"""Opt-in declared-channel eligibility, separate from live permission (DLV-08/09).

The original Coordinator/default hold is unchanged. ScientificCoordinator uses
the same operation ports, owners, journal and delivery validator; this module
does not issue grants or make a native call.
"""
import copy
from contextvars import ContextVar
from dataclasses import dataclass
import inspect

from . import api, codec
from .coordinator import Coordinator, root_of
from .model import ExecutionError, canonical, contract, digest, qualified, reference
from .recovery import copied_pin, visible_scientific_followup
from .registry import _verify_implementation, key
from .scientific import match_run
from . import stage_records as records
from .clock import require_before

_ACTIVE_READ = ContextVar('crucis_scientific_channel_read', default=None)
CHANNEL_PARAMETERS = {'name': 'crucis.declared_stage_document.channel_schedule', 'version': records.VERSION}
CHANNEL_POLICY = {'name': 'crucis.declared_stage_document.fixed_channel', 'version': records.VERSION}
TIMING = {'name': 'crucis.declared_stage_document.original_boundary_window', 'version': records.VERSION}
CRITICAL = {'name': 'crucis.declared_stage_document.admission_critical', 'version': records.VERSION}


@dataclass(frozen=True, slots=True)
class ScientificDeliveryRequest:
    binding: api.ResolvedOperationBinding
    plan: dict
    run: dict
    channel: dict
    handoff: dict
    launch: dict
    stage: dict
    action: api.BoundInput
    response: api.BoundInput


@dataclass(frozen=True, slots=True)
class ScientificDeliveryMatch:
    exact_input_tuple: tuple
    policy: dict
    implementation: dict
    frontier: dict
    condition: dict
    timing_relation: dict


def input_tuple(request):
    return (digest(canonical(request.binding.record)), digest(canonical(request.plan)),
        request.run, request.channel, request.handoff, request.launch, digest(canonical(request.stage)),
        qualified(request.action.reference, request.action.source_package),
        qualified(request.response.reference, request.response.source_package))


def _record(resolver, ref):
    if ref.get('binding') != 'external': raise ExecutionError('crucis.qualified_reference_required')
    return resolver.record(ref, ref['package_id'])


def _same(resolver, left, anchor, right):
    record, pid = resolver.record(left, anchor)
    target, target_pid = _record(resolver, right)
    if pid != target_pid or record != target: raise ExecutionError('crucis.scientific_reference_mismatch')


def _same_account_record(resolver, left, anchor, right):
    """Journal revisions retain an immutable account in different snapshots.

    Only this account comparison crosses snapshot identities. Resolve both exact
    references and require the complete immutable record, including its ID and
    provenance, to agree; matching account labels or payloads is insufficient.
    Other scientific premises continue to require their original package pins.
    """
    record, _ = resolver.record(left, anchor)
    target, _ = _record(resolver, right)
    if record['record_type'] != 's3.account' or target['record_type'] != 's3.account' or record != target:
        raise ExecutionError('crucis.scientific_reference_mismatch')


def _channels(match, resolver):
    run, pid = _record(resolver, match.run)
    trial, tpid = resolver.record(run['payload']['trial'], pid)
    condition, cpid = resolver.record(trial['payload']['condition'], tpid)
    information, ipid = resolver.record(condition['payload']['information'], cpid)
    if information['payload']['channels']['extent'] != 'complete_for_scope':
        raise ExecutionError('crucis.information_coverage_unestablished')
    return trial, tpid, condition, cpid, information, ipid


