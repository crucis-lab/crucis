"""Qualified observed-input checks, separate from intentions and permissions.

DLV-09/10. The investigator must explicitly supply a source-qualified receipt
assessment in the selected cutoff. Metadata labels alone never establish a
native effect or complete ingress. This module verifies the exact evidence
joined by that scoped qualification; it does not authenticate an investigator,
grant authority, certify isolation or invoke a receiver.
"""
from crucis_causal.execution import stage_records as records
from crucis_causal._support.native_json import loads as native_json
from crucis_causal.execution.model import ExecutionError, canonical, qualified
from crucis_causal.execution.stage_boundary import appended, decode_before
from crucis_causal.execution.stage_receiver import PROFILE

QUALIFICATION = {'name': 'crucis.direct_claim_assessment.observed_delivery_qualification', 'version': records.SCOPE_VERSION}
INGRESS = {'name': 'crucis.direct_claim_assessment.complete_ingress_qualification', 'version': records.SCOPE_VERSION}


def _record(ref, read):
    resolver = records.resolver_for(read); record, pid = resolver.record(ref, ref['package_id']); resolver.closure(pid)
    return record, pid


def _receipt(ref, context, *, continuation=False):
    record, _ = _record(ref, context.read)
    if record['record_type'] != 's1.artifact_snapshot' or record['payload']['format'].get('state') != 'known' or record['payload']['format'].get('value') != PROFILE:
        raise ExecutionError('crucis.delivery_receipt_format')
    return native_json(records.artifact(ref, context.read), context.read.limits,
        nullable=('/delivery_command',) if continuation else ())


def _qualified(question, subjects, evidence, context, known_at):
    required_subjects, required_evidence = set(map(canonical, subjects)), set(map(canonical, evidence))
    answers = set()
    for ref in context.checks:
        if canonical(ref) not in known_at: continue
        record, pid = _record(ref, context.read)
        if record['record_type'] != 's3.assessment': continue
        p = record['payload']
        if p['question'] != question or p['procedure'] != question: continue
        qualification_frontier, qpid = _record(qualified(p['frontier'], pid), context.read)
        if qualification_frontier['record_type'] != 's3.frontier': continue
        selected = qualification_frontier['payload']['local_records']
        prior_known = {canonical(qualified(r, qpid)) for r in selected['members']}
        if selected['extent'] != 'complete_for_scope' or selected['gaps'] or not prior_known <= known_at: continue
        if canonical(ref) in prior_known: raise ExecutionError('crucis.delivery_qualification_self_support')
        if required_subjects != {canonical(qualified(r, pid)) for r in p['scope']['subjects']} or p['scope']['qualifiers']: continue
        if not required_evidence <= {canonical(qualified(r, pid)) for r in p['basis']['members']} or p['basis']['extent'] != 'complete_for_scope' or p['basis']['gaps']: continue
        # Qualifications are adopted from this exact supplied assessor, not
        # arbitrary reachable records bearing a favorable result.
        if qualified(record['producer'], pid) != context.source['producer']: continue
        component, cpid = _record(context.source['producer'], context.read)
        implementation = component['payload']['implementation']
        if implementation['state'] != 'known' or qualified(implementation['value']['artifact'], cpid) != context.source['implementation']: continue
        if p['result']['state'] == 'known' and type(p['result']['value']) is bool: answers.add(p['result']['value'])
    if len(answers) > 1: raise ExecutionError('crucis.delivery_qualifications_conflict')
    return answers == {True}


