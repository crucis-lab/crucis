"""Opaque all-selected barrier and exact occurrence callback controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from copy import deepcopy
from multi_input_phase_case import complete
from multi_input_case import capture
from crucis_causal.continuous import proof_set_admission as a
from crucis_causal.execution.model import ExecutionError
from crucis_causal.execution.qualification_control import QualificationHold


class Readiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=TemporaryDirectory(prefix='mi-readiness-');cls.x=complete(Path(cls.temp.name))
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_actual_all_selected_barrier_and_exact_callbacks(self):
        x=self.x
        self.assertTrue(x.readiness.ready,x.readiness.payload['facets'])
        x.control.install_readiness(x.readiness)
        for _ in range(8):
            for j in range(3):
                self.assertEqual(a.exact_emission(x.readiness,x.control,x.window.x.r.emissions[j]),
                    (x.window.x.specs[j]['data']['content_digest']['value'],'test_fixture'))
        self.assertEqual(x.control.inspect()['used']['cold_check'],3)

    def test_no_dict_or_fixture_native_authority_or_unselected_emission(self):
        x=self.x
        with self.assertRaises(QualificationHold):x.control.install_readiness(x.readiness.payload)
        with self.assertRaises(ExecutionError):a.exact_emission(x.readiness,x.control,x.window.x.r.emissions[0],native=True)
        with self.assertRaises(ExecutionError):a.exact_emission(x.readiness,x.control,x.window.x.r.emissions[3])

    def test_missing_policy_or_changed_observation_holds(self):
        x=self.x;f=x.window.x.f
        ready=a.assess(x.window.manifest_pin,population=x.window.x.population,phase=x.phase,observation_pin=x.observation,
            header=x.header,procedure=x.procedure,read=f.read())
        self.assertFalse(ready.ready)
        from crucis_causal.continuous import multi_input_records as wire
        h=wire.resolver(f.read()).artifact(x.observation,'VerificationObservation');h['checks'][2]['state']='started_unknown'
        changed=capture(f,'VerificationObservation',h)
        held=a.assess(x.window.manifest_pin,population=x.window.x.population,phase=x.phase,observation_pin=changed,
            header=x.header,procedure=x.procedure,read=f.read())
        self.assertFalse(held.ready);self.assertEqual(held.payload['facets']['cold_coverage']['state'],'unresolved')


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
