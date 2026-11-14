"""RC3 actual shared scientific coordinator eligibility with opt-in codecs."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from continuous_stage_case import build
from crucis_causal.continuous import records,delivery
from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError
from crucis_causal.execution.scientific_channels import ScientificChannelRegistry,DeclaredStageDocumentRule


class ContinuousStage(unittest.TestCase):
    def test_actual_shared_delivery_eligibility_for_real_plan(self):
        x=build('B1')
        reg=ScientificChannelRegistry(record_codecs=(records,))
        reg.register(delivery.POLICY,x.pin,DeclaredStageDocumentRule(x.pin,profile=x.scalar_profile.profile))
        outcome=reg.delivery(x.binding,x.view,x.read())
        self.assertEqual(outcome.policy,delivery.POLICY)
        self.assertEqual(outcome.condition,x.condition)
        with self.assertRaises(ExecutionError):ScientificChannelRegistry().delivery(x.binding,x.view,x.read())
        with self.assertRaises(ExecutionError):reg.delivery(x.binding,x.view,replace(x.read(),access=api.supplied_read([])))

    def test_actual_broker_owners_and_lost_ack_keep_one_append(self):
        from declared_broker_case import Environment
        from test_audit_declared_stage_broker import LostReply
        from crucis_causal.execution.model import identity
        with tempfile.TemporaryDirectory(prefix='crucis-real-broker-') as tmp:
            env=Environment(Path(tmp),case_value=build('H1'),transport_factory=LostReply)
            plan=env.plan();self.assertEqual(plan.state,'completed',plan.issues)
            admission=env.admit(plan.value);self.assertEqual(admission.state,'completed',admission.issues)
            transmission=identity()
            out=env.issue(admission.value,transmission)
            self.assertNotEqual(out.state,'completed')
            self.assertEqual((env.memory.appends,env.transport.sends),(1,1))
            replay=env.issue(admission.value,transmission)
            self.assertNotEqual(replay.state,'completed')
            query=env.plan(env.lookup(plan.value.command));self.assertEqual(query.state,'completed',query.issues)
            admitted=env.admit(query.value);self.assertEqual(admitted.state,'completed',admitted.issues)
            found=env.issue(admitted.value);self.assertEqual(found.state,'completed',found.issues)
            self.assertEqual((env.memory.appends,env.transport.sends),(1,1))
            self.assertFalse(any(r['record_type']=='s3.exposure_entry' for r in found.records.records))


if __name__=='__main__':unittest.main()
