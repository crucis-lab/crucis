"""S6 canonical-wire and adverse controls (DLV-08/09/10)."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import unittest

from crucis_causal.reporting import codec

FIXTURES = Path(__file__).parent / "fixtures/s6-wire"


def specimen(name):
    return codec.inspect((FIXTURES / f"{name}.json").read_bytes())


def payload(package, identifier):
    return next(record["payload"] for record in package["records"] if record["id"] == identifier)


class ReportingWire(unittest.TestCase):
    def test_complete_cases_and_exact_old_release_dependencies(self):
        for name in ("private-a2", "public-a2", "public-notice", "corrected-c", "interrupted-c"):
            with self.subTest(name=name):
                snapshot = specimen(name)
                self.assertEqual(codec.dumps(snapshot.package), snapshot.source_bytes)
        a2, notice = specimen("public-a2"), specimen("public-notice")
        dep = next(row for row in notice.package["dependencies"] if row["key"] == "public-a2")
        self.assertEqual(dep["pin"], codec.pin(a2.source_bytes))
        self.assertEqual(payload(notice.package, "status")["relation"], {"kind": "superseded"})
        self.assertNotIn(b"corrected.c", notice.source_bytes)
        self.assertNotIn(b"paired-contrast", a2.source_bytes)

    def test_private_value_and_unknown_effect_survive_exact_replay(self):
        private = specimen("private-a2").package
        contrast = payload(private, "claim.contrast")
        self.assertEqual(codec.read_number(contrast["value"]["number"]), Fraction(3, 25))
        self.assertEqual(payload(private, "claim.registration")["value"], "unresolved")
        interrupted = specimen("interrupted-c").package
        timeout = payload(interrupted, "publication.timeout")
        commit = payload(interrupted, "publication.commit")
        self.assertEqual(timeout["intent"], commit["intent"])
        self.assertEqual(timeout["outcome"]["state"], "unknown")
        self.assertEqual(commit["outcome"]["state"], "committed")
        current = payload(interrupted, "pointer.read")["outcome"]
        self.assertEqual(current["revision"], "8")
        self.assertNotIn("correlation", current)
        self.assertEqual(payload(interrupted, "pointer.effect")["outcome"]["state"], "unknown")

    def test_reference_order_and_version_errors_stay_distinct(self):
        good = specimen("public-a2").package
        variants = [
            ("noncanonical_bytes", lambda x: codec.inspect(codec.dumps(x) + b"\n")),
            ("reference_target", lambda x: self.change(x, "certificate", "check_plan",
                                                     codec.local("missing", "s6.check_plan"))),
            ("undeclared_dependency", lambda x: self.change(
                x, "certificate", "check_plan", codec.external("unknown", "checks", "s6.check_plan")
            )),
            ("duplicate_or_unordered_key", lambda x: self.reorder(x)),
            ("shape", lambda x: self.change(x, "release", "unused", True)),
        ]
        for reason, run in variants:
            with self.subTest(reason=reason), self.assertRaisesRegex(codec.WireError, reason):
                run(deepcopy(good))
        wrong = deepcopy(good)
        wrong["format"]["version"] = "future"
        with self.assertRaisesRegex(codec.WireError, "shape"):
            codec.dumps(wrong)

    @staticmethod
    def change(package, identifier, field, value):
        payload(package, identifier)[field] = value
        return codec.dumps(package)

    @staticmethod
    def reorder(package):
        package["records"].reverse()
        return codec.dumps(package)

    def test_numeric_and_structure_limits(self):
        with self.assertRaisesRegex(codec.WireError, "duplicate_property"):
            codec.inspect(b'{"a":"b","a":"c"}')
        with self.assertRaisesRegex(codec.WireError, "tagged_numeric"):
            codec.inspect(b'{"a":0.12}')
        with self.assertRaisesRegex(codec.WireError, "noncanonical_rational"):
            codec.read_number({"number_kind": "rational", "numerator": "6", "denominator": "50"})
        limits = codec.Limits()
        with self.assertRaisesRegex(codec.WireError, "depth_limit"):
            codec.inspect(b"[" * 49 + b"]" * 49, limits)
        with self.assertRaisesRegex(codec.WireError, "manifest_limit"):
            codec.inspect(b"x" * (limits.wire.snapshot_bytes + 1), limits)
        with self.assertRaisesRegex(codec.WireError, "record_limit"):
            codec.inspect(specimen("private-a2").source_bytes,
                          replace(limits, wire=replace(limits.wire, records=1)))
        with self.assertRaisesRegex(codec.WireError, "occurrence_limit"):
            codec.inspect(specimen("private-a2").source_bytes, replace(limits, occurrence_checks=1))

    def test_proof_and_check_cycles(self):
        good = specimen("public-a2").package
        payload(good, "scope")["subjects"] = [codec.local("view", "s6.view")]
        with self.assertRaisesRegex(codec.WireError, "proof_cycle"):
            codec.dumps(good)
        good = specimen("public-a2").package
        check = payload(good, "checks")["checks"][0]
        check["prerequisites"] = [check["key"]]
        with self.assertRaisesRegex(codec.WireError, "check_cycle"):
            codec.dumps(good)

    def test_restricted_notice_cannot_admit_a_replacement_field(self):
        notice = specimen("public-notice").package
        payload(notice, "status")["relation"]["replacement"] = codec.local("view", "s6.view")
        with self.assertRaisesRegex(codec.WireError, "shape"):
            codec.dumps(notice)
