"""Actual receipt projections, qualified source joins and unresolved alternatives."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from declared_delivery_evidence_case import EvidenceFixture
from crucis_causal.execution.model import ExecutionError
from crucis_causal.execution.stage_receiver import PROFILE
from crucis_causal.measurement import delivery_evidence as delivery


class DeliveryEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = EvidenceFixture(); cls.views = dict(cls.fixture.f.x.all_views)

    def setUp(self):
        # The supplied read port closes over this owned dictionary. Preserve
        # its identity while restoring the immutable pre-case source set.
        self.fixture.f.x.all_views.clear()
        self.fixture.f.x.all_views.update(self.views)

    def check(self, **kwargs):
        x = self.fixture; ref,value,context,known = x.qualify(**kwargs)
        return delivery.mutation(ref,value,x.f.x.plan,context,known)

    def test_actual_append_plus_explicit_qualification_establishes_receipt(self):
        self.assertTrue(self.check()); self.assertEqual(self.fixture.memory.appends,1); self.assertEqual(self.fixture.memory.advances,0)

    def test_metadata_without_qualification_is_not_known_receipt(self):
        self.assertFalse(self.check(include_qualification=False))

    def test_negative_or_conflicting_qualifications_never_let_positive_win(self):
        self.assertFalse(self.check(qualified_result=False))
        with self.assertRaisesRegex(ExecutionError,'qualifications_conflict'): self.check(extra_result=False)

    def test_missing_receipt_keeps_effect_unestablished(self):
        def edit(v): v['receiver_receipt']={'state':'unknown','reason':'lost','basis':[]}
        # Call the raw check before qualifying an absent required artifact.
        x=self.fixture; ref,v,c,k=x.qualify(); edit(v)
        self.assertFalse(delivery.mutation(ref,v,x.f.x.plan,c,k))

    def test_wrong_after_projection_rejects(self):
        def edit(v): v['after_state']['value']=self.fixture.before_ref
        with self.assertRaisesRegex(ExecutionError,'projection_mismatch'): self.check(edit=edit)

    def test_copied_positive_label_cannot_replace_raw_receipt(self):
        x=self.fixture; bad=copy.deepcopy(x.receipt); bad['mutation']='unconfirmed'
        ref=x.f.capture(bad,PROFILE)
        with self.assertRaisesRegex(ExecutionError,'raw_receipt_mismatch'):
            self.check(edit=lambda v:v['receiver_receipt'].update(value=ref))

    def test_changed_command_and_no_addition_plan_reject(self):
        with self.assertRaisesRegex(ExecutionError,'raw_receipt_mismatch'):
            self.check(edit=lambda v:v['command'].update(value=self.fixture.f.x.plan['native']['launch_intent']))
        x=self.fixture; ref,v,c,k=x.qualify(); plan=copy.deepcopy(x.f.x.plan); plan['document']={'disposition':'none_by_condition'}
        with self.assertRaisesRegex(ExecutionError,'addition_not_declared'): delivery.mutation(ref,v,plan,c,k)


if __name__=='__main__': unittest.main()
