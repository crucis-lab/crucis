"""R01/R02 closed .3 profiles; public controlled tapes, no study inputs."""
from copy import deepcopy
from fractions import Fraction as F
from unittest.mock import patch
import unittest

from continuous_case import documents,model,premise
from continuous_numeric_case import fixture
from test_audit_continuous_validation import material
from crucis_causal.continuous import records,numeric,checker,validation,recipes
from crucis_causal.execution.model import ExecutionError,canonical
from crucis_causal.execution.registry import PayloadRegistry
from crucis_causal.measurement.codec import Limits

C=records.for_profile(recipes.DIVERSE)
FAMILIES=(recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER)


def promote(shape,value):
    value=deepcopy(value);value['contract']=C.selected(shape);return value


class DiverseNumeric(unittest.TestCase):
    def test_actual_captured_artifact_uses_selected_profile(self):
        from continuous_package_case import Fixture
        from crucis_causal.connections.model import Builder
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.execution.model import qualified
        import declared_stage_case as old
        f=Fixture()
        value=promote('RealModel',records.artifact(f.models['source'],'RealModel',f.read()))
        def capture(fmt,body):
            b=Builder('R01 public .3 captured-artifact control')
            r=capture_bytes(b,canonical(body),format_contract=fmt)
            v=f.add(old.frame1(b,[r],tuple(f.views.values())))
            return qualified(r,v.package_id)
        selected=capture(C.selected('RealModel'),value)
        self.assertEqual(C.artifact(selected,'RealModel',f.read()),value)
        with self.assertRaises(ExecutionError):records.artifact(selected,'RealModel',f.read())
        wrong=capture(records.selected('RealModel'),value)
        with self.assertRaises(ExecutionError):C.artifact(wrong,'RealModel',f.read())

    def test_fifteen_forms_strict_legacy_and_explicit_install(self):
        for shape,value in documents().items():
            new=promote(shape,value)
            self.assertEqual(C.loads(shape,canonical(new)),new)
            with self.assertRaises(ExecutionError):records.validate(shape,new)
            self.assertEqual(records.validate(shape,value),value)
        registry=PayloadRegistry();records.install(registry)
        p=promote('AnalyticRecord',premise(True))
        with self.assertRaises(ExecutionError):registry.decode(C.selected('AnalyticRecord'),p)
        C.install(registry)
        self.assertEqual(registry.decode(C.selected('AnalyticRecord'),p),p)
        self.assertEqual(registry.decode(records.selected('AnalyticRecord'),premise(True)),premise(True))

    def test_unknown_family_version_role_and_legacy_range_reject(self):
        for family in FAMILIES:
            for kind in ('source','fork','triangle'):
                m=promote('RealModel',model());m['family']=family.rsplit('.',1)[0]+'.'+kind
                self.assertEqual(C.validate('RealModel',m),m)
                if family!=recipes.CHAIN:
                    with self.assertRaises(ExecutionError):numeric.produce(bytes(160000),family=family)
        for kind in ('fork','triangle','unknown'):
            with self.assertRaises(ExecutionError):numeric.produce(bytes(160000),family='uniform_chain_5.'+kind,profile=recipes.DIVERSE)
        for profile in ('999',None,False):
            with self.assertRaises(ExecutionError):records.for_profile(profile)
        m=promote('RealModel',model());m['roles'][1]['role']='X'
        with self.assertRaises(ExecutionError):C.validate('RealModel',m)
        m=promote('RealModel',model());m['family']='external.module:execute'
        with self.assertRaises(ExecutionError):C.validate('RealModel',m)

    def test_c0_fixed_vector_cell_and_csv_parity(self):
        for seed in (0,0xdeadbeaf):
            _,t,old=fixture(seed)
            new=numeric.produce(t,profile=recipes.DIVERSE)
            self.assertEqual((new.rows,new.csv),(old.rows,old.csv))
            result=checker.check(t,new.rows,new.csv,profile=recipes.DIVERSE)
            self.assertEqual((result.cell_agreement,result.serialization),('verified','verified'))

    def test_three_sources_signed_corners_and_large_values(self):
        bounds=((2,3,4,1,1),(2,3,4,4,1),(2,4,5,1,1))
        for family,expected in zip(FAMILIES,bounds):
            for byte in (0,1,254):
                t=bytes([byte])*160000
                c=numeric.produce(t,family=family,profile=recipes.DIVERSE)
                self.assertEqual(c.reason,'candidate')
                self.assertLessEqual(c.operations,250000)
                self.assertLessEqual(len(c.csv),262144)
                if byte==0:self.assertEqual(list(map(int,c.rows[0][1:])),[-b*2**40 for b in expected])
                checked=checker.check(t,c.rows,c.csv,family=family,profile=recipes.DIVERSE)
                self.assertEqual((checked.cell_agreement,checked.serialization),('verified','verified'))
                if family==recipes.COLLIDER and byte in (1,254):
                    self.assertGreater(abs(F(c.csv.splitlines()[1].split(b',')[2].decode())),4)
                    with self.assertRaises(ExecutionError):numeric.serialize(c.rows)
                    table=promote('CellTable',documents()['CellTable']);table['rows']=[list(r) for r in c.rows]
                    self.assertEqual(C.validate('CellTable',table),table)
                    table['contract']=records.selected('CellTable')
                    with self.assertRaises(ExecutionError):records.validate('CellTable',table)

    def test_checker_does_not_call_producer_or_use_parent_registry_program(self):
        _,t,_=fixture(0)
        c=numeric.produce(t,family=recipes.COLLIDER,profile=recipes.DIVERSE)
        with patch.object(numeric,'produce',side_effect=AssertionError('producer called')),patch.object(numeric,'certify_row',side_effect=AssertionError('producer called')):
            self.assertEqual(checker.check(t,c.rows,c.csv,family=recipes.COLLIDER,profile=recipes.DIVERSE).cell_agreement,'verified')
        from dataclasses import replace
        wrong=replace(recipes.recipe(recipes.COLLIDER,profile=recipes.DIVERSE),mechanisms=recipes.recipe(recipes.CHAIN).mechanisms)
        with patch.object(numeric,'recipe',return_value=wrong):bad=numeric.produce(t,family=recipes.COLLIDER,profile=recipes.DIVERSE)
        self.assertEqual(checker.check(t,bad.rows,bad.csv,family=recipes.COLLIDER,profile=recipes.DIVERSE).cell_agreement,'rejected')

    def test_wrong_noise_role_tape_and_source_cannot_certify(self):
        _,t,_=fixture(0)
        for family in FAMILIES[1:]:
            c=numeric.produce(t,family=family,profile=recipes.DIVERSE)
            swapped=bytearray(t);swapped[:32],swapped[32:64]=t[32:64],t[:32]
            for tape in (bytes(swapped),t[:-1],bytes([t[0]^128])+t[1:]):
                self.assertEqual(checker.check(tape,c.rows,c.csv,family=family,profile=recipes.DIVERSE).cell_agreement,'rejected')
            self.assertEqual(checker.check(t,c.rows,c.csv,profile=recipes.DIVERSE).cell_agreement,'rejected')

    def test_full_material_facets_and_mixed_profile_join(self):
        shapes=('ProducerCertificate','CellTable','GenerationSpec','RealizationIntent','SeedBinding','RealModel','ObservationPolicy')
        for family in FAMILIES:
            args,kw=material();args=[promote(s,v) for s,v in zip(shapes,args)]
            c=numeric.produce(kw['tape'],family=family,profile=recipes.DIVERSE)
            args[5]['family']=family;args[1]['rows']=[list(r) for r in c.rows]
            kw.update(data=c.csv,cell_bytes=canonical(args[1]))
            args[0]['data'].update(numeric.pin(c.csv));args[0]['cell_table'].update(numeric.pin(kw['cell_bytes']))
            result=validation.assess(*args,**kw,record_codec=C)
            self.assertTrue(result.all_verified,result)
            restricted=validation.assess(*args,**{**kw,'seed':None},record_codec=C)
            self.assertEqual(dict(restricted.facets)['tape_derivation'],'unresolved')
            self.assertEqual(dict(restricted.facets)['cell_agreement'],'verified')
            args[-1]['contract']=records.selected('ObservationPolicy')
            with self.assertRaises(ExecutionError):validation.assess(*args,**kw,record_codec=C)

    def test_precision_operation_digit_interruption_and_restart_bounds(self):
        from crucis_causal.continuous import recovery
        from continuous_case import uid
        for family in FAMILIES:
            t=bytearray(bytes([0x33])*160000);t[:32]=(2**255-1).to_bytes(32,'big')
            held=numeric.produce(bytes(t),family=family,profile=recipes.DIVERSE)
            self.assertEqual((held.reason,held.completed_rows,held.blocked_row),('precision_cap',0,0))
            for limits,reason in ((Limits(rational_operations=1),'arithmetic_operation_limit'),(Limits(intermediate_digits=1),'intermediate_digit_limit')):
                self.assertEqual(numeric.produce(bytes(t),family=family,profile=recipes.DIVERSE,limits=limits).reason,reason)
            _,fixed_tape,_=fixture(0)
            held=numeric.produce(fixed_tape,family=family,profile=recipes.DIVERSE,interrupt=lambda r:r==417)
            self.assertEqual((held.reason,held.completed_rows),('interrupted',417));self.assertIsNone(held.csv)
        intent=promote('RealizationIntent',documents()['RealizationIntent'])
        state=recovery.charge(recovery.begin(intent,uid('new-run-1')),100,physical_limit=500)
        next_state=recovery.restart(state,intent,uid('new-run-2'),continuation=state.run_id)
        self.assertEqual((next_state.logical_used,next_state.physical_used),(100,100))
        with self.assertRaises(ExecutionError):recovery.restart(state,intent,uid('new-run-3'),continuation=state.run_id,checkpoint={'row':417})

    def test_all_rows_refine_to_256_within_counted_caps(self):
        word=(2**127-1).to_bytes(16,'big')+bytes(16)
        t=(word*5)*1000
        for family in FAMILIES:
            c=numeric.produce(t,family=family,profile=recipes.DIVERSE)
            self.assertEqual(c.reason,'candidate');self.assertEqual({r[0] for r in c.rows},{'256'})
            checked=checker.check(t,c.rows,c.csv,family=family,profile=recipes.DIVERSE)
            self.assertEqual(checked.cell_agreement,'verified')
            self.assertLessEqual(max(c.operations,checked.operations),250000)


if __name__=='__main__':unittest.main()
