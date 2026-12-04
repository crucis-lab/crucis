"""Explicit finite source-case/task constructor using unchanged S2 formats.

DLV-08/09/10. Supplied artifacts and case identity are investigator declarations.
This writes no pass, truth, independence, authenticity or native-readiness claim.
Actual qualification, trial admission and handoff remain separate operations.
"""
from dataclasses import dataclass

from .errors import ServiceError
from .model import contract, index, known, not_applicable, scope, source, unknown
from .operations import atomic, get, parameter


@dataclass(frozen=True,slots=True)
class CaseSpec:
    case_key: dict
    domain: dict
    evidence: tuple
    source_kind: dict
    operation: dict
    deliverables: tuple
    coverage: dict
    fulfillment_rule: dict
    assumptions: tuple=()
    limitations: tuple=()


@dataclass(frozen=True,slots=True)
class CaseDraft:
    requirement: dict
    source_definition: dict
    case_slot: dict
    case_revision: dict
    response: dict
    task: dict


def prepare(spec,context):
    def build(tx):
        if not isinstance(spec,CaseSpec) or not isinstance(spec.evidence,tuple) or not 1<=len(spec.evidence)<=64 or not isinstance(spec.deliverables,tuple) or not 1<=len(spec.deliverables)<=64:
            raise ServiceError('s2.declared_case_spec_required')
        get(spec.domain,context,'s1.domain'); get(spec.coverage,context,'s2.coverage_spec')
        for ref in spec.evidence: get(ref,context,'s1.artifact_snapshot')
        for ref in spec.assumptions: get(ref,context,'s2.requirement')
        for ref in spec.limitations: get(ref,context,'s2.limitation')
        requirement=tx.add('requirement',{'predicate':contract('s2.supplied_payload'),'subjects':list(spec.evidence),
            'parameters':[],'scope':scope(spec.domain),'source':source(context.author)})
        population=parameter(tx,context,'population',{'frame':known(list(spec.evidence)),
            'unit':known('source_case'),'extent':known('complete_for_scope')})
        definition=tx.add('source_definition',{'source_kind':spec.source_kind,'domain':known(spec.domain),
            'evidence':index(spec.evidence),'access':unknown(),'population':population,'assumptions':list(spec.assumptions),
            'lineage':[],'source':source(context.author)})
        slot=tx.add('case_slot',{'requirement':requirement,'sources':[definition],'domain_requirements':[],
            'resolution_rule':contract('s2.explicit_single_selection'),'parameters':[],'scope':scope(spec.domain),'source':source(context.author)})
        revision=tx.add('case_revision',{'case_key':spec.case_key,'prior':not_applicable(),'origin_time':unknown(),
            'aliases':[],'scope':scope(spec.domain),'domains':index([spec.domain]),'evidence':index(spec.evidence),
            'definitions':[definition],'relations':[],'exposure':index([],extent='not_examined'),
            'limitations':list(spec.limitations),'source':source(context.author)})
        response=tx.add('response_contract',{'deliverables':list(spec.deliverables),'coverage':spec.coverage,
            'fulfillment_rule':spec.fulfillment_rule,'parameters':[],'source':source(context.author)})
        task_definition=tx.add('task_definition',{'operation':spec.operation,'scope':scope(spec.domain),'response':response,
            'completion':spec.fulfillment_rule,'completion_parameters':[],'assumptions':list(spec.assumptions),'source':source(context.author)})
        task=tx.add('task_binding',{'definition':task_definition,'cases':[slot],'domains':[spec.domain],'targets':[],
            'scope':scope(spec.domain),'source':source(context.author)})
        return CaseDraft(requirement,definition,slot,revision,response,task),(),(revision,slot,task)
    return atomic(context,build)
