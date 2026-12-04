"""Actual S3 delivery authority over imported synthetic stage metadata.

The original launch/stage observations remain hand-specified protocol evidence.
This helper qualifies new delivery effects, not native launch or causal behavior.
"""
from dataclasses import replace
import inspect
from pathlib import Path

import declared_stage_case as case
from test_audit_execution_wire import implementation
from test_audit_declared_stage_receiver import Memory
from crucis_causal.execution import api, codec, stage_records as records, stage_broker
from crucis_causal.execution.authority import DriverBoundary
from crucis_causal.execution.coordinator import AdmissionRule, OwnerAllocation, read_with, relocate, root_of, typed_document
from crucis_causal.execution.journal import Journal, resolve_binding
from crucis_causal.execution.model import Builder, contract, identity, index, known, number, qualified, reference
from crucis_causal.execution.owners import LocalOwner
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.scientific_channels import CHANNEL_POLICY, DeclaredStageDocumentRule, ScientificChannelRegistry, ScientificCoordinator
from crucis_causal.execution.stage_receiver import StageAccessor, StageReceiver


def eligible(binding, requirement_context, frontier, read):
    return api.RequirementEvaluation(requirement_context, (), (), (), frontier)


class FixedClock:
    def __init__(self, memory): self.memory = memory
    def now(self, context): return api.CallResult('completed', self.memory.clock())


