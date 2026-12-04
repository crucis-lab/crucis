"""Genuine new S2 B0 binding around a controlled local input/continuation fixture.

No native Copilot, sampled data, independent scientific case or S7 certificate.
The literal data and neutral query are actually supplied to the controlled
memory accessor. Its explicit finite-input profile is the qualification premise.
"""
import copy
from dataclasses import replace
from pathlib import Path
import tempfile
from types import SimpleNamespace

import declared_stage_case as case
from declared_controlled_reference_case import Fixture
from test_audit_declared_trial import DeclaredTrialTests
from test_audit_execution_wire import implementation
from crucis_causal.connections.model import Builder as B1,contract as c1,source as source1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.services import RecordBuffer,IdentityService,ContractRegistry
from crucis_causal.connections.api import RouteSpec
from crucis_causal.execution import api,codec,stage_records as records
from crucis_causal.execution.coordinator import typed_document
from crucis_causal.execution.model import Builder,canonical,contract,identity,index,known,not_applicable,qualified,reference,scope,unknown
from crucis_causal.execution.registry import supplied_callable,SuppliedRegistryContext,ExactDriverRegistry,ExactDecisionRegistry,PayloadRegistry
from crucis_causal.execution.stage_receiver import StageReceiver,StageAccessor,PROFILE
from crucis_causal.experiments import api as a2,core
from crucis_causal.experiments.declared_trial import prepare
from crucis_causal.experiments.handoff import compiler_context,freeze_s1,install_projection
from crucis_causal.experiments.completion import install as install_completion
from crucis_causal.experiments.model import contract as c2,source as source2
from crucis_causal.experiments.operations import assessment
from crucis_causal.experiments.resolver import parse_snapshot as parse2,ReadAccess
from crucis_causal.experiments.services import ProjectionRegistry
from crucis_causal.execution.scientific_channels import CHANNEL_PARAMETERS
from crucis_causal.measurement import delivery_evidence as delivery