def _stage(stage, plan, context):
    if stage['plan'] != context.plan or stage['attempt'] != plan['native']['attempt'] or stage['launch_intent'] != plan['native']['launch_intent'] or stage['observed_boundary'] != plan['stage']['boundary']:
        raise ExecutionError('crucis.delivery_stage_plan_mismatch')
    before = decode_before(records.artifact(stage['before_state'], context.read))
    expected = {'attempt': stage['attempt'], 'native_subject': stage['native_subject'], 'stage_occurrence': stage['stage_occurrence'],
        'boundary': stage['observed_boundary'], 'ordinal': stage['ordinal'], 'ownership': stage['ownership'],
        'original_launch': stage['launch_intent'], 'native_source': plan['stage']['native_source']}
    if any(before[k] != v for k,v in expected.items()): raise ExecutionError('crucis.delivery_before_binding')
    association, apid = _record(stage['association'], context.read)
    if association['record_type'] != 's3.native_association' or association['payload']['relation'] != 'supported' or not association['payload']['basis'] or qualified(association['payload']['attempt'], apid) != stage['attempt'] or qualified(association['payload']['native_subject'], apid) != stage['native_subject']:
        raise ExecutionError('crucis.delivery_native_association_missing')
    subject, spid = _record(stage['native_subject'], context.read)
    if subject['record_type'] != 's3.native_subject' or qualified(subject['payload']['origin_attempt'], spid) != stage['attempt']:
        raise ExecutionError('crucis.delivery_native_subject_mismatch')
    return before


def mutation(observation_ref, observation, plan, context, known_at):
    """Return known receipt of the declared document only for a qualified append."""
    if observation['plan'] != context.plan or observation['facet'] != 'mutation' or observation['result'].get('state') != 'known' or observation['result'].get('value') != 'one_append_observed': return False
    for key in ('command', 'before_state', 'after_state', 'receiver_receipt'):
        if observation[key]['state'] != 'known': return False
    stage = records.typed(observation['stage_binding'], 'StageBinding', context.read)
    before = _stage(stage, plan, context)
    receipt_ref = observation['receiver_receipt']['value']
    receipt = _receipt(receipt_ref, context)
    fields = {'contract','classification','command','stage_occurrence','mutation','before','after','advancement'}
    if not isinstance(receipt, dict) or set(receipt) != fields or receipt['contract'] != PROFILE or receipt['classification'] != 'positive' or receipt['mutation'] != 'one_append_observed' or receipt['advancement'] != 'still_paused' or receipt['command'] != observation['command']['value'] or receipt['stage_occurrence'] != stage['stage_occurrence'] or receipt['before'] != before:
        raise ExecutionError('crucis.delivery_raw_receipt_mismatch')
    first = decode_before(records.artifact(observation['before_state']['value'], context.read))
    after = decode_before(records.artifact(observation['after_state']['value'], context.read), after=True)
    if receipt['before'] != first or receipt['after'] != after: raise ExecutionError('crucis.delivery_projection_mismatch')
    document = plan['document'].get('condition_document')
    if plan['document']['disposition'] != 'one_by_policy' or document is None: raise ExecutionError('crucis.delivery_addition_not_declared')
    text = records.artifact(document['rendered_document'], context.read, document['digest']).decode('utf-8')
    appended(before, after, text)
    command = observation['command']['value']; original, cpid = _record(command, context.read)
    if original['record_type'] != 's3.effect_command' or original['payload']['operation']['name'] != 's3.op.deliver':
        raise ExecutionError('crucis.delivery_original_command_missing')
    binding, bpid = _record(qualified(original['payload']['binding'], cpid), context.read)
    responses = [qualified(r, bpid) for role in binding['payload']['roles'] if role['role'] == 's3.role.responses' for r in role['members']['members']]
    if len(responses) != 1: raise ExecutionError('crucis.delivery_original_payload_missing')
    response, rpid = _record(responses[0], context.read)
    if response['record_type'] != 's1.action_response' or response['payload']['response_state'] != 'returned' or [qualified(r, rpid) for r in response['payload']['content']] != [document['rendered_document']]:
        raise ExecutionError('crucis.delivery_original_payload_missing')
    return _qualified(QUALIFICATION, [context.plan, observation['stage_binding'], observation_ref],
        [receipt_ref, command, observation['source']['implementation'], plan['stage']['native_source'], stage['before_state']], context, known_at)


