"""Declared-document mechanics behind the existing one-use EffectDriver boundary.

DLV-08/09/10. The owning process explicitly supplies the transport. No grant,
issue permit, secret or callable is serialized to a worker. Physical channel
authentication/isolation is a separately qualified transport responsibility.
"""
import copy
import inspect

from . import api, codec, stage_records as records
from .coordinator import read_with, typed_document
from .drivers import _capture
from .effects import EffectDriver, EffectMethod, capture_reply_problem
from .journal import resolve_binding
from .model import Builder, ExecutionError, canonical, contract, identity, index, known, not_applicable, number, qualified, reference, scope, unknown
from .registry import supplied_callable, callable_value, _verify_implementation
from .scientific_channels import ScientificChannelRegistry
from .stage_boundary import appended, decode_before
from .stage_receiver import PROFILE as RECEIVER

QUERY = {'name': 'crucis.declared_stage_document.insertion_query', 'version': records.VERSION}
CHANNEL = {'name': 'crucis.declared_stage_document.owned_control', 'version': records.VERSION}
OUTPUT = {'name': 'crucis.declared_stage_document.delivery_evidence', 'version': records.VERSION}


def insertion_query(value):
    if not isinstance(value, dict) or set(value) != {'contract', 'plan', 'stage', 'delivery_command'} or value['contract'] != QUERY:
        raise ExecutionError('crucis.insertion_query_grammar')
    for field, expression in (('plan', 'KnownRef(typed_payload)'), ('stage', 'KnownRef(typed_payload)'), ('delivery_command', 'KnownRef(effect_command)')):
        records.validate_value(value[field], expression)
        if value[field]['binding'] != 'external': raise ExecutionError('crucis.qualified_receiver_query_required')
    return copy.deepcopy(value)


class LocalStageTransport:
    """Actual in-process binding; not a physical worker/channel qualification."""
    def __init__(self, receiver, channel): self.receiver, self.channel = receiver, channel
    def insert(self, command, stage, before, document):
        if stage['stage_occurrence'] != self.receiver.before['stage_occurrence'] or before != self.receiver.before:
            raise ExecutionError('crucis.receiver_transport_stage_mismatch')
        return canonical(self.receiver.insert_document_once(self.channel, command, document))
    def lookup(self, command, stage):
        if stage['stage_occurrence'] != self.receiver.before['stage_occurrence']:
            raise ExecutionError('crucis.receiver_transport_stage_mismatch')
        return canonical(self.receiver.lookup_insertion(self.channel, command))
    def __reduce__(self): raise TypeError('Actual channel binding cannot be serialized')


