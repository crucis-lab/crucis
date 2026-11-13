"""Native-artifact JSON limits do not broaden S3's strict wire grammar."""
from decimal import Decimal
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from crucis_causal._support.native_json import loads
from crucis_causal.execution import api,codec
from crucis_causal.execution.model import ExecutionError


class NativeJSONTests(unittest.TestCase):
    def test_missing_native_token_is_preserved_at_only_declared_path(self):
        raw=b'{"token":null,"label":"D"}'
        value=loads(raw,api.Limits(),nullable=('/token',))
        self.assertIsNone(value['token']); self.assertEqual(value['label'],'D')
        with self.assertRaises(ExecutionError): codec.loads(raw,api.Limits())

    def test_null_at_other_path_is_rejected(self):
        for raw in (b'{"token":null,"other":null}',b'{"token":{"nested":null}}'):
            with self.subTest(raw=raw),self.assertRaisesRegex(ExecutionError,'null_unqualified'):
                loads(raw,api.Limits(),nullable=('/token',))

    def test_complete_native_request_keeps_exact_numeric_lexemes(self):
        value=loads(b'{"messages":[{"role":"user","content":"literal"}],"max_tokens":4096,"temperature":0.10,"optional":null}',
            api.Limits(),nullable=None,numbers=True)
        self.assertEqual(value['max_tokens'],4096); self.assertEqual(value['temperature'],Decimal('0.10'))
        self.assertIsNone(value['optional'])

    def test_number_optin_does_not_enable_nonfinite_or_unbounded_numbers(self):
        for raw in (b'{"v":NaN}',b'{"v":Infinity}',b'{"v":'+b'1'*257+b'}',b'{"v":1e1000001}'):
            with self.subTest(raw=raw[:30]),self.assertRaises(ExecutionError): loads(raw,api.Limits(),numbers=True)
        with self.assertRaises(ExecutionError): loads(b'{"v":1}',api.Limits())

    def test_duplicate_unicode_and_collection_limits_preserved(self):
        for raw in (b'{"a":true,"a":false}',b'{"a":"\\ud800"}',b'{"a":[]} trailing'):
            with self.subTest(raw=raw),self.assertRaises(ExecutionError): loads(raw,api.Limits())
        with self.assertRaises(ExecutionError): loads(b'[[[[]]]]',api.Limits(max_depth=2))
        with self.assertRaises(ExecutionError): loads(b'[true,false]',api.Limits(max_collection_items=1))


if __name__=='__main__': unittest.main()
