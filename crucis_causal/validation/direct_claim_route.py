"""Scoped installed direct-claim candidate route using actual S4/S5 APIs.

Input interpretation/reference qualification is supplied by existing S4 context.
Pure calculation is distinct from durable recording, recovery and presentation.
"""
from dataclasses import dataclass
from fractions import Fraction
from crucis_causal.execution.model import canonical,digest,ExecutionError
from crucis_causal.measurement.declared_assessment import Adjudicator,RULE
from crucis_causal.finding.rules import NumberEvidence,comparison


@dataclass(frozen=True)
class DirectWork:
    occurrence:str
    binding_digest:dict
    result:object
    decisions:tuple


def evaluate(*,occurrence,interpretation,truth,warrant,basis,context):
    if not occurrence or context.occurrence!=occurrence:raise ExecutionError('proof.claim_occurrence_mismatch')
    binding=(interpretation,truth,warrant,basis,context.comparison,context.frontier,context.audience)
    result=Adjudicator().assess(interpretation,truth,warrant,basis,RULE,context)
    decisions=[]
    if not result.holds:
        for row in result.rows:
            from crucis_causal.execution.stage_records import exact
            values=[]
            for key in ('resolution','unwarranted_positive','unwarranted_negative'):
                value=row[key]
                if value['state']!='known':values.append((key,'unresolved'));continue
                number=value['value'];evidence=NumberEvidence('outer_bound',exact(number['lower']),exact(number['upper']))
                # This is a scoped exact control predicate (>0), not a new
                # confirmatory benefit/harm margin or main-study rule.
                values.append((key,comparison('gt',Fraction(0),evidence)))
            decisions.append((row['key'],tuple(values)))
    return DirectWork(occurrence,digest(canonical(binding)),result,tuple(decisions))


def result_bytes(work):
    if not isinstance(work,DirectWork):raise TypeError('actual_direct_work_required')
    return canonical({'contract':{'name':'crucis.direct_claim_path.work','version':'1'},
        'occurrence':work.occurrence,'binding_digest':work.binding_digest,'rows':list(work.result.rows),
        'holds':list(work.result.holds),'applicability_checks':list(work.result.applicability_checks),
        'provenance':work.result.provenance,'exact_input_tuple':list(work.result.exact_input_tuple)})


def finding_evaluator(descriptor,*,work,material_identity,component='unwarranted_positive',key='forward'):
    """Installed S5 exact reader for the *captured actual* S4 sidecar result.

    The rule qualifier separately checks that the selected typed payload's
    captured bytes equal result_bytes(work). This adapter does not turn that
    evidence into an invented generic s4.result or a reported calculation.
    """
    from pathlib import Path
    from crucis_causal.finding.work import Evaluator
    from crucis_causal.finding.rules import evaluate as exact_decision
    from crucis_causal.execution.stage_records import exact
    rows=[r for r in work.result.rows if r['key']==key]
    def reader(material,spec):
        if (material.package_id,material.record_id)!=tuple(material_identity) or len(rows)!=1 or work.result.holds:
            raise ValueError('direct_result_binding')
        value=rows[0][component]
        if value['state']!='known':raise ValueError('direct_result_unavailable')
        return NumberEvidence('outer_bound',exact(value['value']['lower']),exact(value['value']['upper']))
    return Evaluator(descriptor,Path(__file__).read_bytes(),lambda prepared:exact_decision(prepared,reader))


def prepare_measurement_record(work,head,transaction):
    """Record actual S4 sidecar work on the unchanged generic S3 journal."""
    from .journalio import identity_for,prepare_event
    value=result_bytes(work)
    import json
    return prepare_event(head,transaction,identity_for(head.account,transaction,'direct-measurement'),
        'crucis.direct_claim.measurement',json.loads(value))
