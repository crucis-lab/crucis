"""Owned canned-development S1/S2/S3 launch wiring. No launch at import.

The installer supplies an actual launcher and clock. This file loads no key,
endpoint, callable or executable from a record. Native qualification, cutoff
collection and scientific adjudication remain distinct responsibilities.
"""
from dataclasses import replace
from pathlib import Path

from crucis_causal.connections import api as s1
from crucis_causal.connections.model import Builder as B1,contract as c1
from crucis_causal.connections.services import RecordBuffer,IdentityService,ContractRegistry
from crucis_causal.connections.ports import prepared_connection
from crucis_causal.execution import api,codec,stage_records as records
from crucis_causal.execution.bridge import working_s1
from crucis_causal.execution.authority import DriverBoundary
from crucis_causal.execution.coordinator import AdmissionRule,OwnerAllocation,read_with,typed_document,frozen
from crucis_causal.execution.drivers import NativeDriver,NativeMechanics
from crucis_causal.execution.journal import Journal,resolve_binding
from crucis_causal.execution.model import Builder,canonical,contract,digest,identity,index,known,not_applicable,number,qualified,reference,scope,unknown
from crucis_causal.execution.owners import LocalOwner
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.scheduled_launch import ScheduledLaunchPreparer
from crucis_causal.execution.staged_process import StagedProcessMechanics
from crucis_causal.execution.scientific_channels import ScientificCoordinator,ScientificChannelRegistry,DeclaredLaunchAdmission,DeclaredStageDocumentRule,CHANNEL_POLICY
from test_audit_execution_wire import implementation
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.model import source as source1
from crucis_causal.execution.model import unknown_ref
from crucis_causal.execution.stage_boundary import BEFORE
from crucis_causal.execution.stage_owner_guard import LiveStageOwnerGuard
from crucis_causal.execution.stage_connection import inspect_connection
from crucis_causal.execution.actuator_accessor import bind_actor
from crucis_causal.execution.stage_receiver import StageReceiver
from crucis_causal.execution.stage_broker import StageBroker,LocalStageTransport
from crucis_causal.execution.scientific_channels import CRITICAL
import crucis_causal.execution.actuator_accessor as accessor_source
import compiled_case as author

CATALOG=contract('crucis.synthetic.actor_profile')
CHANNEL=contract('crucis.synthetic.owned_private_launcher')
OPS=tuple(contract(x) for x in ('s3.op.launch','s3.op.deliver','s3.op.lookup_delivery'))


def delivery_requirements(binding,requirement_context,frontier,read):
    # The common coordinator and installed scientific-channel rule check the
    # actual closure. This profile requests no additional scientific claims.
    return api.RequirementEvaluation(requirement_context,(),(),(),frontier)


