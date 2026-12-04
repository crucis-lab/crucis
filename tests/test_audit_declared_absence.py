"""Known no-premise basis requires actual new S2 binding and two observed gates."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from declared_absence_case import AbsenceFixture
from crucis_causal.measurement.declared_assessment import _basis
from crucis_causal.connections.model import Builder,contract as c1,source
from crucis_causal.execution.model import ExecutionError,identity,known,not_applicable,qualified
import declared_stage_case as case


class AbsenceEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.fixture=AbsenceFixture(); cls.views=dict(cls.fixture.x.all_views)

    def setUp(self):
        self.fixture.x.all_views.clear(); self.fixture.x.all_views.update(self.views)

    def test_complete_new_B0_inputs_and_actual_no_addition_continuation_establish_absence(self):
        f=self.fixture; ref,_,context=f.qualified_basis()
        self.assertIs(_basis(ref,context).received,False); self.assertEqual(f.advances,1); self.assertEqual(len(f.received),2)

    def test_missing_input_capture_does_not_prove_empty_premises(self):
        f=self.fixture; ref,_,context=f.qualified_basis(ingress=False)
        self.assertIsNone(_basis(ref,context).received)

    def test_missing_continuation_does_not_prove_no_addition(self):
        f=self.fixture; ref,_,context=f.qualified_basis(continuation=False)
        self.assertIsNone(_basis(ref,context).received)

    def test_metadata_without_explicit_source_qualification_remains_unknown(self):
        f=self.fixture; ref,_,context=f.qualified_basis(qualify=False)
        self.assertIsNone(_basis(ref,context).received)

    def test_forbidden_but_reported_exposure_cannot_be_erased_by_policy(self):
        f=self.fixture; x=f.x; b=Builder('Synthetic contradictory forbidden exposure')
        p=b.add('presentation',{'information_contract':{'name':'crucis.stage_document','version':'0.1.0-proposal.1'},
            'payload':known({'artifact':x.document['condition_document']['rendered_document'],'selector':not_applicable()}),
            'endpoint':not_applicable(),'domain':known(x.domain['variables']),'schema':not_applicable(),
            'recipient':x.document_store,'state':'delivered','attempt':x.attempt,'source':source('observed')})
        v=f.add(case.frame1(b,[p],tuple(x.all_views.values()))); extra=qualified(p,v.package_id)
        ref,_,context=f.qualified_basis(extra_ingress=[extra])
        self.assertIsNone(_basis(ref,context).received)

    def test_sidecar_cannot_replace_actual_run_information_policy(self):
        f=self.fixture; ref,_,context=f.qualified_basis()
        body=copy.deepcopy(f.x.plan); body['id']=identity(); body['scientific']['information_policy']=f.previous_information
        context.plan=f.typed('Plan',body); context.read=f.x.read()
        with self.assertRaisesRegex(ExecutionError,'scientific_policy_mismatch'): _basis(ref,context)


if __name__=='__main__': unittest.main()
