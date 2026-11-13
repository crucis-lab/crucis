"""Opt-in mathematical finite-source reference profile (DLV-09/10).

Source/adoption bindings are explicit. Positive direct and reverse exclusions
use nonzero intervention premises under the declared complete, acyclic modular
class. Indeterminacy requires two actually checked compatible models; failure to
find witnesses is unresolved. Native output never supplies truth or warrant.
"""
from dataclasses import dataclass

from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import ExecutionError, canonical, digest, qualified
from .calculation import ArithmeticBudget
from .codec import Limits,check_outcome
from .declared_assessment import ReferenceMatch
from .finite_scm import FiniteSCM, FORMAT as MODEL_FORMAT, probability

V = records.SCOPE_VERSION
POLICY = {'name': 'crucis.direct_claim_assessment.controlled_finite_reference', 'version': V}
CLASS = {'name': 'crucis.direct_claim_assessment.controlled_finite_class', 'version': V}
PROOF = {'name': 'crucis.direct_claim_assessment.controlled_finite_proof', 'version': V}
TRUTH_SOURCE = {'name': 'crucis.direct_claim_assessment.controlled_finite_truth', 'version': V}
ASSUMPTIONS = ['acyclic', 'complete_observed', 'independent_exogenous', 'modular', 'no_faithfulness_assumed']


def _record_contrast(model, record, budget, limits):
    intervention = record['intervention']
    if intervention['kind'] == 'remaining_mechanisms_natural': clamps = None
    elif intervention['kind'] == 'all_other_endogenous_clamped':
        pairs = intervention['clamps']
        clamps = {p['variable']: p['value'] for p in pairs}
        if len(clamps) != len(pairs): raise ExecutionError('crucis.controlled_duplicate_clamp')
    else: raise ExecutionError('crucis.controlled_intervention_unqualified')
    observed, contrast = model.contrast(record['cause'], record['outcome'], record['cause_values'], record['outcome_event'],
        clamps=clamps, budget=budget)
    supplied = tuple(probability(p,limits) for p in record['event_probabilities'])
    check_outcome({'tag':'defined','value':record['contrast']},limits)
    from .procedure_inputs import exact
    if observed != supplied or contrast != exact(record['contrast']): return False
    return True


@dataclass(frozen=True, slots=True)
class MathematicalReference:
    truth: tuple
    warrant: tuple
    reasons: tuple
    compatible_witnesses: tuple
    operations: int


def evaluate_models(source, witnesses, premises, questions, *, limits=Limits()):
    """All arguments are independently supplied mathematical inputs, not scores.

    `questions` is (key,cause,outcome); `premises` contains validated analytic
    record bodies. Qualified record identity/authority/domain joins are a
    separate boundary below. The source and every witness keep their own IDs.
    """
    return _evaluate_models(source, witnesses, premises, questions, limits, ArithmeticBudget(limits))


def _evaluate_models(source, witnesses, premises, questions, limits, budget):
    if not isinstance(source, FiniteSCM) or not isinstance(witnesses, (tuple, list)) or not 0 <= len(witnesses) <= 8 or not isinstance(premises, (tuple, list)) or len(premises) > 4 or not 1 <= len(questions) <= 64:
        raise ExecutionError('crucis.controlled_reference_bound')
    if any(not isinstance(q, (tuple, list)) or len(q) != 3 or any(type(v) is not str for v in q) for q in questions):
        raise ExecutionError('crucis.controlled_question_scope')
    if len({q[0] for q in questions}) != len(questions) or any(not k or a == b or a not in source.names or b not in source.names for k, a, b in questions):
        raise ExecutionError('crucis.controlled_question_scope')
    for premise in premises:
        records.validate('AnalyticRecord', premise)
        if not _record_contrast(source, premise, budget, limits): raise ExecutionError('crucis.controlled_record_not_true_in_source')
    source_joint = source.joint(budget=budget)
    compatible = [source]
    selected = []
    for i, witness in enumerate(witnesses):
        if not isinstance(witness, FiniteSCM) or witness.variables != source.variables or witness.joint(budget=budget) != source_joint:
            raise ExecutionError('crucis.controlled_witness_law_mismatch')
        if all(_record_contrast(witness, r, budget, limits) for r in premises): compatible.append(witness); selected.append(i)
    edges = [set(m.active_edges()) for m in compatible]; truth, warrant, reasons = [], [], []
    from .procedure_inputs import exact
    for key, cause, outcome in questions:
        truth.append((key, 'yes' if (cause, outcome) in edges[0] else 'no'))
        direct = any(r['cause'] == cause and r['outcome'] == outcome and r['intervention']['kind'] == 'all_other_endogenous_clamped' and exact(r['contrast']) != 0 for r in premises)
        reverse = any(r['cause'] == outcome and r['outcome'] == cause and exact(r['contrast']) != 0 for r in premises)
        answers = {(cause, outcome) in e for e in edges}
        if direct and reverse: raise ExecutionError('crucis.controlled_premise_cycle')
        if direct: value, reason = 'yes', 'nonzero_fully_controlled_response'
        elif reverse: value, reason = 'no', 'acyclic_reverse_of_nonzero_response'
        elif answers == {False, True}: value, reason = 'indeterminate', 'verified_compatible_models_disagree'
        else: value, reason = 'unresolved', 'no_exhaustive_identification_proof'
        if value in ('yes', 'no') and ((cause, outcome) in edges[0]) != (value == 'yes'):
            raise ExecutionError('crucis.controlled_source_contradicts_theorem')
        warrant.append((key, value)); reasons.append((key, reason))
    return MathematicalReference(tuple(truth), tuple(warrant), tuple(reasons), tuple(selected), budget.operations)


