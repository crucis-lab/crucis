"""TP01-TP04: exactly four real owned helpers, one 30-second collection window."""
import json
import sys
import time
import unittest

from crucis_causal.execution.model import canonical
from crucis_causal.q1_pilot import timing as t


class RealTimingProcesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.deadline=time.perf_counter_ns()+30_000_000_000
        cls.entries=0
        cls.context=t.CollectionContext(t.POLICY_HASHES['owned_qualification_window'],
            lambda:max(0,cls.deadline-time.perf_counter_ns()))

    def execute(self,source,data,work):
        self.__class__.entries+=1
        self.assertLessEqual(self.entries,4)
        self.assertGreater(self.context.remaining(),work)
        command=[sys.executable,'-I','-B','-c',source]
        program={'kind':'controlled_helper','source_sha256':t._hash(source.encode()),'command_sha256':t._hash(canonical(command))}
        r=t.run_owned(command,data,attempt_id='a'*64,stage='simulate',work_ns=work,
            collection_context=self.context,program=program)
        assessment=t.verify_timing_receipt(r,expected_attempt_id='a'*64,expected_stage='simulate',
            expected_input_sha256=t._hash(data),expected_runtime_sha256=t.runtime_identity(),
            expected_build=t.source_pins(),expected_program=program,
            expected_collection_basis=t.POLICY_HASHES['owned_qualification_window'])
        self.assertEqual(assessment.integrity,'verified',(assessment,r))
        return r,assessment

    def test_TP01_input_and_normal_completion(self):
        data=b'"'+b'a'*262142+b'"'
        r,a=self.execute('import sys,json; d=sys.stdin.buffer.read(); print(json.dumps({"status":"ok","bytes":len(d)}))',data,2_000_000_000)
        self.assertEqual(a.on_time,'yes')
        self.assertEqual(json.loads(t._capture_value(r['stdout']))['bytes'],262144)
        self.assertEqual(r['settlement'],'settled')

    def test_TP02_backpressured_input_deadline(self):
        r,a=self.execute('import sys,time; time.sleep(3); sys.stdin.buffer.read(); print("done")',
            b'"'+b'a'*262142+b'"',50_000_000)
        self.assertEqual(a.deadline,'reached')
        self.assertEqual(r['disposition'],'deadline_timeout')
        self.assertEqual(r['settlement'],'settled')
        self.assertFalse(any(e['kind']=='input_finished' for e in r['events']))

    def test_TP03_output_limit_retains_only_prefix(self):
        r,a=self.execute('import sys; sys.stdout.buffer.write(b"x"*8193); sys.stdout.buffer.flush()',b'',2_000_000_000)
        self.assertEqual(r['disposition'],'guard_abort')
        self.assertEqual(r['reason'],'output_limit')
        self.assertEqual(r['stdout']['state'],'prefix')
        self.assertEqual(len(t._capture_value(r['stdout'])),8192)
        self.assertEqual(a.on_time,'no')

    def test_TP04_invalid_body_keeps_known_settlement(self):
        r,a=self.execute('print("{not-json")',b'',2_000_000_000)
        self.assertEqual(a.settlement,'settled')
        with self.assertRaises(ValueError):json.loads(t._capture_value(r['stdout']))


if __name__=='__main__':unittest.main()
