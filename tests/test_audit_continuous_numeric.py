"""RC2 CF01-04: real public fixed tapes, separately derived exact checking."""
from dataclasses import replace
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import unittest

from crucis_causal.continuous import bit_source,numeric,checker
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.calculation import ArithmeticBudget
from crucis_causal.measurement.codec import Limits
from continuous_numeric_case import fixture,tape,check,counts


class ContinuousNumeric(unittest.TestCase):
    def test_two_published_vectors_full_candidates_and_independent_check(self):
        expected=('c41d340e99271944d30b10ebf4be9a368f47b3eb1fcc431b5124b8b75d534df1',
            '3537734cabc6d94eff5b253f228414b4ccd4de412f0c7dfd0a09d1e95ce14e4c')
        for i,seed in enumerate((0xdeadbeaf,0)):
            pin,t,c=fixture(seed)
            raw=Path(__file__).with_name('data').joinpath('continuous',f'pcg64-testset-{i+1}.csv').read_bytes()
            self.assertEqual(sha256(raw).hexdigest(),expected[i])
            words=[int(line.split(b',')[1],16) for line in raw.splitlines()[1:]]
            self.assertEqual(len(words),1000)
            self.assertEqual(t[:8000],b''.join(w.to_bytes(8,'big') for w in words))
            self.assertEqual(c.reason,'candidate');self.assertEqual(len(c.rows),1000)
            self.assertLessEqual(len(c.csv),225015);self.assertLess(c.operations,250000)
            result=check(t,c.rows,c.csv)
            self.assertEqual((result.cell_agreement,result.serialization),('verified','verified'))
            self.assertEqual(tape(seed,pin),t)
            self.assertEqual(checker.replay(t,None,pin),'unresolved')
        self.assertLessEqual(counts['derivations'],64);self.assertLessEqual(counts['full_checks'],128)

    def test_no_seed_entropy_or_pin_coercion(self):
        pin=bit_source.actual_pin()
        for seed in (None,b'',bytes(31),bytes(33),0,False):
            with self.assertRaises(ExecutionError):bit_source.derive(seed,pin)
        with self.assertRaises(ExecutionError):bit_source.derive(bytes(32),replace(pin,version='wrong'))
        from unittest.mock import patch
        original=Path.read_bytes
        def changed_seedsequence(path):
            raw=original(path)
            return raw+b'CF04 changed SeedSequence evidence' if path.name.startswith('bit_generator.') and path.suffix in ('.so','.pyd') else raw
        with patch.object(Path,'read_bytes',changed_seedsequence):
            with self.assertRaisesRegex(ExecutionError,'pin_mismatch'):bit_source.derive(bytes(32),pin)

    def test_reserved_addressing_leading_zero_and_shared_noise(self):
        self.assertEqual([numeric.offset(*p) for p in ((0,0),(0,1),(1,0),(999,4))],[0,32,160,159968])
        t=bytes(range(160))*1000
        self.assertEqual(numeric.prefixes(t,0,64)[0],int.from_bytes(bytes(range(8)),'big'))
        self.assertEqual(numeric.prefixes(t,1,128)[1],int.from_bytes(bytes(range(32,48)),'big'))
        b=ArithmeticBudget(Limits());k=numeric.certify_row(bytes(160000),0,64,b)
        self.assertEqual(k,tuple(v*2**40 for v in (-2,-3,-4,-1,-1)))

    def test_refinement_first_stage_and_cap_hold_without_row_replacement(self):
        t=bytearray(bytes([0x33])*160000)
        t[:8]=(2**63-1).to_bytes(8,'big');t[8:32]=bytes(24)
        c=numeric.produce(bytes(t));self.assertEqual(c.reason,'candidate');self.assertEqual(c.rows[0][0],'128')
        self.assertEqual(check(bytes(t),c.rows,c.csv).cell_agreement,'verified')
        t[:32]=(2**255-1).to_bytes(32,'big')
        c=numeric.produce(bytes(t));self.assertEqual((c.reason,c.completed_rows,c.blocked_row,c.prefix_bits),('precision_cap',0,0,256))
        self.assertIsNone(c.csv)

    def test_deliberate_duplicate_rows_are_valid_numeric_but_not_pcg_replay(self):
        t=bytes([0x33])*160000;c=numeric.produce(t)
        self.assertEqual(len(set(c.rows)),1)
        self.assertEqual(check(t,c.rows,c.csv).serialization,'verified')
        pin=bit_source.actual_pin()
        self.assertNotEqual(t,tape(0,pin))

    def test_arithmetic_and_interruption_hold_preserve_progress(self):
        _,t,c=fixture(0)
        held=numeric.produce(t,limits=Limits(rational_operations=1))
        self.assertEqual(held.reason,'arithmetic_operation_limit');self.assertIsNone(held.csv)
        digits=numeric.produce(t,limits=Limits(intermediate_digits=1))
        self.assertEqual(digits.reason,'intermediate_digit_limit');self.assertIsNone(digits.csv)
        held=numeric.produce(t,interrupt=lambda row:row==417)
        self.assertEqual((held.reason,held.completed_rows,held.blocked_row),('interrupted',417,417))
        self.assertIsNone(held.csv)
        self.assertEqual(numeric.produce(t).rows,c.rows)
        self.assertEqual(check(t,c.rows,c.csv,limits=Limits(rational_operations=1)).cell_agreement,'unresolved')
        from unittest.mock import patch
        with (patch.object(numeric,'certify_row',side_effect=AssertionError('producer called')),
                patch.object(numeric,'serialize',side_effect=AssertionError('producer called'))):
            self.assertEqual(check(t,c.rows,c.csv).cell_agreement,'verified')

    def test_one_fault_at_a_time_holds_emission(self):
        _,t,c=fixture(0)
        rows=[list(r) for r in c.rows];rows[0][1]=str(int(rows[0][1])+1)
        self.assertEqual(check(t,rows,c.csv).cell_agreement,'rejected')
        rows=[list(r) for r in c.rows];rows[0][0]='256'
        self.assertEqual(check(t,rows,c.csv).cell_agreement,'rejected')
        for changed in (t[:-1],bytes([t[0]^128])+t[1:],
                b''.join(t[i:i+8][::-1] for i in range(0,len(t),8))):
            self.assertEqual(check(changed,c.rows,c.csv).cell_agreement,'rejected')
        for raw in (c.csv[:-1],c.csv.replace(b'\n',b'\r\n'),b'\xef\xbb\xbf'+c.csv,
                c.csv.replace(b'V1,V2',b'V2,V1'),c.csv.replace(b'.',b'e',1)):
            self.assertEqual(check(t,c.rows,raw).serialization,'rejected')
        self.assertEqual(check(t,c.rows[:-1],c.csv).cell_agreement,'rejected')
        # A low-order fault can preserve every cell. It is a tape/binding fault,
        # not evidence that exact numerical agreement must necessarily change.
        low=t[:-1]+bytes([t[-1]^1])
        self.assertEqual(check(low,c.rows,c.csv).cell_agreement,'verified')
        self.assertFalse(checker.blob_matches(low,numeric.pin(t)))

    def test_exact_decimal_boundaries_no_binary_float_rounding(self):
        for k in (0,-1,1,-2**42,2**42-1):
            self.assertEqual(F(numeric.decimal_cell(k)),F(2*k+1,2**41))
        with self.assertRaises(ExecutionError):numeric.serialize([])


if __name__=='__main__':unittest.main()
