"""RC4 captured material joins and emission gates over existing S1-S4 carriers.

This module consumes supplied evidence and actual storage observations. It grants
no authority and does not replace the S3 publication/owner/lookup protocols.
"""
from dataclasses import dataclass
from hashlib import sha256

from crucis_causal.execution import api,codec,stage_records as base
from crucis_causal.execution.model import ExecutionError,canonical,digest,qualified,walk
from . import records,validation,bit_source,checker,coordinates

CHECKER_QUALIFICATION={'name':'crucis.continuous.independent_checker_qualification','version':'0.1.0-proposal.2'}
PUBLICATION_CHECK={'name':'crucis.continuous.material_publication','version':'0.1.0-proposal.2'}
FIXTURE_SEEDS=frozenset(sha256(n.to_bytes(32,'big')).hexdigest() for n in (0,0xdeadbeaf))


def record(ref,read):
    resolver=base.resolver_for(read)
    r,pid=resolver.record(ref,ref['package_id']);resolver.closure(pid)
    return r,pid


def positive(ref,question,subjects,read,*,frontier=None):
    r,pid=record(ref,read);p=r['payload']
    if (r['record_type']!='s3.assessment' or p['question']!=question
            or p['result'].get('state')!='known' or p['result'].get('value') is not True
            or p['conflicts_with'] or not p['basis']['members']
            or not set(map(canonical,subjects))<={canonical(qualified(x,pid)) for x in p['scope']['subjects']}
            or frontier is not None and qualified(p['frontier'],pid)!=frontier):
        raise ExecutionError('crucis.real_scoped_check_unestablished')
    return r


def assess_captured(certificate_ref,read,*,record_codec=records):
    records=record_codec
    p=records.artifact(certificate_ref,'ProducerCertificate',read)
    i=records.artifact(p['intent'],'RealizationIntent',read)
    g=records.artifact(i['generation_spec'],'GenerationSpec',read)
    b=records.artifact(i['seed_binding'],'SeedBinding',read)
    m=records.artifact(g['source_model'],'RealModel',read)
    o=records.artifact(g['observation_policy'],'ObservationPolicy',read)
    c=records.artifact(g['reference_class'],'RealClass',read)
    co=records.artifact(g['coordinates'],'CoordinateBasis',read)
    if (c['source_model']!=g['source_model'] or c['coordinates']!=g['coordinates']
            or c['observation_policy']!=g['observation_policy'] or c['case_scope']!=g['case_scope']
            or c['domain']!=m['domain'] or co['variables']!=m['domain']):
        raise ExecutionError('crucis.real_generation_source_class_binding')
    coordinates.qualify({'variables':m['domain'],'variable_map':co['variable_map'],'coordinates':g['coordinates']},
        g['source_model'],g['case_scope'],read,record_codec=records)
    h=records.artifact(p['cell_table']['artifact'],'CellTable',read)
    raw=base.artifact(p['cell_table']['artifact'],read)
    data=base.artifact(p['data']['artifact'],read)
    tape=base.artifact(p['tape']['artifact'],read)
    seed=implementation=environment=None
    try:seed=base.artifact(b['material']['artifact'],read)
    except ExecutionError:pass
    try:
        implementation=base.artifact(g['bit_source']['implementation'],read)
        environment=base.artifact(g['bit_source']['environment'],read)
    except ExecutionError:pass
    # Reconstruct the *declared* evidence pin. The replay procedure separately
    # compares it with the actual runtime. A different current environment is
    # unavailable replay, not evidence that the archived tape was wrong.
    pin=None
    if implementation is not None and environment is not None:
        try:
            im=codec.loads(implementation,read.limits);en=codec.loads(environment,read.limits)
            if (im.get('profile')=='numpy.PCG64_seedsequence_binary_closure/v1'
                    and type(en.get('numpy')) is str and im.get('numpy')==en['numpy']):
                pin=bit_source.Pcg64Pin(en['numpy'],sha256(implementation).hexdigest(),sha256(environment).hexdigest())
        except (ExecutionError,AttributeError):pass
    refs={'certificate':certificate_ref,'cell_table':p['cell_table']['artifact'],'generation_spec':i['generation_spec'],
        'intent':p['intent'],'seed_binding':i['seed_binding'],'source_model':g['source_model'],
        'observation_policy':g['observation_policy']}
    result=validation.assess(p,h,g,i,b,m,o,references=refs,data=data,tape=tape,cell_bytes=raw,
        seed=seed,pcg_pin=pin,implementation_bytes=implementation,environment_bytes=environment,record_codec=records)
    return result,p,i,b


@dataclass(frozen=True)
class CommitObservation:
    """Trusted host's actual S3 lookup result plus read-back bytes, not a label.

    Caller must retain the operation/admission/driver receipts. On cold replay
    the original immutable evidence is checked again at the selected cutoff.
    """
    lookup: api.CallResult
    bytes: bytes


