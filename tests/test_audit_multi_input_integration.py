"""MI10 connected controlled accounts/windows and original-evidence recovery."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
from multi_input_phase_case import complete
from multi_input_window_case import window
from crucis_causal.execution.proof_control import ProofSetControl
from crucis_causal.execution.proof_phase import PhaseCoordinator
from crucis_causal.execution import proof_process,codec
from crucis_causal.execution.model import canonical,digest,ExecutionError
from crucis_causal.execution.qualification_control import QualificationHold
from crucis_causal.continuous import multi_input_records as wire,packages,proof_verifier
from crucis_causal.q1_pilot import multi_input_host as host,multi_input_manifest as manifests


class JoinedWindows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=TemporaryDirectory(prefix='mi-joined-free-')
        cls.x=complete(Path(cls.temp.name))
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_complete_six_account_three_selected_and_no_native_permission(self):
        x=self.x
        self.assertEqual(len(x.window.x.population.payload['members']),6)
        self.assertEqual(len(x.phase.body['results']),3)
        self.assertTrue(x.readiness.ready,x.readiness.payload['facets'])
        self.assertTrue(all(r['state']=='result_recorded' for r in x.coordinator.lookup(x.phase.body['operation_id'])['checks']))
        prepared=host.prepare(x.window.manifest_pin,x.window.x.f.read())
        binding=host.HostBinding(prepared,x.readiness,x.control)
        with self.assertRaises(ExecutionError):binding.before_slot('N01',read=x.window.x.f.read(),current_qualification=lambda:True,native=True)
        self.assertTrue(all(s[1]=='undispatched' for s in x.control.inspect()['slots']))

    def test_lost_ready_ack_and_cold_phase_lookup_do_not_replay(self):
        x=self.x
        def lost(_):raise OSError('controlled readiness reply loss')
        with self.assertRaises(OSError):x.control.install_readiness(x.readiness,fault=lost)
        with closing(x.control._db()) as db:self.assertEqual(x.control._meta(db)['proof_readiness'],x.readiness.payload)
        before=x.control.inspect()['used'];f=x.window.x.f
        def read_result(pin,raw):
            f.add(codec.parse_snapshot(raw,f.read().limits))
            return wire.validate('MaterialAssessment',wire.resolver(f.read()).artifact(pin,'MaterialAssessment'))
        with patch.object(packages,'assess_captured',side_effect=AssertionError('recovery must not replay')):
            phase=x.coordinator.restore(x.phase.body['operation_id'],root=Path(self.temp.name)/'retained',
                program=proof_process.install_program(Path(proof_verifier.__file__),scope='test_fixture'),
                qualify_capture=lambda binding:digest(canonical(binding)),read_result=read_result)
        self.assertEqual(phase.body['results'],x.phase.body['results'])
        self.assertEqual(x.control.inspect()['used'],before)

    def test_takeover_cannot_inherit_old_opaque_readiness(self):
        x=self.x;x.control.install_readiness(x.readiness)
        owner=x.control.owner
        x.control.takeover('replacement-owner',expected_owner=owner,expected_clock_identity='perf_counter')
        with self.assertRaises(QualificationHold):x.control.begin_slot('N01')
        fresh=ProofSetControl(x.control.path,clock=time.perf_counter_ns,live_gate=lambda:True,owner='replacement-owner')
        with self.assertRaisesRegex(QualificationHold,'readiness_owner'):fresh.begin_slot('N01')


class PaidShapeControlledOnly(unittest.TestCase):
    def test_single_selected_paid_envelope_still_has_complete_six_account_and_no_native_permission(self):
        w=window(paid=True)
        self.assertEqual(len(w.proof_set['selected']),1)
        self.assertEqual(len(w.x.population.payload['members']),6)
        self.assertEqual(len(manifests.validate(w.manifest,w.x.f.read())),8)
        self.assertEqual(w.manifest['limits']['provider']['kind'],'paid')
        self.assertTrue(all(s['route']['kind']=='native_automatic' for s in w.manifest['workflow_slots']))
        with TemporaryDirectory(prefix='mi-joined-paid-shape-') as root:
            x=complete(Path(root),w)
            self.assertTrue(x.readiness.ready,x.readiness.payload['facets'])
            self.assertEqual(len(x.phase.body['results']),1)
            self.assertNotIn('physical_attempts',x.control.inspect()['used'])
            from crucis_causal.continuous.proof_set_admission import exact_emission
            from crucis_causal.execution.model import ExecutionError
            with self.assertRaises(ExecutionError):exact_emission(x.readiness,x.control,w.x.r.emissions[0],native=True)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