def channel_schedule(channel, channel_pid, context, *, record_codec=records):
    resolver = records.resolver_for(context)
    refs = channel['payload']['parameters']
    if len(refs) != 1: raise ExecutionError('crucis.single_stage_schedule_required')
    parameter, ppid = resolver.record(refs[0], channel_pid)
    p = parameter['payload']
    if parameter['record_type'] != 's2.parameter_set' or p['schema'] != CHANNEL_PARAMETERS:
        raise ExecutionError('crucis.stage_schedule_grammar_unqualified')
    if len(p['bindings']) != 1:
        raise ExecutionError('crucis.stage_schedule_grammar_unqualified')
    binding = p['bindings'][0]
    if binding['key'] != 'schedule' or binding['role'] != 'crucis.stage_schedule' or binding['value']['state'] != 'known':
        raise ExecutionError('crucis.stage_schedule_grammar_unqualified')
    ref = qualified(binding['value']['value'], ppid)
    schedule = record_codec.loads('LaunchSchedule', records.artifact(ref, context))
    from .stage_boundary import check_bounds
    check_bounds(schedule['bounds'])
    return ref, schedule


def _window_equal(plan, stage, schedule):
    window = plan['window']
    if stage['window'] != window or window['original_launch'] != plan['native']['launch_intent']:
        raise ExecutionError('crucis.original_clock_changed')
    if {k: v for k, v in window.items() if k != 'original_launch'} != schedule['bounds']:
        raise ExecutionError('crucis.schedule_clock_mismatch')


def _known_time(value):
    return {'state': 'known', 'value': value, 'basis': []}


def _before_state(plan, stage, validity, context):
    from .stage_boundary import decode_before
    before = decode_before(records.artifact(stage['before_state'], context))
    if stage['before_state_contract'] != before['contract']:
        raise ExecutionError('crucis.before_state_contract_mismatch')
    for field, expected in (('attempt', stage['attempt']), ('native_subject', stage['native_subject']),
            ('stage_occurrence', stage['stage_occurrence']), ('boundary', stage['observed_boundary']),
            ('ordinal', stage['ordinal']), ('ownership', stage['ownership']), ('original_launch', stage['launch_intent'])):
        if before[field] != expected: raise ExecutionError('crucis.before_state_binding_mismatch')
    if before['native_source'] != plan['stage']['native_source']:
        raise ExecutionError('crucis.stage_source_mismatch')
    reading = api.ClockReading(_known_time(before['captured_at']), {'state': 'unresolved', 'reasons': ['s3.not_observed'], 'evidence': []}, api.RecordDelta())
    for end in ('dispatch_deadline', 'execution_deadline'):
        require_before(_known_time(plan['window'][end]), reading)
    if validity['valid_until'] != _known_time(plan['window']['execution_deadline']):
        raise ExecutionError('crucis.stage_validity_deadline_mismatch')
    if validity['epoch'] != before['owner_epoch']:
        raise ExecutionError('crucis.stage_epoch_mismatch')
    resolver = records.resolver_for(context)
    ownership, opid = _record(resolver, stage['ownership'])
    _same(resolver, ownership['payload']['owner'], opid, validity['owner'])
    observation, obs_pid = _record(resolver, stage['observation'])
    _same(resolver, observation['payload']['subject'], obs_pid, stage['attempt'])
    if observation['payload']['value'] is not True or observation['payload']['source_time'] != _known_time(before['captured_at']):
        raise ExecutionError('crucis.stage_observation_unestablished')
    return before


def _schedule_equal(plan, schedule):
    for field in ('stage', 'document', 'domain'):
        if plan[field] != schedule[field]: raise ExecutionError('crucis.launch_schedule_mismatch')
    if plan['recipients']['native_entry'] != schedule['entry_recipient'] or plan['recipients']['endpoint'] != schedule['stage_endpoint']:
        raise ExecutionError('crucis.schedule_recipient_mismatch')


