"""D01 exact S1/S2/S3 metadata admission; no native effects or providers."""
import copy
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
import declared_stage_case as case
from crucis_causal.execution import api, codec
from crucis_causal.execution.coordinator import AdmissionRule, Coordinator
from crucis_causal.execution.model import ExecutionError, contract, identity, reference, scope
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.scientific import match_run
from crucis_causal.execution.scientific_channels import (CHANNEL_POLICY, DeclaredLaunchAdmission,
    DeclaredStageDocumentRule, ScientificChannelRegistry, ScientificCoordinator, _domain,
    _same, _same_account_record)


def registry(x):
    r = ScientificChannelRegistry()
    r.register(CHANNEL_POLICY, x.pin, DeclaredStageDocumentRule(x.pin))
    return r


class StageAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.good = case.bind_stage(case.build('H1'))

    def test_real_S2_compiler_handoff_and_exact_scientific_match_qualify_metadata(self):
        x = self.good
        match = match_run(x.run, x.request, x.attempt, x.handoff, codec.Resolver(x.read().views, limits=case.L))
        self.assertEqual(match.request, x.request)
        self.assertEqual(match.attempt, x.attempt)
        outcome = registry(x).delivery(x.binding, x.view, x.read())
        self.assertEqual(outcome.condition, x.condition)
        self.assertEqual(outcome.frontier, x.stage['frontier'])
        self.assertEqual(x.plan['native']['native_subject']['state'], 'unknown')
        self.assertEqual(x.stage['native_subject']['target_type'], 's3.native_subject')

    def test_launch_checks_actual_S2_schedule_without_future_plan_dependency(self):
        x = self.good
        checked = DeclaredLaunchAdmission(case.ENTRY).evaluate(x.launch_binding, x.launch_requirements, x.launch_frontier, x.read())
        self.assertFalse(checked.issues)
        self.assertFalse(checked.withheld)
        self.assertNotIn('plan', x.schedule)
        wrong = DeclaredLaunchAdmission(contract('crucis.fixture.unsupplied_entry')).evaluate(
            x.launch_binding, x.launch_requirements, x.launch_frontier, x.read())
        self.assertTrue(wrong.issues)

    def test_common_coordinator_revalidates_optin_but_original_default_still_holds(self):
        x = self.good
        def eligibility(binding, requirement_context, frontier, read):
            return api.RequirementEvaluation(requirement_context, (), (), (), frontier)
        rule = AdmissionRule(contract('crucis.fixture.stage_launch'), (contract('s3.op.deliver'),), x.pin, supplied_callable(eligibility))
        with self.assertRaisesRegex(ExecutionError, 'scientific_followup_policy_unqualified'):
            Coordinator((rule,))._evaluate(x.binding, x.view, x.read())
        coordinator = ScientificCoordinator((rule,), scientific_channels=registry(x))
        evaluation, _ = coordinator._evaluate(x.binding, x.view, x.read())
        self.assertFalse(evaluation.issues)
        self.assertFalse(evaluation.withheld)
        # A scientific match is a pure return value, not LiveAdmission or a grant.
        self.assertNotIsInstance(evaluation, api.LiveAdmission)

    def test_fallible_H1_overreach_is_admissible_not_a_trusted_premise(self):
        x = self.good
        self.assertEqual(x.analytic['intervention']['kind'], 'remaining_mechanisms_natural')
        self.assertEqual(x.claim['truth_role'], 'fallible_treatment')
        self.assertEqual(x.claim['reference_class_use'], 'excluded')
        self.assertIsNotNone(registry(x).delivery(x.binding, x.view, x.read()))

    def test_stripped_critical_metadata_rejects_same_other_bytes(self):
        x = self.good
        package = x.view.package; package['extensions'] = []
        changed = codec.parse_snapshot(codec.dumps(package, case.L), case.L)
        views = tuple(changed if v.package_id == changed.package_id else v for v in x.read().views)
        context = replace(x.read(), views=views)
        source_views = tuple(changed if v.package_id == changed.package_id else v for v in x.binding.inputs.source_views)
        entries = tuple(replace(e, source_digest=changed.digest) if e.source_package == changed.package_id else e for e in x.binding.inputs.entries)
        binding = replace(x.binding, inputs=api.PinnedInputs(entries, source_views))
        with self.assertRaisesRegex(ExecutionError, 'scientific_critical_binding_missing'):
            registry(x).delivery(binding, changed, context)

    def test_stale_bound_views_cannot_restore_stripped_critical_metadata(self):
        x = self.good
        package = x.view.package; package['extensions'] = []
        changed = codec.parse_snapshot(codec.dumps(package, case.L), case.L)
        context = replace(x.read(), views=tuple(changed if v.package_id == changed.package_id else v for v in x.read().views))
        with self.assertRaisesRegex(ExecutionError, 'scientific_input_view_changed'):
            registry(x).delivery(x.binding, changed, context)

    def test_wrong_boundary_attempt_channel_payload_and_nonadaptivity_hold(self):
        edits = [
            lambda p: p['stage'].update(boundary=contract('crucis.fixture.other_boundary')),
            lambda p: p['native'].update(attempt=reference(identity(), 's1.attempt', p['native']['attempt']['package_id'])),
            lambda p: p['scientific'].update(channel=reference(identity(), 's2.channel_binding', p['scientific']['channel']['package_id'])),
            lambda p: p['document']['condition_document'].update(digest={'algorithm': 'sha256', 'value': '0' * 64, 'byte_length': '1', 'scope': {'kind': 'full_content'}}),
            lambda p: p['selection'].update(outcome_adaptive=True),
            lambda p: p['document'].update(disposition='forbidden_by_route')]
        # One real compiler fixture reused for pure counterfactual metadata tests;
        # each changed carrier is new, never a native trial or independent case.
        for edit in edits:
            with self.subTest(edit=edits.index(edit)):
                x = case.build('H1')
                try:
                    x = case.bind_stage(x, edit_plan=edit)
                    with self.assertRaises(ExecutionError): registry(x).delivery(x.binding, x.view, x.read())
                except ExecutionError:
                    pass  # a closed payload may reject even before eligibility

    def test_expired_or_uncertain_captured_stage_cannot_be_admitted(self):
        for value in (case.time_at(20), {**case.time_at(5), 'uncertainty_seconds': {'state': 'unresolved', 'reasons': ['s3.not_observed'], 'evidence': []}}):
            x = case.bind_stage(case.build(), edit_before=lambda p: p.update(captured_at=value))
            with self.assertRaises(ExecutionError): registry(x).delivery(x.binding, x.view, x.read())

    def test_injective_complete_variable_and_value_maps_are_checked(self):
        x = self.good
        p = copy.deepcopy(x.plan)
        p['domain']['value_maps'].append(p['domain']['value_maps'][0])
        with self.assertRaisesRegex(ExecutionError, 'value_map_missing_or_ambiguous'): _domain(p, codec.Resolver(x.read().views, limits=case.L))
        p = copy.deepcopy(x.plan); p['domain']['variable_map'] = p['domain']['value_maps'][0]
        with self.assertRaises(ExecutionError): _domain(p, codec.Resolver(x.read().views, limits=case.L))

    def test_denied_read_scope_is_not_recreated_from_metadata(self):
        x = self.good
        context = replace(x.read(), access=api.supplied_read(()))
        with self.assertRaisesRegex(ExecutionError, 'read_denied'): registry(x).delivery(x.binding, x.view, context)

    def account_snapshots(self, edit=None):
        x = self.good
        original = x.all_views[x.plan['native']['launch_intent']['package_id']]
        account = next(r for r in original.records if r['record_type'] == 's3.account')
        package = original.package
        package['package_id'] = identity()
        target = next(r for r in package['records'] if r['id'] == account['id'])
        if edit is not None: edit(target)
        if target['id'] != account['id']:
            # Keep references to the original account intact while also carrying
            # a genuinely distinct account with the same payload.
            package['records'].append(copy.deepcopy(account))
        later = codec.parse_snapshot(codec.dumps(package, case.L), case.L)
        resolver = codec.Resolver((*x.read().views, later), limits=case.L)
        return resolver, reference(account['id'], 'account', original.package_id), reference(target['id'], 'account', later.package_id)

    def test_immutable_account_survives_different_journal_snapshot_pins(self):
        resolver, before, later = self.account_snapshots()
        _same_account_record(resolver, before, before['package_id'], later)
        with self.assertRaisesRegex(ExecutionError, 'scientific_reference_mismatch'):
            _same(resolver, before, before['package_id'], later)

    def test_different_account_identity_rejects_even_with_same_payload(self):
        resolver, before, later = self.account_snapshots(lambda r: r.update(id=identity()))
        with self.assertRaisesRegex(ExecutionError, 'scientific_reference_mismatch'):
            _same_account_record(resolver, before, before['package_id'], later)

    def test_changed_account_content_rejects_across_snapshots(self):
        with self.assertRaisesRegex(ExecutionError, 'record_identity_conflict'):
            resolver, before, later = self.account_snapshots(lambda r: r['payload'].update(purpose='observe'))
            _same_account_record(resolver, before, before['package_id'], later)

    def test_account_exception_cannot_compare_nonaccount_records(self):
        x = self.good
        ref = x.stage['native_subject']
        with self.assertRaisesRegex(ExecutionError, 'scientific_reference_mismatch'):
            _same_account_record(codec.Resolver(x.read().views, limits=case.L), ref, ref['package_id'], ref)


if __name__ == '__main__': unittest.main()
