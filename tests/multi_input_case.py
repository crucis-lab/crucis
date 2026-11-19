"""Public syntactic fixtures; these labels/digests grant no evidence or permission."""
from copy import deepcopy
import re

from continuous_case import uid,ref,source,number
from crucis_causal.continuous import multi_input_records as m
from crucis_causal.execution import proof_records as p
from crucis_causal.execution.model import digest


def blob(label='blob'):
    return {'artifact':ref('s1.artifact_snapshot',label),'package_digest':digest(('package/'+label).encode()),
        'content_digest':digest(label.encode())}


def pin(shape,label=None):
    return {**blob(label or shape),'payload_format':deepcopy(m.codec().formats[shape])}


def stamp():
    return {'domain':'fixture_clock','epoch':uid('clock'),'tick_ns':'0','evidence':[ref('s3.assessment')]}


def policy():
    return {'procedure':{'name':'fixture.material','version':'1'},'implementation':blob('verifier'),
        'qualification':[ref('s3.assessment')],'material_profile':{'name':'fixture.material','version':'1'},
        'required_facets':list(m.MATERIAL_FACETS),'replay':'one_budgeted_check'}


def sample(shape,label='sample',*,profile=None):
    """Convenient schema population only; assertions use independently stated rules."""
    counter=0
    def value(expr):
        nonlocal counter
        counter+=1;k=label+str(counter)
        if isinstance(expr,dict):return {key:value(t) for key,t in expr.items()}
        if isinstance(expr,list):return value(expr[0])
        array=re.fullmatch(r'(.+)\[(\d+)\.\.(\d+)\]',expr)
        if array:return [value(array[1]) for _ in range(int(array[2]))]
        if expr.startswith('Literal<'):return expr[8:-1]
        if expr.startswith('Enum<'):return expr[5:-1].split('|')[0]
        if expr.startswith('O<'):return {'state':'unknown','reason':'fixture_unknown','basis':[]}
        if expr.startswith('Ref<'):return ref(expr[4:-1].split('|')[0],k)
        if expr=='Ref':return ref('s3.assessment',k)
        if expr.startswith('BoundArtifact<'):return pin(expr[14:-1],k)
        if expr=='BoundBlob':return blob(k)
        if expr=='UUID':return uid(k)
        if expr=='Contract':return {'name':'fixture.declaration','version':'1'}
        if expr=='Source':return source()
        if expr=='ClockStamp':return stamp()
        if expr=='ScopedKey':return 'key'+str(counter)
        if expr=='Code':return 'fixture_code'
        if expr=='NatText':return '0'
        if expr=='PositiveIntText':return '1'
        if expr=='Bool':return False
        if expr=='FullDigest':return digest(b'fixture')
        if expr=='ExactRational':return number('1/3')
        if expr=='VerificationPolicy':return policy()
        if expr=='Facet':return p.facet('unresolved','syntactic_only',[ref('s3.assessment')])
        if expr in m.codec().shapes:return value(m.codec().shapes[expr])
        if expr=='DocumentBytes':
            from continuous_case import art
            return {'record':art(k),'interpretation':art(k+'i'),'rendered_document':art(k+'d'),
                'rendering':{'name':'fixture.render','version':'1'},'digest':digest(b'note'),'utf8_bytes':'4'}
        raise AssertionError(expr)
    selected=m.selected(shape,profile=profile)
    actual=next(k for k,v in m.codec().formats.items() if v==selected)
    result=value(m.codec().shapes[actual]);result['contract']=selected
    if shape=='TrancheSpec':result['scope']='test_fixture';result['study_policy'].update(profile=m.FIXTURE,exposure='controlled_fixture')
    if shape=='MaterialSpec':result['scope']='test_fixture'
    if shape=='VerificationIntent':
        work,total=m.phase_bounds(profile)
        result.update(work_ns=work,total_ns=total)
        result['outer_window'].update(active_ns='5100000000000',total_ns='6300000000000')
    if shape=='ProofSetSpec':result['context_digest']=m.context_digest(result)
    if shape=='WindowManifest' and profile==m.FREE_THREE_TIMING:
        result['limits'].update(purpose='free_native_qualification',provider='zero_provider')
    return result


