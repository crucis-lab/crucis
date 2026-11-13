"""Actual S3 one-use launch into an owned synthetic child, not a Copilot run."""
import hashlib
import copy
from dataclasses import replace
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'tests'))
sys.path.insert(0,str(ROOT/'tests/audit_fixtures/sc3_runtime'))
import dispatch_case
from crucis_causal.execution.model import ExecutionError, identity
from crucis_causal.execution.model import reference,qualified,unknown,Builder,contract,index,scope
from crucis_causal.execution.coordinator import typed_document,frozen,root_of
from crucis_causal.execution.journal import resolve_binding
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.stage_boundary import BEFORE
from crucis_causal.execution.stage_owner_guard import LiveStageOwnerGuard
from crucis_causal.execution.stage_connection import inspect_connection
from crucis_causal.execution.private_actuator import PrivateActuator
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.staged_process import StagedProcessMechanics
WORKER=ROOT/'tests/audit_fixtures/declared_stage/actuator_worker.py'


class Mechanics(dispatch_case.Mechanics):
    def __init__(self,component,client,expected_mode):
        super().__init__(component,client,expected_mode)
        self.processes=[]; self.gate='normal'; self.oracle=None
        self.actual=StagedProcessMechanics(supplied_callable(super().prepare),supplied_callable(self.spawn),
            hashlib.sha256(WORKER.read_bytes()).hexdigest(),timeout=2)
    def spawn(self,call):
        env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','TEMP','TMP','PATH') if k in os.environ}
        process=subprocess.Popen([sys.executable,'-I','-B',str(WORKER),'--gate',self.gate,'--oracle',str(self.oracle)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        self.processes.append(process); return process
    def invoke(self,call): return self.actual.invoke(call)
    def cleanup(self):
        for process in self.processes:
            if process.poll() is None: process.kill()
            process.wait(timeout=5)
            runtime=next((x for x in self.actual.owned.values() if isinstance(x,PrivateActuator) and x.process is process),None)
            if runtime is not None: runtime.release_after_exit()
            else:
                for stream in (process.stdin,process.stdout,process.stderr): stream.close()


class StagedProcessTests(unittest.TestCase):
    def environment(self,root):
        env=dispatch_case.Environment(root,SimpleNamespace(epoch='0'),scientific_path='local',mechanics_factory=Mechanics)
        env.mechanics.oracle=root/'oracle.jsonl'; self.addCleanup(env.mechanics.cleanup); return env

    def test_real_guarded_launch_has_native_subject_and_handle_and_issue_replay_never_spawns(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=self.environment(Path(tmp)); planned=env.plan(env.launch(mode='local'))
            self.assertEqual(planned.state,'completed',planned.issues)
            admitted=env.admit(planned.value); self.assertEqual(admitted.state,'completed',admitted.issues)
            transmission=identity(); sent=env.issue(admitted.value,transmission=transmission)
            self.assertEqual(sent.state,'completed',sent.issues)
            self.assertEqual(len(sent.value.result.live_handles),1)
            subjects=[r for r in sent.records.records if r['record_type']=='s3.native_subject']
            self.assertEqual(len(subjects),1); self.assertEqual(len(env.mechanics.processes),1)
            runtime=env.mechanics.actual.owned_runtime(planned.value.command)
            self.assertIsInstance(runtime,PrivateActuator); self.assertEqual(runtime.ready()['documents'],['Generated'])
            replay=env.issue(admitted.value,transmission=transmission)
            self.assertNotEqual(replay.state,'rejected',replay.issues)
            self.assertEqual(len(env.mechanics.processes),1)

    def test_revoked_live_grant_prevents_actual_process_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=self.environment(Path(tmp)); planned=env.plan(env.launch(mode='local'))
            self.assertEqual(planned.state,'completed',planned.issues)
            admitted=env.admit(planned.value); self.assertEqual(admitted.state,'completed',admitted.issues)
            env.owner.authority.revoke(admitted.value.live_grants[0])
            result=env.issue(admitted.value)
            self.assertNotEqual(result.state,'completed'); self.assertEqual(env.mechanics.processes,[])

    def test_untrusted_ready_pin_keeps_possible_launch_and_no_paid_or_process_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=self.environment(Path(tmp)); env.mechanics.gate='wrong_pin'
            planned=env.plan(env.launch(mode='local')); self.assertEqual(planned.state,'completed',planned.issues)
            admitted=env.admit(planned.value); self.assertEqual(admitted.state,'completed',admitted.issues)
            transmission=identity(); held=env.issue(admitted.value,transmission=transmission)
            self.assertNotEqual(held.state,'completed'); self.assertEqual(len(env.mechanics.processes),1)
            self.assertTrue(any(e.boundary=='may_have_crossed' for e in held.effects))
            env.issue(admitted.value,transmission=transmission)
            self.assertEqual(len(env.mechanics.processes),1)

    def test_connection_witness_requires_actual_handle_origin_state_and_current_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=self.environment(Path(tmp)); planned=env.plan(env.launch(mode='local'))
            self.assertEqual(planned.state,'completed',planned.issues)
            admitted=env.admit(planned.value); self.assertEqual(admitted.state,'completed',admitted.issues)
            sent=env.issue(admitted.value); self.assertEqual(sent.state,'completed',sent.issues)
            subject=next(r for r in sent.records.records if r['record_type']=='s3.native_subject')
            view=next(v for v in sent.records.dependencies if v.format['name']=='s3.account_package' and any(r['id']==subject['id'] for r in v.records))
            subject_ref=reference(subject['id'],'native_subject',view.package_id)
            handle=sent.value.result.live_handles[0]
            actual=env.driver.connections.get(handle)
            from test_audit_execution_wire import implementation
            pin=implementation(WORKER.read_bytes()); env.include(pin.source_view)
            # An actual context record, with deliberately unresolved temporal
            # qualification. The witness below does not qualify that context
            # for scientific delivery or replace the actual issuer check.
            b=Builder('Controlled handle-context observation; no timing guarantee')
            validity,storage=typed_document(b,contract('s3.payload.validity'),{'owner':env.component,
                'scope':scope(subject_ref),'epoch':actual.epoch,'valid_from':unknown(),'valid_until':unknown(),
                'receiver_check':contract('crucis.synthetic.actual_owner_check'),'revocation':contract('crucis.synthetic.actual_capability')})
            env.include(storage)
            ownership=b.add('ownership_context',{'owner':env.component,'scope':scope(subject_ref),'validity':validity,
                'receiver_guarantee':unknown(),'basis':[subject_ref,planned.value.command],'supersedes':[]})
            audience=root_of(env.view,records.resolver_for(env.context.read))['audience']
            root=b.add('projection_view',{'view_role':'audience_projection','audience':qualified(audience,env.view.package_id),
                'projection_contract':contract('crucis.synthetic.handle_context'),'members':index([ownership,validity]),'claims':index(),'limits':index()})
            observed=frozen(b,root,env.context.read); env.include(observed)
            before={'contract':BEFORE,'attempt':qualified(subject['payload']['origin_attempt'],view.package_id),
                'native_subject':subject_ref,'stage_occurrence':identity(),'boundary':{'name':'crucis.synthetic.stage_ready','version':records.VERSION},
                'ordinal':'1','captured_at':{'time_type':'utc_instant','value':datetime.now(timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z'),
                    'precision':'fractional_second','clock':unknown(),'uncertainty_seconds':unknown()},
                'native_source':pin.reference,'field_name':'global_state.user_data.knowledge_docs','field_type':'list',
                **actual.runtime.ready(),'owner_epoch':actual.epoch,
                'ownership':qualified(ownership,observed.package_id),
                'original_launch':planned.value.command}
            guard=LiveStageOwnerGuard(before)
            binding=resolve_binding(planned.value.binding,planned.value.source_view.package_id,records.resolver_for(env.context.read))
            guard.bind(planned.value.command,binding,((env.owner,admitted.value.live_grants[0],replace(env.octx,read=env.context.read)),))
            witness=inspect_connection(env.driver,handle,before,guard,env.context.read)
            self.assertEqual(witness.current['documents'],['Generated']); self.assertEqual(witness.epoch,actual.epoch)
            self.assertTrue(witness.evidence.dependencies)
            calls=actual.runtime.calls
            with self.assertRaises(ExecutionError): inspect_connection(env.driver,{'handle':'serialized label'},before,guard,env.context.read)
            changed=copy.deepcopy(before); changed['owner_epoch']='different'
            with self.assertRaises(ExecutionError): inspect_connection(env.driver,handle,changed,guard,env.context.read)
            self.assertEqual(actual.runtime.calls,calls)
            env.owner.authority.revoke(admitted.value.live_grants[0])
            with self.assertRaisesRegex(ExecutionError,'actual_stage_live_owner_unestablished'):
                inspect_connection(env.driver,handle,before,guard,env.context.read)
            self.assertEqual(actual.runtime.calls,calls)


if __name__=='__main__': unittest.main()
