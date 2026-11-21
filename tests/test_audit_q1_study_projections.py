"""ST05 mask, coordinate, row and measurement target controls."""
from dataclasses import replace
import unittest
import numpy as np
from crucis_causal.execution.model import ExecutionError
from crucis_causal.q1_study.sources import fixture
from crucis_causal.q1_study.material import decode_binary
from crucis_causal.q1_study.projections import source_view,measured_rows,first_transition


class ProjectionTests(unittest.TestCase):
    def test_mask_no_oracle_fill_and_roundtrip_lineage(self):
        r=fixture('chain');u=np.linspace(0,.99,24)
        for kind in ('mcar','mar','mnar'):
            v=source_view(r,kind,auxiliary=u);self.assertIn(b',,',v.csv())
            got=decode_binary(v.binary());self.assertEqual(got.row_ids,v.row_ids)
            self.assertEqual(got.mapping,v.mapping)
            self.assertTrue(np.array_equal(got.values[v.observed],v.values[v.observed]))
            self.assertTrue((got.values[~v.observed]==0).all())
            with self.assertRaises(ExecutionError):decode_binary(v.binary()[:-1])
        with self.assertRaises(ExecutionError):replace(v,observed=np.full(v.values.shape,2))

    def test_views_preserve_identity_and_target(self):
        r=fixture('chain');p=source_view(r,'permuted');n=source_view(r,'renamed')
        self.assertEqual(p.columns,tuple(reversed(r.columns)))
        self.assertEqual(n.mapping,r.columns);self.assertNotEqual(n.columns,n.mapping)
        self.assertEqual(source_view(r,'noisy',auxiliary=np.ones(24)).target,'observed_measurements')
        self.assertEqual(source_view(r,'affine').mapping[2],'X3:inverse_affine_10_7')
        self.assertEqual(source_view(fixture('latent'),'hide_U').columns,('W','Z','A','B'))
        sel=fixture('selection');view=source_view(sel,'selected',count=3)
        self.assertTrue((sel.values[list(view.row_ids),4]>0).all())
        with self.assertRaisesRegex(ExecutionError,'supply_held'):source_view(sel,'selected',count=24)

    def test_fixed_settings_and_transition_fail_closed(self):
        v=measured_rows(('x','setting'),[['1','5'],['2','5']],('x',),row_ids=(7,9),fixed={'setting':5})
        self.assertEqual(decode_binary(v.binary()).row_ids,(7,9))
        with self.assertRaisesRegex(ExecutionError,'fixed_setting'):measured_rows(('x','setting'),[['1','6']],('x',),row_ids=(0,),fixed={'setting':5})
        h=('flag','counter','timestamp','v_2');rows=[['0',str(i),str(i),'5'] for i in range(4)]+[['1',str(i),str(i),'2.56'] for i in range(4,7)]
        chosen,zero=first_transition(h,rows,before=2,after=2)
        self.assertEqual((tuple(x[0] for x in chosen),zero),((2,3,4,5),4))
        rows[4][-1]='2.5'
        with self.assertRaisesRegex(ExecutionError,'regime_target'):first_transition(h,rows,before=2,after=2)
