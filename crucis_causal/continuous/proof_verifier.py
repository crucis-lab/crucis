"""Installed continuous cold verifier and bounded, recorded-only source bridge.

Source snapshots and original storage-response evidence cross this bridge;
live issue tokens, grants, credentials and native/provider ports never do.
"""
if __name__=='__main__' and not __package__:
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    __package__='crucis_causal.continuous'

import base64
import json
from pathlib import Path
from crucis_causal.execution import api,codec,stage_records as base
from crucis_causal.execution.model import ExecutionError,canonical,contract,digest,qualified
from crucis_causal.execution.registry import SuppliedRegistryContext,ExactDriverRegistry,ExactDecisionRegistry,PayloadRegistry
from . import packages,material_admission as material,multi_input_records as wire,records,recipes,checker


def _fixture_seed(spec,read):
    if spec['scope']=='test_fixture':
        scalar=records.for_profile(recipes.DIVERSE)
        intent=scalar.loads('RealizationIntent',wire.resolver(read).artifact(spec['intent'],'RealizationIntent'))
        seed=scalar.artifact(intent['seed_binding'],'SeedBinding',read)
        raw=base.artifact(seed['material']['artifact'],read)
        if raw not in (bytes(32),(0xdeadbeaf).to_bytes(32,'big')):raise ExecutionError('proof.fixture_material_not_admitted')


SOURCE_V2='crucis.continuous.proof_source_envelope/v2'


def _publication_matches(spec,commit,read):
    """Bind recorded storage to this emission before any numerical replay."""
    scalar=records.for_profile(recipes.DIVERSE)
    emission=scalar.loads('InputEmission',wire.resolver(read).artifact(spec['emission'],'InputEmission'))
    material=emission['material_package'];lookup=commit.lookup
    if (lookup.state!='completed' or lookup.issues or lookup.value.state!='committed'
            or lookup.value.package_id!=material['package_id']
            or lookup.value.digest!=digest(commit.bytes)
            or not checker.blob_matches(commit.bytes,material)):
        raise ExecutionError('proof.material_publication_mismatch')
    view=codec.parse_snapshot(commit.bytes,read.limits)
    if view.package_id!=material['package_id'] or view.format!=material['format']:
        raise ExecutionError('proof.material_publication_mismatch')
    receipt,pid=packages.record(emission['publication_receipt'],read)
    if (receipt['record_type']!='s3.publication_receipt'
            or receipt['payload']['subject_package']!=material['package_id']
            or not any(v.package_id==pid and receipt in v.records for v in lookup.records.dependencies)):
        raise ExecutionError('proof.material_publication_receipt_mismatch')


def _recorded_publication(lookup_issue,readback):
    issued=lookup_issue.value
    return {'lookup':{'command':issued.token.command,'binding':issued.result.binding,
        'receipts':issued.result.receipts['members'],
        'dependencies':[v.package_id for v in lookup_issue.records.dependencies]},
        'readback':base64.b64encode(readback).decode()}


def export_sources(read,lookup_issue=None,readback=None,*,specs,headers,intent_pin,procedure,frontier,audience,
        publication_contexts=None):
    """Trusted host captures an actual lookup, never a supplied 'committed' flag."""
    intent=wire.validate('VerificationIntent',wire.resolver(read).artifact(intent_pin,'VerificationIntent'))
    if intent['purpose']['kind']!='window_cold_phase':raise ExecutionError('proof.cold_intent_required')
    intended={c['check_key']:c for c in intent['purpose']['checks']}
    if set(specs)!=set(intended) or set(headers)!=set(intended):raise ExecutionError('proof.exact_source_check_set')
    for key,spec in specs.items():
        check=intended[key]
        captured=wire.resolver(read).artifact(check['material_spec'],'MaterialSpec')
        if canonical(spec)!=canonical(captured) or spec['input_key']!=check['input_key']:raise ExecutionError('proof.source_spec_binding_mismatch')
    for spec in specs.values():_fixture_seed(wire.validate('MaterialSpec',spec),read)
    if publication_contexts is not None:
        if lookup_issue is not None or readback is not None or set(publication_contexts)!=set(specs):
            raise ExecutionError('proof.exact_publication_context_set')
        publications={}
        for key,(issue,raw) in publication_contexts.items():
            commit=packages.commit_observation(issue,read,raw)
            _publication_matches(specs[key],commit,read)
            publications[key]=_recorded_publication(issue,raw)
    else:
        commit=packages.commit_observation(lookup_issue,read,readback)
        for spec in specs.values():_publication_matches(spec,commit,read)
    if len(read.views)>512 or sum(len(v.source_bytes) for v in read.views)>64*1048576:
        raise ExecutionError('proof.source_budget')
    value={'views':[base64.b64encode(v.source_bytes).decode() for v in read.views],
        'specs':specs,'headers':headers,
        'intent_pin':intent_pin,'procedure':procedure,'frontier':frontier,'audience':audience}
    if publication_contexts is None:value.update(_recorded_publication(lookup_issue,readback))
    else:value.update(schema=SOURCE_V2,publications=publications)
    raw=canonical(value)
    if len(raw)>64*1048576:raise ExecutionError('proof.source_budget')
    return raw


