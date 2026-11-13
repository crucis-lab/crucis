"""D01 closed grammar, explicit registry and unchanged default holds (DLV-08/09)."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from crucis_causal.execution import api, codec, stage_records as records
from crucis_causal.execution.coordinator import Coordinator
from crucis_causal.execution.model import Builder, ExecutionError, canonical, contract, digest, identity, index, reference, scope, unknown
from crucis_causal.execution.registry import PayloadRegistry
from crucis_causal.execution.scientific_channels import (
    CHANNEL_POLICY, TIMING, ScientificChannelRegistry, ScientificCoordinator,
    ScientificDeliveryRequest, ScientificDeliveryMatch, input_tuple)
from test_audit_execution_wire import implementation


def ref(kind='s1.observation', name=None):
    return reference(str(uuid.uuid5(uuid.NAMESPACE_URL, name or identity())).replace('-5', '-4', 1), kind,
        'd620ef2a-3120-4e10-9725-1affc42ab693') if name else reference(identity(), kind, identity())


def source():
    return {'producer': ref('s1.component'), 'implementation': ref('s1.artifact_snapshot'),
        'basis': [ref()], 'basis_kind': 'observed'}


def time_value(minute=0):
    from crucis_causal.execution.model import known, number
    return {'time_type': 'utc_instant', 'value': '2026-11-12T12:%02d:00Z' % minute,
        'precision': 'second', 'clock': unknown(), 'uncertainty_seconds': known(number('0'))}


def analytic():
    return {'id': identity(), 'contract': records.selected('AnalyticRecord'), 'source': source(),
        'case_scope': ref('s2.requirement'), 'causal_class': ref('s2.requirement'), 'domain': ref('s1.domain'),
        'cause': 'V1', 'outcome': 'V3', 'cause_values': ['true', 'false'], 'outcome_event': 'true',
        'intervention': {'kind': 'all_other_endogenous_clamped', 'clamps': [
            {'variable': k, 'value': 'true'} for k in ('V2', 'V4', 'V5')]},
        'event_probabilities': [{'number_kind': 'rational', 'numerator': '19', 'denominator': '20'},
            {'number_kind': 'rational', 'numerator': '29', 'denominator': '100'}],
        'contrast': {'number_kind': 'rational', 'numerator': '33', 'denominator': '50'},
        'qualification': [ref('s2.assessment')], 'truth_role': 'admitted_analytic_premise'}


class StageRecordsTests(unittest.TestCase):
    def test_all_closed_schemas_compile(self):
        from jsonschema import Draft202012Validator
        self.assertEqual(len(records._catalog()['shapes']), 31)
        Draft202012Validator.check_schema({'$defs': records._definitions()})
        for name in records._catalog()['shapes']:
            self.assertEqual(records._validator(name).schema['$ref'], '#/$defs/' + name)

    def test_record_exact_interventions_and_closed_nested_objects(self):
        good = analytic()
        self.assertEqual(records.validate('AnalyticRecord', good), good)
        variants = []
        a = copy.deepcopy(good); a['intervention']['clamps'].append(a['intervention']['clamps'][0]); variants.append(a)
        a = copy.deepcopy(good); a['event_probabilities'][0]['numerator'] = '21'; variants.append(a)
        a = copy.deepcopy(good); a['contrast']['numerator'] = '34'; variants.append(a)
        a = copy.deepcopy(good); a['source']['undeclared'] = True; variants.append(a)
        a = copy.deepcopy(good); a['contract']['version'] = 'future'; variants.append(a)
        a = copy.deepcopy(good); a['cause_values'] = ['true', 'true']; variants.append(a)
        a = copy.deepcopy(good); a['domain']['binding'] = 'internal'; a['domain'].pop('package_id'); variants.append(a)
        for bad in variants:
            with self.subTest(value=bad), self.assertRaises(ExecutionError): records.validate('AnalyticRecord', bad)

    def test_duplicate_json_keys_nonfinite_nul_and_exact_values_reject(self):
        with self.assertRaises(ExecutionError): records.loads('FieldValue', b'{"variable":"x","variable":"y","value":"a"}')
        for bad in ({'variable': 'a\x00', 'value': 'b'}, {'variable': 'a', 'value': float('nan')}):
            with self.assertRaises((ExecutionError, ValueError)): records.validate('FieldValue', bad)
        for value in (True, 0.66, {'number_kind': 'int', 'text': True}):
            bad = analytic(); bad['contrast'] = value
            with self.assertRaises(ExecutionError): records.validate('AnalyticRecord', bad)
        for value in ({'number_kind': 'rational', 'numerator': '66', 'denominator': '100'},
                {'number_kind': 'int', 'text': '-0'}, {'number_kind': 'int', 'text': '0\n'}):
            bad = analytic(); bad['contrast'] = value
            with self.assertRaises(ExecutionError): records.validate('AnalyticRecord', bad)

    def test_observation_facets_and_missing_deciding_evidence(self):
        # Facet names cannot borrow a different facet's success token.
        self.assertNotIn('included_exactly', records._catalog()['facet_result_enums']['mutation'])
        a = {'id': identity(), 'contract': records.selected('DeliveryObservation'), 'source': source(),
            'plan': ref('s3.typed_payload'), 'stage_binding': ref('s3.typed_payload'),
            'command': {'state': 'unknown', 'reason': 'not_observed', 'basis': []}, 'facet': 'mutation',
            'result': {'state': 'known', 'value': 'one_append_observed', 'basis': [ref()]},
            'before_state': {'state': 'unknown', 'reason': 'not_observed', 'basis': []},
            'after_state': {'state': 'unavailable', 'reason': 'lost_capture', 'basis': [ref()]},
            'receiver_receipt': {'state': 'unknown', 'reason': 'not_observed', 'basis': []},
            'observed_frontier': ref('s3.frontier'), 'observed_at': time_value(),
            'occurrence_time': {'state': 'unknown', 'reason': 'not_observed', 'basis': []}, 'revises': []}
        records.validate('DeliveryObservation', a)
        for replacement in ({'state': 'known', 'value': 'included_exactly', 'basis': [ref()]},
                {'state': 'known', 'value': 'one_append_observed', 'basis': []}):
            with self.assertRaises(ExecutionError): records.validate('DeliveryObservation', {**a, 'result': replacement})

    def test_mask_partition_and_duplicate_keys(self):
        q, d = ref('s1.proposition'), ref('s1.proposition')
        c = {'id': identity(), 'contract': records.selected('Comparison'), 'source': source(),
            'source_case': ref('s2.case_revision'), 'trial': ref('s2.trial_slot'), 'source_block_key': 'block',
            'lineage': [ref()], 'condition': 'H1', 'route': 'stock_automatic', 'endpoint': contract('test.endpoint'),
            'questions': [q, d], 'primary_questions': [q], 'diagnostic_questions': [d],
            'weights_policy': {'state': 'unknown', 'reason': 'unregistered', 'basis': []},
            'cluster_policy': {'state': 'unknown', 'reason': 'unregistered', 'basis': []},
            'planned_arms': ['H0', 'H1'], 'baseline_sharing': 'none', 'missingness_policy': contract('test.keep_slots')}
        records.validate('Comparison', c)
        for bad in ({**c, 'diagnostic_questions': [q]}, {**c, 'questions': [q, q]}, {**c, 'primary_questions': []}):
            with self.assertRaises(ExecutionError): records.validate('Comparison', bad)

    def test_rendered_categories_and_names_follow_explicit_maps(self):
        from crucis_causal.execution.stage_rendering import render_document
        premise = analytic()
        names = {f'V{i}': f'N{i}' for i in range(1, 6)}
        values = {f'V{i}': {'true': '1', 'false': '0'} for i in range(1, 6)}
        rendered = render_document(premise, b'A fallible direct-effect interpretation.', variables=names, values=values)
        self.assertIn('outcome event N3=1', rendered)
        self.assertIn('set N1=1 gives probability 19/20', rendered)
        self.assertIn('setting N1=0 gives probability 29/100', rendered)
        self.assertIn('N2=1, N4=1, N5=1', rendered)
        self.assertNotIn('V1=', rendered)
        self.assertNotIn('reference_class', rendered)
        with self.assertRaises(ExecutionError): render_document(premise, b'comment', variables={}, values=values)

    def test_registration_requires_exact_signature_unique_policy_and_actual_pin(self):
        pin = implementation(b'D01 supplied policy fixture')
        class Rule:
            def check(self, request, context): return None
        r = ScientificChannelRegistry(); r.register(CHANNEL_POLICY, pin, Rule())
        with self.assertRaises(ExecutionError): r.register(CHANNEL_POLICY, pin, Rule())
        class Wrong:
            def check(self, request, context, extra=None): return None
        with self.assertRaises(ExecutionError): ScientificChannelRegistry().register(CHANNEL_POLICY, pin, Wrong())
        with self.assertRaises(ExecutionError): ScientificChannelRegistry().register(CHANNEL_POLICY, replace(pin, content_digest=digest(b'wrong')), Rule())

    def test_registry_rejects_issues_effects_and_changed_input_matches(self):
        pin = implementation(b'D01 exact tuple registry control')
        binding = api.ResolvedOperationBinding({'id': identity()}, {}, api.PinnedInputs((), ()))
        a = api.BoundInput('s3.role.actions', ref('s1.action_request'), {}, identity(), digest(b'a'))
        r = api.BoundInput('s3.role.responses', ref('s1.action_response'), {}, identity(), digest(b'r'))
        request = ScientificDeliveryRequest(binding,
            {'policies': {'scientific_rule': CHANNEL_POLICY, 'scientific_implementation': pin.reference},
             'scientific': {'condition': ref('s2.condition')}}, ref('s2.run_binding'), ref('s2.channel_binding'),
            ref('s2.request_binding_receipt'), ref('s3.effect_command'), {'frontier': ref('s3.frontier')}, a, r)
        expected = ScientificDeliveryMatch(input_tuple(request), CHANNEL_POLICY, pin.reference,
            request.stage['frontier'], request.plan['scientific']['condition'], TIMING)
        class Rule:
            def __init__(self, result): self.result = result
            def check(self, request, context): return self.result
        for result in (api.CallResult('completed', expected), api.CallResult('partial', expected, issues=(api.Issue('test.hold', scope(), ()),)),
                api.CallResult('completed', replace(expected, exact_input_tuple=())),
                api.CallResult('completed', expected, issues=(api.Issue('test.hold', scope(), ()),)),
                api.CallResult('completed', expected, effects=(object(),))):
            registry = ScientificChannelRegistry(); registry.register(CHANNEL_POLICY, pin, Rule(result))
            if result.state == 'completed' and result.value == expected and not result.issues and not result.effects:
                self.assertEqual(registry.check(request, None), expected)
            else:
                with self.assertRaises(ExecutionError): registry.check(request, None)

    def test_original_and_optin_without_registry_hold_visible_scientific_delivery(self):
        b = Builder('D01 default hold fixture')
        target = b.add('target', {'definition': contract('s3.scientific_execution'), 'scope': scope(), 'subjects': index(), 'requirements': index(), 'relations': index()})
        account = b.add('account', {'purpose': 'execute', 'target': target, 'related_accounts': index()})
        frontier = b.add('frontier', {'local_records': index([account, target]), 'source_positions': index(), 'selection_rule': contract('test.fixed')})
        audience = b.add('audience', {'purpose': contract('test.private'), 'recipients': index(), 'disclosure_policy': {'binding': 'unresolved', 'target_type': 's1.policy', 'reason': 's3.not_observed', 'evidence': [], 'source_labels': []}, 'authority': unknown()})
        requirements = b.add('requirement_context', {'catalog': contract('test.explicit'), 'requested_claims': index(), 'coverage': index()})
        disposition = b.add('disposition', {'kind': 'held', 'operations': index(), 'requirements': requirements, 'frontier': frontier, 'basis': []})
        root = b.add('account_view', {'account': account, 'view_role': 'full_account', 'audience': audience, 'frontier': frontier,
            'requirements': requirements, 'activities': index(), 'evidence': index(), 'assessments': index(), 'disposition': disposition,
            'obligations': index(), 'collections': index()})
        view = codec.parse_snapshot(codec.dumps(b.package(root), api.Limits()), api.Limits())
        resolver = codec.Resolver((view,), limits=api.Limits())
        binding = api.ResolvedOperationBinding({'payload': {'operation': contract('s3.op.deliver')}}, {'package_id': view.package_id}, api.PinnedInputs((), (view,)))
        for coordinator in (Coordinator(), ScientificCoordinator()):
            with self.assertRaisesRegex(ExecutionError, 'scientific_followup_policy_unqualified'):
                coordinator._scientific(binding, view, resolver)

    def test_decoders_are_optin_and_dont_install_a_scientific_rule(self):
        p = PayloadRegistry()
        self.assertFalse(p.supports(records.selected('Plan')))
        records.install(p)
        self.assertTrue(p.supports(records.selected('Plan')))
        for corrected in records.SCOPE_PAYLOADS:
            self.assertTrue(p.supports(records.selected(corrected)))
            self.assertFalse(p.supports({**records.selected(corrected), 'version': records.VERSION}))
        self.assertEqual(ScientificChannelRegistry()._rules, {})


if __name__ == '__main__': unittest.main()