def commit_observation(issued,read,readback):
    """Decode S3's *recorded* local-storage response without changing its wire.

    Coordinator.issue returns DriverEvidence rather than the storage port's
    transient CommitLookup. Bind its exact lookup command, role parameters and
    typed response before making the internal assessment projection.
    """
    from crucis_causal.execution.model import contract
    if (not isinstance(issued,api.CallResult) or issued.state!='completed' or issued.issues
            or not isinstance(issued.value,api.IssueReceipt)
            or not isinstance(issued.value.result,api.DriverEvidence)):
        raise ExecutionError('crucis.real_actual_lookup_issue_required')
    evidence=issued.value.result
    command,pid=record(issued.value.token.command,read)
    if command['record_type']!='s3.effect_command' or command['payload']['operation']!=contract('s3.op.lookup_publication'):
        raise ExecutionError('crucis.real_lookup_operation')
    binding,bpid=record(evidence.binding,read)
    resolver=base.resolver_for(read)
    actual,apid=resolver.record(command['payload']['binding'],pid)
    if actual!=binding or apid!=bpid:raise ExecutionError('crucis.real_lookup_binding')
    parameters={p['key']:p['value']['value'] for p in binding['payload']['parameters'] if p['value']['state']=='known'}
    values=[]
    for ref in evidence.receipts['members']:
        typed,tpid=record(ref,read);p=typed['payload']
        if typed['record_type']!='s3.typed_payload' or p['payload_contract']!=contract('s3.local_storage_response'):
            raise ExecutionError('crucis.real_lookup_response_contract')
        content=p['content']
        if content['selector']['state']!='not_applicable':raise ExecutionError('crucis.real_lookup_whole_response')
        data=codec.loads(base.artifact(qualified(content['artifact'],tpid),read),read.limits)
        if (set(data)!={'state','package_id','digest'} or data['state'] not in ('committed','not_committed','unknown','disputed')
                or data['package_id']!=parameters.get('package_id') or data['digest']!=parameters.get('digest')):
            raise ExecutionError('crucis.real_lookup_response_binding')
        values.append(data)
    if len(values)!=1:raise ExecutionError('crucis.real_single_lookup_response')
    value=values[0]
    return CommitObservation(api.CallResult('completed',api.CommitLookup(value['state'],value['package_id'],value['digest'],issued.records),
        records=issued.records),readback)


def material_role_packages(refs,read,*,record_codec=records):
    """Close explicit v3 semantic references as well as native carrier refs.

    An independently readable metadata artifact does not publish its referenced
    seed or proof. Full material publication must include those exact packages;
    partial facet checking can deliberately have less access.
    """
    records=record_codec
    resolver=base.resolver_for(read);pending=list(refs);seen=set();required=set()
    formats={canonical(records.selected(s)):s for s in records.catalog()['records']}
    formats[canonical(records.selected('AnalyticRecord'))]='AnalyticRecord'
    while pending:
        ref=pending.pop();key=canonical(ref)
        if key in seen:continue
        if len(seen)>=int(read.limits.max_total_reference_nodes):raise ExecutionError('crucis.real_material_reference_limit')
        seen.add(key)
        found,pid=resolver.record(ref,ref['package_id'])
        required.update(v.package_id for v in resolver.closure(pid))
        value=found
        if found['record_type']=='s1.artifact_snapshot':
            fmt=found['payload']['format']
            shape=formats.get(canonical(fmt['value'])) if fmt['state']=='known' else None
            if shape:value=records.artifact(ref,shape,read)
        for _,item,_ in walk(value):
            if isinstance(item,dict) and item.get('binding') in ('internal','external') and 'target_type' in item:
                pending.append(qualified(item,pid))
            elif isinstance(item,dict) and set(item)=={'package_id','format','sha256','bytes'}:
                view=resolver.view(item['package_id'])
                if view.format!=item['format'] or not checker.blob_matches(view.source_bytes,item):
                    raise ExecutionError('crucis.real_lineage_manifest_pin')
                required.update(v.package_id for v in resolver.closure(view.package_id))
    return required


@dataclass
class VerificationDiagnostics:
    """Actual observed arithmetic only; never a reported pass or launch grant."""
    material: object = None


@dataclass(frozen=True)
class VerifiedEmission:
    data_sha256: str
    scope: str
    material: object


def verify_emission(ref,read,*,commit,accepted_checker,scope,record_codec=records):
    value=verify_emission_detailed(ref,read,commit=commit,accepted_checker=accepted_checker,
        scope=scope,record_codec=record_codec)
    return value.data_sha256,value.scope


