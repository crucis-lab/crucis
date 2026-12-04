"""Pre-entry and uncertain-creation controls; these mocks launch zero helpers."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
import unittest
from crucis_causal.execution import proof_process as p
from crucis_causal.execution.qualification_control import QualificationHold


class BeforeEntry(unittest.TestCase):
    def test_unknown_or_expired_clock_never_enters_constructor(self):
        with TemporaryDirectory(prefix='mi-before-entry-') as root:
            path=Path(root)/'guarded.py';path.write_text('raise AssertionError("must not run")',encoding='utf8')
            program=p.install_program(path,scope='test_fixture')
            for clock,reason in ((lambda:'unknown','clock_unavailable_before_creation'),(lambda:110,'work_deadline_before_creation')):
                with patch.object(p.subprocess,'Popen',side_effect=AssertionError('constructor must not enter')) as called:
                    value=p.OwnedProofProcess().run(program,b'{}',operation_id=str(uuid4()),anchor_ns=0,work_end_ns=110,total_end_ns=120,
                        live_gate=lambda:True,clock=clock)
                self.assertEqual(called.call_count,0);self.assertIs(value.receipt['entered'],False)
                self.assertEqual(value.receipt['reason'],reason)

    def test_failed_creation_ack_does_not_assert_absent_effect(self):
        with TemporaryDirectory(prefix='mi-unknown-entry-') as root:
            path=Path(root)/'guarded.py';path.write_text('pass',encoding='utf8')
            program=p.install_program(path,scope='test_fixture')
            with patch.object(p.subprocess,'Popen',side_effect=OSError('controlled constructor acknowledgement loss')) as called:
                value=p.OwnedProofProcess().run(program,b'{}',operation_id=str(uuid4()),anchor_ns=0,work_end_ns=110,total_end_ns=120,
                    live_gate=lambda:True,clock=lambda:1)
            self.assertEqual(called.call_count,1);self.assertEqual(value.receipt['entered'],'unknown')
            self.assertEqual(value.receipt['settlement'],'unknown')


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
