"""Scope-bound interpretation and signed assessment, independent of native mechanics.

DLV-08/09/10. No default semantic qualifier or scientific oracle is installed.
Qualified policy/implementation bindings and exact supplied evidence are required.
The procedures are pure; output recording/publication has a separate identity and
effect boundary. Existing Q01 and existing S1-S4 formats are unchanged.
"""
import copy
from dataclasses import dataclass, replace
import inspect

from crucis_causal.execution import api, stage_records as records
from crucis_causal._support.native_json import loads as native_json
from crucis_causal.execution.model import ExecutionError, canonical, digest, qualified
from crucis_causal.execution.registry import key, _verify_implementation
from crucis_causal.execution.recovery import copied_pin
from crucis_causal.systems.copilot_interpretation import CONVERTED, RAW_FCI, local_pair
from crucis_causal.systems.copilot_objects import SELECTED_LOCAL, read_matrix, read_local
from .declared_scope import ScopeContext, read_scope
from .direct_claims import RULE, OUTCOMES, NATIVE, TRUTH, WARRANT, signed_outcomes

V = records.SCOPE_VERSION
PROFILES = {name: {'name': 'crucis.direct_claim_assessment.' + suffix, 'version': V} for name, suffix in
    [('I0', 'object_custody'), ('I1', 'reported_adjacency'), ('I2', 'direct_candidate'), ('I3', 'local_selected_answer')]}
MEANING_QUESTION = {'name': 'crucis.direct_claim_assessment.meaning_qualification', 'version': V}
COMMON_READER = {'name': 'crucis.direct_claim_assessment.scoped_reader', 'version': V}
BASIS_POLICY = {'name': 'crucis.direct_claim_assessment.received_evidence', 'version': V}
MODES = {name: {'name': 'crucis.direct_claim_assessment.meaning_' + name, 'version': V} for name in
    ('adjacency', 'direct_positive', 'closed_negative', 'noncommitment', 'local_direct', 'local_c_denial')}


@dataclass(frozen=True, slots=True)
class MeaningProfile:
    profile: dict
    decoder: dict
    implementation: api.PinnedArtifactIdentity
    qualifier: dict
    qualifications: tuple


@dataclass(frozen=True, slots=True)
class ProcedureContext:
    read: api.PinnedReadContext
    scopes: ScopeContext
    comparison: dict
    audience: dict
    source: dict
    frontier: dict
    occurrence: str
    checks: tuple
    implementations: tuple
    meanings: object = None
    references: object = None
    reference_policy: dict | None = None
    product: dict | None = None
    plan: dict | None = None
    record_codec: object = records


@dataclass(frozen=True, slots=True)
class InterpretationResult:
    exact_input_tuple: tuple
    rows: tuple
    applicability_checks: tuple
    holds: tuple
    provenance: dict


@dataclass(frozen=True, slots=True)
class AssessmentResult:
    exact_input_tuple: tuple
    rows: tuple
    applicability_checks: tuple
    holds: tuple
    provenance: dict


@dataclass(frozen=True, slots=True)
class SlotInput:
    comparison: dict
    question_scope: dict
    execution: dict
    product_state: str
    optional_interpretation: dict
    frontier: dict


@dataclass(frozen=True, slots=True)
class SlotAssessmentResult:
    exact_input_tuple: tuple
    rows: tuple
    applicability_checks: tuple
    holds: tuple
    provenance: dict


def _record(ref, read):
    resolver = records.resolver_for(read)
    record, pid = resolver.record(ref, ref['package_id'])
    resolver.closure(pid)
    return record, pid


def _context(context):
    if not isinstance(context, ProcedureContext) or not isinstance(context.scopes, ScopeContext):
        raise ExecutionError('crucis.exact_procedure_context_required')
    # A scope has its own bounded supplied closure and independent read grant.
    # Do not consume S4's snapshot budget with unrelated assessment history. All
    # shared snapshots must nevertheless be the exact same pinned source bytes.
    main = {v.package_id: v for v in context.read.views}
    records.resolver_for(context.scopes.read)
    for view in context.scopes.read.views:
        original = main.get(view.package_id)
        if original is None or original.digest != view.digest or original.source_bytes != view.source_bytes:
            raise ExecutionError('crucis.scope_source_identity_mismatch')
    records.validate('Source', context.source)
    records.validate_value(context.occurrence, 'ID')
    if not 1 <= len(context.checks) <= 4096 or not 1 <= len(context.implementations) <= 3:
        raise ExecutionError('crucis.procedure_checks_and_implementations_required')
    if context.source['implementation'] not in context.implementations:
        raise ExecutionError('crucis.procedure_source_implementation_mismatch')
    for ref in (*context.checks, *context.implementations, *context.source['basis'], context.source['producer'], context.frontier, context.audience):
        _record(ref, context.read)
    for ref in context.implementations: records.artifact(ref, context.read)
    comparison = records.typed(context.comparison, 'Comparison', context.read)
    if context.plan is not None and getattr(context,'record_codec',records).typed(context.plan, 'Plan', context.read)['comparison'] != context.comparison:
        raise ExecutionError('crucis.procedure_plan_comparison_mismatch')
    return comparison


