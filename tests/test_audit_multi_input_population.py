"""Actual six-occurrence joins over public fixtures; no scientific sampling."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from multi_input_population_case import fixture
from multi_input_case import capture
from crucis_causal.continuous import population_admission as pop,packages,multi_input_records as wire
from crucis_causal.execution.model import ExecutionError


class Populations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.x=fixture()

    def test_complete_six_and_no_replay_during_join(self):
        with patch.object(packages,'assess_captured',side_effect=AssertionError('population must not replay')):
            p=self.x.assess()
        self.assertTrue(p.ready,p.payload['facets']);self.assertEqual(len(p.payload['members']),6)
        self.assertEqual(len(set(m['case_slot']['target'] for m in p.payload['members'])),6)

    def test_missing_proof_retains_all_six_rows(self):
        empty=pop.EvidenceIndex(self.x.f.read)
        p=self.x.assess(evidence=empty)
        self.assertFalse(p.ready);self.assertEqual(len(p.payload['members']),6)
        self.assertEqual(p.payload['facets']['material_coverage']['state'],'unresolved')

    def test_missing_or_mutated_order_cannot_become_ready(self):
        for assigned in (self.x.orders[:5],deepcopy(self.x.orders)):
            if len(assigned)==6:assigned[0]['binding']['value']['rank']['value']='1'
            p=self.x.assess(assigned=assigned)
            self.assertFalse(p.ready)

    def test_wrong_source_and_duplicate_occurrence_reject(self):
        t=wire.resolver(self.x.f.read()).artifact(self.x.tranche,'TrancheSpec')
        t['slots'][0]['generation_spec']=t['slots'][1]['generation_spec']
        p=self.x.assess(tranche_pin=capture(self.x.f,'TrancheSpec',t))
        self.assertFalse(p.ready);self.assertEqual(p.payload['facets']['source_allocation']['state'],'rejected')
        t['slots'][0]['input_key']=t['slots'][1]['input_key']
        with self.assertRaises(ExecutionError):wire.validate('TrancheSpec',t)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