def _domain(plan, resolver):
    d = plan['domain']
    domain, pid = _record(resolver, d['variables'])
    if domain['record_type'] != 's1.domain' or domain['payload']['domain_kind'] != 'finite' or domain['payload']['extent'] != 's1.full_for_interface':
        raise ExecutionError('crucis.complete_finite_domain_required')
    keys = {v['key'] for v in domain['payload']['members']}
    if not keys or len(keys) > 64: raise ExecutionError('crucis.domain_size')
    mapping, mpid = _record(resolver, d['variable_map'])
    m = mapping['payload']
    _same(resolver, m['to'], mpid, d['variables'])
    if mapping['record_type'] != 's1.mapping' or m['mapping_kind'] != 'permutation':
        raise ExecutionError('crucis.injective_variable_map_required')
    targets, sources = [], []
    for entry in m['entries']:
        if len(entry['from']) != 1 or len(entry['to']) != 1: raise ExecutionError('crucis.injective_variable_map_required')
        targets.append(entry['to'][0]['key']); sources.append(entry['from'][0]['key'])
    origin, _ = resolver.record(m['from'], mpid)
    if len(set(targets)) != len(targets) or set(targets) != keys or len(set(sources)) != len(sources) or set(sources) != {v['key'] for v in origin['payload']['members']}:
        raise ExecutionError('crucis.incomplete_variable_map')
    # Every represented categorical variable must have an explicit complete,
    # injective value-domain mapping. Domain identities, not display labels, bind it.
    mapped_domains = []
    for ref in d['value_maps']:
        record, rpid = _record(resolver, ref); p = record['payload']
        if record['record_type'] != 's1.mapping' or p['mapping_kind'] != 'permutation':
            raise ExecutionError('crucis.injective_value_map_required')
        source, spid = resolver.record(p['from'], rpid); target, tpid = resolver.record(p['to'], rpid)
        a, b = [e['from'] for e in p['entries']], [e['to'] for e in p['entries']]
        if any(len(x) != 1 for x in a + b): raise ExecutionError('crucis.injective_value_map_required')
        aa, bb = [x[0]['key'] for x in a], [x[0]['key'] for x in b]
        if len(set(aa)) != len(aa) or len(set(bb)) != len(bb) or set(aa) != {x['key'] for x in source['payload']['members']} or set(bb) != {x['key'] for x in target['payload']['members']}:
            raise ExecutionError('crucis.incomplete_value_map')
        mapped_domains.append((record, rpid, target, tpid))
    level_maps = {}
    for entry in domain['payload']['members']:
        variable, vpid = resolver.record(entry['variable'], pid)
        space = variable['payload']['value_space']
        if space['state'] != 'known': raise ExecutionError('crucis.category_value_space_unestablished')
        value = space['value']
        if value['space_type'] not in ('boolean', 'categorical', 'ordered_categorical') or not value['levels']:
            raise ExecutionError('crucis.category_value_space_unqualified')
        expected = {canonical(qualified(r, vpid)) for r in value['levels']}
        candidates = []
        variable_ref = qualified(entry['variable'], pid)
        for mapping, mpid, target, tpid in mapped_domains:
            covered = {canonical(qualified(r, mpid)) for r in mapping['payload']['coverage']['subjects']}
            levels = {canonical(qualified(m['variable'], tpid)) for m in target['payload']['members']}
            if canonical(variable_ref) in covered and levels == expected:
                candidates.append(mapping)
        if len(candidates) != 1: raise ExecutionError('crucis.category_value_map_missing_or_ambiguous')
        level_maps[entry['key']] = {e['to'][0]['key']: e['from'][0]['key'] for e in candidates[0]['payload']['entries']}
    return {'variables': {e['to'][0]['key']: e['from'][0]['key'] for e in m['entries']}, 'values': level_maps}