def _same_record(left, lpid, right, rpid, resolver):
    return resolver.record(left, lpid)[0] == resolver.record(right, rpid)[0]


def _alignment(native, read):
    resolver = records.resolver_for(read)
    mapping, pid = _record(native['mapping'], read)
    if mapping['record_type'] != 's1.mapping' or mapping['payload']['mapping_kind'] != 'permutation':
        raise ExecutionError('crucis.native_complete_permutation_required')
    p = mapping['payload']
    if not _same_record(p['from'], pid, native['domain'], native['domain']['package_id'], resolver):
        raise ExecutionError('crucis.native_mapping_source_mismatch')
    start, spid = resolver.record(p['from'], pid); end, epid = resolver.record(p['to'], pid)
    for domain in (start, end):
        d = domain['payload']
        if d['domain_kind'] != 'finite' or d['extent'] != 's1.full_for_interface' or not 1 <= len(d['members']) <= 64:
            raise ExecutionError('crucis.native_domain_unqualified')
        if len({r['key'] for r in d['members']}) != len(d['members']): raise ExecutionError('crucis.native_domain_key_collision')
    sources = {m['key']: m for m in start['payload']['members']}; targets = {m['key']: m for m in end['payload']['members']}
    result = {}
    for entry in p['entries']:
        if len(entry['from']) != 1 or len(entry['to']) != 1: raise ExecutionError('crucis.native_mapping_not_injective')
        a, b = entry['from'][0], entry['to'][0]
        if a['key'] not in sources or b['key'] not in targets or a['key'] in result or b['key'] in result.values():
            raise ExecutionError('crucis.native_mapping_not_injective')
        if not _same_record(a['domain'], pid, p['from'], pid, resolver) or not _same_record(b['domain'], pid, p['to'], pid, resolver):
            raise ExecutionError('crucis.native_mapping_member_domain')
        if not _same_record(sources[a['key']]['variable'], spid, targets[b['key']]['variable'], epid, resolver):
            raise ExecutionError('crucis.native_mapping_variable_identity')
        result[a['key']] = b['key']
    if set(result) != set(sources) or set(result.values()) != set(targets):
        raise ExecutionError('crucis.native_mapping_incomplete')
    return result, qualified(p['to'], pid)


def _scope(anchor, context, comparison, domain):
    return read_scope(anchor, context.scopes, expected_domain=domain, expected_questions=comparison['questions'],
        expected_primary=comparison['primary_questions'], expected_audience=context.audience)


def _attempt_comparison(native, comparison, read):
    """Reuse actual S2 handoff verification; an attempt label alone is insufficient."""
    from crucis_causal.execution.scientific import match_run
    resolver = records.resolver_for(read)
    output, opid = _record(native['output'], read)
    if output['record_type'] != 's1.output' or native['attempt'] not in [qualified(r, opid) for r in output['payload']['subjects']]:
        raise ExecutionError('crucis.native_output_attempt_binding')
    if native['artifact'] not in [qualified(r, opid) for r in output['payload']['source']['evidence']]:
        raise ExecutionError('crucis.native_output_artifact_lineage')
    candidates = []
    for ref in native['source']['basis']:
        if ref['target_type'] != 's2.request_binding_receipt': continue
        receipt, pid = _record(ref, read)
        p = receipt['payload']
        if qualified(p['attempt'], pid) == native['attempt']:
            candidates.append((ref, receipt, pid))
    if len(candidates) != 1: raise ExecutionError('crucis.native_scientific_handoff_missing')
    ref, receipt, pid = candidates[0]; p = receipt['payload']
    match = match_run(qualified(p['run'], pid), qualified(p['request'], pid), native['attempt'], ref, resolver)
    if match.trial != comparison['trial']: raise ExecutionError('crucis.native_comparison_trial_mismatch')


def _native_plan(native, context):
    if context.plan is not None and native['attempt'] != getattr(context,'record_codec',records).typed(context.plan, 'Plan', context.read)['native']['attempt']:
        raise ExecutionError('crucis.native_plan_attempt_mismatch')


