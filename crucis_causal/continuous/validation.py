"""RC2 five independent facets, over caller-supplied immutable evidence bytes."""
from dataclasses import dataclass
from hashlib import sha256

from crucis_causal.execution.model import ExecutionError,canonical
from . import records,checker,bit_source
from .recipes import recipe, LEGACY

FACETS=('binding','tape_derivation','cell_agreement','serialization','profile_conformance')


@dataclass(frozen=True)
class MaterialAssessment:
    facets: tuple
    reasons: tuple
    operations: int

    @property
    def all_verified(self):return all(v=='verified' for _,v in self.facets)


def assess(certificate,table,spec,intent,seed_binding,model,observation,*,
        references,data,tape,cell_bytes,seed,pcg_pin,implementation_bytes,environment_bytes,record_codec=records):
    """No producer flags are trusted; absence of seed affects replay only.

    `references` binds the exact seven records, not paths to reopen. Capture,
    source qualification, audience closure and publication are later gates.
    """
    records=record_codec
    for name,value in (('ProducerCertificate',certificate),('CellTable',table),
            ('GenerationSpec',spec),('RealizationIntent',intent),('SeedBinding',seed_binding),
            ('RealModel',model),('ObservationPolicy',observation)):
        records.validate(name,value)
    from .records import coherent
    wire_profile=coherent(certificate,table,spec,intent,seed_binding,model,observation,record_codec=records)
    expected={'certificate','cell_table','generation_spec','intent','seed_binding','source_model','observation_policy'}
    if set(references)!=expected:raise ExecutionError('crucis.real_material_reference_roles')
    bound=(certificate['intent']==references['intent']==table['intent']
        and certificate['generation_spec']==references['generation_spec']==intent['generation_spec']
        and intent['seed_binding']==references['seed_binding']
        and spec['source_model']==references['source_model']
        and spec['observation_policy']==references['observation_policy']==model['observation_policy']
        and certificate['producer_run']==table['producer_run']
        and certificate['cell_table']['artifact']==references['cell_table']
        and checker.blob_matches(data,certificate['data'])
        and checker.blob_matches(tape,certificate['tape'])
        and checker.blob_matches(cell_bytes,certificate['cell_table'])
        and cell_bytes==canonical(table))
    try:
        recipe(model['family'],profile=wire_profile);source_supported=True
    except ExecutionError:source_supported=False
    profile=(source_supported
        and spec['observation_policy']==model['observation_policy']
        and observation['domain']==model['domain']
        and observation['case_scope']==spec['case_scope']
        and [r['role'] for r in model['roles']]==list(records.ROLES)
        and seed_binding['material']['bytes']=='32')
    reasons=[];derivation='unresolved'
    if seed is not None:
        if not checker.blob_matches(seed,seed_binding['material']):derivation='rejected';reasons.append('seed_binding_mismatch')
        elif not isinstance(pcg_pin,bit_source.Pcg64Pin):reasons.append('bit_source_pin_unavailable')
        elif implementation_bytes is None or environment_bytes is None:reasons.append('bit_source_evidence_unavailable')
        elif (sha256(implementation_bytes).hexdigest()!=pcg_pin.implementation_sha256
                or sha256(environment_bytes).hexdigest()!=pcg_pin.environment_sha256):
            derivation='rejected';reasons.append('bit_source_evidence_mismatch')
        else:
            try:derivation=checker.replay(tape,seed,pcg_pin)
            except ExecutionError as exc:
                derivation='unresolved' if exc.code in ('crucis.real_bit_source_pin_mismatch',
                    'crucis.real_bit_source_binary_closure_unavailable') else 'rejected'
                reasons.append('bit_source_runtime_unavailable' if derivation=='unresolved' else 'bit_source_invalid_material')
            except (ImportError,OSError):
                derivation='unresolved';reasons.append('bit_source_runtime_unavailable')
    else:reasons.append('seed_unavailable_for_audience')
    numeric=(checker.check(tape,table['rows'],data,family=model['family'],profile=wire_profile) if source_supported
        else checker.NumericCheck('unresolved','unresolved','source_recipe_unavailable',0))
    reasons.append(numeric.reason)
    return MaterialAssessment(tuple(zip(FACETS,('verified' if bound else 'rejected',derivation,
        numeric.cell_agreement,numeric.serialization,'verified' if profile else 'rejected'))),tuple(reasons),numeric.operations)