def no_document(basis, plan, context, known_at):
    """Known no-premise ingress requires complete channels AND actual advance.

    The scope is the declared finite-input, network-qualified workflow profile;
    complete input capture is a separately supplied qualification, never inferred
    from a list of files, a plan, a rejected request or an empty delivery.
    """
    if basis['scope_kind'] != 'workflow_received' or plan['document']['disposition'] != 'none_by_condition' or basis['admitted_premises'] or basis['fallible_claims']: return False
    information, ipid = _record(plan['scientific']['information_policy'], context.read)
    channels = information['payload']['channels']
    if channels['extent'] != 'complete_for_scope' or channels['gaps']: return False
    resolver = records.resolver_for(context.read); ingress = []; used = set()
    for channel_ref in channels['members']:
        channel, cpid = resolver.record(channel_ref, ipid); p = channel['payload']
        if p['disposition'] == 'forbidden': continue
        # B0's stage channel must actually forbid a supplement. A no-document
        # sidecar cannot override a permissive or required S2 channel.
        if p['information'].get('name') == 'crucis.stage_document': return False
        if p['recipient']['state'] != 'known' or p['payload_requirement']['state'] != 'known': return False
        requirement, rpid = resolver.record(p['payload_requirement']['value'], cpid)
        payloads = [qualified(r, rpid) for r in requirement['payload']['subjects']]
        if len(payloads) != 1 or payloads[0]['target_type'] != 's1.artifact_snapshot': return False
        matches = []
        for ref in basis['ingress_observations']:
            observation, opid = _record(ref, context.read)
            if observation['record_type'] != 's1.presentation': continue
            v = observation['payload']
            if v['information_contract'] != p['information'] or v['state'] not in ('delivered','access_observed') or qualified(v['attempt'], opid) != plan['native']['attempt'] or qualified(v['recipient'], opid) != qualified(p['recipient']['value'], cpid) or v['payload']['state'] != 'known' or v['payload']['value']['selector']['state'] != 'not_applicable': continue
            if qualified(v['payload']['value']['artifact'], opid) == payloads[0]: matches.append(ref)
        if len(matches) != 1: return False
        records.artifact(payloads[0], context.read); ingress.extend([matches[0], payloads[0]]); used.add(canonical(matches[0]))
    if not ingress: return False
    # Unexpected/forbidden observed ingress cannot disappear because the
    # policy says it should not have occurred. Preserve it as an unresolved
    # exposure; permissions and observed effects are distinct.
    if used != {canonical(r) for r in basis['ingress_observations']}: return False
    if not _qualified(INGRESS, [context.plan], [plan['scientific']['information_policy'], *ingress], context, known_at): return False
    for observation_ref in basis['delivery_observations']:
        observation = records.typed(observation_ref, 'DeliveryObservation', context.read)
        if observation['plan'] != context.plan or observation['facet'] != 'advancement' or observation['result'].get('state') != 'known' or observation['result'].get('value') != 'advanced' or observation['receiver_receipt']['state'] != 'known' or observation['command']['state'] != 'known': continue
        stage = records.typed(observation['stage_binding'], 'StageBinding', context.read); before = _stage(stage, plan, context)
        if observation['command']['value'] != plan['native']['launch_intent']: raise ExecutionError('crucis.no_document_original_continuation_required')
        receipt_ref = observation['receiver_receipt']['value']
        receipt = _receipt(receipt_ref, context, continuation=True)
        fields = {'contract','classification','command','stage_occurrence','advancement','native_completion','before_advance','document_disposition','delivery_command'}
        if not isinstance(receipt, dict) or set(receipt) != fields or receipt['contract'] != PROFILE or receipt['classification'] != 'positive' or receipt['command'] != observation['command']['value'] or receipt['stage_occurrence'] != stage['stage_occurrence'] or receipt['advancement'] != 'callback_returned' or receipt['native_completion'] != 'not_established' or receipt['before_advance'] != before or receipt['document_disposition'] != 'none_by_condition' or receipt['delivery_command'] is not None:
            raise ExecutionError('crucis.no_document_advance_receipt_mismatch')
        if _qualified(QUALIFICATION, [context.plan, observation['stage_binding'], observation_ref],
            [receipt_ref, observation['command']['value'], observation['source']['implementation'], plan['stage']['native_source'], stage['before_state']], context, known_at): return True
    return False