class MeaningRegistry:
    """Explicit source-pinned, per-object/per-question meaning qualifications."""
    def __init__(self): self._profiles = {}

    def register(self, profile):
        if not isinstance(profile, MeaningProfile) or profile.profile not in PROFILES.values():
            raise ExecutionError('crucis.meaning_profile_unqualified')
        _verify_implementation(profile.implementation)
        k = key(profile.profile)
        if k in self._profiles: raise ExecutionError('crucis.duplicate_meaning_profile')
        self._profiles[k] = MeaningProfile(copy.deepcopy(profile.profile), copy.deepcopy(profile.decoder), copied_pin(profile.implementation),
            copy.deepcopy(profile.qualifier), tuple(copy.deepcopy(profile.qualifications)))

    def qualify(self, selected, native, scoped, context):
        p = self._profiles.get(key(selected))
        if p is None: raise ExecutionError('crucis.meaning_profile_unavailable')
        _verify_implementation(p.implementation)
        records.artifact(p.implementation.reference, context.read)
        result = {q.key: set() for q in scoped.questions}
        if selected == PROFILES['I0']: return p, result
        resolver = records.resolver_for(context.read)
        output, opid = _record(native['output'], context.read)
        component, cpid = resolver.record(output['payload']['native_producer'], opid)
        implementation = component['payload']['implementation']
        if implementation['state'] != 'known': raise ExecutionError('crucis.native_source_implementation_unestablished')
        selector = implementation['value']['selector']
        if selector['state'] != 'not_applicable' and not (selector['state'] == 'known' and selector['value'] == {'selector_type': 'json_pointer', 'pointer': ''}):
            raise ExecutionError('crucis.native_whole_source_implementation_required')
        native_impl = qualified(implementation['value']['artifact'], cpid)
        records.artifact(native_impl, context.read)
        questions = {canonical(q.proposition): q.key for q in scoped.questions}
        required_basis = {canonical(r) for r in (native['output'], native['artifact'], native_impl, p.implementation.reference)}
        seen = set()
        for ref in p.qualifications:
            assessment, apid = _record(ref, context.read); a = assessment['payload']
            if assessment['record_type'] != 's3.assessment' or qualified(assessment['producer'], apid) != p.qualifier:
                raise ExecutionError('crucis.meaning_qualifier_mismatch')
            producer, ppid = resolver.record(assessment['producer'], apid)
            impl = producer['payload']['implementation']
            if impl['state'] != 'known' or qualified(impl['value']['artifact'], ppid) != p.implementation.reference:
                raise ExecutionError('crucis.meaning_qualifier_implementation')
            mode = next((m for m, procedure in MODES.items() if procedure == a['procedure']), None)
            if mode is None or a['question'] != MEANING_QUESTION or a['result']['state'] != 'known' or a['result']['value'] is not True:
                raise ExecutionError('crucis.meaning_qualification_unestablished')
            if qualified(a['frontier'], apid) != context.frontier or a['scope']['qualifiers'] or a['conflicts_with']:
                raise ExecutionError('crucis.meaning_frontier_or_conflict')
            subjects = {canonical(qualified(r, apid)) for r in a['scope']['subjects']}
            fixed = {canonical(native['output']), canonical(scoped.domain)}
            if not fixed <= subjects or not subjects - fixed or not subjects - fixed <= set(questions):
                raise ExecutionError('crucis.meaning_object_question_scope')
            basis = a['basis']
            if basis['extent'] != 'complete_for_scope' or basis['gaps'] or not required_basis <= {canonical(qualified(r, apid)) for r in basis['members']}:
                raise ExecutionError('crucis.meaning_source_basis_incomplete')
            for subject in subjects - fixed:
                pair = (questions[subject], mode)
                if pair in seen: raise ExecutionError('crucis.duplicate_meaning_qualification')
                seen.add(pair); result[pair[0]].add(mode)
        return p, result


