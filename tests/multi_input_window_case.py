"""Complete non-dispatchable manifests over the six controlled occurrences."""
from copy import deepcopy,copy
from pathlib import Path
from types import SimpleNamespace
from multi_input_case import sample,capture
from multi_input_population_case import fixture
from continuous_release_case import raw_capture,assessment
from diverse_continuous_case import premise_for
import declared_stage_case as old
from crucis_causal.execution import codec,proof_phase,proof_process
from crucis_causal.execution.model import qualified,reference,identity,scope,known,unknown,not_applicable,index,canonical,digest
from crucis_causal.execution import proof_records as core
from crucis_causal.connections.model import contract as c1
from crucis_causal.experiments.model import source as s2source,contract as c2
from crucis_causal.continuous import multi_input_records as wire,proof_set_admission as admission,proof_verifier,input as inputs,recipes,delivery
from crucis_causal.q1_pilot import multi_input_manifest as manifests


def window(x=None,*,paid=False,profile=None):
    original=x or fixture();x=copy(original);f=copy(original.f);f.views=dict(original.f.views)
    f.material_sources=dict(getattr(original.f,'material_sources',{}));r=copy(original.r);r.f=f;x.f=f;x.r=r
    x.document_premises={}
    C=r.records;bound=wire.resolver(f.read())
    cp=capture(f,'PopulationAssessment',x.population.payload)
    selected=[];dependencies=[]
    cache={}
    def blob(raw):
        if raw not in cache:cache[raw]=core.bound_blob(raw_capture(f,raw,c1('octets')),f.read())
        return deepcopy(cache[raw])
    def dep(key,role,pin,input_key):dependencies.append({'key':key,'role':role,'applies_to':{'kind':'input','input_key':input_key},'pin':pin})
    for j in range(1 if paid else 3):
        s=x.specs[j];e=C.artifact(r.emissions[j],'InputEmission',f.read());g=C.artifact(r.specs[j],'GenerationSpec',f.read())
        native=inputs.compose(r.candidates[j].csv,scope='test_fixture',profile=recipes.DIVERSE)
        metadata=blob(native.metadata)
        selected.append({'input_key':s['input_key'],'material_spec':x.spec_pins[j],'release_proof':x.proofs[j],
            'projection':{'profile':'controlled-continuous-five-variable/v4','csv':s['data'],'metadata':metadata}})
        sources={'checker_implementation':[bound.blob(s['checker']['implementation'])],
            'checker_qualification':[f.views[q['package_id']].source_bytes for q in s['checker']['qualification']],
            'source_model':[C.base.artifact(g['source_model'],f.read())],
            'coordinate_basis':[C.base.artifact(g['coordinates'],f.read())],
            'observation_policy':[C.base.artifact(g['observation_policy'],f.read())],
            'bit_implementation':[C.base.artifact(g['bit_source']['implementation'],f.read())],
            'bit_environment':[C.base.artifact(g['bit_source']['environment'],f.read())],
            'material_package':[r.material.source_bytes],
            'publication_evidence':[f.views[e['publication_receipt']['package_id']].source_bytes],
            'input_projection':[r.candidates[j].csv,native.metadata],
            'proof_runner':[proof_phase.runtime_manifest()],
            'proof_worker':[Path(proof_verifier.__file__).read_bytes()],
            'receipt_qualifier':[Path(proof_process.__file__).read_bytes()]}
        for role,values in sources.items():
            for n,raw in enumerate(values):dep('input'+str(j)+'_'+role+'_'+str(n),role,blob(raw),s['input_key'])
    u=sample('ProofSetSpec',profile=profile);u['source']=x.specs[0]['source'];u.update(id=identity(),population=cp,purpose='paid_development_sizing' if paid else 'free_native_qualification' if profile else 'controlled_fixture',selected=selected)
    clock_evidence=blob(b'controlled fixture clock policy; not live UTC qualification')
    clock_q=assessment(f,{'name':'fixture.clock','version':'1'},[clock_evidence['artifact']])
    clock_policy={'procedure':{'name':'fixture.clock','version':'1'},'evidence':clock_evidence,'qualification':[clock_q]}
    u['context'].update(verification_policy=x.specs[0]['verification_policy'],dependencies=dependencies,
        clock_policy=clock_policy,frontier=x.population.payload['frontier'],audience=f.audience)
    u['context_digest']=wire.context_digest(u);up=capture(f,'ProofSetSpec',u,profile=profile)
    # One explicitly constructed S2 fixture plan, never native execution.
    writer,ctx=old.s2writer(r.scientific_views);rows=[];info_refs=[]
    roster=[]
    keys=[s['input_key'] for s in selected]
    if paid:
        for product in ('stock_graph','delivered_evidence_graph'):
            for condition in ('B0','B1','H0','H1'):roster.append((keys[0],product,condition,None))
    else:
        for key in keys:roster.extend(((key,'stock_graph','B0','PC'),(key,'delivered_evidence_graph','B1','PC')))
        roster.extend(((keys[2],'delivered_evidence_graph','H0','FGES'),(keys[2],'delivered_evidence_graph','H1','FGES')))
    with ctx.records.begin(ctx.author,ctx.clock) as tx:
        src=lambda:s2source(ctx.author)
        coverage=tx.add('coverage_spec',{'domain':known(f.domain['variables']),'predicate':c2('fixture.direct_graph'),
            'parameters':[],'extent':'complete_for_scope','omission':c2('fixture.no_inference'),'scope':scope(f.domain['variables']),'source':src()})
        response=tx.add('response_contract',{'deliverables':[],'coverage':coverage,'fulfillment_rule':c2('fixture.explicit'),'parameters':[],'source':src()})
        td=tx.add('task_definition',{'operation':c2('fixture.graph'),'scope':scope(f.domain['variables']),'response':response,
            'completion':c2('fixture.explicit'),'completion_parameters':[],'assumptions':[],'source':src()})
        subject=tx.add('subject_binding',{'native_subject':unknown(),'configuration':unknown(),'support':unknown(),'requirements':[],
            'parameters':[],'scope':scope(f.domain['variables']),'source':src()})
        plan=reference(identity(),'s2.plan_snapshot');trials=[];tasks=[];conditions=[]
        for ordinal,(key,product,condition,route) in enumerate(roster):
            j=keys.index(key);case=r.cases[j]
            task=tx.add('task_binding',{'definition':td,'cases':[case],'domains':[f.domain['variables']],
                'targets':[],'scope':scope(case),'source':src()});tasks.append(task)
            channel=tx.add('channel_binding',{'information':c2('fixture.record'),'recipient':unknown(),
                'domain':known(f.domain['variables']),'payload_requirement':unknown(),'disposition':'permitted',
                'parameters':[],'scope':scope(case),'source':src()})
            info=tx.add('information_policy',{'channels':index([channel]),'state_policy':not_applicable(),'constraints':[],
                'scope':scope(case),'source':src()});info_refs.append(info)
            condition_ref=tx.add('condition',{'condition_key':{'namespace':'test_fixture','key':condition},'applies_to':scope(case),
                'varies':[],'preserves':[],'information':info,'transforms':[],'parameters':[],'source':src()});conditions.append(condition_ref)
            trial=tx.add('trial_slot',{'origin_plan':plan,'case_requirement':case,'task':task,'condition':condition_ref,'subject':subject,
                'repeat_key':{'namespace':'test_fixture','key':str(ordinal)},'randomness':[],'source':src()});trials.append(trial)
            run=tx.add('run_binding',{'plan':plan,'trial':trial,'resolutions':[],'materialization':index(),
                'subject':subject,'assessments':[],'source':src()})
            rows.append((run,task,condition_ref,channel))
        tx.add('plan_snapshot',{'purpose':c2('fixture.multi_input'),'definitions':[td,response], 'collections':[f.frame],
            'tasks':tasks,'conditions':conditions,'subjects':[subject],'comparisons':[],'trials':index(trials),
            'resolution_requirements':[],'commitment_requirements':[],'prior_evidence':index(),'limitations':[],'source':src()},plan['target']);tx.commit()
    view=f.add(codec.parse_snapshot(writer.view().source_bytes,old.L))
    for v in writer.base._views.values():f.add(codec.parse_snapshot(v.source_bytes,old.L))
    rows=[tuple(qualified(ref,view.package_id) for ref in row) for row in rows]
    info_refs=[qualified(ref,view.package_id) for ref in info_refs]
    m=sample('WindowManifest',profile=profile);m['source']=x.specs[0]['source'];m.update(id=identity(),window_id=identity(),proof_set=up,workflow_slots=[],documents=[],
        frontier=x.population.payload['frontier'],audience=f.audience)
    guard=blob(b'fixture native environment identity; not isolation proof')
    m['environment'].update(clock_policy=clock_policy)
    for key in ('native_source','image','worker','wire_guard','observer','normalization_policy','execution_boundary'):m['environment'][key]=guard
    m['environment']['helpers']=[guard];m['environment']['qualifications']=[clock_q]
    qualifier=assessment(f,admission.manifest_check(profile=profile),[up['artifact'],guard['artifact']])
    m['prerequisites']['mechanical']=[qualifier];m['prerequisites']['route_support']=[]
    # The minimum route-support list requires an explicit scoped fixture check.
    m['prerequisites']['route_support']=[{'route':'fixture','scope':guard,'checks':[qualifier]}]
    m['prerequisites']['claim_paths']=[]
    for ordinal,((key,product,condition,route),(run,task,cref,channel),info) in enumerate(zip(roster,rows,info_refs)):
        j=keys.index(key);sid='N'+str(ordinal+1).zfill(2)
        rp={'kind':'native_automatic','policy':guard} if paid else {'kind':'scripted_diagnostic','route':route,'response_script':guard}
        if condition=='B0':entry={'kind':'absent','information_policy':info,'absence_requirement':f.case_scope};stage={'disposition':'none_by_condition'}
        else:
            g=C.artifact(r.specs[j],'GenerationSpec',f.read());premise=premise_for(g['source_model'] and recipes.COLLIDER if j==2 else recipes.BRANCH if j==1 else recipes.CHAIN,condition=='B1')
            premise.update(id=identity(),source=x.specs[0]['source'],domain=f.domain['variables'],case_scope=f.case_scope,
                causal_class=f.class_requirement,coordinate_basis=g['coordinates'],qualification=[f.qualification])
            # H0/H1 share exact scientific premise, interpretation differs.
            cache=getattr(x,'document_premises',{});cache_key=(key,'B' if condition=='B1' else 'H')
            if cache_key not in cache:cache[cache_key]=raw_capture(f,canonical(C.validate('AnalyticRecord',premise)),C.selected('AnalyticRecord'))
            x.document_premises=cache;premise_ref=cache[cache_key];premise=C.artifact(premise_ref,'AnalyticRecord',f.read())
            text=b'This establishes a direct edge.' if condition in ('B1','H1') else b'This establishes only a path.'
            tr=raw_capture(f,text,c1('text'));interpret={'id':identity(),'contract':C.selected('InterpretiveClaim'),'source':x.specs[0]['source'],
                'record':premise_ref,'target':f.questions[0],'text':tr,'truth_role':'fallible_treatment','reference_class_use':'excluded'}
            ip=raw_capture(f,canonical(C.validate('InterpretiveClaim',interpret)),C.selected('InterpretiveClaim'))
            rendered=delivery.render_document(premise,text,variables={f'V{i}':f'V{i}' for i in range(1,6)},record_codec=C).encode();rendered_pin=blob(rendered)
            entry={'kind':'present','record':core.bound_artifact(premise_ref,'AnalyticRecord',f.read(),wire.codec().formats),
                'interpretation':core.bound_artifact(ip,'InterpretiveClaim',f.read(),wire.codec().formats),'rendered':rendered_pin,
                'boundary':delivery.policy(C),'information_policy':info}
            stage={'disposition':'one_by_policy' if product=='delivered_evidence_graph' else 'forbidden_by_route',
                'condition_document':{'record':premise_ref,'interpretation':ip,'rendered_document':rendered_pin['artifact'],
                    'rendering':delivery.rendering(C),'digest':digest(rendered),'utf8_bytes':str(len(rendered))}}
        m['documents'].append({'input_key':key,'product':product,'condition':cref,'entry':entry,'stage':stage})
        plan_value=manifests.make_v4_plan({},slot_key=sid,condition=condition,data=r.candidates[j].csv,
            worker_sha256=guard['content_digest']['value'],wire_guard_sha256=guard['content_digest']['value'],
            document_bytes=None if condition=='B0' else rendered)
        m['workflow_slots'].append({'slot_key':sid,'input_key':key,'run':run,'task':task,'condition':cref,'channel':channel,
            'product':product,'route':rp,'native_plan':blob(canonical(plan_value))})
    purpose=u['purpose'];m['limits']={'purpose':purpose,'provider':'zero_provider','counters':[
        {'key':k,'maximum':str(v)} for k,v in manifests.limits(purpose,len(keys),profile=profile).items()]}
    if paid:
        account_check=assessment(f,{'name':'crucis.multi_input.account_selection','version':wire.VERSION},[guard['artifact']])
        pricing_check=assessment(f,{'name':'crucis.multi_input.pricing_qualification','version':wire.VERSION},[guard['artifact']])
        m['limits']['provider']={'kind':'paid','account_selection':account_check,'model':'gpt-4o-mini-2024-07-18',
            'transport':guard,'pricing':guard,'pricing_checks':[pricing_check],'output_tokens':'4096','IO_ns':'60000000000',
            'physical_attempt_reservation_microUSD':'29031'}
        if profile in (wire.PAID_PROVIDER,wire.PAID_BUDGET):
            m['limits']['provider'].update(model='gpt-5-mini',physical_attempt_reservation_microUSD='108192',
                integration_profile={'name':'fixture.azure.compatibility','version':'1'},integration_evidence=guard,
                output_budget_kind='total_completion_including_reasoning')
        if profile==wire.PAID_BUDGET:
            m['limits']['provider'].update(output_tokens='25000',physical_attempt_reservation_microUSD='150000')
    ordered=[s['slot_key'] for s in m['workflow_slots']]
    if paid:
        arm_to_slot={('stock' if s['product']=='stock_graph' else 'delivery')+'_'+roster[j][2]:s['slot_key'] for j,s in enumerate(m['workflow_slots'])}
        order=next(member for member in x.population.payload['members'] if member['input_key']==keys[0])['workflow_order']['value']['arm_order']['value']
        ordered=[arm_to_slot[arm] for arm in order]
    m['dispatch_order']={'state':'known','value':{'kind':'assigned_development' if paid else 'fixed_qualification','slots':ordered,'basis':[qualifier]},'basis':[qualifier]}
    mp=capture(f,'WindowManifest',m,profile=profile)
    return SimpleNamespace(x=x,manifest=m,manifest_pin=mp,proof_set=u,proof_set_pin=up,population_pin=cp,selected=selected)