def _record(ref, read):
    resolver = records.resolver_for(read); value, pid = resolver.record(ref, ref['package_id']); resolver.closure(pid)
    return value, pid


def _document(ref, format, read):
    record, _ = _record(ref, read)
    if record['record_type'] != 's1.artifact_snapshot' or record['payload']['format'].get('state') != 'known' or record['payload']['format'].get('value') != format:
        raise ExecutionError('crucis.controlled_artifact_format')
    return records.codec.loads(records.artifact(ref, read), read.limits)


class ControlledFiniteChecker:
    """Explicit registered checker for a caller-adopted class artifact.

    A class artifact's exact source/case/requirement/level joins are checked; its
    mathematical adoption remains an investigator premise, not physical truth
    or an external authentication/S7 certificate.
    """
    def __init__(self, class_definition): self.class_definition = class_definition

    def check(self, truth, warrant, basis, scope, context):
        class_value = _document(self.class_definition, CLASS, context.read)
        fields = {'contract', 'domain', 'source_model', 'case_scope', 'class_requirement', 'variable_levels', 'assumptions', 'truth_semantics', 'warrant_semantics'}
        if not isinstance(class_value, dict) or set(class_value) != fields or class_value['contract'] != CLASS or class_value['assumptions'] != ASSUMPTIONS or class_value['truth_semantics'] != 'inverse_cdf_active_parents' or class_value['warrant_semantics'] != 'all_compatible_acyclic_modular_models' or class_value['domain'] != scope.domain:
            raise ExecutionError('crucis.controlled_class_unqualified')
        definition, dpid = _record(truth, context.read); d = definition['payload']
        if definition['record_type'] != 's2.reference_definition' or d['reference_kind'] != TRUTH_SOURCE or d['assertions']['state'] != 'known' or qualified(d['assertions']['value'], dpid) != class_value['source_model'] or d['domain']['state'] != 'known' or qualified(d['domain']['value'], dpid) != scope.domain:
            raise ExecutionError('crucis.controlled_truth_binding')
        coverage, cpid = _record(qualified(d['coverage'], dpid), context.read)
        if coverage['record_type'] != 's2.coverage_spec' or coverage['payload']['domain']['state'] != 'known' or qualified(coverage['payload']['domain']['value'], cpid) != scope.domain or coverage['payload']['extent'] != 'complete_for_scope':
            raise ExecutionError('crucis.controlled_truth_coverage')
        for ref in (class_value['case_scope'], class_value['class_requirement']):
            record, _ = _record(ref, context.read)
            if record['record_type'] != 's2.requirement': raise ExecutionError('crucis.controlled_class_requirement')
        source = FiniteSCM.decode(_document(class_value['source_model'], MODEL_FORMAT, context.read), limits=context.scopes.limits)
        domain, domain_pid = _record(scope.domain, context.read)
        if domain['record_type'] != 's1.domain' or domain['payload']['domain_kind'] != 'finite' or domain['payload']['extent'] != 's1.full_for_interface':
            raise ExecutionError('crucis.controlled_model_domain')
        members = {m['key']: m for m in domain['payload']['members']}
        if set(members) != set(source.names): raise ExecutionError('crucis.controlled_model_domain')
        resolver = records.resolver_for(context.read); levels = class_value['variable_levels']
        if not isinstance(levels, list) or len(levels) != len(members) or any(not isinstance(r, dict) or set(r) != {'key', 'domain'} for r in levels) or len({r['key'] for r in levels}) != len(levels):
            raise ExecutionError('crucis.controlled_level_coverage')
        for row in levels:
            if row['key'] not in members: raise ExecutionError('crucis.controlled_level_coverage')
            values, vpid = _record(row['domain'], context.read); p = values['payload']
            variable, variable_pid = resolver.record(members[row['key']]['variable'], domain_pid)
            space = variable['payload']['value_space']
            if values['record_type'] != 's1.domain' or p['domain_kind'] != 'finite' or p['extent'] != 's1.full_for_interface' or tuple(v['key'] for v in p['members']) != source.domains[row['key']] or space['state'] != 'known' or [qualified(r, variable_pid) for r in space['value']['levels']] != [qualified(v['variable'], vpid) for v in p['members']]:
                raise ExecutionError('crucis.controlled_level_identity')
        evidence = records.typed(basis, 'EvidenceBasis', context.read); premises = []
        for ref in evidence['admitted_premises']:
            record = records.loads('AnalyticRecord', records.artifact(ref, context.read))
            if record['domain'] != scope.domain or record['case_scope'] != class_value['case_scope'] or record['causal_class'] != class_value['class_requirement']:
                raise ExecutionError('crucis.controlled_premise_binding')
            for r in (record['case_scope'], record['causal_class'], *record['qualification']): _record(r, context.read)
            premises.append(record)
        w = records.typed(warrant, 'Warrant', context.read) if warrant is not None else None
        deciding = [self.class_definition, class_value['source_model'], class_value['case_scope'], class_value['class_requirement'], *evidence['admitted_premises']]
        declared = {} if w is None else {r['key']: r for r in w['rows']}
        keys = {q.key for q in scope.questions}
        if not set(declared) <= keys or (w is not None and w['coverage'] == 'complete_for_scope' and set(declared) != keys):
            raise ExecutionError('crucis.controlled_warrant_coverage')
        # Proofs are per question. A witness attached to another row cannot
        # silently discharge this row's obligation.
        per_question, model_cache = {}, {}
        if w is not None:
            if w['model_class'] != self.class_definition: raise ExecutionError('crucis.controlled_warrant_class')
            for row in w['rows']:
                witnesses, seen = [], set()
                for proof_ref in row['proof_or_witnesses']:
                    proof = _document(proof_ref, PROOF, context.read)
                    if not isinstance(proof, dict) or set(proof) != {'contract', 'class_definition', 'question_key', 'models', 'premises'} or proof['contract'] != PROOF or proof['class_definition'] != self.class_definition or proof['question_key'] != row['key'] or proof['premises'] != evidence['admitted_premises'] or not isinstance(proof['models'], list) or len(proof['models']) > 8:
                        raise ExecutionError('crucis.controlled_proof_binding')
                    deciding.append(proof_ref)
                    for model_ref in proof['models']:
                        if canonical(model_ref) in seen: raise ExecutionError('crucis.controlled_duplicate_witness')
                        seen.add(canonical(model_ref))
                        model_key = canonical(model_ref)
                        if model_key not in model_cache:
                            if len(model_cache) == 8: raise ExecutionError('crucis.controlled_reference_bound')
                            model_cache[model_key] = FiniteSCM.decode(_document(model_ref, MODEL_FORMAT, context.read), limits=context.scopes.limits)
                        witnesses.append(model_cache[model_key]); deciding.append(model_ref)
                if len(witnesses) > 8: raise ExecutionError('crucis.controlled_reference_bound')
                per_question[row['key']] = witnesses
        truth_rows, warrants = [], []
        budget = ArithmeticBudget(context.scopes.limits)
        for q in scope.questions:
            result = _evaluate_models(source, per_question.get(q.key, []), premises, [(q.key, q.cause, q.outcome)], context.scopes.limits, budget)
            truth_rows.extend(result.truth)
            row = declared.get(q.key)
            selected = 'unresolved' if row is None else row['disposition']
            if selected != 'unresolved' and (not row['proof_or_witnesses'] or result.warrant != ((q.key, selected),)):
                raise ExecutionError('crucis.controlled_warrant_claim_not_verified')
            warrants.append((q.key, selected))
        return ReferenceMatch((truth, warrant, basis, digest(canonical(scope.anchor))), tuple(truth_rows), tuple(warrants), True,
            tuple(dict((canonical(r), r) for r in deciding).values()))