def recorded_commit(value,read):
    """Decode the original recorded response without reconstituting a live token."""
    q=value['lookup'];command,pid=packages.record(q['command'],read)
    binding,bpid=packages.record(q['binding'],read)
    if command['record_type']!='s3.effect_command' or command['payload']['operation']!=contract('s3.op.lookup_publication'):
        raise ExecutionError('proof.recorded_lookup_operation')
    actual,apid=base.resolver_for(read).record(command['payload']['binding'],pid)
    if (actual,apid)!=(binding,bpid):raise ExecutionError('proof.recorded_lookup_binding')
    params={p['key']:p['value']['value'] for p in binding['payload']['parameters'] if p['value']['state']=='known'}
    if len(q['receipts'])!=1:raise ExecutionError('proof.recorded_single_response')
    r,rpid=packages.record(q['receipts'][0],read);p=r['payload']
    if r['record_type']!='s3.typed_payload' or p['payload_contract']!=contract('s3.local_storage_response') or p['content']['selector']['state']!='not_applicable':
        raise ExecutionError('proof.recorded_response_contract')
    answer=codec.loads(base.artifact(qualified(p['content']['artifact'],rpid),read),read.limits)
    if (set(answer)!={'state','package_id','digest'} or answer['state']!='committed'
            or answer['package_id']!=params.get('package_id') or answer['digest']!=params.get('digest')):
        raise ExecutionError('proof.recorded_response_binding')
    views={v.package_id:v for v in read.views}
    deps=tuple(views[pid] for pid in q['dependencies'])
    delta=api.RecordDelta(dependencies=deps)
    return packages.CommitObservation(api.CallResult('completed',api.CommitLookup(answer['state'],answer['package_id'],answer['digest'],delta),records=delta),
        base64.b64decode(value['readback'],validate=True))


def install(raw,scope):
    if scope not in ('test_fixture','development_input'):raise ExecutionError('proof.verifier_scope')
    # This private source envelope carries base64 *foreign snapshots*, not a
    # new 1-MiB proof payload. Each decoded imported snapshot retains its own
    # original limits below. The aggregate and per-retained-file caps remain.
    value=codec.loads(raw,api.Limits(max_manifest_bytes=str(64*1048576),max_scalar_utf8_bytes='22369624'))
    common={'views','specs','headers','intent_pin','procedure','frontier','audience'}
    plural=value.get('schema')==SOURCE_V2
    expected=common|({'schema','publications'} if plural else {'lookup','readback'})
    if set(value)!=expected or len(value['views'])>512:raise ExecutionError('proof.source_shape')
    views=[];size=0
    for encoded in value['views']:
        data=base64.b64decode(encoded,validate=True);size+=len(data)
        if size>64*1048576:raise ExecutionError('proof.source_budget')
        views.append(codec.parse_snapshot(data,api.Limits()))
    if len({v.package_id for v in views})!=len(views):raise ExecutionError('proof.duplicate_source_package')
    registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
    base.install(registry.payloads);records.for_profile(recipes.DIVERSE).install(registry.payloads)
    read=api.PinnedReadContext(tuple(views),api.supplied_read([v.package_id for v in views]),registry,api.Limits())
    intent=wire.validate('VerificationIntent',wire.resolver(read).artifact(value['intent_pin'],'VerificationIntent'))
    if intent['purpose']['kind']!='window_cold_phase':raise ExecutionError('proof.cold_intent_required')
    intended={c['check_key']:c for c in intent['purpose']['checks']}
    if set(value['specs'])!=set(intended) or set(value['headers'])!=set(intended):
        raise ExecutionError('proof.exact_source_check_set')
    if plural:
        if set(value['publications'])!=set(intended):raise ExecutionError('proof.exact_publication_context_set')
        for publication in value['publications'].values():
            if set(publication)!= {'lookup','readback'}:raise ExecutionError('proof.publication_context_shape')
        commits={key:recorded_commit(p,read) for key,p in value['publications'].items()}
    else:
        commit=recorded_commit(value,read);commits={key:commit for key in intended}
    for key,spec in value['specs'].items():
        if canonical(spec)!=canonical(wire.resolver(read).artifact(intended[key]['material_spec'],'MaterialSpec')):
            raise ExecutionError('proof.source_spec_binding_mismatch')
        _publication_matches(spec,commits[key],read)
    if wire.resolver(read).blob(value['procedure'])!=Path(material.__file__).read_bytes():
        raise ExecutionError('proof.installed_procedure_mismatch')
    def evaluate(check):
        key=check['check_key'];spec=wire.validate('MaterialSpec',value['specs'][key])
        if digest(canonical(spec))!=check['material_spec']['content_digest'] or spec['input_key']!=check['input_key']:
            raise ExecutionError('proof.source_spec_binding_mismatch')
        if spec['scope']!=scope:raise ExecutionError('proof.verifier_scope_mismatch')
        _fixture_seed(spec,read)
        pin=spec['checker']['implementation'];actual=wire.resolver(read).blob(pin)
        if actual!=Path(packages.__file__).with_name('checker.py').read_bytes():raise ExecutionError('proof.current_checker_mismatch')
        view=next(v for v in views if v.package_id==pin['artifact']['package_id'])
        accepted=api.PinnedArtifactIdentity(pin['artifact'],pin['content_digest'],{'state':'not_applicable'},view)
        if check!=intended.get(key):raise ExecutionError('proof.source_check_binding_mismatch')
        w=material.InstalledMaterialVerifier(lambda:read,commits[key],accepted).verify(spec)
        return material.assessment(w,value['headers'][key],spec_pin=check['material_spec'],
            intent_pin=value['intent_pin'],check_key=key,procedure=spec['verification_policy']['implementation'],frontier=value['frontier'],audience=value['audience'])
    return evaluate


if __name__=='__main__':
    from crucis_causal.execution.proof_phase_worker import serve
    serve(install)