class Interpreter:
    def interpret(self, native_object, question, profile, context):
        inputs = (copy.deepcopy(native_object), copy.deepcopy(question), copy.deepcopy(profile), copy.deepcopy(context.comparison))
        try:
            comparison = _context(context)
            native = records.typed(native_object, 'NativeObject', context.read)
            _attempt_comparison(native, comparison, context.read)
            _native_plan(native, context)
            mapping, domain = _alignment(native, context.read)
            scoped = _scope(question, context, comparison, domain)
            if not isinstance(context.meanings, MeaningRegistry): raise ExecutionError('crucis.meaning_registry_required')
            descriptor, modes = context.meanings.qualify(profile, native, scoped, context)
            basis = [native_object, *native['capture_basis'], *descriptor.qualifications]
            if len(basis) > 64: raise ExecutionError('crucis.interpretation_basis_limit')
            rows, holds = [], []
            meaning = 'explicit_local_answer' if profile == PROFILES['I3'] else 'reported_adjacency' if profile in (PROFILES['I0'], PROFILES['I1']) else 'direct_candidate'
            decoded, local = None, None
            if native['capture'] in ('complete', 'committed_subset'):
                if descriptor.decoder in (CONVERTED, RAW_FCI):
                    decoded, _ = read_matrix(native, context.read, descriptor.decoder)
                    if set(decoded.order) != set(mapping): raise ExecutionError('crucis.native_observed_order_mismatch')
                elif descriptor.decoder == SELECTED_LOCAL:
                    local = read_local(native, context.read)
                    if not {local['left'], local['right']} <= set(mapping): raise ExecutionError('crucis.local_observed_order_mismatch')
                elif profile != PROFILES['I0']: raise ExecutionError('crucis.native_decoder_unqualified')
            for q in scoped.questions:
                disposition, reason = 'unresolved', 'meaning_unqualified'
                m = modes[q.key]
                if native['capture'] not in ('complete', 'committed_subset'):
                    reason = 'capture_unavailable' if native['capture'] == 'unavailable' else 'capture_disputed'
                elif profile == PROFILES['I0']:
                    reason = 'object_custody_only'
                elif profile == PROFILES['I3'] and local is not None and 'local_direct' in m:
                    left, right = mapping[local['left']], mapping[local['right']]
                    pair = local_pair(local['token'], left, right, c_scope_qualified='local_c_denial' in m)
                    if (q.cause, q.outcome) in pair:
                        disposition = pair[(q.cause, q.outcome)]; reason = 'literal_selected_response'
                elif decoded is not None:
                    pair = next((p for p in decoded.pairs if {mapping[p.left], mapping[p.right]} == {q.cause, q.outcome}), None)
                    if pair is None: reason = 'pair_not_captured'
                    elif profile == PROFILES['I1'] and 'adjacency' in m:
                        if pair.reported_adjacency == 'yes': disposition, reason = 'yes', 'reported_adjacency'
                        elif pair.reported_adjacency == 'no' and native['capture'] == 'complete' and 'closed_negative' in m:
                            disposition, reason = 'no', 'closed_reported_absence'
                        elif 'noncommitment' in m: disposition, reason = 'unreported', 'open_omission'
                    elif profile == PROFILES['I2'] and descriptor.decoder == CONVERTED and pair.family != 'mixed_unqualified':
                        arrows = {(mapping[a], mapping[b]) for a, b in pair.directed_entries}
                        if (q.cause, q.outcome) in arrows and 'direct_positive' in m:
                            disposition, reason = 'yes', 'qualified_direct_candidate'
                        elif (pair.family == 'absent' or pair.family == 'directed_entry' and (q.outcome, q.cause) in arrows) and native['capture'] == 'complete' and 'closed_negative' in m:
                            disposition, reason = 'no', 'qualified_direct_negative'
                        elif 'noncommitment' in m: disposition, reason = 'unreported', 'qualified_noncommitment'
                if disposition == 'unresolved': holds.append('crucis.' + reason + ':' + q.key)
                rows.append({'key': q.key, 'question': q.proposition, 'native': disposition, 'meaning': meaning,
                    'basis': copy.deepcopy(basis), 'reason': {'state': 'known', 'value': reason, 'basis': copy.deepcopy(basis)}})
            provenance = {'source': copy.deepcopy(context.source), 'scope_digest': scoped.snapshot_digest,
                'decoder': descriptor.decoder, 'profile': profile, 'implementation': descriptor.implementation.reference,
                'frontier': context.frontier, 'capture': native['capture']}
            return InterpretationResult(inputs, tuple(rows), tuple(context.checks), tuple(holds), provenance)
        except (ExecutionError, ValueError, TypeError, KeyError) as exc:
            code = exc.code if isinstance(exc, ExecutionError) else 'crucis.interpretation_input_unqualified'
            return InterpretationResult(inputs, (), tuple(context.checks), (code,), {'source': copy.deepcopy(context.source)})


@dataclass(frozen=True, slots=True)
class ReferenceMatch:
    exact_input_tuple: tuple
    truth: tuple
    warrant: tuple
    compatible: bool | None
    deciding_basis: tuple
    holds: tuple = ()


