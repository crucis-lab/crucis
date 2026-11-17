"""Actual owned helper port, not a native application or provider campaign."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from uuid import uuid4

from crucis_causal.execution import proof_process as p
from crucis_causal.execution.qualification_control import QualificationHold


class OwnedProofPort(unittest.TestCase):
    def run_helper(self,source,descriptor=b'{}',*,work=2_000_000_000,on_line=None):
        with TemporaryDirectory(prefix='mi05-controlled-port-') as root:
            path=Path(root)/'helper.py';path.write_text(source,encoding='utf-8')
            program=p.install_program(path,scope='test_fixture');op=str(uuid4());anchor=time.perf_counter_ns()
            driver=p.OwnedProofProcess()
            value=driver.run(program,descriptor,operation_id=op,anchor_ns=anchor,
                work_end_ns=anchor+work,total_end_ns=anchor+4_000_000_000,
                live_gate=lambda:True,on_line=on_line)
            return value,program,op,driver

    def test_actual_normal_entry_and_capture(self):
        v,program,op,driver=self.run_helper('import sys; data=sys.stdin.buffer.read(); print(len(data))')
        result=p.qualify(v,program=program,descriptor=b'{}',operation_id=op)
        self.assertTrue(result['entered']);self.assertEqual(result['settlement'],'settled')
        self.assertEqual(result['input_sent_bytes'],'2');self.assertEqual(driver.inspect_owned(op),'unavailable')
        with self.assertRaises(AttributeError):v.receipt_bytes=b'{}'
        with self.assertRaises(QualificationHold):p.qualify(v.receipt,program=program,descriptor=b'{}',operation_id=op)

    def test_actual_private_request_ack_then_result(self):
        source='import sys\nsys.stdin.buffer.readline()\nsys.stdout.buffer.write(b"request\\n");sys.stdout.buffer.flush()\nack=sys.stdin.buffer.readline()\nsys.stdout.buffer.write(b"done\\n");sys.stdout.buffer.flush()\n'
        seen=[]
        def broker(line):
            seen.append(line)
            return p.ProtocolReply(b'ack' if line==b'request' else b'',line==b'done')
        v,program,op,_=self.run_helper(source,on_line=broker)
        p.qualify(v,program=program,descriptor=b'{}',operation_id=op)
        self.assertEqual(seen,[b'request',b'done'])

    def test_actual_deadline_reaps_owned_helper(self):
        v,program,op,driver=self.run_helper('import time; time.sleep(2)',work=300_000_000)
        self.assertEqual(v.receipt['reason'],'work_deadline')
        self.assertEqual(v.receipt['settlement'],'settled')
        self.assertEqual(driver.inspect_owned(op),'unavailable')
        with self.assertRaises(QualificationHold):p.qualify(v,program=program,descriptor=b'{}',operation_id=op)

    def test_actual_prefix_capture_is_not_full_output(self):
        v,program,op,_=self.run_helper('import sys; sys.stdout.buffer.write(b"x"*8193); sys.stdout.buffer.flush()')
        self.assertEqual(v.receipt['stdout']['state'],'prefix')
        self.assertGreater(int(v.receipt['stdout']['seen_bytes']),8192)
        with self.assertRaises(QualificationHold):p.qualify(v,program=program,descriptor=b'{}',operation_id=op)

    def test_actual_stdin_backpressure_stops_with_original_deadline(self):
        v,program,op,driver=self.run_helper('import time; time.sleep(2)',descriptor=b'x'*262144,work=300_000_000)
        self.assertEqual(v.receipt['reason'],'work_deadline')
        self.assertEqual(v.receipt['input_sent_bytes'],'unknown')
        with self.assertRaises(QualificationHold):p.qualify(v,program=program,descriptor=b'x'*262144,operation_id=op)

    def test_actual_lost_protocol_ack_does_not_launch_again(self):
        source='import sys,time\nsys.stdin.buffer.readline()\nsys.stdout.buffer.write(b"entered\\n");sys.stdout.buffer.flush()\nsys.stdin.buffer.readline()\n'
        def lost(_):raise OSError('controlled lost acknowledgement')
        v,program,op,driver=self.run_helper(source,on_line=lost)
        self.assertEqual(v.receipt['reason'],'process_observation_unavailable')
        self.assertTrue(v.receipt['entered'])
        with self.assertRaises(QualificationHold):p.qualify(v,program=program,descriptor=b'{}',operation_id=op)
        # Private process registry retains the consumed operation even after reap.
        self.assertIn(op,driver._attempts)

    def test_actual_authority_loss_keeps_entered_unknown(self):
        with TemporaryDirectory(prefix='mi05-authority-') as root:
            path=Path(root)/'helper.py';path.write_text('import time; time.sleep(2)',encoding='utf8')
            program=p.install_program(path,scope='test_fixture');driver=p.OwnedProofProcess();op=str(uuid4());start=time.perf_counter_ns();calls=[0]
            def gate():calls[0]+=1;return calls[0]<=2
            v=driver.run(program,b'{}',operation_id=op,anchor_ns=start,work_end_ns=start+10**9,total_end_ns=start+2*10**9,live_gate=gate)
            self.assertEqual(v.receipt['reason'],'permission_lost');self.assertTrue(v.receipt['entered'])
            with self.assertRaises(QualificationHold):driver.run(program,b'{}',operation_id=op,anchor_ns=start,
                work_end_ns=start+10**9,total_end_ns=start+2*10**9,live_gate=lambda:True)

    def test_actual_postwork_collection_cutoff_does_not_infer_settlement(self):
        source='import sys,time\nsys.stdin.buffer.readline()\nsys.stdout.buffer.write(b"done\\n");sys.stdout.buffer.flush()\ntime.sleep(5)\n'
        v,program,op,driver=self.run_helper(source,work=2_000_000_000,on_line=lambda line:p.ProtocolReply(work_complete=True))
        self.assertIn(v.receipt['reason'],('collection_deadline','cleanup_unconfirmed'))
        self.assertGreaterEqual(int(v.receipt['finished_ns']),int(v.receipt['total_end_ns']))
        self.assertNotEqual(v.receipt['work_finished_ns'],'unknown')
        with self.assertRaises(QualificationHold):p.qualify(v,program=program,descriptor=b'{}',operation_id=op)
        # Test teardown settles only the retained owned object, never a PID.
        owned=driver._owned.get(op)
        if owned is not None:
            if owned.poll() is None:owned.kill()
            owned.wait(timeout=1)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
