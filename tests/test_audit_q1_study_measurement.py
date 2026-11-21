"""ST06 reuse S4 masks/ranges; syntax never supplies scientific authority."""
from fractions import Fraction as F
import unittest
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.direct_claims import signed_outcomes
from crucis_causal.measurement.paired import DeliveryPolicy,Closure,Range
from crucis_causal.q1_study import readers,measurement


class MeasurementTests(unittest.TestCase):
    def test_candidate_endpoint_and_capture_are_separate(self):
        r=readers.copilot_graph([[0,0],[1,0]],('A','B'),encoding='copilot_converted',capture='complete')
        self.assertEqual(r.direct_candidates,(('A','B'),))
        f=readers.copilot_graph([[0,2],[1,0]],('A','B'),encoding='raw_fci',capture='complete')
        self.assertFalse(f.direct_candidates)
        p=readers.copilot_graph([[0,0],[0,0]],('A','B'),encoding='copilot_converted',capture='committed_subset')
        self.assertEqual(p.adjacency[0][-1],'unresolved')
        with self.assertRaises(ExecutionError):readers.copilot_graph([[0,0],[0,0]],('A','B'),encoding='copilot_converted',capture='missing')

    def test_q01_partial_and_delivery_zero_require_different_premises(self):
        q=measurement.q01(('a','b'),{'a':'yes','b':'unresolved'},{'a':'yes','b':'no'})
        self.assertEqual(q.judged,('a',));self.assertEqual(q.matched,1)
        p=DeliveryPolicy('s',frozenset(('attempt',)),frozenset(('channel',)),'receiving','clock',F(10))
        self.assertEqual(measurement.delivered(p,(),None,total_utility_established=True).value,Range(0,1))
        c=Closure('s',p.attempts,p.channels,p.boundary,p.clock,F(10),True,(),'actual-complete-history')
        self.assertEqual(measurement.delivered(p,(),c,total_utility_established=True).value,Range(0,0))

    def test_intended_missing_pair_kept_as_range(self):
        a={'a':signed_outcomes('yes','yes','yes'),'b':signed_outcomes('unresolved','yes','unresolved')}
        b={'a':signed_outcomes('no','yes','yes'),'b':signed_outcomes('no','yes','yes')}
        got=measurement.contrast(a,b,('a','b'),'resolution')
        self.assertEqual(got,Range(F(1,2),1))
        with self.assertRaises(Exception):measurement.contrast(a,{},('a','b'),'resolution')
