
"""B09 preserves reported v1 verdicts and source-specific scope."""

from decimal import Decimal
from hashlib import sha256
import json
import unittest

from crucis_causal.finding.legacy import capture_external_rule, capture_legacy
from crucis_causal.measurement.legacy import LegacyAttribution
from crucis_causal.protocol.kinds import VERDICTS


def attribution(raw, source="legacy.report.v1"):
    return LegacyAttribution(source, sha256(raw).hexdigest(), "controlled historical specimen")


def report(finding, *, version="1.0", extra=()):
    return json.dumps({"audit": "fixture", "protocol": {"version": version},
                       "battery": {"id": "bnd08"}, "runs_manifest_sha256": "a" * 64,
                       "l0": {}, "findings": [finding, *extra]}).encode()


class FindingLegacyCases(unittest.TestCase):
    def test_all_v1_verdicts_and_missing_reasons_are_preserved(self):
        for verdict in VERDICTS:
            row = {"id": "K04", "kind": "name_reliance", "verdict": verdict,
                   "label": "exploratory (threshold set after the data)", "measured_on": "S3",
                   "effect": {"point": 0.167, "metric": "dir_f1@committed", "units": 10}}
            raw = report(row)
            mapping = capture_legacy(raw, attribution(raw), "K04")
            self.assertEqual(mapping.state, "reported")
            carried = mapping.reported["finding"]
            self.assertEqual(carried["verdict"], verdict)
            self.assertEqual(carried["effect"]["point"], Decimal("0.167"))
            self.assertEqual(carried["measured_on"], "S3")
            self.assertNotIn("reason", carried)
            self.assertEqual(mapping.capture.raw, raw)

    def test_m3_and_k11_keep_separate_source_claims(self):
        row = {"id": "K11", "kind": "stage_follows_names", "verdict": "fires",
               "label": "exploratory (threshold set after the data)",
               "effect": {"labels_only": 81, "data_only": 20, "n": 101}}
        raw = report(row)
        k11 = capture_legacy(raw, attribution(raw), "K11")
        self.assertEqual(k11.reported["finding"]["effect"]["labels_only"], 81)
        self.assertEqual(k11.reported["provenance"], "reported_legacy")
        m3 = b'{"M3":{"labels_only":81,"data_only":20,"n":101,"verdict":"supported"}}'
        other = capture_external_rule(m3, attribution(m3, "legacy.bnd08.m3.v1"))
        self.assertEqual(other.state, "reported")
        self.assertEqual(other.reported["n"], 101)
        self.assertNotIn("label", other.reported)
        self.assertEqual(other.capture.raw, m3)

    def test_certificate_format_and_distinct_attribution_gaps(self):
        row = {"id": "K04", "kind": "name_reliance", "verdict": "not_checkable", "label": "unknown",
               "point": None, "lo": None, "hi": None, "reason": "no evidence"}
        body = json.loads(report(row))
        body["certificate_format"] = "audit-certificate/1"
        raw = json.dumps({"body": body, "sha256": "0" * 64}).encode()
        cert = capture_legacy(raw, attribution(raw, "legacy.certificate.v1"), "K04")
        self.assertEqual(cert.reported["finding"]["reason"], "no evidence")
        self.assertEqual(capture_legacy(raw + b" ", attribution(raw, "legacy.certificate.v1"),
                                        "K04").reason, "historical_bytes_changed")
        self.assertEqual(capture_legacy(raw, None, "K04").state, "opaque")
        duplicate = report(row, extra=[row])
        self.assertEqual(capture_legacy(duplicate, attribution(duplicate), "K04").state, "held")
        unsupported = report(row, version="2")
        self.assertEqual(capture_legacy(unsupported, attribution(unsupported), "K04").state, "opaque")
