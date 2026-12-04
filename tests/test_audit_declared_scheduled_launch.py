"""Scientific ENTRY and guarded transport are separate unchanged S3 envelopes."""
import copy
from dataclasses import replace
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'tests'))
import declared_stage_case as case
from crucis_causal.connections import api as s1
from crucis_causal.connections.model import Builder as B1,contract as c1
from crucis_causal.connections.services import RecordBuffer,IdentityService,ContractRegistry
from crucis_causal.connections.ports import prepared_connection
from crucis_causal.execution import api
from crucis_causal.execution.bridge import working_s1
from crucis_causal.execution.journal import resolve_binding
from crucis_causal.execution.model import Builder,contract,index,qualified,reference
from crucis_causal.execution.scheduled_launch import ScheduledLaunchPreparer
from crucis_causal.execution.coordinator import relocate
from crucis_causal.execution import stage_records as records


class ScheduledLaunchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x=x=case.bind_stage(case.build()); resolver=records.resolver_for(x.read())
        buffer=RecordBuffer(B1('Actual protocol native bind; no dispatch'))
        working=working_s1(x.request,x.attempt,resolver,buffer)
        payload=buffer.get(working.request)['payload']
        presentations=tuple(reference(r['id'],'s1.presentation') for r in buffer.snapshot() if r['record_type']=='s1.presentation')
        component=buffer.get(presentations[0])['payload']['recipient']
        registry=ContractRegistry(); registry.register_route(payload['operation'],'recorded',
            presentations=tuple(buffer.get(p)['payload']['information_contract'] for p in presentations))
        services=s1.AdapterServices(IdentityService(),buffer,registry)
        adapter=prepared_connection(component,services,{'kind':'function','entrypoint':c1('canned_test_entry'),'arguments':[]},_routes=('recorded',))
        result=adapter.bind(working.request,s1.PresentedBundle(presentations,payload['presentation_policy']),
            s1.RouteSpec('recorded',c1('recorded'),payload['operation']),s1.DependencyInventory((),case.scope(working.request)),s1.BindContext(services,case.scope(working.request)))
        if result.state!='completed': raise AssertionError([buffer.get(r)['payload'] for r in result.diagnostics])
        native=case.frame1(buffer.builder,[result.value.binding],working.source_views)
        x.all_views[native.package_id]=native
        b=Builder('Pure scheduled launch binding control')
        p=relocate(x.launch_binding.record['payload'],x.launch_binding.context['package_id'])
        for role in p['roles']:
            if role['role']=='s3.role.binding': role['members']=index([qualified(result.value.binding,native.package_id)])
            if role['role']=='s3.role.presentations': role['members']=index([qualified(r,x.request['package_id']) for r in presentations])
        binding=b.add('operation_binding',p)
        root=b.add('projection_view',{'view_role':'audience_projection','audience':x.plan['recipients']['audience'],
            'projection_contract':contract('crucis.scheduled_launch_control'),'members':index([binding]),'claims':index(),'limits':index()})
        view=case.frame3(b,root,tuple(x.all_views.values())); x.all_views[view.package_id]=view
        cls.binding=resolve_binding(qualified(binding,view.package_id),view.package_id,records.resolver_for(x.read()))
        cls.preparer=ScheduledLaunchPreparer(case.ENTRY,contract('crucis.fixture.local_control'),x.schedule_ref)

    def test_actual_s1_binding_and_presentations_project_into_native_arguments_without_effect(self):
        value=self.preparer.prepare(self.binding,self.binding.inputs,self.x.read())
        self.assertEqual(value['schedule'],self.x.schedule_ref)
        self.assertEqual(value['attempt'],self.x.attempt)
        self.assertEqual(value['request'],self.x.request)
        self.assertEqual(len(value['presentations']),2)

    def test_missing_or_reversed_presentation_members_do_not_project(self):
        entries=list(self.binding.inputs.entries)
        missing=api.PinnedInputs(tuple(e for e in entries if e.role!='s3.role.presentations'),self.binding.inputs.source_views)
        with self.assertRaisesRegex(ValueError,'scheduled_presentations_unestablished'):
            self.preparer.prepare(self.binding,missing,self.x.read())
        positions=[i for i,e in enumerate(entries) if e.role=='s3.role.presentations']
        entries[positions[0]],entries[positions[1]]=entries[positions[1]],entries[positions[0]]
        with self.assertRaisesRegex(ValueError,'scheduled_presentations_binding_mismatch'):
            self.preparer.prepare(self.binding,api.PinnedInputs(tuple(entries),self.binding.inputs.source_views),self.x.read())

    def test_unknown_entry_channel_and_extra_invocation_fields_reject(self):
        resolver=records.resolver_for(self.x.read())
        p={r['key']:r['value'] for r in self.binding.record['payload']['parameters']}
        value=resolver.payload(p['invocation']['value'],self.binding.context['package_id'],self.x.registry.payloads)
        for key,replacement in (('native_contract',contract('crucis.unknown_entry')),('channel',contract('crucis.unknown_channel')),('extra',True)):
            changed=copy.deepcopy(value); changed[key]=replacement
            with self.assertRaisesRegex(ValueError,'exact_scheduled_invocation_required'): self.preparer.decode(changed)


if __name__=='__main__': unittest.main()
