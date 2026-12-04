"""Pure v2 manifest policy; stock/variant and native choices remain explicit."""
from copy import deepcopy
import json
from crucis_causal.continuous import multi_input_records as wire,records,recipes,packages
from crucis_causal.execution.model import ExecutionError,canonical,qualified
from .multi_input_population import ARMS
from . import native_manifest as old


def limits(purpose,n,*,profile=None):
    wire.check_profile(profile)
    if profile==wire.FREE_THREE_TIMING and (purpose!='free_native_qualification' or n!=3):
        raise ExecutionError('proof.timing_profile_purpose')
    if profile in (wire.PAID_PROVIDER,wire.PAID_BUDGET) and (purpose!='paid_development_sizing' or n!=1):
        raise ExecutionError('proof.paid_profile_purpose')
    if purpose not in ('controlled_fixture','free_native_qualification','paid_development_sizing') or not 1<=n<=3:
        raise ExecutionError('proof.envelope_purpose')
    result=old.controller_caps()
    del result['cold_proof'];del result['cold_process']
    result.update(cold_phase=1,cold_check=n,proof_worker=1)
    result.update({'proof.data.bytes':64*1048576,'proof.data.items':512})
    result.update(workflows=8,fits_each=24,fits_total=192,cold_workers=1,cold_derivations=n,
        cold_checks=n,active_ns=5100000000000,total_ns=6300000000000,cold_work_ns=110000000000,
        cold_total_ns=120000000000,new_send_ns=480000000000,collection_ns=570000000000,
        slot_total_ns=600000000000,cleanup_ns=30000000000,broker_entries_each=20,broker_entries_total=160,
        provider_actual_attempts=160 if purpose=='paid_development_sizing' else 0,
        provider_microUSD=5000000 if purpose=='paid_development_sizing' else 0,
        CPU=1,memory_bytes=3221225472,pids=128,tmpfs_bytes=67108864,native_files=128,
        native_file_bytes=8388608,native_files_bytes=33554432,worker_items=512,worker_bytes=67108864,
        slot_items=2048,slot_bytes=335544320,shared_items=1024,shared_bytes=67108864,
        window_items=17408,window_bytes=2751463424,ordinary_item_bytes=16777216,
        database_item_bytes=67108864,minimum_free_disk_bytes=10737418240,new_inputs=0,producer_entries=0)
    # Paid envelopes reserve actual physical attempts separately; synthetic
    # provider declarations cannot erase or authorize account liabilities.
    if purpose=='paid_development_sizing':
        result['physical_attempts']=160;result['window_microUSD']=5_000_000
        for key in list(result):
            if key.endswith('.canned') or key=='canned_total':del result[key]
    if wire.physical_timing_profile(profile)==wire.FREE_THREE_TIMING:
        result.update(cold_work_ns=240000000000,cold_total_ns=270000000000)
    return result


def _record(ref,kind,read):
    value,pid=packages.record(ref,read)
    if value['record_type']!=kind:raise ExecutionError('proof.wrong_scientific_record')
    return value['payload'],pid


def condition_key(ref,read):return _record(ref,'s2.condition',read)[0]['condition_key']['key']


