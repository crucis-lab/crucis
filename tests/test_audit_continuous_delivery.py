"""RC3 scalar rendering, coordinate closure, leakage and captured parse gates."""
from dataclasses import replace
from hashlib import sha256
import unittest

from continuous_case import premise
from continuous_numeric_case import fixture
from continuous_package_case import Fixture
from crucis_causal.continuous import delivery,records,input as real_input
from crucis_causal.execution import api,stage_records as base
from crucis_causal.execution.model import ExecutionError,canonical,digest
from crucis_causal.execution.scientific_channels import ScientificChannelRegistry


class ContinuousDelivery(unittest.TestCase):
    def test_raw_unit_rendering_excludes_evaluator_fields(self):
        p=premise(True);text=delivery.render_document(p,b'A fallible interpretation.',variables=dict(zip(records.COLUMNS,records.COLUMNS)))
        self.assertIn('V2>0',text);self.assertIn('V1=1/2',text);self.assertIn('V1=-1/2',text)
        self.assertIn('3/4',text);self.assertIn('1/4',text);self.assertIn('V3=0, V4=0, V5=0',text)
        for leak in ('uniform_chain','family','seed','source_model','proof','qualification','causal_class'):
            self.assertNotIn(leak,text)
        self.assertNotIn('held fixed: ',delivery.render_document(premise(),b'comment',variables=dict(zip(records.COLUMNS,records.COLUMNS))))

    def test_actual_captured_coordinate_admission_and_document_binding(self):
        f=Fixture();profile=delivery.RealProfile(f.class_definition)
        self.assertEqual(profile.domain({'domain':f.domain},f.read()).variables,dict(zip(records.COLUMNS,records.COLUMNS)))
        p=records.artifact(f.premises['B'],'AnalyticRecord',f.read())
        claim={**base.validate('InterpretiveClaim',{
            'id':p['id'],'contract':base.selected('InterpretiveClaim'),'source':p['source'],
            'record':f.premises['B'],'target':f.questions[0],
            'text':f.observation,'truth_role':'fallible_treatment','reference_class_use':'excluded'})}
        # Deliberately wrong text artifact is not accepted as a rendered document.
        from crucis_causal.connections.model import Builder,contract
        from crucis_causal.connections.evidence import capture_bytes
        import declared_stage_case as old
        from crucis_causal.execution.model import qualified
        b=Builder('CF03 fixed fallible comment')
        comment=b'This premise supports a direct relation.'
        cr=capture_bytes(b,comment,format_contract=contract('text'));v=f.add(old.frame1(b,[cr]))
        claim['text']=qualified(cr,v.package_id);claim_ref=f.capture('InterpretiveClaim',claim)
        raw=delivery.render_document(p,comment,variables=dict(zip(records.COLUMNS,records.COLUMNS))).encode()
        b=Builder('Native-facing text only');r=capture_bytes(b,raw,format_contract=contract('text'));v=f.add(old.frame1(b,[r]))
        parts={'record':f.premises['B'],'interpretation':claim_ref,'rendered_document':qualified(r,v.package_id),
            'rendering':delivery.RENDERING,'digest':digest(raw),'utf8_bytes':str(len(raw))}
        plan={'domain':f.domain,'document':{'disposition':'one_by_policy','condition_document':parts}}
        self.assertEqual(profile.document(plan,f.read())[1],raw)
        parts['utf8_bytes']=str(len(raw)+1)
        with self.assertRaises(ExecutionError):profile.document(plan,f.read())
        denied=replace(f.read(),access=api.supplied_read([]))
        with self.assertRaises(ExecutionError):profile.domain(plan,denied)

    def test_explicit_record_registry_and_legacy_defaults(self):
        a=ScientificChannelRegistry();b=ScientificChannelRegistry(record_codecs=(records,))
        self.assertEqual(len(a._record_codecs),1);self.assertEqual(len(b._record_codecs),2)
        with self.assertRaises(ExecutionError):ScientificChannelRegistry(record_codecs=(records,records))

    def test_projection_parser_and_unwind_controls_are_scoped(self):
        _,_,c=fixture(0);bundle=real_input.compose(c.csv,scope='test_fixture')
        self.assertEqual([name for name,_ in bundle.files],['input.csv'])
        self.assertEqual(set(__import__('json').loads(bundle.metadata)),{'columns','input_profile','rows'})
        with self.assertRaises(ExecutionError):real_input.require_dispatchable(bundle,'development_input')
        with self.assertRaises(ExecutionError):real_input.require_dispatchable(replace(bundle,scope='development_input'),'development_input')
        with self.assertRaises(ExecutionError):real_input.compose(c.csv,scope='development_input')
        parsed=[[float(v) for v in row] for row in real_input.guard_csv(c.csv)]
        kw=dict(input_sha256=sha256(c.csv).hexdigest(),normal_return=True,complete=True)
        self.assertEqual(real_input.check_parser(c.csv,parsed,**kw),'verified')
        self.assertEqual(real_input.check_parser(c.csv,parsed,**{**kw,'normal_return':False}),'unresolved')
        parsed[0][0]+=float(records.QUANTUM)
        self.assertEqual(real_input.check_parser(c.csv,parsed,**kw),'rejected')
        self.assertEqual(real_input.check_normalization(parsed,parsed,normal_return=False,complete=True,bound_input=True,bound_parser=True),'unresolved')

    def test_native_facing_stdlib_guard_is_optin_and_keeps_binary_cap(self):
        from crucis_causal.systems.copilot_canned_worker import validate_controlled_input,ProtocolHold
        import json
        _,_,c=fixture(0);bundle=real_input.compose(c.csv,scope='test_fixture')
        metadata=json.loads(bundle.metadata)
        self.assertIsNone(validate_controlled_input(c.csv,metadata))
        for changed in (c.csv[:-1],c.csv.replace(b'\n',b'\r\n'),b'\xef\xbb\xbf'+c.csv):
            with self.assertRaises(ProtocolHold):validate_controlled_input(changed,metadata)
        with self.assertRaises(ProtocolHold):
            validate_controlled_input(c.csv,{**metadata,'input_profile':'controlled-binary-five-variable/v1'})
        self.assertIsNone(validate_controlled_input(b'V1,V2,V3,V4,V5\n0,0,0,0,0\n',
            {'input_profile':'controlled-binary-five-variable/v1','rows':1,'columns':list(records.COLUMNS)}))


if __name__=='__main__':unittest.main()
