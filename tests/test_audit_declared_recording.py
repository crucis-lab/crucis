"""Actual closed S3 drafts, exact replay and immutable preparation boundaries."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from declared_assessment_case import Fixture
from crucis_causal.execution import api,stage_records as records
from crucis_causal.execution.model import Builder,ExecutionError,identity
from crucis_causal.execution.stage_recording import Recorder


class RecordingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.f=Fixture()

    def make(self): return Recorder(Builder('Owned test draft'),self.f.x.read(),self.f.x.plan['recipients']['audience'])

    def test_same_occurrence_same_bytes_reuses_one_typed_carrier(self):
        recorder=self.make(); body=copy.deepcopy(self.f.basis_value)
        first=recorder.append('EvidenceBasis',body); count=len(recorder.builder._records); stores=len(recorder._stores)
        self.assertEqual(recorder.append('EvidenceBasis',body),first)
        self.assertEqual(len(recorder.builder._records),count); self.assertEqual(len(recorder._stores),stores)
        frozen=recorder.seal(); self.assertIs(recorder.seal(),frozen)
        sources=(*frozen.dependencies,frozen.view)
        read=api.PinnedReadContext(sources,api.supplied_read(v.package_id for v in sources),self.f.x.registry,self.f.x.read().limits)
        self.assertEqual(records.typed(first,'EvidenceBasis',read),body)

    def test_changed_assessment_cannot_reuse_original_occurrence(self):
        recorder=self.make(); body=copy.deepcopy(self.f.basis_value); recorder.append('EvidenceBasis',body)
        body['admitted_premises']=[]
        with self.assertRaisesRegex(ExecutionError,'occurrence_conflict'): recorder.append('EvidenceBasis',body)

    def test_reassessment_uses_new_occurrence_and_keeps_original_bytes(self):
        recorder=self.make(); a=copy.deepcopy(self.f.basis_value); old=recorder.append('EvidenceBasis',a)
        b=copy.deepcopy(a); b['id']=identity(); b['admitted_premises']=[]
        new=recorder.append('EvidenceBasis',b); frozen=recorder.seal()
        self.assertNotEqual(old,new); self.assertEqual(len(frozen.references),2)

    def test_no_append_or_diagnostic_after_seal(self):
        recorder=self.make(); recorder.append('EvidenceBasis',self.f.basis_value); frozen=recorder.seal(); raw=frozen.view.source_bytes
        with self.assertRaisesRegex(ExecutionError,'already_sealed'): recorder.append('EvidenceBasis',self.f.basis_value)
        with self.assertRaisesRegex(ExecutionError,'already_sealed'): recorder.diagnostic('crucis.test_hold',[],details='later')
        self.assertEqual(frozen.view.source_bytes,raw)

    def test_denied_or_missing_dependency_cannot_be_sealed_as_complete(self):
        recorder=self.make(); value=copy.deepcopy(self.f.basis_value)
        value['recipient']['package_id']=identity(); recorder.append('EvidenceBasis',value)
        with self.assertRaises(ExecutionError): recorder.seal()
        before=copy.deepcopy(recorder.builder._records)
        with self.assertRaises(ExecutionError): recorder.seal()
        self.assertEqual(recorder.builder._records,before)

    def test_diagnostic_draft_has_no_scientific_claim(self):
        recorder=self.make(); recorder.diagnostic('crucis.test_held',[],details='No native result was captured')
        frozen=recorder.seal(); root=next(r for r in frozen.view.records if r['record_type']=='s3.projection_view')['payload']
        self.assertEqual(root['claims']['members'],[]); self.assertEqual(len(root['limits']['members']),1)

    def test_empty_package_and_producer_identity_collision_reject(self):
        recorder=self.make()
        with self.assertRaisesRegex(ExecutionError,'empty_package'): recorder.seal()
        body=copy.deepcopy(self.f.basis_value); body['id']=recorder.builder.producer['target']
        with self.assertRaisesRegex(ExecutionError,'occurrence_conflict'): recorder.append('EvidenceBasis',body)


if __name__=='__main__': unittest.main()