class ReferenceRegistry:
    """Explicit pure reference/proof checkers, never inferred from native output."""
    def __init__(self): self._entries = {}

    def register(self, policy, implementation, checker):
        _verify_implementation(implementation)
        if list(inspect.signature(checker.check).parameters) != ['truth', 'warrant', 'basis', 'scope', 'context']:
            raise ExecutionError('crucis.reference_checker_signature')
        if key(policy) in self._entries: raise ExecutionError('crucis.duplicate_reference_policy')
        self._entries[key(policy)] = (copy.deepcopy(policy), copied_pin(implementation), checker)

    def check(self, truth, warrant, basis, scoped, context):
        entry = self._entries.get(key(context.reference_policy))
        if entry is None: raise ExecutionError('crucis.reference_policy_unavailable')
        policy, implementation, checker = entry
        _verify_implementation(implementation); records.artifact(implementation.reference, context.read)
        if warrant is not None:
            w = records.typed(warrant, 'Warrant', context.read)
            if w['reference_policy'] != policy or w['checker'] != implementation.reference or w['basis'] != basis:
                raise ExecutionError('crucis.warrant_checker_or_basis_mismatch')
            if w['question_scope'] != scoped.anchor: raise ExecutionError('crucis.warrant_question_scope_mismatch')
            if any(r['disposition'] in ('yes', 'no', 'indeterminate') and not r['proof_or_witnesses'] for r in w['rows']):
                raise ExecutionError('crucis.warrant_proof_missing')
        record, _ = _record(truth, context.read)
        if record['record_type'] != 's2.reference_definition': raise ExecutionError('crucis.truth_definition_required')
        expected = (copy.deepcopy(truth), copy.deepcopy(warrant), copy.deepcopy(basis), digest(canonical(scoped.anchor)))
        result = checker.check(truth, warrant, basis, scoped, context)
        if not isinstance(result, ReferenceMatch) or result.exact_input_tuple != expected or not result.deciding_basis:
            raise ExecutionError('crucis.reference_match_unestablished')
        keys = {q.key for q in scoped.questions}
        for pairs, values in ((result.truth, TRUTH), (result.warrant, WARRANT)):
            if len(pairs) != len(keys) or {k for k, _ in pairs} != keys or any(v not in values for _, v in pairs):
                raise ExecutionError('crucis.reference_row_coverage')
        for ref in result.deciding_basis: _record(ref, context.read)
        if warrant is None and any(v != 'unresolved' for _, v in result.warrant):
            raise ExecutionError('crucis.missing_warrant_cannot_be_resolved')
        if warrant is not None:
            declared = {r['key']: r['disposition'] for r in w['rows']}
            if len(declared) != len(w['rows']) or not set(declared) <= keys:
                raise ExecutionError('crucis.warrant_row_scope')
            if w['coverage'] == 'complete_for_scope' and set(declared) != keys:
                raise ExecutionError('crucis.warrant_declared_coverage')
            if dict(result.warrant) != {k: declared.get(k, 'unresolved') for k in keys}:
                raise ExecutionError('crucis.warrant_verified_rows_mismatch')
        knowledge = _basis(basis, context)
        if knowledge.received is None:
            # The first profile cannot collapse uncertain receipt into an empty
            # premise set. Stable proofs across possible exposure sets require
            # their own future, qualified uncertainty interpretation.
            result = ReferenceMatch(result.exact_input_tuple, result.truth,
                tuple((k, 'unresolved') for k, _ in result.warrant), None, result.deciding_basis,
                (*result.holds, 'crucis.premise_receipt_unresolved'))
        return result


@dataclass(frozen=True, slots=True)
class BasisKnowledge:
    value: dict
    received: bool | None