def verify_emission_detailed(ref,read,*,commit,accepted_checker,scope,record_codec=records,diagnostics=None):
    """Same verification/order as the tuple API, retaining the one actual result."""
    if diagnostics is not None and not isinstance(diagnostics,VerificationDiagnostics):
        raise ExecutionError('crucis.real_diagnostic_type')
    records=record_codec
    from crucis_causal.execution.registry import _verify_implementation
    _verify_implementation(accepted_checker)
    e=records.artifact(ref,'InputEmission',read)
    v=records.artifact(e['validation'],'ValidationReceipt',read)
    if v['certificate']!=e['certificate'] or v['audience']!=e['audience']:
        raise ExecutionError('crucis.real_validation_binding')
    if (v['checker_implementation']!=accepted_checker.reference
            or any(v[f]['verdict']!='verified' for f in validation.FACETS)):
        raise ExecutionError('crucis.real_validation_not_all_verified')
    component,cpid=record(v['checker'],read)
    implementation=component['payload'].get('implementation',{})
    if (component['record_type']!='s1.component' or implementation.get('state')!='known'
            or implementation['value']['selector']['state']!='not_applicable'
            or qualified(implementation['value']['artifact'],cpid)!=accepted_checker.reference):
        raise ExecutionError('crucis.real_checker_component_pin_mismatch')
    base.artifact(accepted_checker.reference,read,accepted_checker.content_digest)
    if not v['checker_qualification']:raise ExecutionError('crucis.real_checker_qualification_missing')
    for q in v['checker_qualification']:
        positive(q,CHECKER_QUALIFICATION,[v['checker'],v['checker_implementation']],read)
    result,p,i,b=assess_captured(e['certificate'],read,record_codec=records)
    if diagnostics is not None:diagnostics.material=result
    if not result.all_verified:raise ExecutionError('crucis.real_cold_validation_held')
    if e['intent']!=p['intent'] or e['data']!=p['data']:
        raise ExecutionError('crucis.real_emission_material_mismatch')
    if scope not in ('test_fixture','development_input','released_benchmark'):
        raise ExecutionError('crucis.real_input_scope')
    if scope!='test_fixture' and b['material']['sha256'] in FIXTURE_SEEDS:
        raise ExecutionError('crucis.real_fixture_seed_not_study_input')
    case,cpid=record(e['case_revision'],read)
    if case['record_type']!='s2.case_revision' or e['data']['artifact'] not in [qualified(x,cpid) for x in case['payload']['evidence']['members']]:
        raise ExecutionError('crucis.real_case_data_mismatch')
    j=e['material_package']
    if not isinstance(commit,CommitObservation) or not isinstance(commit.lookup,api.CallResult):
        raise ExecutionError('crucis.real_actual_commit_observation_required')
    lookup=commit.lookup
    if (lookup.state!='completed' or lookup.issues or not isinstance(lookup.value,api.CommitLookup)
            or lookup.value.state!='committed' or lookup.value.package_id!=j['package_id']
            or lookup.value.digest!=digest(commit.bytes) or not checker.blob_matches(commit.bytes,j)):
        raise ExecutionError('crucis.real_publication_unconfirmed')
    view=codec.parse_snapshot(commit.bytes,read.limits)
    if view.package_id!=j['package_id'] or view.format!=j['format']:
        raise ExecutionError('crucis.real_material_package_identity')
    resolver=base.resolver_for(read)
    if resolver.view(view.package_id).source_bytes!=commit.bytes:raise ExecutionError('crucis.real_material_readback_mismatch')
    resolver.closure(view.package_id)
    # An emission is later than J; neither J nor its dependencies may contain E.
    if ref['package_id'] in {v.package_id for v in resolver.closure(view.package_id)}:
        raise ExecutionError('crucis.real_emission_dependency_cycle')
    receipt,rpid=record(e['publication_receipt'],read);r=receipt['payload']
    if (receipt['record_type']!='s3.publication_receipt' or r['subject_package']!=view.package_id
            or r['subject_format']!=view.format or r['commit_status']!='committed'
            or r['digest']['state']!='known' or r['digest']['value']!=view.digest
            or qualified(r['audience'],rpid)!=e['audience']):
        raise ExecutionError('crucis.real_publication_receipt_mismatch')
    if not any(v.package_id==rpid and any(q['id']==receipt['id'] and q==receipt for q in v.records)
            for v in lookup.records.dependencies):raise ExecutionError('crucis.real_lookup_receipt_missing')
    for q in e['publication_checks']:
        positive(q,PUBLICATION_CHECK,[e['certificate'],e['validation'],e['case_revision'],e['publication_receipt']],read,frontier=e['frontier'])
    required=material_role_packages((e['certificate'],e['validation'],e['case_revision'],e['data']['artifact']),read,record_codec=records)
    if not required<={v.package_id for v in resolver.closure(view.package_id)}:
        raise ExecutionError('crucis.real_material_role_not_in_package')
    return VerifiedEmission(e['data']['sha256'],scope,result)
