"""New S2 conditions/trials keep their own identities and do not assert passes."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
import declared_stage_case as case
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import qualified
from crucis_causal.experiments import core
from crucis_causal.experiments.api import PlanAssessmentContext
from crucis_causal.experiments.declared_trial import Channel,NativeProjection,TrialSpec,prepare
from crucis_causal.experiments.model import contract,known,not_applicable
from crucis_causal.experiments.services import AssessmentRegistry


class DeclaredTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.x=case.bind_stage(case.build())

    def prepare_spec(self,condition='B0'):
        x=self.x; resolver=records.resolver_for(x.read())
        trial,tpid=resolver.record(x.trial,x.trial['package_id'])
        slot=qualified(trial['payload']['case_requirement'],tpid); slot_value,spid=resolver.record(slot,slot['package_id'])
        req=qualified(slot_value['payload']['requirement'],spid)
        policy,ipid=resolver.record(x.information,x.information['package_id']); channels=[]
        for r in policy['payload']['channels']['members']:
            channel,cpid=resolver.record(r,ipid); p=channel['payload']
            channels.append(Channel(p['information'],known(qualified(p['recipient']['value'],cpid)),
                known(qualified(p['domain']['value'],cpid)),known(qualified(p['payload_requirement']['value'],cpid)),
                p['disposition'],tuple(qualified(r,cpid) for r in p['parameters'])))
        request,rpid=resolver.record(x.request,x.request['package_id']); p=request['payload']
        configuration=next(r for r in x.initial.records if r['record_type']=='s1.configuration')
        from crucis_causal.execution.model import reference
        native=NativeProjection(x.native_entry,qualified(reference(configuration['id'],'s1.configuration'),x.initial.package_id),
            p['operation'],contract('s2.roles_or_abstention'),'recorded',{'name':'s1.recorded','version':'0.1.0-proposal.1'},
            p['completion'],x.policy,not_applicable(),not_applicable())
        spec=TrialSpec(x.case,slot,req,x.task,x.domain['variables'],{'namespace':'protocol-new-condition','key':condition},
            {'namespace':'protocol-test','key':'new-attempt-not-independent-case'},contract('s2.declared_development'),
            native,tuple(channels),(x.case,x.task),())
        views=tuple(v for v in resolver.closure(x.run['package_id']) if v.format['name'] in ('s1.connection_package','s2.experiment_package'))
        writer,context=case.s2writer(views)
        return writer,context,spec

    def test_constructs_new_trial_without_relabeling_previous_condition(self):
        writer,context,spec=self.prepare_spec(); result=prepare(spec,context)
        self.assertEqual(result.state,'completed',result.diagnostics)
        trial=writer.get(result.value.trial); condition=writer.get(result.value.condition)
        self.assertEqual(condition['payload']['condition_key']['key'],'B0')
        self.assertEqual(trial['payload']['condition'],result.value.condition)
        self.assertNotEqual(result.value.trial['target'],self.x.trial['target'])
        self.assertFalse(any(r['record_type']=='s2.assessment' for r in result.additions.records))

    def test_new_condition_does_not_itself_admit_a_run(self):
        writer,context,spec=self.prepare_spec(); draft=prepare(spec,context).value
        result=core.bind_run(draft.plan,draft.trial,draft.resolution,(),(),PlanAssessmentContext(context.read,context,AssessmentRegistry()))
        self.assertNotEqual(result.state,'completed'); self.assertTrue(result.diagnostics)

    def test_ambiguous_channel_rejects_atomically(self):
        writer,context,spec=self.prepare_spec(); before=set(writer._records)
        result=prepare(replace(spec,channels=(*spec.channels,spec.channels[0])),context)
        self.assertEqual(result.state,'rejected'); self.assertEqual(set(writer._records),before)
        self.assertIn('s2.declared_channel_ambiguous',[i.code for i in result.diagnostics])

    def test_wrong_case_requirement_does_not_create_ready_metadata(self):
        writer,context,spec=self.prepare_spec(); before=set(writer._records)
        result=prepare(replace(spec,case_requirement=self.x.payload_requirement),context)
        self.assertEqual(result.state,'rejected'); self.assertEqual(set(writer._records),before)


if __name__=='__main__': unittest.main()
