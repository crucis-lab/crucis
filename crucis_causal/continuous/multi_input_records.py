"""Closed multi-input records with separate operational and timing profiles."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

from crucis_causal.execution import proof_records as core
from crucis_causal.execution import stage_records as stage
from crucis_causal.execution import proof_control as timing
from crucis_causal.execution.model import ExecutionError, canonical, digest
from . import records, recipes

VERSION=core.VERSION
FIXTURE={'name':'crucis.multi_input.controlled_fixture','version':VERSION}
DEVELOPMENT={'name':'crucis.q1.multi_input_development','version':VERSION}
TIMING_VERSION='0.1.0-design.3'
FREE_THREE_TIMING=deepcopy(timing.FREE_THREE_TIMING)
PAID_VERSION='0.1.0-design.4'
PAID_PROVIDER={'name':'crucis.multi_input.paid_provider','version':'1.0.0'}
PAID_BUDGET_VERSION='0.1.0-design.5'
PAID_BUDGET={'name':'crucis.multi_input.paid_budget','version':'1.0.0'}
TIMED_RECORDS=frozenset(('ProofSetSpec','WindowManifest','VerificationIntent',
    'MaterialAssessment','VerificationObservation','ReadinessAssessment'))
_ALIASES={name:'V3'+name for name in TIMED_RECORDS}
_PAID_ALIASES={name:'V4'+name for name in TIMED_RECORDS}
_BUDGET_ALIASES={name:'V5'+name for name in TIMED_RECORDS}
_SEMANTIC={alias:name for aliases in (_ALIASES,_PAID_ALIASES,_BUDGET_ALIASES) for name,alias in aliases.items()}
MATERIAL_FACETS=('binding','tape_derivation','cell_agreement','serialization','profile_conformance',
    'publication','dependency_closure','checker_binding','scope_eligibility')


def catalog(): return json.loads(Path(__file__).with_name('multi_input_catalog.json').read_bytes())


def check_profile(profile):
    if profile is not None and profile not in (FREE_THREE_TIMING,PAID_PROVIDER,PAID_BUDGET):
        raise ExecutionError('proof.unregistered_timing_profile')


def physical_timing_profile(profile=None):
    """A provider record version does not expand the physical clock registry."""
    check_profile(profile)
    return deepcopy(FREE_THREE_TIMING) if profile==FREE_THREE_TIMING else None


def profile_version(profile=None):
    check_profile(profile)
    return (PAID_BUDGET_VERSION if profile==PAID_BUDGET else PAID_VERSION if profile==PAID_PROVIDER
        else TIMING_VERSION if profile==FREE_THREE_TIMING else VERSION)


def _variant(shape,format_contract):
    if shape in TIMED_RECORDS and format_contract=={**core.selected(shape),'version':TIMING_VERSION}:
        return _ALIASES[shape]
    if shape in TIMED_RECORDS and format_contract=={**core.selected(shape),'version':PAID_VERSION}:
        return _PAID_ALIASES[shape]
    if shape in TIMED_RECORDS and format_contract=={**core.selected(shape),'version':PAID_BUDGET_VERSION}:
        return _BUDGET_ALIASES[shape]
    return shape


class _VariantCodec(core.PayloadCodec):
    def validate(self,shape,value):
        # Only exact installed tags route to a variant. All malformed/unknown
        # old values retain the original schema and error path.
        if isinstance(value,dict):shape=_variant(shape,value.get('contract'))
        return super().validate(shape,value)


class _VariantResolver(core.BoundResolver):
    def _charge(self,key,raw,table):
        if key not in table:
            if self.bytes+len(raw)>int(self.read.limits.max_external_bytes):
                raise ExecutionError('proof.read_byte_limit')
            if table is self.packages and len(table)>=int(self.read.limits.max_external_packages):
                raise ExecutionError('proof.package_limit')
        return super()._charge(key,raw,table)

    def artifact(self,pin,shape):
        # Same reader/charging state for nested legacy and new references.
        actual=_variant(shape,pin.get('payload_format'))
        value=super().artifact(pin,actual)
        # Raw loads may dispatch by a body's supported contract. A bound read
        # must ALSO agree with its S1 format and its parent's declared role.
        if actual in self.codec.record_shapes and value['contract']!=pin['payload_format']:
            raise ExecutionError('proof.semantic_format_mismatch')
        return value


@lru_cache(maxsize=1)
def codec():
    generic=core.catalog(); specific=catalog()
    shapes={**generic['shapes'],**specific['shapes']}
    bodies={**generic['records'],**specific['records']}
    formats={s:core.selected(s) for s in bodies}
    foreign=records.for_profile(recipes.DIVERSE)
    for name in ('RealModel','GenerationSpec','RealizationIntent','InputEmission',
            'InputSupplyAccount','CohortBinding','AnalyticRecord'):
        formats[name]=foreign.selected(name)
    formats['InterpretiveClaim']=stage.selected('InterpretiveClaim')
    timed=json.loads(Path(__file__).with_name('multi_input_timing_v3.catalog.json').read_bytes())
    if (timed['version']!=TIMING_VERSION or timed['profile']!=FREE_THREE_TIMING
            or set(timed['record_overrides'])!=TIMED_RECORDS):
        raise ExecutionError('proof.installed_timing_catalog_mismatch')
    shapes.update(timed['shapes'])
    for name,overrides in timed['record_overrides'].items():
        alias=_ALIASES[name]
        bodies[alias]={**bodies[name],**overrides}
        formats[alias]={**core.selected(name),'version':TIMING_VERSION}
    paid=json.loads(Path(__file__).with_name('multi_input_paid_provider_v4.catalog.json').read_bytes())
    if (paid['version']!=PAID_VERSION or paid['profile']!=PAID_PROVIDER
            or set(paid['record_overrides'])!=TIMED_RECORDS):
        raise ExecutionError('proof.installed_paid_catalog_mismatch')
    shapes.update(paid['shapes'])
    for name,overrides in paid['record_overrides'].items():
        alias=_PAID_ALIASES[name]
        bodies[alias]={**bodies[name],**overrides}
        formats[alias]={**core.selected(name),'version':PAID_VERSION}
    budget=json.loads(Path(__file__).with_name('multi_input_paid_budget_v5.catalog.json').read_bytes())
    if (budget['version']!=PAID_BUDGET_VERSION or budget['profile']!=PAID_BUDGET
            or set(budget['record_overrides'])!=TIMED_RECORDS):
        raise ExecutionError('proof.installed_paid_budget_catalog_mismatch')
    shapes.update(budget['shapes'])
    for name,overrides in budget['record_overrides'].items():
        alias=_BUDGET_ALIASES[name]
        bodies[alias]={**bodies[name],**overrides}
        formats[alias]={**core.selected(name),'version':PAID_BUDGET_VERSION}
    for name,body in bodies.items():
        header={'id':'UUID','contract':'Contract','source':'Source',
            'predecessors':'BoundArtifact<'+name+'>[0..64]','change_basis':'Ref[0..64]'}
        if name.endswith('Assessment'):header['conflicts_with']='BoundArtifact<'+name+'>[0..64]'
        shapes[name]={**header,**body}
    return _VariantCodec(shapes,formats,record_shapes=bodies)


def selected(shape,*,profile=None):
    check_profile(profile)
    if shape not in codec().record_shapes or shape in _SEMANTIC:raise ExecutionError('proof.unknown_record_shape')
    aliases=(_BUDGET_ALIASES if profile==PAID_BUDGET else _PAID_ALIASES if profile==PAID_PROVIDER
        else _ALIASES if profile==FREE_THREE_TIMING else {})
    return deepcopy(codec().formats[aliases.get(shape,shape)])


def profile_for(shape,format_contract):
    if shape in TIMED_RECORDS and format_contract==selected(shape,profile=PAID_BUDGET):
        return deepcopy(PAID_BUDGET)
    if shape in TIMED_RECORDS and format_contract==selected(shape,profile=PAID_PROVIDER):
        return deepcopy(PAID_PROVIDER)
    if shape in TIMED_RECORDS and format_contract==selected(shape,profile=FREE_THREE_TIMING):
        return deepcopy(FREE_THREE_TIMING)
    if format_contract==selected(shape):return None
    raise ExecutionError('proof.semantic_format_mismatch')


def phase_bounds(profile=None):
    check_profile(profile)
    return tuple(str(n) for n in timing.timing_bounds(physical_timing_profile(profile)))


def unique(values, code):
    if len({canonical(x) for x in values})!=len(values):raise ExecutionError(code)


def context_digest(value):
    body={k:v for k,v in value.items() if k!='context_digest'}
    version=profile_version(profile_for('ProofSetSpec',value.get('contract')))
    return digest(canonical({'kind':'crucis.multi_input.proof_set_context','version':version,'spec':body}))


def validate(shape,value):
    v=codec().validate(shape,value)
    shape=_SEMANTIC.get(shape,shape)
    profile=profile_for(shape,v['contract']) if shape in TIMED_RECORDS else None
    timed=profile==FREE_THREE_TIMING
    for key in ('predecessors','change_basis','conflicts_with'):
        if key in v:unique(v[key],'proof.duplicate_history')
    if shape=='TrancheSpec':
        profile=v['study_policy']['profile']
        if profile not in (FIXTURE,DEVELOPMENT):raise ExecutionError('proof.unregistered_study_profile')
        scope='test_fixture' if profile==FIXTURE else 'development_input'
        exposure='controlled_fixture' if profile==FIXTURE else 'exposed_development'
        if (v['scope'],v['study_policy']['exposure'])!=(scope,exposure):raise ExecutionError('proof.fixture_scope_mismatch')
        unique([s['input_key'] for s in v['slots']],'proof.duplicate_occurrence')
        unique([s['case_slot'] for s in v['slots']],'proof.duplicate_slot')
        unique([s['key'] for s in v['strata']],'proof.duplicate_stratum')
    if shape in ('MaterialSpec','ProofSetSpec'):
        policy=v['verification_policy'] if shape=='MaterialSpec' else v['context']['verification_policy']
        if tuple(policy['required_facets'])!=MATERIAL_FACETS:raise ExecutionError('proof.facet_set_mismatch')
    if shape=='VerificationIntent':
        if int(v['work_ns'])>=int(v['total_ns']):raise ExecutionError('proof.phase_deadline_order')
        if v['anchor']['domain']!=v['outer_window']['anchor']['domain'] or v['anchor']['epoch']!=v['outer_window']['anchor']['epoch']:
            raise ExecutionError('proof.clock_epoch_mismatch')
        if v['purpose']['kind']=='window_cold_phase':
            if (v['work_ns'],v['total_ns'])!=phase_bounds(profile):raise ExecutionError('proof.phase_bounds_changed')
            unique([c['check_key'] for c in v['purpose']['checks']],'proof.duplicate_check')
            unique([c['input_key'] for c in v['purpose']['checks']],'proof.duplicate_occurrence')
    if shape=='VerificationObservation':
        unique([c['check_key'] for c in v['checks']],'proof.duplicate_check')
        for c in v['checks']:
            if c['state']=='result_recorded' and (c['result']['state']!='known' or not c['commit_evidence']):
                raise ExecutionError('proof.result_commit_unestablished')
            if c['state']=='not_started' and c['result']['state']=='known':raise ExecutionError('proof.result_without_entry')
    if shape=='PopulationAssessment':
        unique([m['input_key'] for m in v['members']],'proof.duplicate_occurrence')
        unique([m['case_slot'] for m in v['members']],'proof.duplicate_slot')
    if shape=='ProofSetSpec':
        unique([m['input_key'] for m in v['selected']],'proof.duplicate_occurrence')
        unique([d['key'] for d in v['context']['dependencies']],'proof.duplicate_dependency')
        if v['context_digest']!=context_digest(v):raise ExecutionError('proof.context_digest_mismatch')
        expected=1 if v['purpose']=='paid_development_sizing' else 3
        if v['purpose']!='controlled_fixture' and len(v['selected'])!=expected:raise ExecutionError('proof.selected_count')
    if shape=='WindowManifest':
        if profile in (PAID_PROVIDER,PAID_BUDGET):
            provider=v['limits']['provider']
            if int(provider['physical_attempt_reservation_microUSD'])>625000:
                raise ExecutionError('proof.provider_reservation_bound')
            if profile==PAID_BUDGET and int(provider['output_tokens'])>1000000:
                raise ExecutionError('proof.provider_output_budget_bound')
        if timed and (v['limits']['purpose']!='free_native_qualification' or v['limits']['provider']!='zero_provider'):
            raise ExecutionError('proof.timing_profile_purpose')
        keys=[s['slot_key'] for s in v['workflow_slots']];unique(keys,'proof.duplicate_workflow')
        unique([(d['input_key'],d['product'],d['condition']) for d in v['documents']],'proof.duplicate_document')
        if v['dispatch_order']['state']=='known':
            order=v['dispatch_order']['value']['slots']
            if len(set(order))!=8 or set(order)!=set(keys):raise ExecutionError('proof.dispatch_order_mismatch')
        unique([c['key'] for c in v['limits']['counters']],'proof.duplicate_counter')
    if shape=='ReadinessAssessment':unique([r['input_key'] for r in v['cold_results']],'proof.duplicate_result')
    return v


def loads(shape,raw): return validate(shape,codec().loads(shape,raw))
def dumps(shape,value): return codec().dumps(shape,validate(shape,value))
def resolver(read): return _VariantResolver(read,codec())