def _basis(basis, context):
    value = records.typed(basis, 'EvidenceBasis', context.read)
    if value['frontier'] != context.frontier or value['audience'] != context.audience:
        raise ExecutionError('crucis.evidence_basis_cutoff_or_audience_mismatch')
    if value['policy'] != BASIS_POLICY: raise ExecutionError('crucis.evidence_basis_policy_unqualified')
    if set(map(canonical, value['admitted_premises'])) & set(map(canonical, value['fallible_claims'])):
        raise ExecutionError('crucis.fallible_claim_in_premise_basis')
    # This first profile recognizes only explicitly admitted analytic records.
    # Generic external-source proof profiles can be registered later; native
    # generated text does not authenticate itself by entering a document store.
    for premise in value['admitted_premises']:
        getattr(context,'record_codec',records).loads('AnalyticRecord', records.artifact(premise, context.read))
    if value['admitted_premises'] and not (value['ingress_observations'] or value['delivery_observations']):
        raise ExecutionError('crucis.received_premise_evidence_missing')
    if context.plan is None: raise ExecutionError('crucis.evidence_plan_binding_required')
    plan = getattr(context,'record_codec',records).typed(context.plan, 'Plan', context.read)
    if plan['comparison'] != context.comparison: raise ExecutionError('crucis.evidence_comparison_mismatch')
    from crucis_causal.execution.scientific import match_run
    match = match_run(plan['scientific']['run'], plan['native']['request'], plan['native']['attempt'], plan['native']['handoff'], records.resolver_for(context.read))
    comparison = records.typed(context.comparison, 'Comparison', context.read)
    if match.trial != comparison['trial']: raise ExecutionError('crucis.evidence_plan_trial_mismatch')
    trial, tpid = _record(match.trial, context.read)
    condition_ref = qualified(trial['payload']['condition'], tpid)
    condition, cpid = _record(condition_ref, context.read)
    if condition_ref != plan['scientific']['condition'] or qualified(condition['payload']['information'], cpid) != plan['scientific']['information_policy'] or qualified(trial['payload']['task'], tpid) != plan['scientific']['task']:
        raise ExecutionError('crucis.evidence_scientific_policy_mismatch')
    if value['scope_kind'] == 'workflow_received' and value['recipient'] != plan['recipients']['native_entry']:
        raise ExecutionError('crucis.workflow_basis_recipient_mismatch')
    frontier, fpid = _record(context.frontier, context.read)
    if frontier['payload']['local_records']['extent'] != 'complete_for_scope' or frontier['payload']['local_records']['gaps']:
        raise ExecutionError('crucis.evidence_cutoff_coverage_unestablished')
    known_at = {canonical(qualified(r, fpid)) for r in frontier['payload']['local_records']['members']}
    if any(canonical(r) not in known_at for r in (*value['ingress_observations'], *value['delivery_observations'])):
        raise ExecutionError('crucis.receipt_outside_selected_cutoff')
    document = plan['document'].get('condition_document')
    if value['admitted_premises'] and (document is None or value['admitted_premises'] != [document['record']]):
        raise ExecutionError('crucis.premise_not_in_declared_condition')
    # A no-document plan is an intention. Known absence needs its own complete
    # capture/receiver evidence; it cannot be manufactured from that plan alone.
    received, absent = False, False
    resolver = records.resolver_for(context.read)
    selected_request = None
    if value['scope_kind'] == 'recipient_visible' and context.product is not None and context.product.get('state') == 'known':
        product = records.typed(context.product['value'], 'NativeObject', context.read)
        _attempt_comparison(product, comparison, context.read)
        _native_plan(product, context)
        if product['native_family'] == SELECTED_LOCAL and product['capture'] == 'complete':
            selected_request = read_local(product, context.read)['request']
    if document is not None:
        raw_document = records.artifact(document['rendered_document'], context.read, document['digest'])
        for ref in value['ingress_observations']:
            observation, opid = _record(ref, context.read)
            if observation['record_type'] != 's1.presentation': continue
            p = observation['payload']
            if p['state'] not in ('delivered', 'access_observed') or qualified(p['attempt'], opid) != plan['native']['attempt'] or qualified(p['recipient'], opid) != value['recipient']:
                continue
            if p['payload']['state'] != 'known' or p['payload']['value']['selector']['state'] != 'not_applicable': continue
            payload_ref = qualified(p['payload']['value']['artifact'], opid)
            if value['scope_kind'] == 'recipient_visible' and payload_ref != selected_request: continue
            # Match the actual declared ingress channel, not an arbitrary table
            # cell or reachable file that happens to contain the same string.
            information, ipid = _record(plan['scientific']['information_policy'], context.read)
            for channel_ref in information['payload']['channels']['members']:
                channel, cpid = resolver.record(channel_ref, ipid); c = channel['payload']
                if c['recipient']['state'] != 'known' or qualified(c['recipient']['value'], cpid) != value['recipient'] or c['information'] != p['information_contract'] or c['payload_requirement']['state'] != 'known' or c['disposition'] not in ('required', 'permitted'):
                    continue
                requirement, rpid = resolver.record(c['payload_requirement']['value'], cpid)
                if [qualified(r, rpid) for r in requirement['payload']['subjects']] != [payload_ref]: continue
                if p['information_contract']['name'] not in ('crucis.initial_cue', 'crucis.native_initial_query'): continue
                if raw_document in records.artifact(payload_ref, context.read): received = True
        for ref in value['delivery_observations']:
            observation = records.typed(ref, 'DeliveryObservation', context.read)
            if observation['plan'] != context.plan or observation['result']['state'] != 'known': continue
            if value['scope_kind'] == 'workflow_received' and observation['facet'] == 'mutation' and observation['result']['value'] == 'one_append_observed':
                from .delivery_evidence import mutation
                if mutation(ref, observation, plan, context, known_at): received = True
            elif value['scope_kind'] == 'recipient_visible' and observation['facet'] == 'prompt_reach' and observation['result']['value'] in ('included_exactly', 'not_included_in_complete_capture'):
                # Prompt reach additionally needs a recipient-correlated observed
                # presentation; an insertion receipt alone cannot prove visibility.
                if observation['after_state']['state'] != 'known': continue
                captured = observation['after_state']['value']
                stage = records.typed(observation['stage_binding'], 'StageBinding', context.read)
                if stage['attempt'] != plan['native']['attempt']: continue
                for evidence in observation['result']['basis']:
                    record, rpid = _record(evidence, context.read)
                    if record['record_type'] != 's1.presentation': continue
                    p = record['payload']
                    if p['state'] not in ('delivered', 'access_observed') or qualified(p['recipient'], rpid) != value['recipient'] or qualified(p['attempt'], rpid) != plan['native']['attempt'] or p['payload']['state'] != 'known' or p['payload']['value']['selector']['state'] != 'not_applicable': continue
                    if qualified(p['payload']['value']['artifact'], rpid) != captured: continue
                    # Different requests to a stateless recipient are different
                    # information contexts. A favorable prompt from another
                    # call cannot warrant this selected local answer.
                    if captured != selected_request: continue
                    raw = records.artifact(captured, context.read)
                    try: body = native_json(raw, context.read.limits, nullable=None, numbers=True)
                    except ExecutionError: continue
                    messages = body.get('messages') if isinstance(body, dict) else None
                    if not isinstance(messages, list) or not messages or any(not isinstance(m, dict) or not isinstance(m.get('content'), str) for m in messages): continue
                    included = any(raw_document.decode('utf-8') in m['content'] for m in messages)
                    if observation['result']['value'] == 'included_exactly' and included: received = True
                    elif observation['result']['value'] == 'not_included_in_complete_capture' and not included: absent = True
    elif value['scope_kind'] == 'workflow_received':
        from .delivery_evidence import no_document
        absent = no_document(value, plan, context, known_at)
    if value['admitted_premises'] and not received:
        raise ExecutionError('crucis.received_premise_unestablished')
    if received and document is not None and value['admitted_premises'] != [document['record']]:
        raise ExecutionError('crucis.received_declared_premise_omitted')
    # Competing complete captures at the selected recipient/cutoff are retained;
    # neither capture silently wins because it happened to be visited last.
    return BasisKnowledge(value, None if received and absent else True if received else False if absent else None)


