"""Material-only verification; no future cohort dependency or live permission."""
from copy import deepcopy
from dataclasses import dataclass
import weakref
from pathlib import Path

from crucis_causal.execution import proof_records as core
from crucis_causal.execution.model import ExecutionError,canonical,digest
from . import multi_input_records as wire,packages,records,recipes

SCALAR=records.for_profile(recipes.DIVERSE)
_ISSUED=weakref.WeakSet()
_KEY=object()
PROCEDURE={'name':'crucis.continuous.material_verification','version':wire.VERSION}
QUALIFICATION={'name':'crucis.continuous.material_verification_qualification','version':wire.VERSION}


class MaterialWitness:
    """Installed verifier's actual result; serialized records cannot mint one."""
    __slots__=('spec_bytes','facets_bytes','data_sha256','scope','operations','__weakref__')
    def __init__(self,key,spec,facets,data_sha256,scope,operations):
        if key is not _KEY:raise ExecutionError('proof.installed_verifier_required')
        for name,value in (('spec_bytes',canonical(spec)),('facets_bytes',canonical(facets)),
                ('data_sha256',data_sha256),('scope',scope),('operations',operations)):
            object.__setattr__(self,name,value)
        _ISSUED.add(self)
    def __setattr__(self,*args):raise AttributeError('immutable material observation')
    @property
    def facets(self):
        import json
        return json.loads(self.facets_bytes)
    @property
    def verified(self):return self in _ISSUED and core.all_verified(self.facets)


def is_witness(value):return isinstance(value,MaterialWitness) and value in _ISSUED


def validate_material_spec(spec,read):
    """Pure exact-identity/source checks. This does not evaluate numerical cells."""
    spec=wire.validate('MaterialSpec',spec);resolve=wire.resolver(read)
    tranche=wire.validate('TrancheSpec',resolve.artifact(spec['tranche'],'TrancheSpec'))
    slots=[s for s in tranche['slots'] if s['input_key']==spec['input_key']]
    if len(slots)!=1 or spec['scope']!=tranche['scope']:raise ExecutionError('proof.material_slot_or_scope')
    slot=slots[0]
    intent=SCALAR.loads('RealizationIntent',resolve.artifact(spec['intent'],'RealizationIntent'))
    emission=SCALAR.loads('InputEmission',resolve.artifact(spec['emission'],'InputEmission'))
    if (intent['case_slot']!=slot['case_slot'] or intent['intended_frame']!=tranche['frame']
            or intent['generation_spec']!=slot['generation_spec']['artifact']
            or emission['intent']!=spec['intent']['artifact']
            or emission['case_revision']!=spec['case_revision'] or emission['audience']!=spec['audience']
            or emission['data']['artifact']!=spec['data']['artifact']):
        raise ExecutionError('proof.material_occurrence_mismatch')
    g=SCALAR.loads('GenerationSpec',resolve.artifact(slot['generation_spec'],'GenerationSpec'))
    strata=[s for s in tranche['strata'] if s['key']==slot['stratum_key']]
    if len(strata)!=1 or g['source_model']!=strata[0]['source_model']['artifact']:
        raise ExecutionError('proof.material_source_mismatch')
    raw=resolve.blob(spec['data'])
    if digest(raw)['value']!=emission['data']['sha256'] or len(raw)!=int(emission['data']['bytes']):
        raise ExecutionError('proof.material_data_mismatch')
    validation=SCALAR.artifact(emission['validation'],'ValidationReceipt',read)
    if (spec['checker']['component']!=validation['checker']
            or spec['checker']['implementation']['artifact']!=validation['checker_implementation']
            or spec['checker']['qualification']!=validation['checker_qualification']):
        raise ExecutionError('proof.material_checker_binding')
    return spec


class InstalledMaterialVerifier:
    """Pinned-read/actual-publication adapter, installed by trusted host code."""
    def __init__(self,read_factory,commit,accepted_checker):
        self.read_factory=read_factory;self.commit=commit;self.accepted_checker=accepted_checker

    def verify(self,spec):
        read=self.read_factory();spec=validate_material_spec(spec,read)
        if spec['checker']['implementation']['artifact']!=self.accepted_checker.reference:
            raise ExecutionError('proof.accepted_checker_mismatch')
        wire.resolver(read).blob(spec['checker']['implementation'])
        policy=spec['verification_policy']
        if policy['procedure']!=PROCEDURE or wire.resolver(read).blob(policy['implementation'])!=Path(__file__).read_bytes():
            raise ExecutionError('proof.installed_material_policy_mismatch')
        for q in policy['qualification']:
            packages.positive(q,QUALIFICATION,[policy['implementation']['artifact']],read)
        basis=[spec['emission']['artifact'],spec['intent']['artifact']]
        facets={name:core.facet('unresolved','not_observed',basis) for name in wire.MATERIAL_FACETS}
        observed=packages.VerificationDiagnostics();operations=0;data_sha=None
        try:
            result=packages.verify_emission_detailed(spec['emission']['artifact'],read,commit=self.commit,
                accepted_checker=self.accepted_checker,scope=spec['scope'],record_codec=SCALAR,diagnostics=observed)
            data_sha=result.data_sha256
            facets={name:core.facet('verified','actual_material_and_context_checked',basis) for name in facets}
        except ExecutionError as exc:
            # A failed join is a failed context, not invented false arithmetic.
            facets['dependency_closure']=core.facet('unresolved', 'verification_context_unestablished',basis)
            if 'mismatch' in exc.code or 'fixture_seed' in exc.code:
                facets['binding' if 'fixture_seed' not in exc.code else 'scope_eligibility']=core.facet('rejected','context_rejected',basis)
        if observed.material is not None:
            operations=observed.material.operations
            for name,state in observed.material.facets:
                facets[name]=core.facet(state,'actual_independent_check',basis)
        return MaterialWitness(_KEY,spec,facets,data_sha,spec['scope'],operations)


def assessment(witness,header,*,spec_pin,intent_pin,check_key,procedure,frontier,audience):
    if not is_witness(witness):raise ExecutionError('proof.actual_material_result_required')
    import json
    spec=json.loads(witness.spec_bytes)
    if spec_pin['content_digest']!=digest(witness.spec_bytes):raise ExecutionError('proof.material_spec_digest_mismatch')
    if header['source']['implementation']!=spec['verification_policy']['implementation']['artifact']:
        raise ExecutionError('proof.material_assessment_source_mismatch')
    if procedure!=spec['verification_policy']['implementation']:raise ExecutionError('proof.material_procedure_mismatch')
    value={**deepcopy(header),'material_spec':spec_pin,'verification_intent':intent_pin,
        'check_key':check_key,'facets':witness.facets,'procedure':procedure,'frontier':frontier,'audience':audience}
    return wire.validate('MaterialAssessment',value)