def capture(f,shape,value,*,profile=None):
    from continuous_release_case import raw_capture
    selected=m.selected(shape,profile=profile)
    if value['contract']!=selected:raise ValueError('fixture capture contract mismatch')
    r=raw_capture(f,m.dumps(shape,value),selected)
    return p.bound_artifact(r,shape,f.read(),{**m.codec().formats,shape:selected})


def verification_source(f,spec):
    """Attribute verifier results to its own code, not the input generator."""
    from crucis_causal.connections.model import Builder
    from crucis_causal.execution.model import known,not_applicable,qualified
    import declared_stage_case as old
    from continuous_release_case import dependencies
    implementation=spec['verification_policy']['implementation']['artifact']
    cache=getattr(f,'material_sources',{})
    from crucis_causal.execution.model import canonical
    key=canonical(implementation)
    if key not in cache:
        b=Builder('MI installed material verifier fixture attribution')
        b._records[b.producer['target']]['payload']['implementation']=known({'artifact':implementation,'selector':not_applicable()})
        v=f.add(old.frame1(b,[b.producer],dependencies(f,b._records)))
        cache[key]={'producer':qualified(b.producer,v.package_id),'implementation':implementation,
            'basis':[spec['emission']['artifact']],'basis_kind':'derived'}
        f.material_sources=cache
    return deepcopy(cache[key])


def material_spec(released,index=0):
    """Actual captured/publication fixture, with the new exact proof specification."""
    from pathlib import Path
    from continuous_release_case import raw_capture,assessment,frontier
    from crucis_causal.continuous import material_admission as a
    from crucis_causal.connections.model import contract as c1
    f=released.f;C=released.records
    intent=C.artifact(released.intents[index],'RealizationIntent',f.read())
    generation_ref=released.specs[index] if hasattr(released,'specs') else released.spec
    generation=C.artifact(generation_ref,'GenerationSpec',f.read())
    seed=C.artifact(intent['seed_binding'],'SeedBinding',f.read())
    emitted=C.artifact(released.emissions[index],'InputEmission',f.read())
    validation=C.artifact(released.validations[index],'ValidationReceipt',f.read())
    formats=m.codec().formats
    def bound(ref,shape):return p.bound_artifact(ref,shape,f.read(),formats)
    t=sample('TrancheSpec',released.intents[index]['target'])
    t.update(source=generation['source'],frame=f.frame,frontier=f.frontier,audience=f.audience,
        generation_assignment=seed['assignment_rule'],workflow_order_assignment=seed['assignment_rule'])
    t['study_policy'].update(assignment_rule=seed['assignment_rule'],order_rule=seed['assignment_rule'])
    key=uid('input/'+intent['id'])
    t['strata']=[{'key':'source','source_model':bound(generation['source_model'],'RealModel'),'weight':number(1)}]
    t['slots']=[{'input_key':key,'case_slot':intent['case_slot'],'stratum_key':'source',
        'draw_ordinal':'1','within_stratum_weight':number(1),'generation_spec':bound(generation_ref,'GenerationSpec')}]
    tranche=capture(f,'TrancheSpec',t)
    implementation=raw_capture(f,Path(a.__file__).read_bytes(),c1('source_text'))
    q=assessment(f,a.QUALIFICATION,[implementation],at=frontier(f,[implementation]))
    policy_value=policy();policy_value.update(procedure=a.PROCEDURE,
        implementation=p.bound_blob(implementation,f.read()),qualification=[q],material_profile=C.selected('GenerationSpec'))
    s=sample('MaterialSpec',intent['id'])
    s.update(source=generation['source'],tranche=tranche,input_key=key,
        intent=bound(released.intents[index],'RealizationIntent'),
        emission=bound(released.emissions[index],'InputEmission'),case_revision=emitted['case_revision'],
        data=p.bound_blob(emitted['data']['artifact'],f.read()),frontier=f.frontier,audience=f.audience,
        checker={'component':validation['checker'],
            'implementation':p.bound_blob(validation['checker_implementation'],f.read()),
            'qualification':validation['checker_qualification']},verification_policy=policy_value)
    return m.validate('MaterialSpec',s)
