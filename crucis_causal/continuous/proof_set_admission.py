"""All-selected evidence barrier; recording readiness never grants execution."""
from copy import deepcopy
import json
import weakref
from crucis_causal.execution import proof_records as core
from crucis_causal.execution.proof_phase import is_phase
from crucis_causal.execution.proof_history import lookup
from crucis_causal.execution.model import ExecutionError,canonical,digest
from . import multi_input_records as wire,population_admission as pop,packages

REQUIRED_ROLES=frozenset(('checker_implementation','checker_qualification','source_model','coordinate_basis',
    'observation_policy','bit_implementation','bit_environment','material_package','publication_evidence',
    'input_projection','proof_runner','proof_worker','receipt_qualifier'))


def dependency_context(u,read):
    """A role label is insufficient: compare its bytes with the exact premise."""
    from pathlib import Path
    from . import proof_verifier
    from crucis_causal.execution import proof_phase,proof_process
    r=wire.resolver(read);views={v.package_id:v for v in read.views}
    for selected in u['selected']:
        key=selected['input_key'];s=r.artifact(selected['material_spec'],'MaterialSpec')
        e=pop.SCALAR.loads('InputEmission',r.artifact(s['emission'],'InputEmission'))
        intent=pop.SCALAR.loads('RealizationIntent',r.artifact(s['intent'],'RealizationIntent'))
        generation=pop.SCALAR.artifact(intent['generation_spec'],'GenerationSpec',read)
        expected={'checker_implementation':[r.blob(s['checker']['implementation'])],
            'checker_qualification':[views[q['package_id']].source_bytes for q in s['checker']['qualification']],
            'source_model':[pop.SCALAR.base.artifact(generation['source_model'],read)],
            'coordinate_basis':[pop.SCALAR.base.artifact(generation['coordinates'],read)],
            'observation_policy':[pop.SCALAR.base.artifact(generation['observation_policy'],read)],
            'bit_implementation':[pop.SCALAR.base.artifact(generation['bit_source']['implementation'],read)],
            'bit_environment':[pop.SCALAR.base.artifact(generation['bit_source']['environment'],read)],
            'material_package':[views[e['material_package']['package_id']].source_bytes],
            'publication_evidence':[views[e['publication_receipt']['package_id']].source_bytes],
            'input_projection':[r.blob(selected['projection']['csv']),r.blob(selected['projection']['metadata'])],
            'proof_runner':[proof_phase.runtime_manifest()],
            'proof_worker':[Path(proof_verifier.__file__).read_bytes()],
            'receipt_qualifier':[Path(proof_process.__file__).read_bytes()]}
        found={role:[] for role in REQUIRED_ROLES}
        for dep in u['context']['dependencies']:
            if dep['applies_to']=='all_selected' or dep['applies_to']=={'kind':'input','input_key':key}:
                found[dep['role']].append(r.blob(dep['pin']))
        if any(set(values)!=set(found[role]) for role,values in expected.items()):return False
    return True


Readiness=core.Readiness
is_readiness=core.is_readiness