def _document(plan, context):
    document = plan['document']
    if document['disposition'] != 'one_by_policy': raise ExecutionError('crucis.supplement_forbidden')
    parts = document['condition_document']
    raw = records.artifact(parts['rendered_document'], context, parts['digest'])
    if len(raw) != int(parts['utf8_bytes']) or not 0 < len(raw) <= 16384:
        raise ExecutionError('crucis.supplement_size')
    try: text = raw.decode('utf-8')
    except UnicodeError as exc: raise ExecutionError('crucis.supplement_utf8') from exc
    if '\x00' in text: raise ExecutionError('crucis.supplement_nul')
    record = records.loads('AnalyticRecord', records.artifact(parts['record'], context))
    claim = records.loads('InterpretiveClaim', records.artifact(parts['interpretation'], context))
    if claim['record'] != parts['record'] or record['domain'] != plan['domain']['variables']:
        raise ExecutionError('crucis.record_interpretation_mismatch')
    resolver = records.resolver_for(context)
    translation = _domain(plan, resolver)
    for ref in record['qualification']:
        check, _ = _record(resolver, ref)
        result = check['payload'].get('result')
        if result != 'pass' and result != {'state': 'known', 'value': True, 'basis': []}:
            raise ExecutionError('crucis.analytic_record_qualification_unestablished')
    domain, _ = _record(resolver, record['domain'])
    keys = {m['key'] for m in domain['payload']['members']}
    if not {record['cause'], record['outcome']} <= keys:
        raise ExecutionError('crucis.record_variable_outside_domain')
    if record['intervention']['kind'] == 'all_other_endogenous_clamped':
        if {r['variable'] for r in record['intervention']['clamps']} != keys - {record['cause'], record['outcome']}:
            raise ExecutionError('crucis.incomplete_controlled_clamps')
    levels = translation['values']
    if not set(record['cause_values']) <= set(levels[record['cause']]) or record['outcome_event'] not in levels[record['outcome']]:
        raise ExecutionError('crucis.record_category_outside_domain')
    if any(c['value'] not in levels[c['variable']] for c in record['intervention'].get('clamps', [])):
        raise ExecutionError('crucis.clamp_category_outside_domain')
    from .stage_rendering import RENDERING, render_document
    if parts['rendering'] != RENDERING or raw != render_document(record, records.artifact(claim['text'], context),
            variables=translation['variables'], values=translation['values']).encode('utf-8'):
        raise ExecutionError('crucis.declared_rendering_mismatch')
    # The fallible treatment is deliberately not evaluated for causal truth here.
    return parts, raw, record, claim


