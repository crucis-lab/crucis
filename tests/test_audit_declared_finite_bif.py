"""Exact literal source controls, no fetched document or sampled native dataset."""
import hashlib
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.calculation import CalculationHold
from crucis_causal.measurement.codec import Limits
from crucis_causal.measurement.finite_bif import decode

SOURCE = b'''network example { }
variable Cause { type discrete [ 2 ] { True, False }; }
variable Effect { type discrete [ 2 ] { True, False }; }
probability ( Cause ) { table 0.1, 0.9; }
probability ( Effect | Cause ) { (True) 0.8, 0.2; (False) 0.3, 0.7; }
'''


def conversion(raw=SOURCE, **kwargs):
    args = {'expected_sha256': hashlib.sha256(raw).hexdigest(), 'variables': {'Cause': 'V1', 'Effect': 'V2'},
        'states': {k: {'True': 'true', 'False': 'false'} for k in ('Cause', 'Effect')}}
    args.update(kwargs)
    return decode(raw, **args)


class FiniteBIFTests(unittest.TestCase):
    def test_exact_document_conversion_preserves_order_and_decimals(self):
        converted = conversion(); model = converted.model
        self.assertEqual(converted.native_variables, ('Cause', 'Effect'))
        self.assertEqual(model.domains, {'V1': ('true', 'false'), 'V2': ('true', 'false')})
        self.assertEqual(model.declared_edges, (('V1', 'V2'),))
        self.assertEqual(dict(model.joint())[('true', 'true')], F(2, 25))
        self.assertEqual(model.contrast('V1', 'V2', ['true', 'false'], 'true')[1], F(1, 2))
        self.assertEqual(converted.source_sha256, hashlib.sha256(SOURCE).hexdigest())

    def test_changed_source_pin_rejects(self):
        with self.assertRaisesRegex(ExecutionError, 'source_pin_mismatch'): conversion(expected_sha256='0'*64)

    def test_no_implicit_variable_map_or_collision(self):
        for mapping in ({'Cause': 'V1'}, {'Cause': 'V1', 'Effect': 'V1'}, {'Cause': 'V1', 'Effect': 2}):
            with self.subTest(mapping=mapping), self.assertRaises(ExecutionError): conversion(variables=mapping)

    def test_no_implicit_state_map_or_collision(self):
        for mapping in ({}, {'Cause': {'True': 'true', 'False': 'true'}, 'Effect': {'True': 'true', 'False': 'false'}}):
            with self.subTest(mapping=mapping), self.assertRaises(ExecutionError): conversion(states=mapping)

    def test_unnormalized_row_is_not_repaired(self):
        with self.assertRaisesRegex(ExecutionError, 'row_not_normalized'): conversion(SOURCE.replace(b'0.1, 0.9', b'0.1, 0.8'))

    def test_duplicate_and_missing_conditional_rows_reject(self):
        for raw in (SOURCE.replace(b'(False) 0.3, 0.7;', b'(True) 0.3, 0.7;'), SOURCE.replace(b'(False) 0.3, 0.7;', b'')):
            with self.subTest(raw=raw), self.assertRaises(ExecutionError): conversion(raw)

    def test_flat_conditional_and_extensions_are_explicitly_unsupported(self):
        for raw in (SOURCE.replace(b'(True) 0.8, 0.2; (False) 0.3, 0.7;', b'table 0.8, 0.2, 0.3, 0.7;'), SOURCE+b'property repair = yes;', SOURCE+b'// hidden comment'):
            with self.subTest(raw=raw), self.assertRaises(ExecutionError): conversion(raw)

    def test_wrong_state_count_and_out_of_domain_value_reject(self):
        for raw in (SOURCE.replace(b'discrete [ 2 ]', b'discrete [ 3 ]', 1), SOURCE.replace(b'(False)', b'(Unknown)')):
            with self.subTest(raw=raw), self.assertRaises(ExecutionError): conversion(raw)

    def test_negative_exponent_nonascii_and_byte_limit_reject(self):
        for raw in (SOURCE.replace(b'0.1,', b'-0.1,'), SOURCE.replace(b'0.1,', b'1e-1,'), SOURCE+b'\xff', b' '*262145):
            with self.subTest(length=len(raw)), self.assertRaises(ExecutionError): conversion(raw)

    def test_resource_budget_not_widened(self):
        with self.assertRaises(CalculationHold): conversion(limits=Limits(rational_operations=2))


if __name__ == '__main__': unittest.main()