def assess(manifest_pin,*,population,phase,observation_pin,header,procedure,read,manifest_validator=None):
    if not pop.is_population(population) or not is_phase(phase):raise ExecutionError('proof.actual_join_inputs_required')
    r=wire.resolver(read);m=wire.validate('WindowManifest',r.artifact(manifest_pin,'WindowManifest'))
    profile=wire.profile_for('WindowManifest',m['contract'])
    from pathlib import Path
    if r.blob(procedure)!=Path(__file__).read_bytes() or header['source']['implementation']!=procedure['artifact']:
        raise ExecutionError('proof.readiness_procedure_mismatch')
    u=wire.validate('ProofSetSpec',r.artifact(m['proof_set'],'ProofSetSpec'))
    c=wire.validate('PopulationAssessment',r.artifact(u['population'],'PopulationAssessment'))
    h=wire.validate('VerificationObservation',r.artifact(observation_pin,'VerificationObservation'))
    i=wire.validate('VerificationIntent',r.artifact(h['intent'],'VerificationIntent'))
    b=phase.body;basis=[manifest_pin['artifact'],observation_pin['artifact']]
    facets={name:core.facet('unresolved','required_context_unestablished',basis) for name in wire.codec().shapes['ReadinessAssessment']['facets']}
    def result(name,ok):facets[name]=core.facet('verified' if ok else 'unresolved','exact_join_checked',basis)
    result('population',population.ready and canonical(c)==population.payload_bytes)
    selected=u['selected'];keys=[s['input_key'] for s in selected]
    members={x['input_key']:x for x in c['members']}
    selection=(len(set(keys))==len(keys) and all(k in members for k in keys))
    for s in selected:
        member=members.get(s['input_key'])
        if not member or member['material_proof']['state']!='known' or member['material_proof']['value']!=s['release_proof']:selection=False
        p=wire.validate('MaterialAssessment',r.artifact(s['release_proof'],'MaterialAssessment'))
        if p['material_spec']!=s['material_spec'] or not core.all_verified(p['facets']):selection=False
    result('selection',selection)
    cold=b['results'];expected={s['input_key']:s for s in selected}
    complete=len(cold)==len(expected) and {x['input_key'] for x in cold}==set(expected)
    for x in cold:
        p=wire.validate('MaterialAssessment',r.artifact(x['result'],'MaterialAssessment'))
        if x['input_key'] not in expected or p['material_spec']!=expected[x['input_key']]['material_spec'] or p['verification_intent']!=h['intent'] or not core.all_verified(p['facets']):complete=False
        if canonical(p['facets'])!=canonical(x['facets']):complete=False
    hc={x['input_key']:x for x in h['checks']}
    complete=complete and len(hc)==len(cold) and all(x['input_key'] in hc and hc[x['input_key']]['state']=='result_recorded'
        and hc[x['input_key']]['result'].get('value')==x['result'] for x in cold)
    result('cold_coverage',complete)
    receipt=b['receipt'];purpose=i['purpose']
    # Reconcile the original durable phase and store policy. A timely finish
    # cannot make a longer actual allowance match a shorter declared policy.
    from contextlib import closing
    import sqlite3
    from crucis_causal.q1_pilot.multi_input_manifest import limits
    path=Path(b['control']).resolve()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        meta={k:json.loads(v) for k,v in db.execute('SELECT key,value FROM meta')}
    original=lookup(path,b['operation_id'])
    work_ns,total_ns=map(int,wire.phase_bounds(profile))
    outer=i['outer_window'];start=int(outer['anchor']['tick_ns']);anchor=int(i['anchor']['tick_ns'])
    timing=(meta.get('proof_timing_profile')==profile and
        (i['work_ns'],i['total_ns'])==wire.phase_bounds(profile) and
        u['phase']=={'workers':'1','work_ns':str(work_ns),'total_ns':str(total_ns)} and
        start==meta['start'] and int(outer['active_ns'])==meta['active_ns'] and int(outer['total_ns'])==meta['total_ns'] and
        anchor==original['anchor'] and
        int(receipt['work_end_ns'])==original['work_end']==min(anchor+work_ns,start+meta['active_ns']) and
        int(receipt['total_end_ns'])==original['total_end']==min(anchor+total_ns,start+meta['total_ns']))
    phase_identity=(purpose['kind']=='window_cold_phase' and purpose['manifest']==manifest_pin
        and purpose['proof_set']==m['proof_set'] and purpose['window_id']==m['window_id']
        and i['operation_id']==b['operation_id'] and receipt['operation_id']==b['operation_id']
        and int(i['anchor']['tick_ns'])==int(receipt['anchor_ns'])
        and i['anchor']['epoch']==b['store_id']
        and purpose['control_store_id']==b['store_id'] and purpose['owner_epoch']==str(b['epoch'])
        and canonical(purpose['owner']).decode()==b['owner']
        and manifest_pin['content_digest']['value']==b['manifest']
        and [x['input_key'] for x in purpose['checks']]==keys)
    if phase_identity:
        anchor=i['anchor'];work_end=int(receipt['work_end_ns'])
        for x in h['checks']:
            for name in ('work_finished','durable_result'):
                stamp=x[name]
                if stamp['state']!='known':phase_identity=False;continue
                stamp=stamp['value']
                if (stamp['domain'],stamp['epoch'])!=(anchor['domain'],anchor['epoch']) or not int(anchor['tick_ns'])<=int(stamp['tick_ns'])<work_end:phase_identity=False
    result('timeliness',timing and phase_identity and receipt['clock']['state']=='known'
        and int(receipt['work_finished_ns'])<int(receipt['work_end_ns']) and int(receipt['finished_ns'])<int(receipt['total_end_ns']))
    result('settlement',h['collection']=='closed' and h['worker_settlement']['state']=='known'
        and h['worker_settlement']['value']['state']=='settled' and receipt['settlement']=='settled')
    context=u['context'];roles={k:set() for k in keys}
    for d in context['dependencies']:
        r.blob(d['pin'])
        applies=keys if d['applies_to']=='all_selected' else [d['applies_to']['input_key']]
        for key in applies:
            if key in roles:roles[key].add(d['role'])
    result('dependency_context',all(REQUIRED_ROLES<=v for v in roles.values()) and dependency_context(u,read)
        and context['frontier']==c['frontier']==m['frontier']==h['frontier']
        and context['audience']==c['audience']==m['audience']==h['audience'])
    projection=True
    for s in selected:
        spec=wire.validate('MaterialSpec',r.artifact(s['material_spec'],'MaterialSpec'))
        if s['projection']['csv']!=spec['data']:projection=False
        from .input import compose
        from .recipes import DIVERSE
        native=compose(r.blob(spec['data']),scope='test_fixture',profile=DIVERSE)
        if r.blob(s['projection']['metadata'])!=native.metadata:projection=False
    result('native_projection',projection)
    # Full document/route/limit semantics live in the Q1 manifest policy; the
    # generic join checks the exact admitted input coverage and pinned bytes.
    document_inputs={d['input_key'] for d in m['documents']}
    policy_qualified=False
    if callable(manifest_validator):
        try:policy_qualified=manifest_validator(m,read)==digest(canonical(m))
        except (ExecutionError,ValueError,KeyError):pass
    result('document_bindings',policy_qualified and document_inputs==set(keys) and {s['input_key'] for s in m['workflow_slots']}==set(keys))
    for d in m['documents']:
        if d['entry']['kind']=='present':
            r.blob(d['entry']['rendered']);r.artifact(d['entry']['record'],'AnalyticRecord');r.artifact(d['entry']['interpretation'],'InterpretiveClaim')
    versions=all(v['contract']==wire.selected(name,profile=profile) for name,v in (
        ('ProofSetSpec',u),('VerificationIntent',i),('VerificationObservation',h)))
    versions=versions and all(r.artifact(x['result'],'MaterialAssessment')['contract']==
        wire.selected('MaterialAssessment',profile=profile) for x in cold)
    versions=versions and {x['key']:int(x['maximum']) for x in m['limits']['counters']}==limits(u['purpose'],len(keys),profile=profile)
    result('versions',versions and m['limits']['purpose']==u['purpose'] and b['scope']==population.scope)
    prerequisite=True
    for q in m['prerequisites']['mechanical']:
        try:packages.positive(q,manifest_check(profile=profile),[m['proof_set']['artifact'],m['environment']['worker']['artifact']],read)
        except ExecutionError:prerequisite=False
    result('prerequisite_context',prerequisite)
    payload=wire.validate('ReadinessAssessment',{**deepcopy(header),'manifest':manifest_pin,'population':u['population'],
        'phase_observation':observation_pin,'cold_results':[{'input_key':x['input_key'],'result':x['result']} for x in cold],
        'facets':facets,'procedure':procedure,'frontier':m['frontier'],'audience':m['audience']})
    binding={'control':b['control'],'owner':b['owner'],'epoch':b['epoch'],'manifest':b['manifest'],
        'operation_id':b['operation_id'],'scope':b['scope'],'selected':[]}
    for s in selected:
        spec=wire.resolver(read).artifact(s['material_spec'],'MaterialSpec')
        binding['selected'].append({'input_key':s['input_key'],'emission':spec['emission']['artifact'],
            'data_sha256':spec['data']['content_digest']['value'],'scope':spec['scope']})
    return core._issue_readiness(payload,binding)