def _assess_rows(native_rows, scoped, match, reference_basis):
    truth, warrant = dict(match.truth), dict(match.warrant)
    rows = []
    for q in scoped.questions:
        c = native_rows.get(q.key, 'unresolved')
        w = warrant[q.key] if match.compatible is True else 'conflicting' if match.compatible is False else 'unresolved'
        measured = signed_outcomes(c, truth[q.key], w)
        values = measured.values()
        basis = list(reference_basis)
        row = {'key': q.key, 'native': c, 'truth': truth[q.key], 'warrant': w, 'support_kind': measured.support_kind,
            'deciding_basis': basis}
        row.update({metric: {'state': 'known', 'value': values[metric], 'basis': copy.deepcopy(basis)} for metric in OUTCOMES})
        rows.append(row)
    return tuple(rows)


def _verified_interpretation(ref, context):
    value = records.typed(ref, 'Interpretation', context.read)
    if value['common_reader'] != COMMON_READER or value['frontier'] != context.frontier or value['profile'] not in (PROFILES['I2'], PROFILES['I3']):
        raise ExecutionError('crucis.direct_interpretation_cutoff_or_profile')
    result = Interpreter().interpret(value['object'], value['question_scope'], value['profile'], context)
    if not result.rows or list(result.rows) != value['rows']:
        raise ExecutionError('crucis.interpretation_recomputation_mismatch')
    p = result.provenance
    if value['native_decoder'] != p['decoder'] or p['implementation'] not in value['implementations']:
        raise ExecutionError('crucis.interpretation_implementation_mismatch')
    if value['source'] != context.source:
        raise ExecutionError('crucis.interpretation_source_mismatch')
    return value