class DeclaredStageDocumentRule:
    """Exact, pure scientific eligibility for one fixed stage-document channel."""
    def __init__(self, implementation, *, profile=None):
        self.implementation = copied_pin(implementation)
        self.profile = profile

    def check(self, request, context):
        try:
            if not isinstance(request, ScientificDeliveryRequest): raise ExecutionError('crucis.scientific_request_required')
            resolver = records.resolver_for(context)
            selected_records = records if self.profile is None else self.profile.records
            plan, stage = selected_records.validate('Plan', request.plan), selected_records.validate('StageBinding', request.stage)
            match = match_run(request.run, plan['native']['request'], plan['native']['attempt'], request.handoff, resolver)
            trial, tpid, condition, cpid, information, ipid = _channels(match, resolver)
            s = plan['scientific']
            for field, expected in (('task', trial['payload']['task']), ('condition', trial['payload']['condition'])):
                _same(resolver, expected, tpid, s[field])
            _same(resolver, condition['payload']['information'], cpid, s['information_policy'])
            if s['run'] != request.run or s['channel'] != request.channel or plan['native']['handoff'] != request.handoff or plan['native']['launch_intent'] != request.launch:
                raise ExecutionError('crucis.scientific_input_tuple_mismatch')
            channel, channel_pid = _record(resolver, request.channel)
            if not any(qualified(r, ipid) == request.channel for r in information['payload']['channels']['members']):
                raise ExecutionError('crucis.stage_channel_not_in_condition')
            value = channel['payload']
            if value['disposition'] not in ('permitted', 'required') or value['recipient']['state'] != 'known' or value['domain']['state'] != 'known' or value['payload_requirement']['state'] != 'known':
                raise ExecutionError('crucis.stage_channel_not_permitted')
            _same(resolver, value['recipient']['value'], channel_pid, plan['recipients']['document_store'])
            _same(resolver, value['domain']['value'], channel_pid, plan['domain']['variables'])
            _same(resolver, value['payload_requirement']['value'], channel_pid, s['payload_requirement'])
            schedule_ref, schedule = channel_schedule(channel, channel_pid, context, record_codec=selected_records)
            if schedule_ref != plan['launch_schedule']: raise ExecutionError('crucis.schedule_identity_mismatch')
            _schedule_equal(plan, schedule); _window_equal(plan, stage, schedule)
            if self.profile is None:
                _domain(plan, resolver)
                parts, raw, analytic, claim = _document(plan, context)
            else:
                self.profile.domain(plan, context)
                parts, raw, analytic, claim = self.profile.document(plan, context)
            requirement, rpid = _record(resolver, s['payload_requirement'])
            if [qualified(r, rpid) for r in requirement['payload']['subjects']] != [parts['rendered_document']]:
                raise ExecutionError('crucis.stage_payload_requirement_mismatch')
            comparison = records.typed(plan['comparison'], 'Comparison', context)
            expected = 'none_by_condition' if comparison['condition'] == 'B0' else 'one_by_policy'
            if comparison['route'] != 'declared_delivery_variant' or expected != plan['document']['disposition']:
                raise ExecutionError('crucis.route_condition_mismatch')
            # Payload occurrence IDs differ from typed wrapper IDs. Resolve the
            # actual reference regardless of whether labels happen to coincide.
            if selected_records.typed(stage['plan'], 'Plan', context) != plan: raise ExecutionError('crucis.stage_plan_mismatch')
            native_binding, nbpid = _record(resolver, plan['native']['binding'])
            _same(resolver, native_binding['payload']['request'], nbpid, plan['native']['request'])
            launch, lpid = _record(resolver, request.launch)
            if launch['payload']['operation'] != contract('s3.op.launch'):
                raise ExecutionError('crucis.original_launch_required')
            launch_binding, lbpid = resolver.record(launch['payload']['binding'], lpid)
            launch_roles = {r['role']: r['members']['members'] for r in launch_binding['payload']['roles']}
            for role, expected in (('request', plan['native']['request']), ('attempt', plan['native']['attempt']), ('scientific_binding', request.run)):
                members = launch_roles.get('s3.role.' + role, [])
                if len(members) != 1: raise ExecutionError('crucis.original_launch_binding_mismatch')
                _same(resolver, members[0], lbpid, expected)
            for field, right in (('attempt', plan['native']['attempt']), ('launch_intent', request.launch)):
                if stage[field] != right: raise ExecutionError('crucis.stage_native_binding_mismatch')
            if stage['observed_boundary'] != plan['stage']['boundary'] or stage['ordinal'] != plan['stage']['ordinal'] or stage['ordinal'] != '1':
                raise ExecutionError('crucis.unqualified_stage_occurrence')
            subject, subject_pid = _record(resolver, stage['native_subject'])
            _same(resolver, subject['payload']['origin_attempt'], subject_pid, stage['attempt'])
            association, apid = _record(resolver, stage['association'])
            if association['payload']['relation'] != 'supported' or not association['payload']['basis']:
                raise ExecutionError('crucis.native_association_unestablished')
            _same(resolver, association['payload']['attempt'], apid, stage['attempt'])
            _same(resolver, association['payload']['native_subject'], apid, stage['native_subject'])
            action, response = request.action, request.response
            if action.record['record_type'] != 's1.action_request' or response.record['record_type'] != 's1.action_response':
                raise ExecutionError('crucis.bridge_action_response_required')
            _same(resolver, action.record['payload']['attempt'], action.source_package, stage['attempt'])
            _same(resolver, action.record['payload']['requester'], action.source_package, plan['recipients']['bridge'])
            _same(resolver, action.record['payload']['endpoint'], action.source_package, plan['recipients']['endpoint'])
            _same(resolver, response.record['payload']['request'], response.source_package, qualified(action.reference, action.source_package))
            if response.record['payload']['response_state'] != 'returned' or [qualified(r, response.source_package) for r in response.record['payload']['content']] != [parts['rendered_document']]:
                raise ExecutionError('crucis.fixed_document_response_mismatch')
            endpoint, epid = _record(resolver, plan['recipients']['endpoint'])
            _same(resolver, endpoint['payload']['owner'], epid, plan['recipients']['document_store'])
            _verify_implementation(self.implementation)
            policy = CHANNEL_POLICY if self.profile is None else self.profile.policy
            return api.CallResult('completed', ScientificDeliveryMatch(input_tuple(request), policy,
                self.implementation.reference, stage['frontier'], s['condition'], TIMING))
        except ExecutionError as exc:
            return api.rejected(exc.code)