def validate(manifest,read):
    m=wire.validate('WindowManifest',manifest);r=wire.resolver(read)
    profile=wire.profile_for('WindowManifest',m['contract'])
    u=wire.validate('ProofSetSpec',r.artifact(m['proof_set'],'ProofSetSpec'))
    if u['contract']!=wire.selected('ProofSetSpec',profile=profile):raise ExecutionError('proof.timing_profile_mismatch')
    c=wire.validate('PopulationAssessment',r.artifact(u['population'],'PopulationAssessment'))
    t=wire.validate('TrancheSpec',r.artifact(c['tranche'],'TrancheSpec'))
    keys=[s['input_key'] for s in u['selected']];purpose=u['purpose']
    if m['limits']['purpose']!=purpose:raise ExecutionError('proof.envelope_purpose_mismatch')
    expected=limits(purpose,len(keys),profile=profile);actual={x['key']:int(x['maximum']) for x in m['limits']['counters']}
    if actual!=expected:raise ExecutionError('proof.expanded_counter_mismatch')
    work,total=wire.phase_bounds(profile)
    if u['phase']!={'workers':'1','work_ns':work,'total_ns':total}:raise ExecutionError('proof.phase_policy_mismatch')
    paid=purpose=='paid_development_sizing'
    if paid!=(type(m['limits']['provider']) is dict):raise ExecutionError('proof.provider_envelope_mismatch')
    if not paid and m['limits']['provider']!='zero_provider':raise ExecutionError('proof.free_provider_forbidden')
    if purpose=='free_native_qualification' and keys!=[s['input_key'] for s in t['slots'][:3]]:
        raise ExecutionError('proof.free_first_draw_selection')
    rows=[];docs={(d['input_key'],d['product'],canonical(d['condition'])):d for d in m['documents']}
    query_bases=set()
    for slot in m['workflow_slots']:
        key=slot['input_key']
        if key not in keys:raise ExecutionError('proof.slot_input_not_selected')
        condition=condition_key(slot['condition'],read)
        if condition not in ('B0','B1','H0','H1'):raise ExecutionError('proof.condition_unregistered')
        doc=docs.get((key,slot['product'],canonical(slot['condition'])))
        if doc is None:raise ExecutionError('proof.slot_document_missing')
        expected_disposition='none_by_condition' if condition=='B0' else 'one_by_policy' if slot['product']=='delivered_evidence_graph' else 'forbidden_by_route'
        if doc['stage']['disposition']!=expected_disposition or (doc['entry']['kind']=='absent')!=(condition=='B0'):
            raise ExecutionError('proof.document_delivery_mismatch')
        if doc['entry']['kind']=='present':
            entry=doc['entry'];scalar=records.for_profile(recipes.DIVERSE)
            analytic=scalar.loads('AnalyticRecord',r.artifact(entry['record'],'AnalyticRecord'))
            interpret=records.base.loads('InterpretiveClaim',r.artifact(entry['interpretation'],'InterpretiveClaim'))
            if interpret['record']!=entry['record']['artifact']:raise ExecutionError('proof.interpretation_record_mismatch')
            from crucis_causal.continuous.delivery import render_document
            from crucis_causal.execution.stage_records import artifact
            text=artifact(interpret['text'],read)
            rendered=render_document(analytic,text,variables={f'V{i}':f'V{i}' for i in range(1,6)},record_codec=records.for_profile(recipes.DIVERSE)).encode()
            if r.blob(entry['rendered'])!=rendered:raise ExecutionError('proof.document_rendering_mismatch')
            cd=doc['stage'].get('condition_document')
            if cd is not None and (cd['record']!=entry['record']['artifact'] or cd['interpretation']!=entry['interpretation']['artifact']
                    or cd['rendered_document']!=entry['rendered']['artifact'] or cd['digest']!=entry['rendered']['content_digest']
                    or int(cd['utf8_bytes'])!=len(rendered)):
                raise ExecutionError('proof.stage_document_record_mismatch')
        run,rpid=_record(slot['run'],'s2.run_binding',read)
        trial,tpid=_record(qualified(run['trial'],rpid),'s2.trial_slot',read)
        if qualified(trial['condition'],tpid)!=slot['condition'] or qualified(trial['task'],tpid)!=slot['task']:
            raise ExecutionError('proof.run_task_condition_mismatch')
        task,kpid=_record(slot['task'],'s2.task_binding',read)
        member=next(x for x in c['members'] if x['input_key']==key)
        if member['case_revision']['state']!='known' or [qualified(x,kpid) for x in task['cases']]!=[member['case_revision']['value']]:
            raise ExecutionError('proof.task_case_mismatch')
        channel,chpid=_record(slot['channel'],'s2.channel_binding',read)
        condition_body,condpid=_record(slot['condition'],'s2.condition',read)
        info,ipid=_record(qualified(condition_body['information'],condpid),'s2.information_policy',read)
        if doc['entry']['information_policy']!=qualified(condition_body['information'],condpid):raise ExecutionError('proof.document_information_policy_mismatch')
        if slot['channel'] not in [qualified(x,ipid) for x in info['channels']['members']]:raise ExecutionError('proof.condition_channel_mismatch')
        plan=json.loads(r.blob(slot['native_plan']))
        spec=r.artifact(next(s for s in u['selected'] if s['input_key']==key)['material_spec'],'MaterialSpec')
        if (plan.get('workflow_id')!=slot['slot_key'] or plan.get('condition')!=condition
                or plan.get('case',{}).get('input_profile')!='controlled-continuous-five-variable/v4'
                or plan['case'].get('sha256')!=spec['data']['content_digest']['value']
                or plan['case'].get('bytes')!=int(spec['data']['content_digest']['byte_length'])):
            raise ExecutionError('proof.plan_input_or_slot_mismatch')
        document=None if doc['entry']['kind']=='absent' else r.blob(doc['entry']['rendered'])
        from . import query_policy
        route=slot['route'];binding=None
        if route['kind']=='native_automatic':
            binding=query_policy.resolve(route['policy'],native_source=m['environment']['native_source'],
                condition=condition,information=doc['entry']['information_policy'],plan_query=plan.get('native_query'),
                document=document,resolver=r,profile=profile)
        base=old.QUERY if binding is None else binding['base_query']
        query_bases.add(base)
        expected_query=base+('' if document is None else '\n'+document.decode('utf8'))
        if plan.get('native_query')!=expected_query:raise ExecutionError('proof.native_query_document_mismatch')
        route=slot['route']
        if paid and route['kind']!='native_automatic':raise ExecutionError('proof.paid_choice_forced')
        if not paid and route['kind']!='scripted_diagnostic':raise ExecutionError('proof.free_choice_not_scripted')
        if route['kind']=='scripted_diagnostic':r.blob(route['response_script'])
        else:r.blob(route['policy'])
        rows.append((key,slot['product'],condition,route.get('route'),slot['slot_key'],plan))
    if len(query_bases)!=1:raise ExecutionError('proof.query_policy_mixed_bases')
    if len(set((x[0],x[1],x[2]) for x in rows))!=8:raise ExecutionError('proof.duplicate_workflow_arm')
    treatments={}
    harm_records={}
    for doc in m['documents']:
        condition=condition_key(doc['condition'],read);key=doc['input_key']
        if doc['entry']['kind']=='present':
            entry=doc['entry'];content=(entry['record'],r.blob(entry['rendered']))
            prior=treatments.setdefault((key,condition),content)
            if prior!=content:raise ExecutionError('proof.cross_product_cue_mismatch')
            if condition in ('H0','H1'):
                prior=harm_records.setdefault(key,entry['record'])
                if prior!=entry['record']:raise ExecutionError('proof.harm_record_changed')
    if paid:
        if len(keys)!=1 or {(x[1],x[2]) for x in rows}!={(p,c) for p in ('stock_graph','delivered_evidence_graph') for c in ('B0','B1','H0','H1')}:
            raise ExecutionError('proof.paid_arm_set')
        if m['dispatch_order']['state']!='known' or m['dispatch_order']['value']['kind']!='assigned_development':raise ExecutionError('proof.paid_order_unavailable')
        member=next(x for x in c['members'] if x['input_key']==keys[0])
        assignment=member['workflow_order']
        if assignment['state']!='known':raise ExecutionError('proof.paid_order_unavailable')
        arm_to_slot={('stock' if x[1]=='stock_graph' else 'delivery')+'_'+x[2]:x[4] for x in rows}
        if [arm_to_slot[a] for a in assignment['value']['arm_order']['value']]!=m['dispatch_order']['value']['slots']:
            raise ExecutionError('proof.paid_order_mismatch')
    elif len(keys)==3:
        expected_rows=[]
        for key in keys:expected_rows.extend(((key,'stock_graph','B0','PC'),(key,'delivered_evidence_graph','B1','PC')))
        expected_rows.extend(((keys[2],'delivered_evidence_graph','H0','FGES'),(keys[2],'delivered_evidence_graph','H1','FGES')))
        if [x[:4] for x in rows]!=expected_rows:raise ExecutionError('proof.free_scripted_roster_mismatch')
    for key in keys:
        selected=next(s for s in u['selected'] if s['input_key']==key)
        r.blob(selected['projection']['csv']);r.blob(selected['projection']['metadata'])
    return tuple(deepcopy(x) for x in rows)


