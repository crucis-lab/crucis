"""Scoped readiness on actual adopted evidence, not an overall correctness rate."""
from dataclasses import dataclass
from crucis_causal.execution.model import ExecutionError,canonical,qualified
from crucis_causal.continuous.packages import positive
from . import records
from .coordinator import assessment_scope

GATES=('source','assignment_policy','reference','reader','native_route','main_binding',
       'journey','healthy_control','adverse_control','audience','financial','clock_capacity','provider_credit')


@dataclass(frozen=True)
class Gate:
    name: str
    subjects: tuple
    assessments: tuple
    assessor: dict
    cutoff: dict
    def __post_init__(self):
        if self.name not in GATES or not self.subjects or len(set(map(canonical,self.subjects)))!=len(self.subjects):
            raise ExecutionError('study.readiness_scope')


def qualify(gate,read):
    if not isinstance(gate,Gate):raise ExecutionError('study.readiness_gate_required')
    r=records.resolver(read);r.record(gate.cutoff,'s3.frontier')
    question={'name':'crucis.q1_study.gate.'+gate.name,'version':records.VERSION}
    if not gate.assessments:return {'gate':gate.name,'state':'held','reason':'missing_assessment'}
    for check in gate.assessments:
        try:
            result=positive(check,question,gate.subjects,read,frontier=gate.cutoff)
            assessment_scope(result,question,gate.subjects,gate.assessor,check['package_id'])
        except ExecutionError as e:return {'gate':gate.name,'state':'held','reason':e.code}
    return {'gate':gate.name,'state':'qualified','basis':gate.assessments}


def freeze(gates,read,*,scope):
    if not scope or len(gates)!=len(GATES) or {g.name for g in gates}!=set(GATES):
        raise ExecutionError('study.readiness_gate_coverage')
    rows=tuple(qualify(g,read) for g in gates)
    return {'scope':scope,'state':'ready_for_review' if all(r['state']=='qualified' for r in rows) else 'held',
            'gates':rows,'dispatch_authority':'not_conferred','main_launch_authorized':False,
            'claim':'scoped evidence acceptance, not universal correctness or native success'}