class Runtime:
    def __init__(self,root,x,clock,launcher,worker_sha256):
        self.root,self.x,self.clock=Path(root).resolve(),x,clock
        self.pin=implementation(Path(__file__).read_bytes())
        x.all_views[self.pin.source_view.package_id]=self.pin.source_view
        resolver=records.resolver_for(x.read()); buffer=RecordBuffer(B1('Actual canned native binding'))
        working=working_s1(x.request,x.attempt,resolver,buffer)
        request=buffer.get(working.request)['payload']
        presentations=tuple(reference(r['id'],'s1.presentation') for r in buffer.snapshot() if r['record_type']=='s1.presentation')
        registry=ContractRegistry(); registry.register_route(request['operation'],'direct',
            presentations=tuple(buffer.get(p)['payload']['information_contract'] for p in presentations))
        services=s1.AdapterServices(IdentityService(),buffer,registry)
        component=buffer.get(presentations[0])['payload']['recipient']
        ports=prepared_connection(component,services,{'kind':'function','entrypoint':c1('crucis.synthetic.actor_workflow'),'arguments':[]},_routes=('direct',))
        native=ports.bind(x.request,s1.PresentedBundle(presentations,request['presentation_policy']),
            s1.RouteSpec('direct',c1('owned_private_pipe'),request['operation']),s1.DependencyInventory((),scope(working.request)),s1.BindContext(services,scope(working.request)))
        if native.state!='completed': raise AssertionError([buffer.get(r)['payload'] for r in native.diagnostics])
        snapshot=author.frame1(buffer.builder,[native.value.binding],working.source_views)
        x.all_views[snapshot.package_id]=snapshot
        self.native_binding=qualified(native.value.binding,snapshot.package_id)
        self.launch_roles=tuple({'role':'s3.role.'+name,'members':index(values)} for name,values in
            [('request',[x.request]),('attempt',[x.attempt]),('binding',[self.native_binding]),
             ('presentations',[qualified(p,x.request['package_id']) for p in presentations]),('scientific_binding',[x.run])])
        b=Builder('Owned canned-development controller',implementation=known({'artifact':self.pin.reference,'selector':self.pin.selector}))
        self.component=qualified(b.producer,b.package_id)
        self.audience=b.add('audience',{'purpose':contract('crucis.private_canned_development'),
            'recipients':index([x.bridge]),'disclosure_policy':x.policy,'authority':unknown()})
        requirements=b.add('requirement_context',{'catalog':CATALOG,'requested_claims':index(),'coverage':index()})
        root_ref=b.add('projection_view',{'view_role':'audience_projection','audience':self.audience,
            'projection_contract':contract('crucis.declared_canned.profile'),'members':index([requirements,b.producer]),'claims':index(),'limits':index()})
        metadata=author.frame3(b,root_ref,tuple(x.all_views.values())); x.all_views[metadata.package_id]=metadata
        self.audience=qualified(self.audience,metadata.package_id); self.requirements=qualified(requirements,metadata.package_id)
        self.journal=Journal(self.root/'journal'); self.account=reference(identity(),'account')
        read=x.read(); self.jctx=api.RuntimeContext(read,self.journal.control(self.account))
        self.owner=LocalOwner(self.root/'owner',{'crucis.owned_worker_slots':{'unit':contract('crucis.worker_slot'),'capacity':number('1')}},
            native_operations=OPS,ttl_ns='600000000000')
        with self.owner._db() as db:
            owner_views=tuple(codec.parse_snapshot(bytes(row[0]),api.Limits()) for row in db.execute('SELECT data FROM views'))
        read=read_with(read,*owner_views)
        self.octx=api.RuntimeContext(read,self.owner.control(identity(),max_calls='1000'))
        self.boundary=DriverBoundary(self.journal,self.jctx,((self.owner,self.octx),))
        self.preparer=ScheduledLaunchPreparer(author.ENTRY,CHANNEL,x.schedule_ref)
        x.registry.payloads.register(author.ENTRY,self.preparer.decode)
        self.mechanics=StagedProcessMechanics(supplied_callable(self.preparer.prepare),supplied_callable(launcher),worker_sha256,timeout=30)
        mechanics=NativeMechanics(self.component,CHANNEL,supplied_callable(self.mechanics.prepare),
            ((contract('s3.op.launch'),supplied_callable(self.mechanics.invoke)),))
        self.driver=NativeDriver(self.component,self.pin,self.boundary,mechanics); self.driver.install(x.registry)
        channels=ScientificChannelRegistry(); channels.register(CHANNEL_POLICY,x.pin,DeclaredStageDocumentRule(x.pin))
        self.channels=channels
        self.launch_rule=DeclaredLaunchAdmission(author.ENTRY)
        rules=(AdmissionRule(CATALOG,OPS,self.pin,supplied_callable(self.evaluate)),)
        self.coordinator=ScientificCoordinator(rules,scientific_channels=channels)
        runtime=api.RuntimeContext(read,None)
        initial=OwnerAllocation('operational',self.owner,self.octx,self.amounts('0'),contract('s3.owner.same_request_exact_replay'),'0')
        control=self.coordinator.bind(self.journal,self.jctx,self.journal,(initial,),('operational',),runtime,runtime,
            known(x.schedule['bounds']['execution_deadline']),None)
        self.context=api.CoordinatorContext(read,self.journal,self.journal,{'operational':self.owner},x.registry.drivers,
            x.registry.decisions,control,clock,api.Limits())
        target={'definition':contract('s3.scientific_execution'),'scope':scope(x.run),'subjects':index([x.run]),'requirements':index(),'relations':index()}
        opened=self.coordinator.open(api.CommissionSpec(self.account['target'],'execute',target,self.audience,self.requirements),self.context)
        if opened.state!='completed': raise AssertionError(opened.issues)
        self.view=opened.value; self.include(*opened.records.dependencies,self.view)
        self.leases={}

    def evaluate(self,binding,requirement_context,frontier,read):
        if binding.record['payload']['operation']==contract('s3.op.launch'):
            return self.launch_rule.evaluate(binding,requirement_context,frontier,read)
        return delivery_requirements(binding,requirement_context,frontier,read)

    @staticmethod
    def amounts(quantity):
        return ({'resource':contract('crucis.owned_worker_slots'),'unit':contract('crucis.worker_slot'),'quantity':number(quantity),
            'aggregation':contract('s3.aggregation.replace_then_disjoint_members')},)

    def include(self,*views):
        self.context=replace(self.context,read=read_with(self.context.read,*views))
        for v in views:self.x.all_views[v.package_id]=v

    def retain_clock(self):
        for result in getattr(self.clock,'retained',()): self.include(*result.records.dependencies)

    def launch_request(self):
        b=Builder('Exact predeclared canned native ENTRY')
        invocation={'kind':'s3.native_invocation','recipient':known(self.x.native_entry),'channel':CHANNEL,
            'native_contract':author.ENTRY,'native':{'schedule':self.x.schedule_ref}}
        ref,storage=typed_document(b,author.ENTRY,invocation); self.include(storage)
        root=b.add('projection_view',{'view_role':'audience_projection','audience':self.audience,
            'projection_contract':contract('crucis.canned.entry'),'members':index([ref]),'claims':index(),'limits':index()})
        view=author.frame3(b,root,self.context.read.views); self.include(view)
        parameters={'invocation':known(qualified(ref,view.package_id)),'request_relation':known('same_request'),
            'idempotency':not_applicable(),'purpose':known('scientific_run'),
            'scientific_rule':known(contract('crucis.exact_scheduled_launch'))}
        return api.OperationRequest(contract('s3.op.launch'),self.launch_roles,tuple({'key':k,'value':v} for k,v in parameters.items()),identity())

    def plan(self,request):
        self.retain_clock(); current=self.journal.head(self.account,self.jctx)
        if current.state!='completed':return current
        self.include(*current.records.dependencies,current.value.snapshot)
        planned=self.coordinator.plan(current.value.snapshot,request,self.context.read)
        if planned.state=='completed':self.include(*planned.value.dependencies.views,planned.value.source_view)
        return planned

    def admit(self,prepared):
        self.include(*prepared.dependencies.views,prepared.source_view)
        binding=resolve_binding(prepared.binding,prepared.source_view.package_id,records.resolver_for(self.context.read))
        self.octx=replace(self.octx,read=self.context.read)
        observed=self.owner.inspect(binding,self.octx)
        if observed.state!='completed':return observed
        self.include(*observed.records.dependencies,*observed.value.evidence.dependencies)
        quantity='1' if binding.record['payload']['operation']==contract('s3.op.launch') else '0'
        allocation=OwnerAllocation('operational',self.owner,replace(self.octx,read=self.context.read),self.amounts(quantity),
            contract('s3.owner.same_request_exact_replay'),observed.value.revision['value'])
        runtime=api.RuntimeContext(self.context.read,None)
        control=self.coordinator.bind(self.journal,self.jctx,self.journal,(allocation,),('operational',),runtime,runtime,
            known(self.x.schedule['bounds']['execution_deadline']),None)
        self.context=replace(self.context,control_capability=control)
        current=self.journal.head(self.account,self.jctx)
        result=self.coordinator.admit(prepared,current.value,self.context,identity())
        self.retain_clock(); self.include(*result.records.dependencies)
        if result.state=='completed':
            self.leases[canonical(prepared.command)]=(binding,((self.owner,result.value.live_grants[0],replace(self.octx,read=self.context.read)),))
        return result

    def issue(self,admitted,transmission=None):
        result=self.coordinator.issue(admitted,self.context,transmission or identity())
        self.retain_clock(); self.include(*result.records.dependencies)
        current=self.journal.head(self.account,self.jctx)
        if current.state=='completed': self.include(*current.records.dependencies,current.value.snapshot)
        return result


    def projection(self,b,members):
        return b.add('projection_view',{'view_role':'audience_projection','audience':self.audience,
            'projection_contract':contract('crucis.private_canned_observation'),'members':index(members),'claims':index(),'limits':index()})

    def capture(self,raw,format):
        b=B1('Actual owned canned-development observation')
        ref=capture_bytes(b,raw,format_contract=format)
        view=author.frame1(b,[ref]); self.include(view); return qualified(ref,view.package_id)

    def typed(self,shape,value):
        b=Builder('Immutable declared-evidence record',implementation=known({'artifact':self.pin.reference,'selector':self.pin.selector}))
        records.validate(shape,value)
        ref,storage=typed_document(b,records.selected(shape),value); self.include(storage)
        view=author.frame3(b,self.projection(b,[ref]),self.context.read.views)
        self.include(view); return qualified(ref,view.package_id)

    def declare(self,prepared,condition,source_block_key):
        if hasattr(self,'plan_ref'): raise RuntimeError('Prelaunch declaration already created')
        x=self.x; launch=prepared.command; self.launch_command=launch
        comparison={'id':identity(),'contract':records.selected('Comparison'),'source':x.source,
            'source_case':x.case,'trial':x.trial,'source_block_key':source_block_key,'lineage':[x.case],
            'condition':condition,'route':'declared_delivery_variant','endpoint':contract('crucis.synthetic.missing_product'),
            'questions':x.questions,'weights_policy':{'state':'unknown','reason':'development_not_registered','basis':[]},
            'cluster_policy':{'state':'unknown','reason':'development_not_registered','basis':[]},
            'planned_arms':['B0','B1'] if condition in ('B0','B1') else ['H0','H1'],'baseline_sharing':'none',
            'missingness_policy':contract('crucis.keep_intended_development_slots'),'primary_questions':x.questions[:1],
            'diagnostic_questions':x.questions[1:]}
        comparison_ref=self.typed('Comparison',comparison)
        window={'original_launch':launch,**x.schedule['bounds']}
        plan={'id':identity(),'contract':records.selected('Plan'),'source':x.source,
            'scientific':{'run':x.run,'task':x.task,'condition':x.condition,'information_policy':x.information,
                'channel':x.channel,'payload_requirement':x.payload_requirement,'phase':'unscored_development'},
            'native':{'request':x.request,'attempt':x.attempt,'binding':self.native_binding,'handoff':x.handoff,
                'launch_intent':launch,'native_subject':{'state':'unknown','reason':'not_launched','basis':[]},
                'continuation':{'state':'not_applicable','rule':contract('crucis.fresh_development_workflow'),'scope':scope(x.attempt)}},
            'stage':x.schedule['stage'],'document':x.document,'domain':x.domain,
            'recipients':{'native_entry':x.native_entry,'bridge':x.bridge,'document_store':x.document_store,'endpoint':x.endpoint,'audience':self.audience},
            'window':window,'policies':{'scientific_rule':CHANNEL_POLICY,'scientific_implementation':x.pin.reference,
                'owner_requirements':[x.policy],'resource_policy':x.policy,'exposure_policy':x.policy,'publication_policy':x.policy,'critical_extension':CRITICAL},
            'comparison':comparison_ref,'selection':{'policy':x.policy,'procedure':contract('crucis.fixed_document_before_exposure'),
                'implementation':x.pin.reference,'payload_fixed_before_launch':True,'outcome_adaptive':False,'fallback':'forbidden'},
            'launch_schedule':x.schedule_ref}
        self.plan_value=plan; self.plan_ref=self.typed('Plan',plan); self.comparison_ref=comparison_ref
        return self.plan_ref

    def clock_read(self):
        result=self.clock.now(None); self.retain_clock(); self.include(*result.records.dependencies)
        if result.state!='completed' or result.value.value['state']!='known': raise RuntimeError('Actual clock is unqualified')
        return result.value

    def stage_after_launch(self,issued):
        if hasattr(self,'_stage_claimed'): raise RuntimeError('Stage binding already claimed; no reconstruction')
        self._stage_claimed=True
        x=self.x
        subject=next(r for r in issued.records.records if r['record_type']=='s3.native_subject')
        origin=next(v for v in issued.records.dependencies if v.format['name']=='s3.account_package' and any(r['id']==subject['id'] for r in v.records))
        subject_ref=reference(subject['id'],'native_subject',origin.package_id)
        handle=issued.value.result.live_handles[0]; connection=self.driver.connections.get(handle,role='s3.connection.controller')
        actor=connection.runtime; initial=actor.ready(); first=self.clock_read().value['value']
        b=Builder('Actual cooperative control context',implementation=known({'artifact':self.pin.reference,'selector':self.pin.selector}))
        validity,storage=typed_document(b,contract('s3.payload.validity'),{'owner':self.component,'scope':scope(subject_ref),
            'epoch':connection.epoch,'valid_from':known(first),'valid_until':known(x.schedule['bounds']['execution_deadline']),
            'receiver_check':contract('crucis.actual_issuer_and_private_connection'),'revocation':contract('crucis.actual_owner_and_local_receiver_fence')})
        self.include(storage)
        ownership=b.add('ownership_context',{'owner':self.component,'scope':scope(subject_ref),'validity':validity,
            'receiver_guarantee':unknown(),'basis':[subject_ref,self.launch_command],'supersedes':[]})
        view=author.frame3(b,self.projection(b,[validity,ownership]),self.context.read.views); self.include(view)
        ownership=qualified(ownership,view.package_id)
        before={'contract':BEFORE,'attempt':x.attempt,'native_subject':subject_ref,'stage_occurrence':identity(),
            'boundary':x.schedule['stage']['boundary'],'ordinal':'1','captured_at':first,'native_source':x.schedule['stage']['native_source'],
            'field_name':'global_state.user_data.knowledge_docs','field_type':'list',**initial,
            'owner_epoch':connection.epoch,'ownership':ownership,'original_launch':self.launch_command}
        binding,entries=self.leases[canonical(self.launch_command)]
        temporary=LiveStageOwnerGuard(before); temporary.bind(self.launch_command,binding,entries)
        witness=inspect_connection(self.driver,handle,before,temporary,self.context.read)
        self.include(*witness.evidence.dependencies)
        before['captured_at']=self.clock_read().value['value']
        self.guard=LiveStageOwnerGuard(before); self.guard.bind(self.launch_command,binding,entries)
        before_ref=self.capture(canonical(before),BEFORE)
        observed=B1('Actual private connection stage observation')
        proposition=observed.add('proposition',{'predicate':c1('crucis.pinned_knowledge_return_observed'),
            'arguments':[],'conditioning':[],'scope':scope(x.attempt)})
        observation=observed.add('observation',{'subject':x.attempt,'proposition':proposition,'value':True,
            'scope':scope(x.attempt),'source_time':known(before['captured_at']),'capture_time':known(before['captured_at']),
            'source':source1('observed',evidence=[witness.artifact]),'event':unknown()})
        observation_view=author.frame1(observed,[observation],tuple(v for v in self.context.read.views if v.format['name']=='s1.connection_package')); self.include(observation_view)
        observation=qualified(observation,observation_view.package_id)
        b=Builder('Scoped actual launch association',implementation=known({'artifact':self.pin.reference,'selector':self.pin.selector}))
        frontier=b.add('frontier',{'local_records':index([subject_ref,ownership,witness.artifact,before_ref,observation]),
            'source_positions':index(),'selection_rule':contract('crucis.actual_stage_cutoff')})
        assessed=b.add('assessment',{'question':contract('crucis.actual_private_launch_association'),
            'scope':scope(x.attempt,subject_ref,self.launch_command),'result':known(True),'basis':index([witness.artifact]),
            'frontier':frontier,'procedure':contract('crucis.actual_private_launch_association'),'revises':[],'conflicts_with':[]})
        association=b.add('native_association',{'attempt':x.attempt,'native_subject':subject_ref,'relation':'supported',
            'basis':[witness.artifact],'assessment':known(assessed)})
        view=author.frame3(b,self.projection(b,[frontier,assessed,association]),self.context.read.views); self.include(view)
        stage={'id':identity(),'contract':records.selected('StageBinding'),'source':x.source,'plan':self.plan_ref,
            'native_subject':subject_ref,'attempt':x.attempt,'stage_occurrence':before['stage_occurrence'],
            'observed_boundary':before['boundary'],'ordinal':'1','before_state':before_ref,'before_state_contract':BEFORE,
            'observation':observation,'frontier':qualified(frontier,view.package_id),'ownership':ownership,
            'window':self.plan_value['window'],'launch_intent':self.launch_command,'association':qualified(association,view.package_id)}
        self.stage_value=stage; self.stage_ref=self.typed('StageBinding',stage)
        accessor_pin=implementation(Path(accessor_source.__file__).read_bytes()); self.include(accessor_pin.source_view)
        self.receiver=StageReceiver(self.root/'receiver.sqlite',before,x.schedule['bounds'],x.document['disposition'],
            bind_actor(actor,before,accessor_pin),supplied_callable(self.guard.guard),supplied_callable(self.clock_read),create=True)
        self.channel=self.receiver.open_channel(); self.before=before
        self.broker=StageBroker(self.component,self.pin,self.boundary,x.document_store,self.channels,
            LocalStageTransport(self.receiver,self.channel),supplied_callable(self.clock_read))
        self.broker.install(x.registry)
        return self.stage_ref


    def delivery_request(self):
        x=self.x
        if x.document['disposition']!='one_by_policy': raise RuntimeError('No document is permitted in this condition')
        b=B1('Fixed controller stage request and answer; not native model advice')
        session=b.add('session',{'request':x.request,'native_identity':unknown(),'parent':not_applicable(),'membership':index(),
            'completion_rule':c1('crucis.fixed_document_barrier'),'source':source1('intrinsic')})
        permission=b.add('authority_evidence',{'actor':x.bridge,'policy':x.policy,'operation':c1('append_document'),
            'subjects':[x.attempt],'permitted_effects':['s1.append_document'],'decision':'permitted','validity':scope(x.attempt),'source':source1('intrinsic')})
        action=b.add('action_request',{'session':session,'attempt':x.attempt,'requester':x.bridge,'endpoint':x.endpoint,
            'arguments':[],'question':unknown(),'authority':permission,'native_action_identity':unknown(),'source':source1('intrinsic')})
        shown=b.add('presentation',{'information_contract':{'name':'crucis.stage_document','version':'0.1.0-proposal.1'},
            'payload':known({'artifact':x.document['condition_document']['rendered_document'],'selector':not_applicable()}),
            'endpoint':known(x.endpoint),'domain':known(x.domain['variables']),'schema':not_applicable(),'recipient':x.document_store,
            'state':'permitted','attempt':x.attempt,'source':source1('intrinsic')})
        response=b.add('action_response',{'request':action,'responder':x.bridge,'content':[x.document['condition_document']['rendered_document']],
            'response_state':'returned','delivery':[shown],'source':source1('intrinsic')})
        view=author.frame1(b,[action,response,shown],tuple(v for v in self.context.read.views if v.format['name']=='s1.connection_package'))
        self.include(view); action,response,shown=(qualified(r,view.package_id) for r in (action,response,shown))
        b=Builder('Exact fixed document decision',implementation=known({'artifact':self.pin.reference,'selector':self.pin.selector}))
        decision=b.add('action_decision',{'actions':index([action]),'rule':contract('crucis.fixed_document_before_exposure'),
            'information':index(),'frontier':self.stage_value['frontier'],'selected':index([response]),'assessment':unknown()})
        validity,storage=typed_document(b,records.selected('StageActionValidity'),{'owner':self.component,
            'scope':scope(action),'epoch':self.before['owner_epoch'],'valid_from':known(self.before['captured_at']),
            'valid_until':known(x.schedule['bounds']['execution_deadline']),'receiver_check':contract('crucis.actual_issuer_and_private_connection'),
            'revocation':contract('crucis.actual_owner_and_local_receiver_fence'),'scientific_plan':self.plan_ref,'stage_binding':self.stage_ref})
        self.include(storage); bundle=contract('crucis.single_fixed_document')
        correlation,storage=typed_document(b,contract('s3.payload.correlation'),{'contract':bundle,'entries':[{'action':action,'response':response,'endpoint':x.endpoint}]})
        self.include(storage)
        roles=tuple({'role':'s3.role.'+name,'members':index([value])} for name,value in
            [('decision',decision),('actions',action),('responses',response),('endpoint',x.endpoint),('presentations',shown)])
        parameters=tuple({'key':k,'value':v} for k,v in {'bundle':known(bundle),'correlation':known(correlation),
            'validity':known(validity),'idempotency':not_applicable()}.items())
        binding=b.add('operation_binding',{'operation':contract('s3.op.deliver'),'roles':list(roles),'parameters':list(parameters)})
        # The extension is on the exact supplied binding; copying role lists
        # would lose its admission-critical plan/stage binding.
        root=self.projection(b,[binding,decision,validity,correlation])
        package=b.package(root,self.context.read.views)
        package['extensions'].append({'contract':CRITICAL,'affects':[binding],'critical_for':['s3.op.deliver'],
            'payload':{'content_form':'inline_utf8','text':canonical({'plan':self.plan_ref,'stage':self.stage_ref}).decode()}})
        view=codec.parse_snapshot(codec.dumps(package,api.Limits()),api.Limits()); self.include(view)
        # Coordinator.plan authors its own binding. Keep the critical extension
        # through the supplied scientific action validity rather than pretend
        # this separately authored binding was the executing command.
        from crucis_causal.execution.coordinator import relocate
        p=relocate(next(r for r in view.records if r['id']==binding['target'])['payload'],view.package_id)
        return api.OperationRequest(contract('s3.op.deliver'),tuple(p['roles']),tuple(p['parameters']),identity())

    def bind_delivery_lease(self,prepared):
        binding,entries=self.leases[canonical(prepared.command)]
        self.guard.bind(prepared.command,binding,entries)

    def advance(self,delivery_command=None):
        if delivery_command is None:
            return self.receiver.advance_without_document(self.channel,self.launch_command)
        return self.receiver.advance_after_delivery(self.channel,self.launch_command,delivery_command)
