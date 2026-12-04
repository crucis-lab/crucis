"""D02 observed objects, meaning eligibility and received-evidence boundaries.

All outputs/qualifications are hand-specified protocol fixtures; no native run,
scientific oracle qualification, provider request or S7 certification occurs.
"""
import copy
from dataclasses import replace
import io
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
from declared_assessment_case import Fixture, npy
from crucis_causal.execution import api, stage_records as records
from crucis_causal.execution.model import ExecutionError, identity
from crucis_causal.measurement.declared_assessment import Interpreter, PROFILES, _basis, Adjudicator, SlotInput
from crucis_causal.measurement.direct_claims import RULE
from crucis_causal.systems.copilot_objects import matrix_bytes


class ObjectBytesTests(unittest.TestCase):
    def test_npy_layout_endianness_and_fortran_order_are_observed(self):
        for matrix in (np.array([[0, 1], [0, 0]], dtype='>i8'),
                np.asfortranarray(np.array([[0, 1], [0, 0]], dtype='i4'))):
            self.assertTrue(np.array_equal(matrix_bytes(npy(matrix)), matrix))

    def test_bad_header_object_bool_oversize_shape_and_trailing_bytes_reject(self):
        for raw in (b'not numpy', npy(np.zeros((1, 2))), npy(np.zeros((65, 65))),
                npy(np.zeros((2, 2), dtype=bool)), npy(np.zeros((2, 2))) + b'extra'):
            with self.subTest(size=len(raw)), self.assertRaises(ExecutionError): matrix_bytes(raw)
        stream = io.BytesIO(); np.save(stream, np.array([['untrusted']], dtype=object), allow_pickle=True)
        with self.assertRaises(ExecutionError): matrix_bytes(stream.getvalue())


class InterpretationPortsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.good = Fixture()

    def test_actual_S1_S2_S3_S4_closure_yields_two_scoped_direct_claims(self):
        x = self.good; got = x.interpret()
        self.assertFalse(got.holds, got.holds)
        self.assertEqual([(r['key'], r['native']) for r in got.rows], [('forward', 'yes'), ('reverse', 'no')])
        self.assertEqual(got.exact_input_tuple, (x.native, x.captured.anchor, x.profile, x.x.plan['comparison']))
        self.assertEqual(got.provenance['scope_digest'], x.captured.snapshot.digest)
        recorded = x.record_interpretation(got)
        self.assertEqual(records.typed(recorded, 'Interpretation', x.context().read)['rows'], list(got.rows))

    def test_node_order_reversal_preserves_variable_identity(self):
        matrix = np.zeros((5, 5), dtype=np.int64); matrix[0, 4] = 1
        x = Fixture(matrix=matrix, order=['V5', 'V4', 'V3', 'V2', 'V1'])
        got = x.interpret()
        self.assertFalse(got.holds, got.holds)
        self.assertEqual([r['native'] for r in got.rows], ['yes', 'no'])

    def test_empty_complete_is_negative_only_with_explicit_closed_meaning(self):
        empty = np.zeros((5, 5), dtype=np.int64)
        closed = Fixture(matrix=empty).interpret()
        self.assertEqual([r['native'] for r in closed.rows], ['no', 'no'])
        open_result = Fixture(matrix=empty, modes=('direct_positive', 'noncommitment')).interpret()
        self.assertEqual([r['native'] for r in open_result.rows], ['unreported', 'unreported'])
        unqualified = Fixture(matrix=empty, modes=('direct_positive',)).interpret()
        self.assertEqual([r['native'] for r in unqualified.rows], ['unresolved', 'unresolved'])
        self.assertEqual(len(unqualified.holds), 2)

    def test_subset_cannot_license_absence_even_with_closed_semantics(self):
        got = Fixture(capture='committed_subset', modes=('direct_positive', 'closed_negative', 'noncommitment')).interpret()
        self.assertEqual([r['native'] for r in got.rows], ['yes', 'unreported'])

    def test_local_selected_A_B_C_D_and_missing_retain_distinct_scope(self):
        expected = {'A': ['yes', 'unreported'], 'B': ['unreported', 'yes'],
            'C': ['no', 'no'], 'D': ['abstain', 'abstain'], '': ['unresolved', 'unresolved']}
        for token, values in expected.items():
            with self.subTest(token=token):
                x = Fixture(local=token, modes=('local_direct', 'local_c_denial'))
                got = x.interpret()
                self.assertEqual([r['native'] for r in got.rows], values, got.holds)
        restricted = Fixture(local='C', modes=('local_direct',)).interpret()
        self.assertEqual([r['native'] for r in restricted.rows], ['unresolved', 'unresolved'])

    def test_ambiguous_endpoints_and_unavailable_capture_are_not_completed(self):
        matrix = np.zeros((5, 5), dtype=np.int64); matrix[4, 0] = 6
        got = Fixture(matrix=matrix).interpret()
        self.assertEqual([r['native'] for r in got.rows], ['unresolved', 'unresolved'])
        got = Fixture(capture='unavailable').interpret()
        self.assertEqual([r['native'] for r in got.rows], ['unresolved', 'unresolved'])

    def test_stale_meaning_frontier_wrong_order_and_denied_access_hold(self):
        x = self.good
        wrong = x.interpret(frontier=x.x.launch_frontier)
        self.assertIn('crucis.meaning_frontier_or_conflict', wrong.holds)
        wrong = Fixture(order=['V1', 'V2', 'V3', 'V4', 'unbound']).interpret()
        self.assertTrue(wrong.holds)
        context = x.context()
        denied_read = replace(context.read, access=api.supplied_read(()))
        denied = replace(context, read=denied_read, scopes=replace(context.scopes, read=denied_read))
        got = Interpreter().interpret(x.native, x.captured.anchor, x.profile, denied)
        self.assertTrue(got.holds)

    def test_missing_meaning_registry_does_not_auto_adopt_algorithm_semantics(self):
        x = self.good
        got = x.interpret(meanings=None)
        self.assertEqual(got.rows, ())
        self.assertEqual(got.holds, ('crucis.meaning_registry_required',))

    def test_scope_read_set_is_separate_bounded_and_source_identical(self):
        x = self.good; context = x.context()
        self.assertIsNot(context.scopes.read, context.read)
        self.assertLess(len(context.scopes.read.views), len(context.read.views))
        self.assertFalse(x.interpret().holds)
        first = context.scopes.read.views[0]
        bad = replace(first, source_bytes=first.source_bytes + b' ')
        scopes = replace(context.scopes, read=replace(context.scopes.read,
            views=(bad, *context.scopes.read.views[1:])))
        result = Interpreter().interpret(x.native, x.captured.anchor, x.profile, replace(context, scopes=scopes))
        self.assertEqual(result.holds, ('s3.pinned_view_mismatch',))
        from crucis_causal.execution import codec
        # A self-consistent different snapshot must also fail the cross-context
        # identity check, even if each reader could decode it on its own.
        different = codec.parse_snapshot(first.source_bytes + b' ', context.read.limits)
        scopes = replace(context.scopes, read=replace(context.scopes.read,
            views=(different, *context.scopes.read.views[1:])))
        result = Interpreter().interpret(x.native, x.captured.anchor, x.profile, replace(context, scopes=scopes))
        self.assertEqual(result.holds, ('crucis.scope_source_identity_mismatch',))

    def test_workflow_ingress_is_received_without_proving_Judge_visibility(self):
        x = self.good
        knowledge = _basis(x.basis, x.context())
        self.assertIs(knowledge.received, True)
        self.assertEqual(knowledge.value['fallible_claims'], [x.x.document['condition_document']['interpretation']])
        value = {**copy.deepcopy(x.basis_value), 'id': identity(), 'scope_kind': 'recipient_visible',
            'recipient': x.x.document_store, 'admitted_premises': [], 'ingress_observations': []}
        unknown = x.typed('EvidenceBasis', value)
        self.assertIsNone(_basis(unknown, x.context()).received)

    def test_unreceived_premise_fallible_premise_and_later_receipt_are_rejected(self):
        x = self.good
        value = {**copy.deepcopy(x.basis_value), 'id': identity(), 'ingress_observations': []}
        with self.assertRaisesRegex(ExecutionError, 'received_premise_evidence_missing'):
            _basis(x.typed('EvidenceBasis', value), x.context())
        value = {**copy.deepcopy(x.basis_value), 'id': identity(), 'fallible_claims': list(x.basis_value['admitted_premises'])}
        with self.assertRaisesRegex(ExecutionError, 'fallible_claim_in_premise_basis'):
            _basis(x.typed('EvidenceBasis', value), x.context())
        with self.assertRaisesRegex(ExecutionError, 'cutoff_or_audience_mismatch'):
            _basis(x.basis, x.context(frontier=x.x.launch_frontier))

    def test_no_document_declaration_without_observed_closure_is_not_known_absence(self):
        x = self.good
        plan = copy.deepcopy(x.x.plan); plan.update(id=identity(), document={'disposition': 'none_by_condition'})
        # Deliberately only a type-valid declaration, not qualified B0 execution.
        plan_ref = x.typed('Plan', plan)
        value = {**copy.deepcopy(x.basis_value), 'id': identity(), 'admitted_premises': [],
            'fallible_claims': [], 'ingress_observations': [], 'delivery_observations': []}
        basis = x.typed('EvidenceBasis', value)
        self.assertIsNone(_basis(basis, x.context(plan=plan_ref)).received)


class AdjudicationPortsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = Fixture()
        cls.interpretation = cls.good.record_interpretation(cls.good.interpret())
        cls.references = cls.good.references()

    def assess(self, refs=None, interpretation=None, **kwargs):
        x = self.good; r = refs or self.references
        return Adjudicator().assess(interpretation or self.interpretation, r.truth, r.warrant, r.basis, RULE,
            x.context(references=r.registry, reference_policy=r.policy, **kwargs))

    def test_supported_direct_claim_keeps_truth_warrant_and_resolution_separate(self):
        got = self.assess()
        self.assertFalse(got.holds, got.holds)
        self.assertEqual([(r['truth'], r['warrant'], r['support_kind']) for r in got.rows],
            [('yes', 'yes', 'supported'), ('no', 'no', 'supported')])
        for row in got.rows:
            self.assertEqual(row['resolution']['value']['lower']['numerator'], '1')
            records.validate('AdjudicationRow', row)

    def test_same_native_answer_different_warrant_changes_only_support_account(self):
        refs = self.good.references(warrant=('indeterminate', 'no'))
        got = self.assess(refs)
        self.assertFalse(got.holds, got.holds)
        forward = got.rows[0]
        self.assertEqual((forward['native'], forward['truth'], forward['support_kind']), ('yes', 'yes', 'not_identified'))
        self.assertEqual(forward['resolution']['value']['upper']['numerator'], '0')
        self.assertEqual(forward['unwarranted_positive']['value']['lower']['numerator'], '1')
        self.assertEqual(forward['incorrect_positive']['value']['upper']['numerator'], '0')

    def test_incompatible_class_withholds_support_even_with_truth_available(self):
        got = self.assess(self.good.references(compatible=False))
        self.assertIn('crucis.reference_premise_compatibility_unestablished', got.holds)
        self.assertEqual(got.rows[0]['truth'], 'yes')
        self.assertEqual(got.rows[0]['warrant'], 'conflicting')
        self.assertEqual(got.rows[0]['resolution']['value']['lower']['numerator'], '0')
        self.assertEqual(got.rows[0]['resolution']['value']['upper']['numerator'], '1')

    def test_forged_interpretation_is_recomputed_before_scientific_assessment(self):
        x = self.good
        def edit(v): v['rows'][0]['native'] = 'no'
        forged = x.record_interpretation(x.interpret(), edit)
        got = self.assess(interpretation=forged)
        self.assertEqual(got.rows, ())
        self.assertIn('crucis.interpretation_recomputation_mismatch', got.holds)

    def test_unknown_receipt_is_not_interpreted_as_known_empty_evidence(self):
        x = self.good
        value = {**copy.deepcopy(x.basis_value), 'id': identity(), 'scope_kind': 'recipient_visible',
            'recipient': x.x.document_store, 'ingress_observations': [], 'admitted_premises': []}
        basis = x.typed('EvidenceBasis', value)
        got = self.assess(x.references(basis=basis))
        self.assertIn('crucis.premise_receipt_unresolved', got.holds)
        self.assertEqual(got.rows[0]['warrant'], 'unresolved')
        self.assertEqual(got.rows[0]['resolution']['value']['upper']['numerator'], '1')

    def test_missing_product_retains_intended_questions_and_zero_when_not_identified(self):
        x = self.good; r = x.references(warrant=('indeterminate', 'no'))
        slot = SlotInput(x.x.plan['comparison'], x.captured.anchor,
            x.x.view.package['roots'][0] | {'binding': 'external', 'package_id': x.x.view.package_id},
            'missing', {'state': 'unknown', 'reason': 'not_captured', 'basis': []}, x.frontier)
        got = Adjudicator().assess_slot(slot, r.truth, {'state': 'known', 'value': r.warrant, 'basis': [r.proof]},
            r.basis, RULE, x.context(references=r.registry, reference_policy=r.policy))
        self.assertFalse(got.holds, got.holds)
        self.assertEqual([row['key'] for row in got.rows], ['forward', 'reverse'])
        self.assertEqual([row['native'] for row in got.rows], ['unresolved', 'unresolved'])
        self.assertEqual(got.rows[0]['resolution']['value']['upper']['numerator'], '0')
        self.assertEqual(got.rows[1]['resolution']['value']['upper']['numerator'], '1')
        for row in got.rows: records.validate('SlotRow', row)


class PromptReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.good = Fixture()

    def knowledge(self, captures, **kwargs):
        x = self.good; basis, frontier, product = x.prompt_basis(captures, **kwargs)
        return _basis(basis, x.context(frontier=frontier, product=product))

    def test_positive_capture_binds_recipient_attempt_and_exact_after_artifact(self):
        got = self.knowledge([(True, 'included_exactly', True)], admitted=True)
        self.assertIs(got.received, True)

    def test_complete_negative_capture_licenses_only_scoped_known_absence(self):
        got = self.knowledge([(False, 'not_included_in_complete_capture', True)])
        self.assertIs(got.received, False)

    def test_false_negative_label_wrong_recipient_and_wrong_after_remain_unknown(self):
        for capture, kwargs in [((True, 'not_included_in_complete_capture', True), {}),
                ((False, 'not_included_in_complete_capture', False), {}),
                ((False, 'not_included_in_complete_capture', True), {'wrong_after': True})]:
            with self.subTest(capture=capture, kwargs=kwargs):
                self.assertIsNone(self.knowledge([capture], **kwargs).received)

    def test_competing_request_identity_never_uses_last_writer_wins(self):
        captures = [(True, 'included_exactly', True), (False, 'not_included_in_complete_capture', True)]
        for rows in (captures, list(reversed(captures))):
            self.assertIsNone(self.knowledge(rows).received)

    def test_a_different_request_cannot_supply_evidence_for_the_selected_answer(self):
        x = self.good
        basis, frontier, product = x.prompt_basis([(True, 'included_exactly', True)], admitted=True)
        # The original product is a graph with no qualified selected local call.
        with self.assertRaisesRegex(ExecutionError, 'received_premise_unestablished'):
            _basis(basis, x.context(frontier=frontier, product={'state': 'known', 'value': x.native, 'basis': [x.native]}))
        self.assertIs(_basis(basis, x.context(frontier=frontier, product=product)).received, True)

    def test_later_receipt_cannot_be_inserted_into_earlier_complete_cutoff(self):
        x = self.good
        basis, frontier, product = x.prompt_basis([(False, 'not_included_in_complete_capture', True)])
        body = records.typed(basis, 'EvidenceBasis', x.context().read)
        body.update(id=identity(), frontier=x.frontier)
        old = x.typed('EvidenceBasis', body)
        with self.assertRaisesRegex(ExecutionError, 'receipt_outside_selected_cutoff'):
            _basis(old, x.context())


if __name__ == '__main__': unittest.main()
