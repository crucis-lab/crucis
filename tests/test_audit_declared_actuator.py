"""Real private child + host durable receiver; synthetic native state only."""
import copy
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'tests'))
import declared_stage_case as case
from test_audit_execution_wire import implementation
from test_audit_declared_stage_receiver import Memory
from crucis_causal.execution.actuator_accessor import bind_actor
from crucis_causal.execution.model import ExecutionError, identity, reference
from crucis_causal.execution.private_actuator import ActuatorError, PrivateActuator, decode, wire
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.stage_receiver import StageReceiver
from crucis_causal.systems.copilot_live_list import LiveKnowledgeList

WORKER = ROOT/'tests/audit_fixtures/declared_stage/actuator_worker.py'


@contextmanager
def child(root,gate='normal'):
    env = {k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','TEMP','TMP','PATH') if k in os.environ}
    proc = subprocess.Popen([sys.executable,'-I','-B',str(WORKER),'--oracle',str(root/'oracle.jsonl'),'--gate',gate],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    actor = PrivateActuator(proc,hashlib.sha256(WORKER.read_bytes()).hexdigest(),timeout=2)
    try: yield actor,proc
    finally:
        if proc.poll() is None: proc.kill()
        proc.wait(timeout=5); actor.release_after_exit()


class NativeActuatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = case.bind_stage(case.build())
        cls.pin = implementation((ROOT/'crucis_causal/execution/actuator_accessor.py').read_bytes())

    def receiver(self,root,actor,disposition='one_by_policy',*,create=True):
        initial = actor.ready()
        before = {**copy.deepcopy(self.fixture.before),**initial}
        memory = Memory(before)
        receiver = StageReceiver(root/'host.sqlite',before,self.fixture.schedule['bounds'],disposition,
            bind_actor(actor,before,self.pin),supplied_callable(memory.guard),supplied_callable(memory.clock),create=create)
        return receiver,receiver.open_channel(),memory

    def test_actual_child_append_replay_then_one_release_without_native_completion_claim(self):
        with tempfile.TemporaryDirectory() as tmp, child(Path(tmp)) as (actor,proc):
            root = Path(tmp); receiver,channel,_ = self.receiver(root,actor)
            command = reference(identity(),'effect_command',identity())
            first = receiver.insert_document_once(channel,command,'Scoped record')
            self.assertEqual(first['after']['documents'],['Generated','Scoped record'])
            calls = actor.calls
            self.assertEqual(receiver.insert_document_once(channel,command,'Scoped record'),first)
            self.assertEqual(actor.calls,calls)
            receipt = receiver.advance_after_delivery(channel,reference(identity(),'effect_command',identity()),command)
            self.assertEqual(receipt['advancement'],'callback_returned')
            self.assertEqual(receipt['native_completion'],'not_established')
            proc.wait(timeout=5)
            self.assertEqual((root/'oracle.jsonl').read_text().count('"event":"callback_return"'),1)
            self.assertEqual((root/'oracle.jsonl').read_text().count('"event": "append"'),1)

    def test_revoked_host_guard_prevents_any_append_rpc(self):
        with tempfile.TemporaryDirectory() as tmp, child(Path(tmp)) as (actor,_):
            root = Path(tmp); receiver,channel,memory = self.receiver(root,actor)
            memory.allowed = False; before = actor.calls
            with self.assertRaisesRegex(ExecutionError,'live_receiver_owner_denied'):
                receiver.insert_document_once(channel,reference(identity(),'effect_command',identity()),'Supplement')
            self.assertEqual(actor.calls,before)
            self.assertFalse((root/'oracle.jsonl').exists())

    def test_no_document_release_and_observer_close_leave_work_alive(self):
        with tempfile.TemporaryDirectory() as tmp, child(Path(tmp),'remain_alive') as (actor,proc):
            root = Path(tmp); receiver,channel,_ = self.receiver(root,actor,'none_by_condition')
            receipt = receiver.advance_without_document(channel,reference(identity(),'effect_command',identity()))
            self.assertEqual(receipt['before_advance']['documents'],['Generated'])
            actor.close_observation(); self.assertIsNone(proc.poll())
            with self.assertRaisesRegex(ActuatorError,'connection_unavailable'): actor.read()

    def test_killed_during_native_mutation_retains_host_fence_and_never_reapplies(self):
        for gate,expected in (('before_append',False),('after_append',True)):
            with self.subTest(gate=gate), tempfile.TemporaryDirectory() as tmp, child(Path(tmp),gate) as (actor,proc):
                root=Path(tmp); receiver,channel,_=self.receiver(root,actor)
                command=reference(identity(),'effect_command',identity()); errors=[]
                def send():
                    try: receiver.insert_document_once(channel,command,'Supplement')
                    except Exception as exc: errors.append(exc)
                thread=threading.Thread(target=send); thread.start()
                deadline=time.monotonic()+5
                while not (root/'oracle.jsonl.ready').exists() and time.monotonic()<deadline: time.sleep(.01)
                self.assertTrue((root/'oracle.jsonl.ready').exists())
                proc.kill(); proc.wait(timeout=5); thread.join(5)
                self.assertFalse(thread.is_alive()); self.assertEqual(len(errors),1)
                self.assertEqual(receiver.lookup_insertion(channel,command)['classification'],'unknown')
                calls=actor.calls
                with self.assertRaisesRegex(ExecutionError,'insertion_unresolved_no_reapply'):
                    receiver.insert_document_once(channel,command,'Supplement')
                self.assertEqual(actor.calls,calls)
                self.assertEqual((root/'oracle.jsonl').exists(),expected)

    def test_wrong_actual_worker_pin_poisons_connection_without_rpc(self):
        with tempfile.TemporaryDirectory() as tmp, child(Path(tmp),'wrong_pin') as (actor,_):
            with self.assertRaisesRegex(ActuatorError,'ready_binding'): actor.ready()
            with self.assertRaisesRegex(ActuatorError,'connection_unavailable'): actor.read()
            self.assertEqual(actor.calls,0)

    def test_live_list_replacement_and_reordered_columns_reject(self):
        state=SimpleNamespace(user_data=SimpleNamespace(knowledge_docs=['Generated'],processed_data=SimpleNamespace(columns=['A','B'])))
        accessor=LiveKnowledgeList(state,['A','B'])
        original=state.user_data.knowledge_docs
        state.user_data.knowledge_docs=['Generated']
        with self.assertRaisesRegex(ValueError,'actual_list_identity_changed'): accessor.read()
        state.user_data.knowledge_docs=original; state.user_data.processed_data.columns=['B','A']
        with self.assertRaisesRegex(ValueError,'actual_column_order_changed'): accessor.append('Supplement')
        self.assertEqual(original,['Generated'])

    def test_closed_grammar_rejects_duplicates_numbers_deep_and_oversized_frames(self):
        for raw in (b'{"x":true,"x":false}\n',b'{"x":1}\n',b'{"x":null}\n',wire([[[[[[True]]]]]]),b' '*2300000+b'\n'):
            with self.subTest(size=len(raw)), self.assertRaises(ActuatorError): decode(raw)

    def test_actor_binding_checks_actual_state_and_not_metadata_only(self):
        with tempfile.TemporaryDirectory() as tmp, child(Path(tmp)) as (actor,_):
            initial=actor.ready(); before={**copy.deepcopy(self.fixture.before),**initial}
            before['state_identity']='unobserved identity'
            with self.assertRaisesRegex(ExecutionError,'actual_actor_before_mismatch'): bind_actor(actor,before,self.pin)

    def test_malformed_successful_read_poisons_connection_without_second_exchange(self):
        with tempfile.TemporaryDirectory() as tmp, child(Path(tmp),'bad_read') as (actor,_):
            actor.ready()
            with self.assertRaisesRegex(ActuatorError,'snapshot_shape'): actor.read()
            self.assertEqual(actor.calls,1)
            with self.assertRaisesRegex(ActuatorError,'connection_unavailable'): actor.append('Supplement')
            self.assertEqual(actor.calls,1)

    def test_actual_os_library_writes_cannot_contaminate_private_control_frames(self):
        with tempfile.TemporaryDirectory() as tmp, child(Path(tmp),'os_noise') as (actor,proc):
            self.assertEqual(actor.ready()['documents'],['Generated'])
            self.assertEqual(actor.read()['documents'],['Generated'])
            actor.advance(); proc.wait(timeout=5)
            body=(Path(tmp)/'oracle.jsonl.native.log').read_bytes()
            self.assertIn(b'NATIVE-LIBRARY-STDOUT',body); self.assertIn(b'NATIVE-LIBRARY-STDERR',body)
            self.assertNotIn(b'NATIVE-LIBRARY',b''.join(raw for _,raw in actor.transcript))


if __name__ == '__main__': unittest.main()
