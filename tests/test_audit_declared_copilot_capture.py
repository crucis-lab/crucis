"""Native custody constructors with hand-specified bytes; no Copilot execution."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from declared_assessment_case import Fixture,npy
from crucis_causal.connections.model import Builder
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import ExecutionError,identity
from crucis_causal.systems import copilot_capture as capture
from crucis_causal.systems.copilot_objects import read_matrix,read_local
from crucis_causal.systems.copilot_interpretation import CONVERTED


class CopilotCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=Fixture(local='A'); cls.views=dict(cls.fixture.x.all_views)

    def setUp(self):
        self.fixture.x.all_views.clear(); self.fixture.x.all_views.update(self.views)

    def bindings(self):
        f=self.fixture
        return dict(object_id=identity(),source=f.context().source,attempt=f.x.attempt,native_producer=f.x.native_entry,
            stage=f.native_value['stage'],domain=f.x.domain['variables'],mapping=f.x.domain['variable_map'],
            capture='complete',capture_basis=[f.frontier],derived_from=[],family_assurance=copy.deepcopy(f.native_value['family_assurance']))

    def test_exact_raw_and_metadata_are_preserved_without_scientific_qualification(self):
        f=self.fixture; raw=npy([[0,0],[1,0]])
        result=capture.matrix(Builder('Observed synthetic matrix'),f.x.read(),raw,order=['V1','V5'],decoder=CONVERTED,**self.bindings())
        f.add(result.view); value=result.native_object
        self.assertEqual(records.artifact(value['artifact'],f.x.read()),raw)
        decoded,_=read_matrix(value,f.x.read(),CONVERTED)
        self.assertEqual(decoded.order,('V1','V5')); self.assertEqual(result.holds,())
        self.assertEqual(value['family_assurance']['state'],'unknown')

    def test_malformed_raw_is_retained_with_hold_not_repaired_or_lost(self):
        f=self.fixture; raw=b'incomplete NPY header'
        result=capture.matrix(Builder('Malformed observed bytes'),f.x.read(),raw,order=['V1','V5'],decoder=CONVERTED,**self.bindings())
        f.add(result.view)
        self.assertEqual(records.artifact(result.native_object['artifact'],f.x.read()),raw); self.assertTrue(result.holds)
        with self.assertRaisesRegex(ExecutionError,'order_capture_required'): read_matrix(result.native_object,f.x.read(),CONVERTED)

    def test_changed_order_cardinality_is_held_with_original_bytes(self):
        f=self.fixture; raw=npy([[0,0],[1,0]])
        result=capture.matrix(Builder('Wrong order capture'),f.x.read(),raw,order=['V1'],decoder=CONVERTED,**self.bindings())
        self.assertEqual(result.holds,('crucis.native_capture_order_cardinality',))

    def test_unknown_decoder_and_duplicate_order_reject_before_capture(self):
        f=self.fixture
        for decoder,order in (({'name':'unknown','version':'future'},['V1','V5']),(CONVERTED,['V1','V1'])):
            b=Builder('Rejected capture'); before=set(b._records)
            with self.subTest(decoder=decoder,order=order),self.assertRaises(ExecutionError):
                capture.matrix(b,f.x.read(),b'raw',order=order,decoder=decoder,**self.bindings())
            self.assertEqual(set(b._records),before)

    def test_selected_local_keeps_all_three_original_artifacts(self):
        f=self.fixture; original=read_local(f.native_value,f.x.read())
        result=capture.local(Builder('Observed selected response'),f.x.read(),left='V1',right='V5',token='A',
            request=original['request'],response=original['response'],parsed=original['parsed'],**self.bindings())
        f.add(result.view); local=read_local(result.native_object,f.x.read())
        for field in ('request','response','parsed'): self.assertEqual(local[field],original[field])
        self.assertEqual(local['token'],'A')

    def test_missing_parser_token_is_not_changed_to_abstention(self):
        f=self.fixture; original=read_local(f.native_value,f.x.read())
        result=capture.local(Builder('Missing selected token'),f.x.read(),left='V1',right='V5',token=None,
            request=original['request'],response=original['response'],parsed=original['parsed'],**self.bindings())
        f.add(result.view); self.assertIsNone(read_local(result.native_object,f.x.read())['token'])

    def test_bad_source_rolls_back_owned_capture_records(self):
        f=self.fixture; b=Builder('Rejected source'); before=set(b._records); args=self.bindings(); args['source']['basis']=[]
        with self.assertRaisesRegex(ExecutionError,'stage_payload_grammar'):
            capture.matrix(b,f.x.read(),npy([[0]]),order=['V1'],decoder=CONVERTED,**args)
        self.assertEqual(set(b._records),before)


if __name__=='__main__': unittest.main()