class AbsenceFixture(Fixture):
    def __init__(self, *, case_value=None):
        super().__init__(case_value=case_value); old=self.x; self.previous_information=copy.deepcopy(old.information)
        writer,d,spec=DeclaredTrialTests.prepare_spec(SimpleNamespace(x=old),'B0')
        b=B1('Actual controlled neutral query; no curated record')
        query=capture_bytes(b,b'Discover relationships among the supplied neutral variables.',format_contract=c1('text'))
        schedule=copy.deepcopy(old.schedule); schedule['id']=identity(); schedule['document']={'disposition':'none_by_condition'}
        schedule_artifact=capture_bytes(b,canonical(schedule),format_contract=getattr(old,'record_codec',records).selected('LaunchSchedule'))
        v=self.add(case.frame1(b,[query,schedule_artifact])); query=qualified(query,v.package_id); schedule_ref=qualified(schedule_artifact,v.package_id)
        writer.base=writer.base.with_view(parse2(v.source_bytes,case.L2)); writer.access=ReadAccess(frozenset(set(writer.access.packages)|{v.package_id}))
        with d.records.begin(d.author,d.clock) as tx:
            req=tx.add('requirement',{'predicate':c2('s2.supplied_payload'),'subjects':[query],'parameters':[],
                'scope':scope(query),'source':source2(d.author)})
            param=tx.add('parameter_set',{'schema':CHANNEL_PARAMETERS,'bindings':[{'key':'schedule','role':'crucis.stage_schedule','value':known(schedule_ref)}],
                'source':source2(d.author)}); tx.commit()
        channels=list(spec.channels)
        channels[1]=replace(channels[1],payload_requirement=known(req))
        channels[2]=replace(channels[2],disposition='forbidden',payload_requirement=unknown(),parameters=(param,))
        spec=replace(spec,channels=tuple(channels))
        prepared=prepare(spec,d)
        if prepared.state!='completed': raise AssertionError(prepared.diagnostics)
        draft=prepared.value
        with d.records.begin(d.author,d.clock) as tx:
            checked=assessment(tx,case.assess_context(d),c2('s2.bind_inputs_sources'),(draft.plan,draft.trial,draft.resolution),
                (query,), 'pass'); tx.commit()
        bound=core.bind_run(draft.plan,draft.trial,draft.resolution,(),(checked,),case.assess_context(d))
        if bound.state!='completed': raise AssertionError(bound.diagnostics)
        run_view=self.add(codec.parse_snapshot(writer.frozen([bound.value.binding]).source_bytes,case.L))
        writer.base=writer.base.with_view(parse2(run_view.source_bytes,case.L2)); writer.access=ReadAccess(frozenset(set(writer.access.packages)|{run_view.package_id}))
        run=qualified(bound.value.binding,run_view.package_id)
        native=B1('Fresh controlled request occurrence'); RecordBuffer(native).ingest(old.initial.records)
        registry=ContractRegistry(); registry.register_route(spec.native.operation,'recorded',presentations=(c2('s2.table_input'),c2('crucis.initial_cue'))); install_completion(registry)
        projections=ProjectionRegistry(); compiler=compiler_context(d,RecordBuffer(native),IdentityService(),registry,parse2(old.initial.source_bytes,case.L2),projections)
        install_projection(projections,c2('s2.discover_structure'),spec.native.operation,spec.native.response,'recorded',d.author)
        occurrence=a2.ProjectionOccurrence(identity(),identity())
        projected=core.project_request(run,occurrence,reference(old.native_entry['target'],'s1.component'),
            RouteSpec('recorded',c1('recorded'),spec.native.operation,()),compiler)
        if projected.state!='completed': raise AssertionError(projected.diagnostics)
        rview=self.add(codec.parse_snapshot(freeze_s1(native.package([projected.value.request]),case.L2).source_bytes,case.L))
        receipt=core.record_handoff(run,occurrence,parse2(rview.source_bytes,case.L2),d)
        if receipt.state!='completed': raise AssertionError(receipt.diagnostics)
        handoff_view=self.add(codec.parse_snapshot(writer.frozen([receipt.value]).source_bytes,case.L))
        for dependency in writer.base._views.values(): self.add(codec.parse_snapshot(dependency.source_bytes,case.L))
        # New S2 condition, run, request and attempt; never relabel the old H1.
        old.run=run; old.trial=qualified(draft.trial,run_view.package_id); old.condition=qualified(draft.condition,run_view.package_id)
        old.information=qualified(draft.information,run_view.package_id); old.request=qualified(projected.value.request,rview.package_id)
        old.attempt=qualified(projected.value.attempt,rview.package_id); old.handoff=qualified(receipt.value,handoff_view.package_id)
        old.schedule=schedule; old.schedule_ref=schedule_ref
        old.registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
        records.install(old.registry.payloads)
        selected_records=getattr(old,'record_codec',records)
        if selected_records is not records:selected_records.install(old.registry.payloads)
        old.read=lambda:api.PinnedReadContext(tuple(old.all_views.values()),api.supplied_read(old.all_views),old.registry,case.L)
        case.bind_stage(old,edit_plan=lambda p:p.update(document={'disposition':'none_by_condition'}))
        # The reusable protocol fixture's display condition is H1. Materialize
        # distinct B0 comparison/plan/stage revisions, preserving earlier bytes.
        comparison=records.typed(old.plan['comparison'],'Comparison',old.read()); comparison.update(id=identity(),condition='B0')
        self.comparison=self.typed('Comparison',comparison)
        plan=copy.deepcopy(old.plan); plan.update(id=identity(),comparison=self.comparison)
        old.plan_ref=self.typed('Plan',plan); old.plan=plan
        stage=copy.deepcopy(old.stage); stage.update(id=identity(),plan=old.plan_ref)
        old.stage_ref=self.typed('StageBinding',stage); old.stage=stage
        self.pin2=implementation(Path(__file__).read_bytes()); self.add(self.pin2.source_view)
        self.received=[]
        info,ipid=records.resolver_for(old.read()).record(old.information,old.information['package_id'])
        b=B1('Controlled workflow actually receives exactly its finite declared inputs')
        self.ingress=[]; input_refs=[]
        for channel_ref in info['payload']['channels']['members']:
            resolver=records.resolver_for(old.read()); channel,cpid=resolver.record(channel_ref,ipid); c=channel['payload']
            if c['disposition']=='forbidden': continue
            requirement,rpid=resolver.record(c['payload_requirement']['value'],cpid)
            payload=qualified(requirement['payload']['subjects'][0],rpid)
            self.received.append(records.artifact(payload,old.read())); input_refs.append(payload)
            p=b.add('presentation',{'information_contract':c['information'],'payload':known({'artifact':payload,'selector':not_applicable()}),
                'endpoint':not_applicable(),'domain':known(old.domain['variables']),'schema':not_applicable(),
                'recipient':qualified(c['recipient']['value'],cpid),'state':'delivered','attempt':old.attempt,'source':source1('observed')})
            self.ingress.append(p)
        iv=self.add(case.frame1(b,self.ingress,tuple(old.all_views.values()))); self.ingress=[qualified(r,iv.package_id) for r in self.ingress]
        self.input_refs=input_refs
        state=copy.deepcopy(old.before); self.advances=0
        def read(): return copy.deepcopy(state)
        def append(document): state['documents'].append(document)
        def advance(): self.advances+=1
        def guard(operation,command,before): return before==old.before and len(self.received)==2
        def clock(): return api.ClockReading(known(case.time_at(6)),unknown(),api.RecordDelta())
        with tempfile.TemporaryDirectory(prefix='crucis-complete-input-') as tmp:
            receiver=StageReceiver(Path(tmp)/'ledger.sqlite',old.before,old.schedule['bounds'],'none_by_condition',
                StageAccessor(self.pin2,supplied_callable(read),supplied_callable(append),supplied_callable(advance)),
                supplied_callable(guard),supplied_callable(clock),create=True)
            self.advance_receipt=receiver.advance_without_document(receiver.open_channel(),old.plan['native']['launch_intent'])
        self.receipt_ref=self.capture(self.advance_receipt,PROFILE)
        self.observation_value={'id':identity(),'contract':records.selected('DeliveryObservation'),'source':old.source,
            'plan':old.plan_ref,'stage_binding':old.stage_ref,'command':{'state':'known','value':old.plan['native']['launch_intent'],'basis':[self.receipt_ref]},
            'facet':'advancement','result':{'state':'known','value':'advanced','basis':[self.receipt_ref]},
            'before_state':{'state':'known','value':stage['before_state'],'basis':[self.receipt_ref]},
            'after_state':{'state':'unknown','reason':'not_captured','basis':[]},
            'receiver_receipt':{'state':'known','value':self.receipt_ref,'basis':[self.receipt_ref]},
            'observed_frontier':old.launch_frontier,'observed_at':case.time_at(8),
            'occurrence_time':{'state':'unknown','reason':'fixture','basis':[]},'revises':[]}
        self.observation=self.typed('DeliveryObservation',self.observation_value)

    def qualified_basis(self,*,ingress=True,continuation=True,qualify=True,extra_ingress=()):
        x=self.x; selected_ingress=[*self.ingress,*extra_ingress] if ingress else list(extra_ingress)
        selected_observations=[self.observation] if continuation else []
        mutation_evidence=[self.receipt_ref,x.plan['native']['launch_intent'],self.observation_value['source']['implementation'],
            x.plan['stage']['native_source'],x.stage['before_state']]
        ingress_evidence=[x.information,*sum(([a,b] for a,b in zip(self.ingress,self.input_refs)),[])]
        members=list({canonical(r):r for r in [*self.ingress,*extra_ingress,*self.input_refs,self.observation,*mutation_evidence]}.values())
        b=Builder('Controlled prequalification input frontier')
        front=b.add('frontier',{'local_records':index(members),'source_positions':index(),'selection_rule':contract('crucis.fixture.input_cutoff')})
        v=self.add(case.frame3(b,self.projection(b,[front]),tuple(x.all_views.values()))); front=qualified(front,v.package_id)
        b=Builder('Scoped finite-input qualification',implementation=known({'artifact':self.pin2.reference,'selector':not_applicable()}))
        checks=[]
        for question,subjects,evidence in [(delivery.INGRESS,[x.plan_ref],ingress_evidence),
                (delivery.QUALIFICATION,[x.plan_ref,x.stage_ref,self.observation],mutation_evidence)]:
            checks.append(b.add('assessment',{'question':question,'scope':scope(*subjects),'result':known(True),
                'basis':index(evidence),'frontier':front,'procedure':question,'revises':[],'conflicts_with':[]}))
        v=self.add(case.frame3(b,self.projection(b,checks),tuple(x.all_views.values())))
        source={'producer':qualified(b.producer,v.package_id),'implementation':self.pin2.reference,'basis':[self.observation],'basis_kind':'derived'}
        checks=[qualified(r,v.package_id) for r in checks]
        b=Builder('Controlled selected qualified input frontier')
        front=b.add('frontier',{'local_records':index([*members,*checks]),'source_positions':index(),'selection_rule':contract('crucis.fixture.qualified_input_cutoff')})
        v=self.add(case.frame3(b,self.projection(b,[front]),tuple(x.all_views.values()))); front=qualified(front,v.package_id)
        basis={'id':identity(),'contract':records.selected('EvidenceBasis'),'source':source,'scope_kind':'workflow_received',
            'recipient':x.native_entry,'frontier':front,'admitted_premises':[],'fallible_claims':[],'delivery_observations':selected_observations,
            'exclusions':[],'audience':x.plan['recipients']['audience'],'policy':self.basis_value['policy'],'ingress_observations':selected_ingress}
        ref=self.typed('EvidenceBasis',basis)
        context=SimpleNamespace(read=x.read(),plan=x.plan_ref,comparison=x.plan['comparison'],audience=x.plan['recipients']['audience'],
            source=source,checks=tuple(checks) if qualify else (),frontier=front,product=None,
            record_codec=getattr(x,'record_codec',records))
        return ref,basis,context
