"""Real metadata joins around exact SCM evidence; synthetic products only."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from declared_controlled_reference_case import Fixture
from crucis_causal.execution.model import known, qualified, reference


class ControlledPackageTests(unittest.TestCase):
    def test_total_effect_package_separates_truth_and_warrant(self):
        fixture = Fixture(); refs = fixture.controlled(); result = fixture.assess_controlled(refs)
        self.assertEqual(result.holds, ())
        rows = {r['key']: r for r in result.rows}
        self.assertEqual((rows['forward']['truth'], rows['forward']['warrant']), ('no', 'indeterminate'))
        self.assertEqual(rows['reverse']['warrant'], 'no')
        self.assertNotEqual(refs.source, refs.witness)

    def test_missing_alternative_cannot_be_declared_indeterminate(self):
        fixture = Fixture(); result = fixture.assess_controlled(fixture.controlled(witnesses=False))
        self.assertEqual(result.rows, ()); self.assertIn('crucis.controlled_warrant_claim_not_verified', result.holds)

    def test_unresolved_is_permitted_without_fake_proof(self):
        fixture = Fixture()
        def edit(w): w['rows'][0].update(disposition='unresolved', proof_or_witnesses=[])
        result = fixture.assess_controlled(fixture.controlled(warrant_edit=edit, witnesses=False))
        self.assertEqual(result.holds, ()); self.assertEqual(result.rows[0]['warrant'], 'unresolved')

    def test_wrong_class_assumption_and_unknown_field_reject(self):
        for edit in (lambda c: c['assumptions'].pop(), lambda c: c.update(hidden_assumption=True)):
            with self.subTest(edit=edit):
                fixture = Fixture(); result = fixture.assess_controlled(fixture.controlled(class_edit=edit))
                self.assertIn('crucis.controlled_class_unqualified', result.holds)

    def test_changed_domain_and_level_identity_reject(self):
        for edit in (lambda c: c.update(domain=c['variable_levels'][0]['domain']),
                lambda c: c['variable_levels'][0].update(domain=c['domain'])):
            with self.subTest(edit=edit):
                fixture = Fixture(); result = fixture.assess_controlled(fixture.controlled(class_edit=edit))
                self.assertFalse(result.rows); self.assertTrue(result.holds)

    def test_proof_cannot_change_question_or_omit_admitted_premise(self):
        for edit in (lambda p: p.update(question_key='other'), lambda p: p.update(premises=[])):
            with self.subTest(edit=edit):
                fixture = Fixture(); result = fixture.assess_controlled(fixture.controlled(proof_edit=edit))
                self.assertIn('crucis.controlled_proof_binding', result.holds)

    def test_witness_attached_to_reverse_row_does_not_prove_forward(self):
        fixture = Fixture()
        def edit(proof):
            if proof['question_key'] == 'forward': proof['models'] = []
        result = fixture.assess_controlled(fixture.controlled(proof_edit=edit))
        self.assertIn('crucis.controlled_warrant_claim_not_verified', result.holds)

    def test_wrong_truth_artifact_is_not_reinterpreted_as_source_model(self):
        fixture = Fixture()
        first = next(r for r in fixture.x.initial.records if r['record_type'] == 's1.artifact_snapshot')
        def edit(truth): truth['assertions'] = known(qualified(reference(first['id'], first['record_type']), fixture.x.initial.package_id))
        result = fixture.assess_controlled(fixture.controlled(truth_edit=edit))
        self.assertIn('crucis.controlled_truth_binding', result.holds)

    def test_duplicate_witness_and_future_proof_version_reject(self):
        for edit in (lambda p: p['models'].append(p['models'][0]), lambda p: p['contract'].update(version='future')):
            with self.subTest(edit=edit):
                fixture = Fixture(); result = fixture.assess_controlled(fixture.controlled(proof_edit=edit))
                self.assertFalse(result.rows); self.assertTrue(result.holds)


if __name__ == '__main__': unittest.main()