def make_v4_plan(base,*,slot_key,condition,data,worker_sha256,wire_guard_sha256,document_bytes=None):
    """Pure explicit opt-in; copies native algorithm/pruning configuration."""
    plan=deepcopy(base);plan.update(workflow_id=slot_key,condition=condition)
    if condition=='B0':
        if document_bytes is not None:raise ExecutionError('proof.baseline_document_forbidden')
    elif condition not in ('B1','H0','H1') or type(document_bytes) is not bytes or len(document_bytes)>16384 or b'\0' in document_bytes:
        raise ExecutionError('proof.document_bytes_required')
    plan['native_query']=old.QUERY+('' if document_bytes is None else '\n'+document_bytes.decode('utf8'))
    plan['case']={'input_profile':'controlled-continuous-five-variable/v4','rows':1000,'columns':['V1','V2','V3','V4','V5'],
        'bytes':len(data),'sha256':__import__('hashlib').sha256(data).hexdigest()}
    plan.setdefault('source_pins',{})['worker']={'sha256':worker_sha256}
    plan.setdefault('mechanical_helpers',{})['continuous_wire.py']=wire_guard_sha256
    return plan


def qualify(manifest,read):
    from crucis_causal.execution.model import digest
    validate(manifest,read)
    return digest(canonical(manifest))