class StageBroker:
    def __init__(self, component, implementation, boundary, receiver, scientific_channels, transport, clock):
        if not isinstance(scientific_channels, ScientificChannelRegistry): raise ExecutionError('crucis.scientific_channel_registry_required')
        for method, names in ((transport.insert, ['command', 'stage', 'before', 'document']), (transport.lookup, ['command', 'stage'])):
            if list(inspect.signature(method).parameters) != names: raise ExecutionError('crucis.stage_transport_signature')
        if list(inspect.signature(callable_value(clock)).parameters): raise ExecutionError('crucis.stage_broker_clock_signature')
        _verify_implementation(implementation)
        self.component, self.implementation = copy.deepcopy(component), implementation
        self.scientific_channels, self.transport, self.clock = scientific_channels, transport, clock
        methods = tuple(EffectMethod(contract(op), supplied_callable(self.prepare), supplied_callable(self.execute), OUTPUT)
            for op in ('s3.op.deliver', 's3.op.lookup_delivery'))
        self.driver = EffectDriver(component, implementation, boundary, receiver, CHANNEL, methods)

    def install(self, registry):
        registry.payloads.register(QUERY, insertion_query)
        self.driver.install(registry)

    def _delivery(self, binding, context):
        source = next(v for v in context.views if v.package_id == binding.context['package_id'])
        self.scientific_channels.delivery(binding, source, context)
        resolver = records.resolver_for(context)
        parameters = {p['key']: p['value'] for p in binding.record['payload']['parameters']}
        validity = resolver.payload(parameters['validity']['value'], source.package_id, context.registry.payloads)
        return validity['scientific_plan'], validity['stage_binding']

    def _preflight_capture(self, plan_ref, stage_ref, context):
        selected_records = self.scientific_channels._plan_records(plan_ref, context)
        plan = selected_records.typed(plan_ref, 'Plan', context)
        stage = selected_records.typed(stage_ref, 'StageBinding', context)
        before = decode_before(records.artifact(stage['before_state'], context))
        parts = plan['document'].get('condition_document')
        if parts is None: raise ExecutionError('crucis.stage_broker_document_forbidden')
        document = records.artifact(parts['rendered_document'], context, parts['digest']).decode('utf-8')
        after = {**before, 'documents': before['documents'] + [document]}
        appended(before, after, document)
        # A known local receipt must fit the actual supplied wire limits before
        # mutation. UUID-qualified effect-command refs have the same byte extent.
        prospective = {'contract': RECEIVER, 'classification': 'positive', 'command': before['original_launch'],
            'stage_occurrence': before['stage_occurrence'], 'mutation': 'one_append_observed',
            'before': before, 'after': after, 'advancement': 'still_paused'}
        if len(canonical(prospective)) > int(context.limits.max_scalar_utf8_bytes):
            raise ExecutionError('crucis.stage_receipt_not_representable')

    def prepare(self, binding, inputs, context):
        selected = binding.record['payload']['operation']['name']
        if selected == 's3.op.deliver':
            plan, stage = self._delivery(binding, context)
            self._preflight_capture(plan, stage, context)
            return {'plan': plan, 'stage': stage, 'original_command': None}
        if selected != 's3.op.lookup_delivery': raise ExecutionError('crucis.stage_broker_operation')
        resolver = records.resolver_for(context); pid = binding.context['package_id']
        params = {p['key']: p['value'] for p in binding.record['payload']['parameters']}
        query_record, _ = resolver.record(params['query']['value'], pid)
        if query_record['payload']['payload_contract'] != QUERY or params['receipt_contract']['value'] != RECEIVER:
            raise ExecutionError('crucis.insertion_query_contract')
        query = insertion_query(resolver.payload(params['query']['value'], pid, context.registry.payloads))
        roles = {r['role']: r['members']['members'] for r in binding.record['payload']['roles']}
        if len(roles['s3.role.delivery_command']) != 1 or qualified(roles['s3.role.delivery_command'][0], pid) != query['delivery_command']:
            raise ExecutionError('crucis.insertion_query_original_command')
        command, cpid = resolver.record(query['delivery_command'], pid)
        if command['record_type'] != 's3.effect_command' or command['payload']['operation'] != contract('s3.op.deliver'):
            raise ExecutionError('crucis.insertion_query_not_delivery')
        original = resolve_binding(command['payload']['binding'], cpid, resolver)
        plan, stage = self._delivery(original, context)
        if (plan, stage) != (query['plan'], query['stage']): raise ExecutionError('crucis.insertion_query_stage_changed')
        prior = {r['role']: r['members']['members'] for r in original.record['payload']['roles']}
        for role in ('s3.role.actions', 's3.role.endpoint'):
            if [qualified(r, pid) for r in roles[role]] != [qualified(r, original.context['package_id']) for r in prior[role]]:
                raise ExecutionError('crucis.insertion_query_scope_changed')
        return {'plan': plan, 'stage': stage, 'original_command': query['delivery_command']}

    def execute(self, call):
        arguments = call.invocation
        if set(arguments) != {'plan', 'stage', 'original_command'}: raise ExecutionError('crucis.stage_broker_arguments')
        selected_records = self.scientific_channels._plan_records(arguments['plan'], call.context.read)
        plan = selected_records.typed(arguments['plan'], 'Plan', call.context.read)
        stage = selected_records.typed(arguments['stage'], 'StageBinding', call.context.read)
        before = decode_before(records.artifact(stage['before_state'], call.context.read))
        parts = plan['document'].get('condition_document')
        if parts is None or plan['document']['disposition'] != 'one_by_policy': raise ExecutionError('crucis.stage_broker_document_forbidden')
        document = records.artifact(parts['rendered_document'], call.context.read, parts['digest']).decode('utf-8')
        command = arguments['original_command'] or call.request.command
        try:
            if call.request.binding.record['payload']['operation'] == contract('s3.op.deliver'):
                if arguments['original_command'] is not None: raise ExecutionError('crucis.delivery_original_command_mismatch')
                raw = self.transport.insert(command, stage, before, document)
            else:
                if arguments['original_command'] is None: raise ExecutionError('crucis.lookup_original_command_missing')
                raw = self.transport.lookup(command, stage)
        except Exception as exc:
            code = exc.code if isinstance(exc, ExecutionError) else 'crucis.stage_transport_unconfirmed'
            if type(getattr(exc, 'raw', None)) is bytes:
                return capture_reply_problem(call, exc.raw, code)
            return api.rejected(code, scope(command))
        if type(raw) is not bytes or len(raw) > 2 * 1048576 + 131072:
            return api.rejected('crucis.stage_reply_extent_unqualified', scope(command))
        try:
            value = codec.loads(raw, call.context.read.limits)
            positive = value.get('classification') == 'positive'
            if positive:
                fields = {'contract', 'classification', 'command', 'stage_occurrence', 'mutation', 'before', 'after', 'advancement'}
                if set(value) != fields or value['contract'] != RECEIVER or value['command'] != command or value['stage_occurrence'] != stage['stage_occurrence'] or value['mutation'] != 'one_append_observed' or value['advancement'] != 'still_paused' or value['before'] != before:
                    raise ExecutionError('crucis.stage_positive_receipt_binding')
                appended(before, value['after'], document)
            elif not isinstance(value, dict) or set(value) != {'classification', 'command', 'reason'} or value['classification'] != 'unknown' or value['command'] != command or value['reason'] not in ('no_receipt', 'applying_fence_without_receipt'):
                raise ExecutionError('crucis.stage_unknown_receipt_binding')
            return self._frame(call, arguments, plan, stage, command, raw, value, positive)
        except Exception as exc:
            code = exc.code if isinstance(exc, ExecutionError) else 'crucis.stage_reply_unqualified'
            return capture_reply_problem(call, raw, code)

    def _frame(self, call, arguments, plan, stage, command, raw, value, positive):
        read = call.context.read
        artifact, captured = _capture(raw, RECEIVER, read.views)
        read = read_with(read, captured, self.implementation.source_view)
        before_ref, before_capture = _capture(canonical(value['before']), stage['before_state_contract'], read.views) if positive else (None, None)
        after_ref, after_capture = _capture(canonical(value['after']), stage['before_state_contract'], read.views) if positive else (None, None)
        if positive: read = read_with(read, before_capture, after_capture)
        reading = callable_value(self.clock)()
        if not isinstance(reading, api.ClockReading) or reading.value['state'] != 'known':
            raise ExecutionError('crucis.stage_observation_clock_unestablished')
        b = Builder('Observed declared-document delivery', implementation=known({'artifact': self.implementation.reference, 'selector': self.implementation.selector}))
        frontier = b.add('frontier', {'local_records': index([artifact]), 'source_positions': index(),
            'selection_rule': {'name': 'crucis.declared_stage_document.receiver_reply_cutoff', 'version': records.VERSION}})
        source = {'producer': qualified(b.producer, b.package_id), 'implementation': self.implementation.reference,
            'basis': [artifact, arguments['stage'], command], 'basis_kind': 'observed'}
        observations = []
        selected_records = self.scientific_channels._plan_records(arguments['plan'], read)
        for facet, result in (('mutation', 'one_append_observed' if positive else 'unconfirmed'),
                ('receiver_commit', 'committed' if positive else 'unconfirmed')):
            body = {'id': identity(), 'contract': selected_records.selected('DeliveryObservation'), 'source': source,
                'plan': arguments['plan'], 'stage_binding': arguments['stage'],
                'command': {'state': 'known', 'value': command, 'basis': [artifact]}, 'facet': facet,
                'result': {'state': 'known', 'value': result, 'basis': [artifact]},
                'before_state': {'state': 'known', 'value': before_ref, 'basis': [artifact]} if positive else {'state': 'unknown', 'reason': 'unconfirmed', 'basis': [artifact]},
                'after_state': {'state': 'known', 'value': after_ref, 'basis': [artifact]} if positive else {'state': 'unknown', 'reason': 'unconfirmed', 'basis': [artifact]},
                'receiver_receipt': {'state': 'known', 'value': artifact, 'basis': [artifact]},
                'observed_frontier': qualified(frontier, b.package_id), 'observed_at': reading.value['value'],
                'occurrence_time': {'state': 'unknown', 'reason': 'native_time_not_qualified', 'basis': [artifact]}, 'revises': []}
            selected_records.validate('DeliveryObservation', body)
            ref, store = typed_document(b, selected_records.selected('DeliveryObservation'), body)
            read = read_with(read, store); observations.append(ref)
        exposure = []
        if positive and arguments['original_command'] is None:
            for facet in ('transmitted', 'delivered'):
                exposure.append(b.add('exposure_entry', {'scope': scope(command), 'owner': plan['recipients']['bridge'],
                    'recipient': plan['recipients']['document_store'], 'information': index([plan['document']['condition_document']['rendered_document']]),
                    'facet': facet, 'extent': known(number('1')),
                    'policy': {'name': 'crucis.declared_stage_document.receiver_observed_document_count', 'version': records.VERSION},
                    'basis': [artifact], 'revises': []}))
        # Lookup adds observations of the original occurrence, never another
        # transmission count. Prompt access/use and API charges are not inferred.
        audience = plan['recipients']['audience']
        root = b.add('projection_view', {'view_role': 'audience_projection', 'audience': audience,
            'projection_contract': OUTPUT, 'members': index([*observations, *exposure, frontier, artifact]), 'claims': index(), 'limits': index()})
        view = codec.parse_snapshot(codec.dumps(b.package(root, read.views), read.limits), read.limits)
        codec.Resolver((*read.views, view), limits=read.limits).closure(view.package_id)
        delta = api.RecordDelta(records=view.records, dependencies=(*read.views, view))
        result = api.DriverEvidence(reference(call.request.binding.record['id'], 'operation_binding', call.request.binding.context['package_id']),
            delta, index([stage['native_subject']]), index([qualified(r, view.package_id) for r in observations]), index(), ())
        effect = api.EffectBoundary(call.request.command, 'crossed', known(True), (artifact,), call.transmission)
        return api.CallResult('completed' if positive else 'partial', result, records=delta,
            issues=() if positive else (api.Issue('crucis.delivery_effect_unresolved', scope(command), (artifact,)),), effects=(effect,))
