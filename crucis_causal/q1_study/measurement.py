"""Study bindings onto existing S4 procedures; no new scientific scoring rule."""
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement import judgment,direct_claims,paired
from crucis_causal.measurement.declared_assessment import Adjudicator,ProcedureContext
from crucis_causal.measurement.declared_scope_capture import capture as capture_scope
from . import records


def q01(universe,native,reference):return judgment.judgment(universe,native,reference)


def delivered(policy,candidates,closure,*,total_utility_established):
    return paired.delivery_utility(policy,candidates,closure,total_utility_established=total_utility_established)


def contrast(rows_a,rows_b,primary_keys,outcome):
    return direct_claims.paired_contrast(rows_a,rows_b,primary_keys,outcome)


def assess_direct(interpretation,truth,warrant,basis,rule,context):
    if not isinstance(context,ProcedureContext):raise ExecutionError('study.actual_s4_context_required')
    return Adjudicator().assess(interpretation,truth,warrant,basis,rule,context)


def binding(pin,resolve):
    value=records.validate('MeasurementBinding',resolve.artifact(pin,'MeasurementBinding'))
    reference=records.validate('ReferenceBasis',resolve.artifact(value['reference'],'ReferenceBasis'))
    if value['question']!=reference['question']:raise ExecutionError('study.measurement_question_mismatch')
    for k,t in [('output','s1.output'),('question','s2.requirement'),('execution','s3.attempt')]:resolve.record(value[k],t)
    resolve.record(reference['cutoff'],'s3.frontier');resolve.blob(value['scope'])
    # Actual S3 assessments are resolved, not converted into affirmative checks.
    for check in value['closure']:resolve.record(check,'s3.assessment')
    return value,reference
