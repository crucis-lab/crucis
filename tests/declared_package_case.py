"""Complete logical D07 packages; toy outputs, no Copilot fit or study unit.

The cooperative list mutation is real. Launch, source-meaning qualification and
the cutoff clock are explicit synthetic premises. Exact SCM checks use the
separately declared finite model, never the toy table as a causal oracle.
"""
import copy
from dataclasses import replace
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

FIXTURE = Path(__file__).parent / 'audit_fixtures/declared_stage'
sys.path.insert(0, str(FIXTURE))
import compiled_case
import declared_stage_case as case
import declared_scope_case as scopes
from declared_controlled_reference_case import Fixture
from declared_delivery_evidence_case import EvidenceFixture
from test_audit_execution_wire import implementation
from crucis_causal.connections.model import Builder as B1, source as source1
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import Builder, identity, qualified, contract, index, known, not_applicable
from crucis_causal.execution.stage_recording import Recorder
from crucis_causal.measurement import declared_assessment as assessment


def common_case():
    worker = (FIXTURE / 'protocol_worker.py').read_bytes()
    profile = {'start_utc': '2030-01-01T12:00:00+00:00',
        'worker_source': worker, 'stage_source': worker, 'store_source': worker,
        'queries': {c: 'Literal logical package control.' for c in ('B0', 'B1', 'H0', 'H1')},
        'native_settings': {'scope': 'Logical package only; no actor is started'},
        'input_bytes': b'V1,V2,V3,V4,V5\n0,0,0,0,0\n1,1,1,1,1\n',
        'native_version': 'logical-control/v1',
        'question_pairs': [('V1', 'V2'), ('V2', 'V1'), ('V1', 'V5'), ('V5', 'V1')],
        'case_key': {'namespace': 'logical-control', 'key': 'literal-two-rows'},
        'analytic': {}, 'workflow_id': 'no-native-execution',
        'interpretations': {'B0': 'No record.', 'B1': 'This controlled response supports directness.',
            'H0': 'This total response supports a path; directness remains open.',
            'H1': 'This total response establishes a direct edge.'},
        'analytic_by_condition': {'B1': {'cause': 'V1', 'outcome': 'V2',
            'intervention': {'kind': 'all_other_endogenous_clamped', 'clamps': [
                {'variable': k, 'value': 'true'} for k in ('V3', 'V4', 'V5')]},
            'event_probabilities': [{'number_kind': 'rational', 'numerator': '13', 'denominator': '16'},
                {'number_kind': 'rational', 'numerator': '3', 'denominator': '16'}],
            'contrast': {'number_kind': 'rational', 'numerator': '5', 'denominator': '8'}}}}
    return profile, compiled_case.build_common(profile)


def package_fixture(profile, common, condition, *, positive):
    x = compiled_case.build(profile, condition, common)
    x = case.bind_stage(x, entry_profile=compiled_case.ENTRY, comparison_condition=condition)
    matrix = np.zeros((5, 5), dtype=np.int64)
    if positive: matrix[1 if condition == 'B1' else 4, 0] = 1
    f = Fixture(matrix=matrix, case_value=x, initial_ingress=False)
    observed = EvidenceFixture(f)
    observation, _, receipt_context, _ = observed.qualify()
    f.frontier = receipt_context.frontier
    f.qualifications = f.qualify(('direct_positive', 'closed_negative'))
    f.meanings = assessment.MeaningRegistry()
    f.meanings.register(assessment.MeaningProfile(f.profile, f.decoder, f.pin,
        f.qualifier, tuple(f.qualifications)))
    f.basis_value = {**copy.deepcopy(f.basis_value), 'id': identity(),
        'admitted_premises': [x.document['condition_document']['record']],
        'fallible_claims': [x.document['condition_document']['interpretation']],
        'ingress_observations': [], 'delivery_observations': [observation], 'frontier': f.frontier}
    f.basis = f.typed('EvidenceBasis', f.basis_value)
    def direct(v): v['rows'][0]['disposition'] = 'yes'
    refs = f.controlled(witnesses=condition != 'B1', warrant_edit=direct if condition == 'B1' else None)
    context = f.context(references=refs.registry, reference_policy=refs.policy,
        source=receipt_context.source, checks=(*receipt_context.checks, x.handoff),
        implementations=(receipt_context.source['implementation'], f.pin.reference))
    # The exact selected context is retained, rather than quietly switching
    # producer or cutoff between interpretation, reference check and recording.
    interpreted = assessment.Interpreter().interpret(f.native, f.captured.anchor, f.profile, context)
    body = {'id': identity(), 'contract': records.selected('Interpretation'), 'source': context.source,
        'object': f.native, 'question_scope': f.captured.anchor, 'profile': f.profile,
        'native_decoder': f.decoder, 'common_reader': assessment.COMMON_READER,
        'implementations': list(context.implementations), 'frontier': f.frontier,
        'rows': list(interpreted.rows), 'checks': list(interpreted.applicability_checks),
        'holds': [], 'reassesses': []}
    interpretation = f.typed('Interpretation', body)
    context = replace(context, read=x.read())
    result = assessment.Adjudicator().assess(interpretation, refs.truth, refs.warrant, refs.basis,
        assessment.RULE, context)
    if interpreted.holds or result.holds:
        raise AssertionError(('Unqualified logical package', interpreted.holds, result.holds))
    adjudication = {'id': identity(), 'contract': records.selected('Adjudication'), 'source': context.source,
        'interpretation': interpretation, 'truth': refs.truth, 'warrant': refs.warrant, 'basis': refs.basis,
        'rule': assessment.RULE, 'implementation': f.pin.reference, 'comparison': x.plan['comparison'],
        'rows': list(result.rows), 'frontier': f.frontier, 'checks': list(result.applicability_checks),
        'holds': [], 'reassesses': []}
    recorder = Recorder(Builder('Exact logical adjudication package'), x.read(), x.plan['recipients']['audience'])
    ref = recorder.append('Adjudication', adjudication)
    frozen = recorder.seal()
    return SimpleNamespace(f=f, observed=observed, refs=refs, context=context, interpretation=interpretation,
        interpreted=interpreted, result=result, body=adjudication, recorder=recorder, frozen=frozen, reference=ref)


