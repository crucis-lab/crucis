"""Actual S3 owner revocation at host receiver callback boundary; no native run."""
import copy
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'tests'))
from declared_broker_case import Environment
from crucis_causal.execution.journal import resolve_binding
from crucis_causal.execution.model import ExecutionError, identity, reference
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.stage_owner_guard import LiveStageOwnerGuard
from crucis_causal.execution import stage_records as records


class OwnerGuardTests(unittest.TestCase):
    def admitted(self,root):
        env=Environment(root)
        prepared=env.plan(); self.assertEqual(prepared.state,'completed',prepared.issues)
        admitted=env.admit(prepared.value); self.assertEqual(admitted.state,'completed',admitted.issues)
        binding=resolve_binding(prepared.value.binding,prepared.value.source_view.package_id,records.resolver_for(env.context.read))
        guard=LiveStageOwnerGuard(env.x.before)
        entries=((env.owner,admitted.value.live_grants[0],replace(env.octx,read=env.context.read)),)
        guard.bind(prepared.value.command,binding,entries)
        return env,prepared.value,admitted.value,binding,guard,entries

    def test_actual_grant_is_rechecked_after_revocation_not_receipt_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            env,prepared,admission,_,guard,_=self.admitted(Path(tmp))
            self.assertTrue(guard.guard('insert_document_once',prepared.command,env.x.before))
            env.owner.authority.revoke(admission.live_grants[0])
            self.assertFalse(guard.guard('insert_document_once',prepared.command,env.x.before))
            self.assertEqual(env.memory.appends,0)

    def test_revocation_between_durable_applying_fence_and_callback_keeps_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            env,prepared,admission,_,guard,_=self.admitted(Path(tmp)); checks=[]
            def final_guard(operation,command,before):
                allowed=guard.guard(operation,command,before)
                if operation=='insert_document_once':
                    checks.append(allowed)
                    if len(checks)==1: env.owner.authority.revoke(admission.live_grants[0])
                return allowed
            env.receiver.guard=supplied_callable(final_guard)
            with self.assertRaisesRegex(ExecutionError,'live_receiver_owner_denied'):
                env.receiver.insert_document_once(env.channel,prepared.command,'Supplement')
            self.assertEqual(checks,[True,False]); self.assertEqual(env.memory.appends,0)
            # Read the retained fence with the separately supplied fixture read
            # authority; a revoked insertion grant is not lookup authority.
            env.receiver.guard=supplied_callable(env.memory.guard)
            self.assertEqual(env.receiver.lookup_insertion(env.channel,prepared.command)['classification'],'unknown')

    def test_wrong_command_state_role_and_serialized_grant_do_not_authorize(self):
        with tempfile.TemporaryDirectory() as tmp:
            env,prepared,_,binding,guard,entries=self.admitted(Path(tmp))
            self.assertFalse(guard.guard('insert_document_once',reference(identity(),'effect_command',identity()),env.x.before))
            changed=copy.deepcopy(env.x.before); changed['owner_epoch']='different'
            self.assertFalse(guard.guard('insert_document_once',prepared.command,changed))
            self.assertFalse(guard.guard('advance',prepared.command,env.x.before))
            self.assertFalse(guard.guard('lookup_insertion',prepared.command,env.x.before))
            self.assertFalse(guard.guard('takeover',None,env.x.before))
            with self.assertRaisesRegex(ExecutionError,'actual_stage_owner_grants_required'):
                guard.bind(prepared.command,binding,((env.owner,{'grant':'claimed'},env.octx),))
            guard.bind(prepared.command,binding,entries)


if __name__=='__main__': unittest.main()
