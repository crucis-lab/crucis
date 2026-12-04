"""MI07 independently constructed exact grid boundaries; no source/native run."""
from decimal import Decimal,localcontext
from fractions import Fraction
import unittest

from crucis_causal._support import continuous_wire as w
from crucis_causal.continuous import input as host,recipes
from crucis_causal.execution.model import ExecutionError


def csv(value):
    with localcontext() as c:
        c.prec=100;text=format(Decimal(value.numerator)/Decimal(value.denominator),'.41f')
    return b'V1,V2,V3,V4,V5\n'+((','.join([text]*5)+'\n').encode())*1000


class ContinuousWire(unittest.TestCase):
    def test_exact_valid_positive_negative_and_above_four(self):
        for value in (Fraction(1,2**41),Fraction(-1,2**41),Fraction(9,2)+Fraction(1,2**41),-5+Fraction(1,2**41)):
            raw=csv(value)
            self.assertEqual(w.guard(raw)[0],(value,)*5)
            self.assertEqual(host.guard_csv(raw,profile=recipes.DIVERSE),w.guard(raw))
        with self.assertRaises(ExecutionError):host.guard_csv(csv(Fraction(11,2)+Fraction(1,2**41)),profile=recipes.DIVERSE)

    def test_wrong_spelling_shape_header_and_boundaries(self):
        raw=csv(Fraction(1,2**41))
        for bad in (raw.replace(b'V1,V2',b'V2,V1',1),raw[:-1],raw.replace(b'\n',b'\r\n'),
                raw.replace(b'.',b'e',1),b'x'*262145,csv(Fraction(0)),csv(Fraction(6)+Fraction(1,2**41))):
            with self.assertRaises(w.WireError):w.guard(bad)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
