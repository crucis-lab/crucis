"""Hand-specified protocol fixtures, never a native scientific run or SCM draw."""
import copy
from dataclasses import replace
import io
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import declared_stage_case as case
import declared_scope_case as scopes
from test_audit_execution_wire import implementation
from crucis_causal.connections.model import Builder as B1, contract as c1, source as source1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import api, codec, stage_records as records
from crucis_causal.execution.coordinator import typed_document
from crucis_causal.execution.model import Builder, canonical, identity, index, known, not_applicable, qualified, scope, unknown
from crucis_causal.execution.model import digest
from crucis_causal.experiments.model import contract as c2, source as source2
from crucis_causal.systems.copilot_objects import MATRIX_METADATA, SELECTED_LOCAL
from crucis_causal.systems.copilot_interpretation import CONVERTED
from crucis_causal.measurement import declared_assessment as assessment


def npy(matrix):
    out = io.BytesIO(); np.save(out, np.asarray(matrix), allow_pickle=False)
    return out.getvalue()


class Fixture:
    def __init__(self, *, matrix=None, order=None, capture='complete', modes=('direct_positive', 'closed_negative'), local=None, case_value=None, initial_ingress=True, scope_capture=None):
        # An explicitly supplied, already-bound logical execution preserves its
        # original case/condition/attempt identities across package controls.
        self.x = x = case_value if case_value is not None else case.bind_stage(case.build())
        self.captured = (scope_capture or scopes.capture)(x)
        x.all_views[self.captured.artifact_view.package_id] = self.captured.artifact_view
        self.pin = implementation(Path(assessment.__file__).read_bytes())
        self.add(self.pin.source_view)
        self.profile = assessment.PROFILES['I3' if local is not None else 'I2']
        self.decoder = SELECTED_LOCAL if local is not None else CONVERTED
        b = B1('Hand-specified output and observed ingress; no native execution')
        if matrix is None:
            matrix = np.zeros((5, 5), dtype=np.int64); matrix[4, 0] = 1
        order = order or [f'V{i}' for i in range(1, 6)]
        derived = []
        if local is None:
            raw = npy(matrix)
            artifact = capture_bytes(b, raw, format_contract=c1('npy'))
            metadata = {'contract': MATRIX_METADATA, 'artifact': qualified(artifact, b.package_id),
                'decoder': self.decoder, 'order': order, 'dtype': str(np.asarray(matrix).dtype)}
            meta = capture_bytes(b, canonical(metadata), format_contract=MATRIX_METADATA)
        else:
            for label in ('request', 'response', 'parsed'):
                r = capture_bytes(b, label.encode(), format_contract=c1('text')); derived.append(qualified(r, b.package_id))
            value = {'contract': SELECTED_LOCAL, 'left': 'V1', 'right': 'V5', 'token': local,
                **dict(zip(('request', 'response', 'parsed'), derived))}
            artifact = capture_bytes(b, canonical(value), format_contract=SELECTED_LOCAL)
            meta = artifact
        output = b.output('native_report', {'type_claim': known(self.decoder),
            'payload': {'artifact': artifact, 'selector': not_applicable()}, 'interpretation_gap': []},
            subjects=[x.attempt], evidence=[artifact], native_producer=x.native_entry)
        presentation = b.add('presentation', {'information_contract': {'name': 'crucis.initial_cue', 'version': '0.1.0-proposal.1'},
            'payload': known({'artifact': x.document['condition_document']['rendered_document'], 'selector': not_applicable()}),
            'endpoint': not_applicable(), 'domain': known(x.domain['variables']), 'schema': not_applicable(),
            'recipient': x.native_entry, 'state': 'delivered', 'attempt': x.attempt, 'source': source1('observed')}) if initial_ingress else None
        view = self.add(case.frame1(b, [output, *([presentation] if presentation else [])], tuple(x.all_views.values())))
        self.artifact, self.output = [qualified(r, view.package_id) for r in (artifact, output)]
        self.ingress = qualified(presentation, view.package_id) if presentation else None
        self.native_value = {'id': identity(), 'contract': records.selected('NativeObject'),
            'source': {**x.source, 'basis': [x.handoff]}, 'output': self.output, 'artifact': self.artifact,
            'attempt': x.attempt, 'stage': x.plan['comparison'] and {'name': 'crucis.fixture.graph_return', 'version': records.VERSION},
            'domain': x.domain['variables'], 'mapping': x.domain['variable_map'], 'native_family': self.decoder,
            'capture': capture, 'capture_basis': [qualified(meta, view.package_id)], 'derived_from': derived,
            'family_assurance': {'state': 'unknown', 'reason': 'no_class_lift', 'basis': []}}
        self.native = self.typed('NativeObject', self.native_value)
        frontier_b = Builder('Complete selected protocol cutoff')
        frontier = frontier_b.add('frontier', {'local_records': index([*([self.ingress] if self.ingress else []), self.native]),
            'source_positions': index(), 'selection_rule': {'name': 'crucis.fixture.fixed_cutoff', 'version': records.VERSION}})
        fv = self.add(case.frame3(frontier_b, self.projection(frontier_b, [frontier]), tuple(x.all_views.values())))
        self.frontier = qualified(frontier, fv.package_id)
        self.qualifications = self.qualify(modes)
        self.meanings = assessment.MeaningRegistry()
        self.meanings.register(assessment.MeaningProfile(self.profile, self.decoder, self.pin,
            self.qualifier, tuple(self.qualifications)))
        self.basis_value = {'id': identity(), 'contract': records.selected('EvidenceBasis'), 'source': x.source,
            'scope_kind': 'workflow_received', 'recipient': x.native_entry, 'frontier': self.frontier,
            'admitted_premises': [x.document['condition_document']['record']] if initial_ingress else [],
            'fallible_claims': [x.document['condition_document']['interpretation']] if initial_ingress else [],
            'delivery_observations': [], 'exclusions': [], 'audience': x.plan['recipients']['audience'],
            'policy': assessment.BASIS_POLICY, 'ingress_observations': [self.ingress] if self.ingress else []}
        self.basis = self.typed('EvidenceBasis', self.basis_value)

    def add(self, view):
        self.x.all_views[view.package_id] = view
        return view

    def typed(self, shape, body):
        selected_records = getattr(self.x, 'record_codec', records)
        selected_records.validate(shape, body)
        b = Builder('Synthetic exact ' + shape)
        ref, store = typed_document(b, selected_records.selected(shape), body)
        self.add(store)
        root = self.projection(b, [ref])
        v = self.add(case.frame3(b, root, tuple(self.x.all_views.values())))
        return qualified(ref, v.package_id)

    def projection(self, b, members):
        return b.add('projection_view', {'view_role': 'audience_projection', 'audience': self.x.plan['recipients']['audience'],
            'projection_contract': {'name': 'crucis.fixture.typed_projection', 'version': records.VERSION},
            'members': index(members), 'claims': index(), 'limits': index()})

    def qualify(self, modes):
        b = Builder('Explicit hand-specified meaning qualifications')
        component = b._records[b.producer['target']]['payload']
        component['implementation'] = known({'artifact': self.pin.reference, 'selector': not_applicable()})
        self.qualifier = qualified(b.producer, b.package_id)
        resolver = records.resolver_for(self.x.read())
        output, opid = resolver.record(self.output, self.output['package_id'])
        native_component, cpid = resolver.record(output['payload']['native_producer'], opid)
        native_impl = qualified(native_component['payload']['implementation']['value']['artifact'], cpid)
        refs = []
        for mode in modes:
            refs.append(b.add('assessment', {'question': assessment.MEANING_QUESTION,
                'scope': scope(self.output, self.x.domain['variables'], *self.x.questions),
                'result': known(True), 'basis': index([self.output, self.artifact, native_impl, self.pin.reference]),
                'frontier': self.frontier, 'procedure': assessment.MODES[mode], 'revises': [], 'conflicts_with': []}))
        if not refs:
            root = b.add('frontier', {'local_records': index(), 'source_positions': index(),
                'selection_rule': {'name': 'crucis.fixture.empty', 'version': records.VERSION}})
        else: root = refs[0]
        v = self.add(case.frame3(b, self.projection(b, refs or [root]), tuple(self.x.all_views.values())))
        return [qualified(r, v.package_id) for r in refs]

    def context(self, **kwargs):
        read = self.x.read()
        scope_context = self.captured.context
        values = dict(read=read, scopes=scope_context, comparison=self.x.plan['comparison'],
            audience=self.x.plan['recipients']['audience'], source={'producer': self.qualifier, 'implementation': self.pin.reference,
                'basis': [self.x.handoff], 'basis_kind': 'derived'}, frontier=self.frontier,
            occurrence=identity(), checks=(self.x.handoff,), implementations=(self.pin.reference,), meanings=self.meanings,
            plan=self.x.plan_ref, record_codec=getattr(self.x, 'record_codec', records))
        values.update(kwargs)
        return assessment.ProcedureContext(**values)

    def interpret(self, **kwargs):
        return assessment.Interpreter().interpret(self.native, self.captured.anchor, self.profile, self.context(**kwargs))

    def record_interpretation(self, result, edit=None):
        value = {'id': identity(), 'contract': records.selected('Interpretation'), 'source': self.context().source,
            'object': self.native, 'question_scope': self.captured.anchor, 'profile': self.profile,
            'native_decoder': self.decoder, 'common_reader': assessment.COMMON_READER,
            'implementations': [self.pin.reference], 'frontier': self.frontier, 'rows': list(result.rows),
            'checks': list(result.applicability_checks), 'holds': [], 'reassesses': []}
        if edit: edit(value)
        return self.typed('Interpretation', value)

    def references(self, *, warrant=('yes', 'no'), truth=('yes', 'no'), compatible=True, basis=None):
        """An explicitly installed manual fixture checker, not an SCM oracle."""
        basis = basis or self.basis
        checker_pin = implementation(Path(__file__).read_bytes())
        self.add(checker_pin.source_view)
        body = {'truth': dict(zip(('forward', 'reverse'), truth)),
            'warrant': dict(zip(('forward', 'reverse'), warrant)), 'compatible': compatible}
        b = B1('Independent literal expectations for protocol tests')
        artifact = capture_bytes(b, canonical(body), format_contract=c1('json'))
        view = self.add(case.frame1(b, [artifact])); proof = qualified(artifact, view.package_id)
        writer, d = case.s2writer((self.x.initial, view))
        with d.records.begin(d.author, d.clock) as tx:
            coverage = tx.add('coverage_spec', {'domain': known(self.x.domain['variables']), 'predicate': c2('crucis.direct_cause'),
                'parameters': [], 'extent': 'complete_for_scope', 'omission': c2('s2.asserted_absence'),
                'scope': scope(self.x.domain['variables']), 'source': source2(d.author)})
            definition = tx.add('reference_definition', {'reference_kind': c2('crucis.handworked_protocol_fixture'),
                'assertions': known(proof), 'domain': known(self.x.domain['variables']), 'applicability': [],
                'coverage': coverage, 'tier': known('T1'), 'parameters': [], 'source': source2(d.author)})
            tx.commit()
        frozen = writer.frozen([definition])
        for dependency in writer.base._views.values(): self.add(codec.parse_snapshot(dependency.source_bytes, case.L))
        tv = self.add(codec.parse_snapshot(frozen.source_bytes, case.L))
        truth_ref = qualified(definition, tv.package_id)
        policy = {'name': 'crucis.fixture.handworked_reference', 'version': records.SCOPE_VERSION}
        value = {'id': identity(), 'contract': records.selected('Warrant'), 'source': self.x.source,
            'question_scope': self.captured.anchor, 'model_class': proof, 'basis': basis,
            'reference_policy': policy, 'checker': checker_pin.reference,
            'rows': [{'key': k, 'disposition': v, 'proof_or_witnesses': [proof],
                'reason': {'state': 'known', 'value': 'handworked_protocol_expectation', 'basis': [proof]}} for k, v in body['warrant'].items()],
            'coverage': 'complete_for_scope', 'checks': [self.x.handoff]}
        warrant_ref = self.typed('Warrant', value)
        class ManualChecker:
            def check(checker, truth, warrant, basis, scope, context):
                if (truth, warrant, basis) != (truth_ref, warrant_ref, value['basis']):
                    raise assessment.ExecutionError('crucis.fixture.reference_tuple_mismatch')
                literal = records.codec.loads(records.artifact(proof, context.read), context.read.limits)
                return assessment.ReferenceMatch((truth, warrant, basis, digest(canonical(scope.anchor))),
                    tuple(literal['truth'].items()), tuple(literal['warrant'].items()), literal['compatible'], (proof,))
        registry = assessment.ReferenceRegistry(); registry.register(policy, checker_pin, ManualChecker())
        return SimpleNamespace(truth=truth_ref, warrant=warrant_ref, basis=basis, policy=policy,
            registry=registry, proof=proof, warrant_value=value)

    def prompt_basis(self, captures, *, admitted=False, wrong_after=False, keep_ingress=False):
        """Each literal is (document_in_capture, claimed_result, correct_recipient)."""
        refs = []
        presentations = []
        products = []
        for included, result, correct_recipient in captures:
            b = B1('Hand-specified complete prompt capture')
            document = records.artifact(self.x.document['condition_document']['rendered_document'], self.context().read).decode('utf-8')
            raw = canonical({'messages': [{'role': 'user', 'content': document if included else 'Other text'}]})
            artifact = capture_bytes(b, raw, format_contract=c1('json'))
            pr = b.add('presentation', {'information_contract': c1('crucis.fixture.prompt'),
                'payload': known({'artifact': artifact, 'selector': not_applicable()}), 'endpoint': not_applicable(),
                'domain': known(self.x.domain['variables']), 'schema': not_applicable(),
                'recipient': self.x.document_store if correct_recipient else self.x.native_entry,
                'state': 'delivered', 'attempt': self.x.attempt, 'source': source1('observed')})
            v = self.add(case.frame1(b, [artifact, pr], tuple(self.x.all_views.values())))
            artifact, pr = qualified(artifact, v.package_id), qualified(pr, v.package_id)
            presentations.append(pr)
            local = B1('Selected local object tied to this exact captured request')
            reply = capture_bytes(local, b'A', format_contract=c1('text'))
            parsed = capture_bytes(local, canonical({'selected': 'A'}), format_contract=c1('json'))
            reply, parsed = qualified(reply, local.package_id), qualified(parsed, local.package_id)
            packet = {'contract': SELECTED_LOCAL, 'left': 'V1', 'right': 'V5', 'token': 'A',
                'request': artifact, 'response': reply, 'parsed': parsed}
            selected = capture_bytes(local, canonical(packet), format_contract=SELECTED_LOCAL)
            output = local.output('native_report', {'type_claim': known(SELECTED_LOCAL),
                'payload': {'artifact': selected, 'selector': not_applicable()}, 'interpretation_gap': []},
                subjects=[self.x.attempt], evidence=[selected], native_producer=self.x.native_entry)
            lv = self.add(case.frame1(local, [output], tuple(self.x.all_views.values())))
            native_value = {**copy.deepcopy(self.native_value), 'id': identity(), 'native_family': SELECTED_LOCAL,
                'artifact': qualified(selected, lv.package_id), 'output': qualified(output, lv.package_id),
                'capture_basis': [artifact], 'derived_from': [artifact, reply, parsed]}
            products.append(self.typed('NativeObject', native_value))
            observed = {'id': identity(), 'contract': records.selected('DeliveryObservation'), 'source': self.x.source,
                'plan': self.x.plan_ref, 'stage_binding': self.x.stage_ref,
                'command': {'state': 'unknown', 'reason': 'protocol_fixture', 'basis': []}, 'facet': 'prompt_reach',
                'result': {'state': 'known', 'value': result, 'basis': [pr]},
                'before_state': {'state': 'unknown', 'reason': 'not_captured', 'basis': []},
                'after_state': {'state': 'known', 'value': self.artifact if wrong_after else artifact, 'basis': [pr]},
                'receiver_receipt': {'state': 'unknown', 'reason': 'not_a_mutation', 'basis': []},
                'observed_frontier': self.frontier, 'observed_at': case.time_at(8),
                'occurrence_time': {'state': 'known', 'value': case.time_at(7), 'basis': [pr]}, 'revises': []}
            refs.append(self.typed('DeliveryObservation', observed))
        b = Builder('Selected later cutoff with complete prompt receipts')
        f = b.add('frontier', {'local_records': index([*refs, *presentations, *products, self.ingress]),
            'source_positions': index(), 'selection_rule': {'name': 'crucis.fixture.later_cutoff', 'version': records.VERSION}})
        v = self.add(case.frame3(b, self.projection(b, [f]), tuple(self.x.all_views.values())))
        frontier = qualified(f, v.package_id)
        value = {**copy.deepcopy(self.basis_value), 'id': identity(), 'scope_kind': 'recipient_visible',
            'recipient': self.x.document_store, 'frontier': frontier, 'delivery_observations': refs,
            'admitted_premises': list(self.basis_value['admitted_premises']) if admitted else [],
            'ingress_observations': [self.ingress] if keep_ingress else []}
        product = {'state': 'known', 'value': products[0], 'basis': [products[0]]} if len(products) == 1 else {
            'state': 'unknown', 'reason': 'selected_request_unestablished', 'basis': products}
        return self.typed('EvidenceBasis', value), frontier, product