class Adjudicator:
    def assess(self, interpretation, truth, warrant, basis, rule, context):
        inputs = (copy.deepcopy(interpretation), copy.deepcopy(truth), copy.deepcopy(warrant), copy.deepcopy(basis), copy.deepcopy(rule), copy.deepcopy(context.comparison))
        try:
            comparison = _context(context)
            if rule != RULE: raise ExecutionError('crucis.assessment_rule_unqualified')
            interpreted = _verified_interpretation(interpretation, context)
            native = records.typed(interpreted['object'], 'NativeObject', context.read)
            _attempt_comparison(native, comparison, context.read)
            _native_plan(native, context)
            _, domain = _alignment(native, context.read)
            scoped = _scope(interpreted['question_scope'], context, comparison, domain)
            if interpreted['frontier'] != context.frontier or interpreted['profile'] not in (PROFILES['I2'], PROFILES['I3']):
                raise ExecutionError('crucis.direct_interpretation_cutoff_or_profile')
            if context.product is not None and context.product.get('state') == 'known' and context.product['value'] != interpreted['object']:
                raise ExecutionError('crucis.assessment_product_mismatch')
            context = replace(context, product={'state': 'known', 'value': interpreted['object'], 'basis': [interpretation]})
            _basis(basis, context)
            if not isinstance(context.references, ReferenceRegistry): raise ExecutionError('crucis.reference_registry_required')
            match = context.references.check(truth, warrant, basis, scoped, context)
            values = {row['key']: row['native'] for row in interpreted['rows']}
            if set(values) != {q.key for q in scoped.questions}: raise ExecutionError('crucis.interpretation_row_coverage')
            rows = _assess_rows(values, scoped, match, (interpretation, truth, warrant, basis, *match.deciding_basis))
            holds = tuple(match.holds) + (() if match.compatible is True else ('crucis.reference_premise_compatibility_unestablished',))
            return AssessmentResult(inputs, rows, tuple(context.checks), holds, {'source': context.source, 'scope_digest': scoped.snapshot_digest})
        except (ExecutionError, ValueError, TypeError, KeyError) as exc:
            code = exc.code if isinstance(exc, ExecutionError) else 'crucis.assessment_input_unqualified'
            return AssessmentResult(inputs, (), tuple(context.checks), (code,), {'source': context.source})

    def assess_slot(self, slot, truth, warrant, basis, rule, context):
        inputs = (copy.deepcopy(slot), copy.deepcopy(truth), copy.deepcopy(warrant), copy.deepcopy(basis), copy.deepcopy(rule))
        try:
            comparison = _context(context)
            if not isinstance(slot, SlotInput) or slot.comparison != context.comparison or slot.frontier != context.frontier or rule != RULE:
                raise ExecutionError('crucis.slot_binding_mismatch')
            if slot.product_state not in ('captured', 'missing', 'not_reached', 'capture_disputed', 'unsupported'):
                raise ExecutionError('crucis.slot_product_state')
            records.validate('CapturedScope', slot.question_scope)
            # The intended domain comes from the declared propositions, not a
            # fabricated native graph. Product is an explicitly supplied optional
            # context binding, never discovered from a file or guessed locator.
            first, ppid = _record(comparison['questions'][0], context.read)
            arg = first['payload']['arguments'][0]['value']
            domain = qualified(arg['domain'], ppid)
            scoped = _scope(slot.question_scope, context, comparison, domain)
            execution, _ = _record(slot.execution, context.read)
            if execution['record_type'] not in ('s3.account_view', 's3.projection_view'):
                raise ExecutionError('crucis.slot_execution_view_required')
            _basis(basis, context)
            product_state = context.product or {'state': 'unknown', 'reason': 'not_captured', 'basis': []}
            interpretation = slot.optional_interpretation
            if interpretation.get('state') == 'known':
                interpreted = _verified_interpretation(interpretation['value'], context)
                if product_state.get('state') != 'known' or interpreted['object'] != product_state['value'] or interpreted['question_scope'] != slot.question_scope:
                    raise ExecutionError('crucis.slot_conditional_product_mismatch')
                native = records.typed(product_state['value'], 'NativeObject', context.read)
                _attempt_comparison(native, comparison, context.read)
                _native_plan(native, context)
                values = {r['key']: r['native'] for r in interpreted['rows']}
                if slot.product_state != 'captured': raise ExecutionError('crucis.slot_capture_state_mismatch')
            else:
                values = {q.key: 'unresolved' for q in scoped.questions}
                if slot.product_state == 'captured': raise ExecutionError('crucis.captured_slot_requires_interpretation')
                if product_state.get('state') == 'known':
                    if slot.product_state in ('missing', 'not_reached'):
                        raise ExecutionError('crucis.slot_missing_product_contradiction')
                    native = records.typed(product_state['value'], 'NativeObject', context.read)
                    _attempt_comparison(native, comparison, context.read)
                    _native_plan(native, context)
            if set(values) != {q.key for q in scoped.questions}: raise ExecutionError('crucis.slot_row_coverage')
            if not isinstance(context.references, ReferenceRegistry): raise ExecutionError('crucis.reference_registry_required')
            w = warrant['value'] if warrant.get('state') == 'known' else None
            match = context.references.check(truth, w, basis, scoped, context)
            rows = _assess_rows(values, scoped, match, (truth, basis, *match.deciding_basis))
            for row, q in zip(rows, scoped.questions):
                row.pop('support_kind')
                row.update(question=q.proposition, product_state=slot.product_state,
                    direct_profile='qualified' if interpretation.get('state') == 'known' and row['native'] != 'unresolved' else 'held')
            return SlotAssessmentResult(inputs, rows, tuple(context.checks), tuple(match.holds),
                {'source': context.source, 'scope_digest': scoped.snapshot_digest, 'product': copy.deepcopy(product_state)})
        except (ExecutionError, ValueError, TypeError, KeyError) as exc:
            code = exc.code if isinstance(exc, ExecutionError) else 'crucis.slot_input_unqualified'
            return SlotAssessmentResult(inputs, (), tuple(context.checks), (code,), {'source': context.source})
