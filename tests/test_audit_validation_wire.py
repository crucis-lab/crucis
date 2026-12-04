"""S7 wire acceptance and recovery boundaries (DLV-08/09/10)."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import unittest

from crucis_causal.validation import codec
from s7_wire_examples import specimens

FIXTURES = Path(__file__).parent / "fixtures" / "s7-wire"


def body(snapshot, key):
    return next(record["payload"] for record in snapshot.package["records"] if record["id"] == key)


class ValidationWire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specimens = specimens()

    def test_complete_canonical_specimens_and_scope(self):
        for name, specimen in self.specimens.items():
            self.assertEqual(codec.inspect((FIXTURES / f"{name}.json").read_bytes()), specimen)
            self.assertEqual(codec.dumps(specimen.package), specimen.source_bytes)
        failed = self.specimens["a"]
        self.assertNotIn("evaluation", body(failed, "assessment"))
        held = self.specimens["b"]
        self.assertEqual(codec.read_number(body(held, "measurement")["response"]["value"]), Fraction(-1, 5))
        self.assertEqual(body(held, "realization")["pairs"][4]["output"]["state"], "withheld")
        disputed = body(self.specimens["c-disputed"], "gate")["rows"][0]["evidence"]
        self.assertEqual(disputed["state"], "disputed")
        self.assertEqual(len(disputed["alternatives"]), 2)
        self.assertIn(b"s5.decision", self.specimens["d-private"].source_bytes)
        self.assertNotIn(b"s5.decision", self.specimens["d-outward"].source_bytes)

    def test_self_support_and_invalid_local_links_fail(self):
        value = self.specimens["a"].package
        realization = next(row for row in value["records"] if row["id"] == "realization")
        realization["payload"]["disposition"]["basis"] = [codec.local("construction", "s7.check")]
        with self.assertRaisesRegex(codec.WireError, "proof_cycle"):
            codec.dumps(value)
        realization["payload"]["disposition"]["basis"] = [codec.local("missing", "s7.check")]
        with self.assertRaisesRegex(codec.WireError, "reference_target"):
            codec.dumps(value)

    def test_malformed_and_opaque_boundaries(self):
        for raw, code in [(b'{"a":"b","a":"c"}', "duplicate_property"),
                          (b'{"a":0.12}', "tagged_numeric"),
                          (b'[' * 49 + b']' * 49, "depth_limit"),
                          (self.specimens["a"].source_bytes + b"\n", "noncanonical_bytes")]:
            with self.subTest(code=code), self.assertRaisesRegex(codec.WireError, code):
                codec.inspect(raw)
        value = self.specimens["a"].package
        value["format"]["version"] = "unknown"
        with self.assertRaisesRegex(codec.WireError, "shape"):
            codec.dumps(value)
        value["format"]["version"] = codec.VERSION
        value["invented"] = True
        with self.assertRaisesRegex(codec.WireError, "shape"):
            codec.dumps(value)
        self.assertEqual(codec.preserve_opaque(b"future", "source").source_bytes, b"future")
        limits = codec.Limits()
        with self.assertRaisesRegex(codec.WireError, "record_limit"):
            codec.inspect(self.specimens["a"].source_bytes, replace(limits, wire=replace(limits.wire, records=1)))