def observation(phase,intent_pin,*,header,receipt_pin,effect_evidence,read):
    """Seal actual owned observations after durable R and receipt captures.

    The host's S3 recorder supplies the effect observation, not this pure join.
    Its evidence must contain the exact captured receipt; metadata is never
    treated as a reconstructed process handle or a new execution permission.
    """
    from crucis_causal.execution.model import qualified
    if not is_phase(phase):raise ExecutionError('proof.actual_phase_required')
    b=phase.body;r=wire.resolver(read)
    if r.blob(receipt_pin)!=canonical(b['receipt']):raise ExecutionError('proof.receipt_capture_mismatch')
    effect,pid=packages.record(effect_evidence,read)
    if effect['record_type']!='s3.effect_observation' or receipt_pin['artifact'] not in [qualified(x,pid) for x in effect['payload']['evidence']]:
        raise ExecutionError('proof.receipt_observation_unestablished')
    i=wire.validate('VerificationIntent',r.artifact(intent_pin,'VerificationIntent'))
    if i['operation_id']!=b['operation_id']:raise ExecutionError('proof.original_phase_mismatch')
    checks=i['purpose']['checks'];basis=[effect_evidence]
    stamp=lambda n:{**i['anchor'],'tick_ns':str(n),'evidence':basis}
    known=lambda v:{'state':'known','value':v,'basis':basis}
    by_key={x['input_key']:x for x in b['results']}
    rows=[]
    for c in checks:
        x=by_key[c['input_key']]
        rows.append({'check_key':c['check_key'],'input_key':c['input_key'],'state':'result_recorded',
            'result':known(x['result']),'work_finished':known(stamp(x['work_finished'])),
            'durable_result':known(stamp(x['durable_result'])),'commit_evidence':basis,'basis':basis})
    entry=next(e for e in b['receipt']['events'] if e['kind']=='creation_finished')
    return wire.validate('VerificationObservation',{**deepcopy(header),'intent':intent_pin,
        'entry':known({'state':'entered','at':stamp(int(b['receipt']['anchor_ns'])+int(entry['elapsed_ns'])),'evidence':basis}),
        'checks':rows,'worker_settlement':known({'state':'settled','at':stamp(b['receipt']['finished_ns']),'evidence':basis}),
        'collection':'closed','frontier':r.artifact(i['purpose']['proof_set'],'ProofSetSpec')['context']['frontier'],
        'audience':r.artifact(i['purpose']['proof_set'],'ProofSetSpec')['context']['audience']})


MANIFEST_CHECK={'name':'crucis.multi_input.manifest_qualification','version':wire.VERSION}


def manifest_check(*,profile=None):
    wire.check_profile(profile)
    return {**MANIFEST_CHECK,'version':wire.TIMING_VERSION if profile is not None else wire.VERSION}


def exact_emission(readiness,control,emission,*,native=False):
    if not is_readiness(readiness) or not readiness.ready:raise ExecutionError('proof.readiness_unestablished')
    b=readiness.binding
    if str(control.path)!=b['control'] or control.owner!=b['owner'] or control.epoch!=b['epoch']:
        raise ExecutionError('proof.readiness_owner_mismatch')
    control._change(lambda db,m,now:None)
    if native and b['scope']=='test_fixture':raise ExecutionError('proof.fixture_not_dispatchable')
    selected=[x for x in b['selected'] if x['emission']==emission]
    if len(selected)!=1:raise ExecutionError('proof.emission_not_selected')
    return selected[0]['data_sha256'],selected[0]['scope']
