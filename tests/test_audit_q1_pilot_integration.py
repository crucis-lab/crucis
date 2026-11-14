"""Cold verification and real local subprocess rehearsal for DLV-08–DLV-10."""

from copy import deepcopy
import os
from pathlib import Path
import tempfile
import unittest

from crucis_causal.q1_pilot.evidence import _comparison_counts, verify_report
from crucis_causal.q1_pilot.manifest import make_manifest
from crucis_causal.q1_pilot.pilot import read_json, rehearse, verify_rehearsal
from crucis_causal.q1_pilot.scheduler import PilotError, read_journal, run_pilot
from crucis_causal.q1_pilot.timing import RECEIPT, REHEARSAL


class PilotIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory(dir=os.environ.get('CRUCIS_TEST_TEMP'))
        cls.addClassCleanup(scratch.cleanup)
        cls.path = Path(scratch.name) / 'rehearsal'
        cls.manifest = make_manifest()
        cls.timing = rehearse(cls.manifest, cls.path, test_timeout=0.05)
        cls.journal = read_journal(cls.path / 'qualification.sqlite')
        cls.report = read_json(cls.path / 'qualification.json')
        cls.late = read_json(cls.path / 'late-evidence.json')

    def test_exact_route_preserves_original_claim_when_later_evidence_is_observed(self):
        self.assertEqual(self.report['known_answer_checks'], {'checked': 39, 'matched': 39})
        self.assertEqual({block['lane'] for block in self.report['blocks']}, {'qualification'})
        self.assertEqual(self.report['counts']['assigned_blocks'], 14)
        changed = [arm for block in self.report['blocks'] for arm in block['arms']
                   if arm['later_assessment'] and arm['decision']['claim'] != arm['later_assessment']['decision']['claim']]
        self.assertEqual({arm['later_assessment']['decision']['claim'] for arm in changed},
                         {'Y->X', 'direct_effect'})
        self.assertTrue(all(arm['decision']['claim'] == 'hold' for arm in changed))
        verify_report(self.manifest, self.journal, self.report, self.late)

    def test_cold_verifier_rejects_false_scope_count_and_delivery_binding(self):
        for field, value in [('scope', 'native workflow improvement'),
                             ('counts', {'assigned_blocks': 16})]:
            with self.subTest(field=field):
                corrupted = {**self.report, field: value}
                with self.assertRaisesRegex(ValueError, 'recomputed'):
                    verify_report(self.manifest, self.journal, corrupted, self.late)
        corrupted = deepcopy(self.journal)
        block = corrupted['blocks']['q-useful_action']
        block['arms']['selective']['steps']['plan']['output']['input_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Unverified plan input'):
            verify_report(self.manifest, corrupted, self.report, self.late)

    def test_real_timeout_and_reconciliation_hold_admission_at_short_test_timeout(self):
        self.assertEqual(self.timing['contract'],REHEARSAL)
        self.assertEqual(self.timing['largest_block']['follow_ups'], 2)
        timeout = self.timing['timeout']
        raw=timeout['receipt']['timing_receipt']
        self.assertEqual(raw['contract'],RECEIPT)
        self.assertEqual(raw['disposition'],'deadline_timeout')
        self.assertEqual(raw['settlement'],'settled')
        deadline=next(e for e in raw['events'] if e['kind']=='deadline_observed')
        self.assertGreaterEqual(int(deadline['stamp']['value']),int(raw['limits']['work_ns']))
        self.assertTrue(deadline['process_alive'])
        diagnostics = {'timeout': timeout}
        if not timeout['settled_and_debited']:
            # Class cleanup removes these files. Retain the actual predicate
            # inputs in the failure receipt instead of guessing after cleanup.
            try:
                journal = read_journal(self.path / 'timeout.sqlite')
                diagnostics.update(timeout_counts=journal['counts'],
                                   timeout_block=journal['blocks']['q-useful_action'])
            except Exception as error:
                diagnostics['journal_diagnostic_error'] = f'{type(error).__name__}: {error}'
        self.assertTrue(timeout['settled_and_debited'], diagnostics)
        self.assertTrue(self.timing['recovery']['same_attempt_and_wave'])
        self.assertFalse(self.timing['development_admission'])
        with self.assertRaisesRegex(ValueError, 'declared development clock'):
            verify_rehearsal(self.manifest, self.path)

    def test_failed_pair_retains_follow_up_work_and_admission_cannot_change(self):
        block = deepcopy(next(row for row in self.report['blocks'] if row['id'] == 'q-useful_action'))
        selective = next(arm for arm in block['arms'] if arm['arm'] == 'selective')
        selective['judgment']['adjudicable'] = False
        comparison = _comparison_counts([block], 'useful_action')[0]
        self.assertEqual(comparison['unresolved'], 1)
        self.assertEqual(comparison['follow_up_attempt_difference'], 1)
        with self.assertRaisesRegex(PilotError, 'admission'):
            run_pilot(self.manifest, self.path / 'qualification.sqlite', lambda *_: self.fail('dispatched'),
                      qualification=True, adjudicate=lambda *_: True, admission={'build': 'changed'})


if __name__ == '__main__':
    unittest.main()