class ScientificChannelRegistry:
    def __init__(self, *, record_codecs=()):
        self._rules = {}
        codecs = {key(records.selected('Plan')): records}
        for selected in record_codecs:
            identity = key(selected.selected('Plan'))
            if identity in codecs: raise ExecutionError('crucis.duplicate_scientific_record_codec')
            codecs[identity] = selected
        self._record_codecs = codecs

    def _plan_records(self, ref, context):
        resolver = records.resolver_for(context)
        record, _ = _record(resolver, ref)
        selected = self._record_codecs.get(key(record['payload'].get('payload_contract')))
        if selected is None: raise ExecutionError('crucis.scientific_record_codec_unavailable')
        return selected

    def register(self, policy, implementation, rule):
        _verify_implementation(implementation)
        if list(inspect.signature(rule.check).parameters) != ['request', 'context']:
            raise ExecutionError('crucis.scientific_channel_signature')
        k = key(policy)
        if k in self._rules: raise ExecutionError('crucis.duplicate_scientific_channel')
        self._rules[k] = (copy.deepcopy(policy), copied_pin(implementation), rule)

    def check(self, request, context):
        policy = request.plan['policies']['scientific_rule']
        entry = self._rules.get(key(policy))
        if entry is None: raise ExecutionError('s3.scientific_followup_policy_unqualified')
        policy, implementation, rule = entry
        _verify_implementation(implementation)
        if request.plan['policies']['scientific_implementation'] != implementation.reference:
            raise ExecutionError('crucis.scientific_implementation_mismatch')
        result = rule.check(request, context)
        expected = ScientificDeliveryMatch(input_tuple(request), policy, implementation.reference,
            request.stage['frontier'], request.plan['scientific']['condition'], TIMING)
        if not isinstance(result, api.CallResult) or result.state != 'completed' or result.issues or result.effects or result.value != expected:
            raise ExecutionError('crucis.scientific_channel_match_unestablished')
        return result.value

    def delivery(self, binding, view, context):
        resolver = records.resolver_for(context)
        from .decisions import verify_input
        for source in binding.inputs.source_views:
            if resolver.view(source.package_id).source_bytes != source.source_bytes:
                raise ExecutionError('crucis.scientific_input_view_changed')
        for entry in binding.inputs.entries:
            verify_input(entry, context)
        pid = binding.context['package_id']
        parameters = {p['key']: p['value'] for p in binding.record['payload']['parameters']}
        validity_ref = parameters['validity']['value']
        validity = resolver.payload(validity_ref, pid, context.registry.payloads)
        selected_records = self._plan_records(validity['scientific_plan'], context)
        selected_records.validate('StageActionValidity', validity)
        plan = selected_records.typed(validity['scientific_plan'], 'Plan', context)
        stage = selected_records.typed(validity['stage_binding'], 'StageBinding', context)
        if stage['plan'] != validity['scientific_plan']: raise ExecutionError('crucis.stage_plan_mismatch')
        if plan['policies']['critical_extension'] != CRITICAL:
            raise ExecutionError('crucis.scientific_critical_contract_mismatch')
        root = root_of(view, resolver)
        _same(resolver, root['audience'], view.package_id, plan['recipients']['audience'])
        launch, launch_pid = _record(resolver, plan['native']['launch_intent'])
        _same_account_record(resolver, launch['payload']['account'], launch_pid, qualified(root['account'], view.package_id))
        _before_state(plan, stage, validity, context)
        roles = {r['role']: r['members']['members'] for r in binding.record['payload']['roles']}
        for role in ('decision', 'actions', 'responses', 'endpoint', 'presentations'):
            if len(roles.get('s3.role.' + role, [])) != 1: raise ExecutionError('crucis.single_document_bundle_required')
        actual = {'plan': validity['scientific_plan'], 'stage': validity['stage_binding']}
        critical = []
        from crucis_causal.connections.validation import content_bytes
        for source in (*[resolver.view(v.package_id) for v in binding.inputs.source_views], view):
            for item in (source.package, *source.records):
                for extension in item['extensions']:
                    if extension['contract'] == CRITICAL and 's3.op.deliver' in extension['critical_for']:
                        critical.append(codec.loads(content_bytes(extension['payload']), context.limits))
        if not critical or any(value != actual for value in critical): raise ExecutionError('crucis.scientific_critical_binding_missing')
        presentation, pp = resolver.record(roles['s3.role.presentations'][0], pid)
        p = presentation['payload']; document = plan['document'].get('condition_document')
        if document is None or p['state'] != 'permitted' or p['payload']['state'] != 'known' or p['payload']['value']['selector']['state'] != 'not_applicable':
            raise ExecutionError('crucis.stage_presentation_unestablished')
        _same(resolver, p['payload']['value']['artifact'], pp, document['rendered_document'])
        _same(resolver, p['recipient'], pp, plan['recipients']['document_store'])
        _same(resolver, p['attempt'], pp, plan['native']['attempt'])
        channel, _ = _record(resolver, plan['scientific']['channel'])
        if p['information_contract'] != channel['payload']['information']:
            raise ExecutionError('crucis.stage_information_contract_mismatch')
        if p['domain']['state'] != 'known': raise ExecutionError('crucis.stage_presentation_domain_unknown')
        _same(resolver, p['domain']['value'], pp, plan['domain']['variables'])
        entries = {e.role: e for e in binding.inputs.entries if e.role in ('s3.role.actions', 's3.role.responses')}
        request = ScientificDeliveryRequest(binding, plan, plan['scientific']['run'], plan['scientific']['channel'],
            plan['native']['handoff'], plan['native']['launch_intent'], stage, entries['s3.role.actions'], entries['s3.role.responses'])
        return self.check(request, context)