class Environment:
    def __init__(self, root, *, transport_factory=None, case_value=None):
        self.x = x = case.bind_stage(case.build()) if case_value is None else case_value
        self.pin = implementation(Path(stage_broker.__file__).read_bytes())
        x.all_views[self.pin.source_view.package_id] = self.pin.source_view
        self.accessor_pin = implementation(Path(inspect.getsourcefile(Memory)).read_bytes())
        x.all_views[self.accessor_pin.source_view.package_id] = self.accessor_pin.source_view
        actor = Builder('Actual guarded broker fixture', implementation=known({'artifact': self.pin.reference, 'selector': self.pin.selector}))
        actor_root = actor.add('projection_view', {'view_role': 'audience_projection', 'audience': x.plan['recipients']['audience'],
            'projection_contract': contract('crucis.fixture.actual_broker'), 'members': index([actor.producer]), 'claims': index(), 'limits': index()})
        actor_view = case.frame3(actor, actor_root, tuple(x.all_views.values()))
        x.all_views[actor_view.package_id] = actor_view
        self.component = qualified(actor.producer, actor_view.package_id)
        read = x.read(); resolver = records.resolver_for(read)
        original_root = root_of(x.view, resolver)
        self.account = qualified(original_root['account'], x.view.package_id)
        self.journal = Journal(root / 'journal')
        self.jctx = api.RuntimeContext(read, self.journal.control(self.account))
        # Import the complete supplied synthetic S3 history, preserving original
        # record identities. Journal-local account refs must have their actual
        # account/target records, not merely an external root-view dependency.
        historical = {}
        for view in read.views:
            if view.format['name'] != 's3.account_package': continue
            for record in view.records:
                if record['id'] in historical and historical[record['id']] != record:
                    raise AssertionError('Conflicting fixture history identity')
                historical[record['id']] = record
        adopted = self.journal.append(self.account, '0', identity(),
            api.CommitDelta(records=tuple(historical.values()), roots=tuple(x.view.package['roots']), dependencies=read.views), self.jctx)
        if adopted.state != 'completed': raise AssertionError(adopted.issues)
        self.head = adopted.value.head
        read = read_with(read, self.head.snapshot)
        self.owner = LocalOwner(root / 'owner', {'s3.fixture_work': {'unit': contract('fixture_unit'), 'capacity': number('100')}},
            native_operations=(contract('s3.op.deliver'), contract('s3.op.lookup_delivery')), ttl_ns='300000000000')
        with self.owner._db() as db:
            views = tuple(codec.parse_snapshot(bytes(r[0]), case.L) for r in db.execute('SELECT data FROM views'))
        read = read_with(read, *views)
        self.octx = api.RuntimeContext(read, self.owner.control(identity(), max_calls='1000'))
        self.allocation = OwnerAllocation('delivery', self.owner, self.octx,
            ({'resource': contract('s3.fixture_work'), 'unit': contract('fixture_unit'), 'quantity': number('1'),
                'aggregation': contract('s3.aggregation.replace_then_disjoint_members')},), contract('s3.owner.same_request_exact_replay'), '0')
        self.boundary = DriverBoundary(self.journal, self.jctx, ((self.owner, self.octx),))
        profile = getattr(x, 'scalar_profile', None)
        channels = ScientificChannelRegistry(record_codecs=() if profile is None else (profile.records,))
        channels.register(CHANNEL_POLICY if profile is None else profile.policy, x.pin,
            DeclaredStageDocumentRule(x.pin, profile=None if profile is None else profile.profile))
        self.memory = Memory(x.before)
        accessor = StageAccessor(self.accessor_pin, supplied_callable(self.memory.read), supplied_callable(self.memory.append), supplied_callable(self.memory.advance))
        self.receiver = StageReceiver(root / 'receiver.sqlite', x.before, x.schedule['bounds'], 'one_by_policy', accessor,
            supplied_callable(self.memory.guard), supplied_callable(self.memory.clock), create=True)
        self.channel = self.receiver.open_channel()
        self.transport = stage_broker.LocalStageTransport(self.receiver, self.channel)
        if transport_factory: self.transport = transport_factory(self.transport)
        self.broker = stage_broker.StageBroker(self.component, self.pin, self.boundary, x.document_store, channels,
            self.transport, supplied_callable(self.memory.clock))
        self.broker.install(x.registry)
        requirement, _ = resolver.record(x.launch_requirements, x.launch_requirements['package_id'])
        rule = AdmissionRule(requirement['payload']['catalog'], (contract('s3.op.deliver'), contract('s3.op.lookup_delivery')),
            self.pin, supplied_callable(eligible))
        self.coordinator = ScientificCoordinator((rule,), scientific_channels=channels)
        runtime = api.RuntimeContext(read, None)
        control = self.coordinator.bind(self.journal, self.jctx, self.journal, (self.allocation,), ('delivery',), runtime, runtime,
            known(case.time_at(30)), None)
        self.context = api.CoordinatorContext(read, self.journal, self.journal, {'delivery': self.owner}, x.registry.drivers,
            x.registry.decisions, control, FixedClock(self.memory), case.L)

    def request(self):
        payload = relocate(self.x.binding.record['payload'], self.x.view.package_id)
        return api.OperationRequest(contract('s3.op.deliver'), tuple(payload['roles']), tuple(payload['parameters']), identity())

    def include(self, *views): self.context = replace(self.context, read=read_with(self.context.read, *views))

    def plan(self, request=None):
        head = self.journal.head(self.account, self.jctx)
        if head.state != 'completed': raise AssertionError(head.issues)
        self.include(*head.records.dependencies, head.value.snapshot)
        return self.coordinator.plan(head.value.snapshot, request or self.request(), self.context.read)

    def admit(self, prepared, occurrence=None):
        self.include(*prepared.dependencies.views, prepared.source_view)
        binding = resolve_binding(prepared.binding, prepared.source_view.package_id, records.resolver_for(self.context.read))
        inspected = self.owner.inspect(binding, replace(self.octx, read=self.context.read))
        if inspected.state != 'completed': return inspected
        self.include(*inspected.records.dependencies, *inspected.value.evidence.dependencies)
        if inspected.value.revision['state'] != 'known': raise AssertionError('Owner revision is unresolved')
        allocation = replace(self.allocation, expected_revision=inspected.value.revision['value'],
            context=replace(self.octx, read=self.context.read))
        runtime = api.RuntimeContext(self.context.read, None)
        control = self.coordinator.bind(self.journal, self.jctx, self.journal, (allocation,), ('delivery',), runtime, runtime,
            known(case.time_at(30)), None)
        self.context = replace(self.context, control_capability=control)
        head = self.journal.head(self.account, self.jctx).value
        return self.coordinator.admit(prepared, head, self.context, occurrence or identity())

    def issue(self, admission, transmission=None):
        result = self.coordinator.issue(admission, self.context, transmission or identity())
        self.include(*result.records.dependencies)
        return result

    def lookup(self, command):
        b = Builder('Exact read-only insertion reconciliation query')
        query = {'contract': stage_broker.QUERY, 'plan': self.x.plan_ref, 'stage': self.x.stage_ref, 'delivery_command': command}
        ref, store = typed_document(b, stage_broker.QUERY, query)
        root = b.add('projection_view', {'view_role': 'audience_projection', 'audience': self.x.plan['recipients']['audience'],
            'projection_contract': contract('crucis.fixture.lookup'), 'members': index([ref]), 'claims': index(), 'limits': index()})
        self.include(store)
        view = case.frame3(b, root, self.context.read.views); self.include(view)
        prior = relocate(self.x.binding.record['payload'], self.x.view.package_id)
        roles = tuple([{'role': 's3.role.delivery_command', 'members': index([command])}] +
            [r for r in prior['roles'] if r['role'] in ('s3.role.actions', 's3.role.endpoint')])
        params = ({'key': 'query', 'value': known(qualified(ref, view.package_id))},
            {'key': 'receipt_contract', 'value': known(stage_broker.RECEIVER)})
        return api.OperationRequest(contract('s3.op.lookup_delivery'), roles, params, identity())
