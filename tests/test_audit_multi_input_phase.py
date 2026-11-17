"""MI05 actual three-source phase, exact cold intent and original recovery."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from multi_input_phase_case import complete
from crucis_causal.execution import proof_process
from crucis_causal.continuous import proof_verifier
from crucis_causal.execution.qualification_control import QualificationHold

class ColdPhase(unittest.TestCase):
    def test_actual_three_source_checks_original_phase_and_recovery(self):
        with TemporaryDirectory(prefix='mi-owned-cold-') as root:
            x=complete(Path(root));body=x.phase.body
            self.assertEqual(len(body['results']),3)
            self.assertTrue(all(v['state']=='verified' for r in body['results'] for v in r['facets'].values()))
            operation=body['operation_id'];snap=x.coordinator.lookup(operation)
            self.assertEqual(snap['state'],'closed_complete')
            self.assertEqual([r['state'] for r in snap['checks']],['result_recorded']*3)
            before=x.control.inspect()['used']
            with self.assertRaisesRegex(QualificationHold,'reconcile_only'):
                x.coordinator.run(operation,snap['body'],program=proof_process.install_program(Path(proof_verifier.__file__),scope='test_fixture'),
                    root=Path(root)/'never',prepare_sources=lambda:(_ for _ in ()).throw(AssertionError('must not reenter')),
                    capture_result=lambda x:x,validate_result=lambda x,y:x)
            self.assertEqual(x.control.inspect()['used'],before)
            self.assertLess(int(body['receipt']['work_finished_ns'])-snap['anchor'],110*10**9)
            self.assertLess(int(body['receipt']['finished_ns'])-snap['anchor'],120*10**9)

if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
