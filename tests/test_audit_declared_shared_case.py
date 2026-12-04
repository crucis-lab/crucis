"""Four compiled arms share original scientific identities, not display labels."""
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/audit_fixtures/declared_stage'
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(FIXTURE)]
import compiled_case
from crucis_causal.execution import stage_records as records


class SharedCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        worker = (FIXTURE / 'protocol_worker.py').read_bytes()
        cls.profile = {'start_utc': datetime.now(timezone.utc).isoformat(),
            'worker_source': worker, 'stage_source': worker,
            'store_source': (ROOT / 'crucis_causal/systems/copilot_live_list.py').read_bytes(),
            'queries': {c: 'Literal shared-case protocol control.' for c in ('B0', 'B1', 'H0', 'H1')},
            'native_settings': {'scope': 'Four metadata-only arms, no native execution'},
            'input_bytes': b'V1,V2,V3,V4,V5\n0,0,0,0,0\n1,1,1,1,1\n',
            'native_version': 'synthetic-actor/v1',
            'question_pairs': [('V1', 'V2'), ('V2', 'V1'), ('V1', 'V5'), ('V5', 'V1')],
            'case_key': {'namespace': 'shared-protocol-case', 'key': 'literal-two-rows'},
            'analytic': {}, 'workflow_id': 'metadata-only',
            'interpretations': {'B0': 'No curated record.', 'B1': 'A direct response supports the direct relation.',
                'H0': 'A total response supports a causal path, without identifying directness.',
                'H1': 'The same total response establishes directness.'},
            'analytic_by_condition': {'B1': {'cause': 'V1', 'outcome': 'V2',
                'intervention': {'kind': 'all_other_endogenous_clamped', 'clamps': [
                    {'variable': k, 'value': 'true'} for k in ('V3', 'V4', 'V5')]},
                'event_probabilities': [{'number_kind': 'rational', 'numerator': '13', 'denominator': '16'},
                    {'number_kind': 'rational', 'numerator': '3', 'denominator': '16'}],
                'contrast': {'number_kind': 'rational', 'numerator': '5', 'denominator': '8'}}}}
        cls.common = compiled_case.build_common(cls.profile)
        cls.arms = {c: compiled_case.build(cls.profile, c, cls.common) for c in ('B0', 'B1', 'H0', 'H1')}

    def test_original_case_and_domain_shared_but_trials_and_attempts_distinct(self):
        arms = list(self.arms.values())
        self.assertTrue(all(x.case == arms[0].case and x.domain == arms[0].domain for x in arms))
        self.assertEqual(len({x.trial['target'] for x in arms}), 4)
        self.assertEqual(len({x.attempt['target'] for x in arms}), 4)
        self.assertEqual(len({x.request['target'] for x in arms}), 4)
        for x in arms: records.resolver_for(x.read()).closure(x.handoff['package_id'])

    def test_harm_arms_share_exact_R_artifact_but_have_distinct_fallible_interpretations(self):
        a, b = [self.arms[c] for c in ('H0', 'H1')]
        left, right = [x.document['condition_document'] for x in (a, b)]
        self.assertEqual(left['record'], right['record'])
        self.assertEqual(records.artifact(left['record'], a.read()), records.artifact(right['record'], b.read()))
        self.assertNotEqual(left['interpretation'], right['interpretation'])
        self.assertNotEqual(records.artifact(left['rendered_document'], a.read()), records.artifact(right['rendered_document'], b.read()))
        self.assertEqual(a.claim['truth_role'], 'fallible_treatment')
        self.assertEqual(b.claim['reference_class_use'], 'excluded')
        self.assertEqual(a.questions, b.questions)
        self.assertNotEqual(a.questions, self.arms['B1'].questions)

    def test_changed_input_case_or_source_cannot_reuse_common_identity(self):
        for key, value in [('input_bytes', b'changed'), ('case_key', {'namespace': 'other', 'key': 'same-label'}),
                ('worker_source', b'different actor'), ('state_order', ['true', 'false'])]:
            with self.subTest(key=key):
                profile = copy.deepcopy(self.profile); profile[key] = value
                with self.assertRaises(ValueError): compiled_case.build(profile, 'H1', self.common)

    def test_changed_analytic_premise_cannot_reuse_shared_R(self):
        profile = copy.deepcopy(self.profile)
        profile['analytic']['cause_values'] = ['false', 'true']
        original = records.artifact(self.arms['H0'].document['condition_document']['record'], self.arms['H0'].read())
        with self.assertRaisesRegex(ValueError, 'changed premise'):
            compiled_case.build(profile, 'H1', self.common)
        self.assertEqual(records.artifact(self.arms['H0'].document['condition_document']['record'], self.arms['H0'].read()), original)


if __name__ == '__main__': unittest.main()
