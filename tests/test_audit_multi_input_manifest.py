"""Complete controlled free manifest and adverse exact joins; no native work."""
from copy import deepcopy
import unittest
from multi_input_window_case import window
from crucis_causal.q1_pilot import multi_input_manifest as m,multi_input_realization as realization
from crucis_causal.execution.model import ExecutionError


class Manifests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.w=window()

    def test_complete_three_input_eight_workflow_free_plan(self):
        rows=m.validate(self.w.manifest,self.w.x.f.read())
        self.assertEqual(len(rows),8);self.assertEqual([r[3] for r in rows],['PC']*6+['FGES']*2)
        self.assertEqual(len(set(r[0] for r in rows)),3)
        self.assertEqual(len(realization.prepare(self.w.population_pin,[s['input_key'] for s in self.w.selected],self.w.x.f.read(),purpose='controlled_fixture')),3)
        self.assertEqual(self.w.manifest['limits']['provider'],'zero_provider')

    def test_exact_limits_documents_order_and_joins(self):
        for mutate in (lambda v:v['limits']['counters'][0].update(maximum='0'),
            lambda v:v['workflow_slots'][0].update(condition=v['workflow_slots'][1]['condition']),
            lambda v:v['workflow_slots'][0].update(input_key=v['workflow_slots'][2]['input_key']),
            lambda v:v['documents'][1]['stage'].update(disposition='forbidden_by_route'),
            lambda v:v['workflow_slots'][0]['route'].update(route='FGES')):
            v=deepcopy(self.w.manifest);mutate(v)
            with self.assertRaises(ExecutionError):m.validate(v,self.w.x.f.read())

    def test_v4_adaptation_preserves_native_choices_and_legacy_plan(self):
        base={'native':{'selection':'automatic','pruning':{'iterations':20}},'source_pins':{},'mechanical_helpers':{}}
        value=m.make_v4_plan(base,slot_key='N01',condition='B0',data=self.w.x.r.candidates[0].csv,
            worker_sha256='a'*64,wire_guard_sha256='b'*64)
        self.assertEqual(value['native'],base['native']);self.assertNotIn('case',base)
        self.assertIs(type(value['case']['bytes']),int)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