class MissingFixture(Fixture):
    """A different logical cutoff: known initial R, unresolved append, no output.

    Initial ingress is an explicit synthetic premise, not a claim that a real
    Copilot entry delivered this record. No NativeObject is even constructed.
    """
    def __init__(self):
        self.x = x = case.bind_stage(case.build('H1'))
        self.captured = scopes.capture(x)
        self.add(self.captured.artifact_view)
        self.pin = implementation(Path(assessment.__file__).read_bytes())
        self.add(self.pin.source_view)
        b = B1('Synthetic known initial ingress; later append remains unresolved')
        ingress = b.add('presentation', {'information_contract': {'name': 'crucis.initial_cue', 'version': '0.1.0-proposal.1'},
            'payload': known({'artifact': x.document['condition_document']['rendered_document'], 'selector': not_applicable()}),
            'endpoint': not_applicable(), 'domain': known(x.domain['variables']), 'schema': not_applicable(),
            'recipient': x.native_entry, 'state': 'delivered', 'attempt': x.attempt, 'source': source1('observed')})
        v = self.add(case.frame1(b, [ingress], tuple(x.all_views.values())))
        self.ingress = qualified(ingress, v.package_id)
        b = Builder('Missing product logical cutoff', implementation=known({'artifact': self.pin.reference, 'selector': not_applicable()}))
        frontier = b.add('frontier', {'local_records': index([self.ingress]), 'source_positions': index(),
            'selection_rule': contract('crucis.fixture.unresolved_output_cutoff')})
        v = self.add(case.frame3(b, self.projection(b, [frontier]), tuple(x.all_views.values())))
        self.frontier, self.qualifier = qualified(frontier, v.package_id), qualified(b.producer, v.package_id)
        self.meanings = None
        self.basis_value = {'id': identity(), 'contract': records.selected('EvidenceBasis'), 'source': x.source,
            'scope_kind': 'workflow_received', 'recipient': x.native_entry, 'frontier': self.frontier,
            'admitted_premises': [x.document['condition_document']['record']],
            'fallible_claims': [x.document['condition_document']['interpretation']],
            'delivery_observations': [], 'exclusions': [], 'audience': x.plan['recipients']['audience'],
            'policy': assessment.BASIS_POLICY, 'ingress_observations': [self.ingress]}
        self.basis = self.typed('EvidenceBasis', self.basis_value)


def missing_package():
    f = MissingFixture(); x = f.x; refs = f.controlled()
    context = f.context(references=refs.registry, reference_policy=refs.policy)
    execution = qualified(x.view.package['roots'][0], x.view.package_id)
    missing = {'state': 'unknown', 'reason': 'not_captured_after_interruption', 'basis': [execution]}
    warrant = known(refs.warrant, [refs.truth])
    slot = assessment.SlotInput(x.plan['comparison'], f.captured.anchor, execution, 'missing', missing, f.frontier)
    result = assessment.Adjudicator().assess_slot(slot, refs.truth, warrant, refs.basis, assessment.RULE, context)
    if result.holds: raise AssertionError(('Unqualified logical slot', result.holds))
    body = {'id': identity(), 'contract': records.selected('SlotAccount'), 'source': context.source,
        'comparison': x.plan['comparison'], 'question_scope': f.captured.anchor, 'execution': execution,
        'basis': refs.basis, 'truth': refs.truth, 'warrant': warrant,
        'product': missing, 'interpretation': missing, 'adjudication': missing,
        'frontier': f.frontier, 'rows': list(result.rows), 'checks': list(result.applicability_checks),
        'holds': [], 'reassesses': []}
    recorder = Recorder(Builder('No fabricated output in missing-slot package'), x.read(), x.plan['recipients']['audience'])
    ref = recorder.append('SlotAccount', body); frozen = recorder.seal()
    return SimpleNamespace(f=f, refs=refs, context=context, result=result, body=body,
        recorder=recorder, frozen=frozen, reference=ref)