class DeclaredLaunchAdmission:
    """Pure launch evaluator for an explicitly scheduled native entry profile.

    This evaluator establishes its narrow prerequisite only. It refuses a request
    for additional claims rather than fabricating their evidence.
    """
    def __init__(self, entry_profile, *, profile=None):
        key(entry_profile)
        self.entry_profile = copy.deepcopy(entry_profile)
        self.profile = profile

    def evaluate(self, binding, requirement_context, frontier, read):
        try:
            if binding.record['payload']['operation'] != contract('s3.op.launch'):
                raise ExecutionError('crucis.launch_admission_operation')
            resolver = records.resolver_for(read)
            pid = binding.context['package_id']
            roles = {r['role']: r['members']['members'] for r in binding.record['payload']['roles']}
            def one(name):
                refs = roles.get('s3.role.' + name, [])
                if len(refs) != 1: raise ExecutionError('crucis.launch_identity_unestablished')
                record, owner = resolver.record(refs[0], pid)
                return qualified(refs[0], owner)
            run, request, attempt = one('scientific_binding'), one('request'), one('attempt')
            receipts = [(r, v.package_id) for v in binding.inputs.source_views for r in v.records
                if r['record_type'] == 's2.request_binding_receipt' and r['payload']['run']['target'] == run['target']
                and r['payload']['request']['target'] == request['target'] and r['payload']['attempt']['target'] == attempt['target']]
            if len(receipts) != 1: raise ExecutionError('crucis.launch_handoff_unestablished')
            receipt, hpid = receipts[0]
            match = match_run(run, request, attempt, reference(receipt['id'], receipt['record_type'], hpid), resolver)
            _, _, _, _, information, ipid = _channels(match, resolver)
            schedules = []
            for ref in information['payload']['channels']['members']:
                channel, cpid = resolver.record(ref, ipid)
                parameters = channel['payload']['parameters']
                if parameters:
                    selected_records = records if self.profile is None else self.profile.records
                    schedule_ref, schedule = channel_schedule(channel, cpid, read, record_codec=selected_records)
                    schedules.append((channel, cpid, schedule_ref, schedule))
            if len(schedules) != 1: raise ExecutionError('crucis.single_stage_schedule_required')
            channel, cpid, schedule_ref, schedule = schedules[0]
            if schedule['entry_profile'] != self.entry_profile: raise ExecutionError('crucis.native_entry_profile_mismatch')
            endpoint, epid = _record(resolver, schedule['stage_endpoint'])
            if channel['payload']['recipient']['state'] != 'known': raise ExecutionError('crucis.stage_recipient_unknown')
            _same(resolver, channel['payload']['recipient']['value'], cpid, qualified(endpoint['payload']['owner'], epid))
            if channel['payload']['domain']['state'] != 'known': raise ExecutionError('crucis.stage_domain_unknown')
            _same(resolver, channel['payload']['domain']['value'], cpid, schedule['domain']['variables'])
            if self.profile is None: _domain(schedule, resolver)
            else: self.profile.domain(schedule, read)
            disposition = schedule['document']['disposition']
            permitted = channel['payload']['disposition'] in ('permitted', 'required')
            if permitted != (disposition == 'one_by_policy') or channel['payload']['disposition'] == 'unresolved':
                raise ExecutionError('crucis.schedule_channel_disposition_mismatch')
            params = {p['key']: p['value'] for p in binding.record['payload']['parameters']}
            invocation = resolver.payload(params['invocation']['value'], pid, read.registry.payloads)
            if invocation.get('native_contract') != self.entry_profile or invocation.get('native', {}).get('schedule') != schedule_ref:
                raise ExecutionError('crucis.native_launch_schedule_mismatch')
            if invocation.get('recipient', {}).get('state') != 'known' or invocation['recipient']['value'] != schedule['entry_recipient']:
                raise ExecutionError('crucis.native_entry_recipient_mismatch')
            req, _ = _record(resolver, requirement_context)
            if req['payload']['requested_claims']['members']:
                raise ExecutionError('crucis.additional_launch_claims_unqualified')
            return api.RequirementEvaluation(requirement_context, (), (), (), frontier)
        except ExecutionError as exc:
            issue = api.Issue(exc.code, {'subjects': [], 'qualifiers': []}, ())
            return api.RequirementEvaluation(requirement_context, (), (), (issue,), frontier)


class ScientificCoordinator(Coordinator):
    """Explicit opt-in coordinator; all inherited live authority gates remain."""
    def __init__(self, rules=(), *, scientific_channels=None, **services):
        super().__init__(rules, **services)
        if scientific_channels is not None and not isinstance(scientific_channels, ScientificChannelRegistry):
            raise ExecutionError('crucis.scientific_registry_required')
        self.scientific_channels = scientific_channels

    def _evaluate(self, binding, view, read):
        token = _ACTIVE_READ.set(read)
        try: return super()._evaluate(binding, view, read)
        finally: _ACTIVE_READ.reset(token)

    def _scientific(self, binding, view, resolver):
        if binding.record['payload']['operation'] == contract('s3.op.deliver') and visible_scientific_followup(binding, view, resolver):
            if self.scientific_channels is None: raise ExecutionError('s3.scientific_followup_policy_unqualified')
            read = _ACTIVE_READ.get()
            if read is None: raise ExecutionError('crucis.scientific_read_context_required')
            self.scientific_channels.delivery(binding, view, read)
            return
        return super()._scientific(binding, view, resolver)
