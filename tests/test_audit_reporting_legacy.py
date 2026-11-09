"""Legacy interpretation stays source-reported and read-only."""
from dataclasses import replace
from hashlib import sha256
import unittest

from crucis_causal.measurement.legacy import LegacyAttribution
from crucis_causal.reporting.legacy import (
    CERTIFICATE, MARKDOWN, ReceiptBinding, capture_legacy, capture_receipt, reconcile_receipts,
)


def digest(raw):
    return sha256(raw).hexdigest()


SOURCE = (
    b'{"body":{"certificate_format":"audit-certificate/1","protocol":{"version":"1.0"},'
    b'"numbers":{"/l0/0":{"value":0.1200}},"rerun":"do not invoke"},"sha256":"declared"}'
)
RECEIPT = (
    b'{"pass":true,"numbers_compared":1,"same_host":false,"tolerance":0.001,'
    b'"files_changed":[],"number_mismatches":[],"verdict_changes":[],"hash_ok":true}'
)


class ReportingLegacy(unittest.TestCase):
    def test_capture_preserves_reported_decimal_and_separate_presentation(self):
        attribution = LegacyAttribution(CERTIFICATE, digest(SOURCE), "explicit legacy fixture")
        capture = capture_legacy(SOURCE, attribution)
        self.assertEqual(capture.state, "reported")
        self.assertIn(b"0.1200", capture.raw)
        self.assertEqual(capture_legacy(SOURCE, replace(attribution, expected_sha256="0" * 64)).state, "held")
        presentation = b"# Legacy\n\n0.12\n"
        markdown = capture_legacy(presentation, LegacyAttribution(MARKDOWN, digest(presentation), "text"))
        self.assertEqual((markdown.state, markdown.raw), ("preserved", presentation))

    def test_conflicting_receipts_and_changed_comparison_basis(self):
        certificate = capture_legacy(SOURCE, LegacyAttribution(CERTIFICATE, digest(SOURCE), "source"))
        binding = ReceiptBinding(certificate.digest, digest(RECEIPT), "pinned verifier output",
                                 "legacy.audit-certificate/1.verify", "a" * 64)
        first = capture_receipt(RECEIPT, certificate, binding)
        self.assertEqual((first.state, first.tolerance, first.compared), ("passed", "0.001", 1))
        failed_bytes = RECEIPT.replace(b'"pass":true', b'"pass":false').replace(
            b'"verdict_changes":[]', b'"verdict_changes":[{"id":"k01"}]')
        second = capture_receipt(failed_bytes, certificate, replace(binding, receipt_digest=digest(failed_bytes)))
        self.assertEqual(reconcile_receipts(first, second), "disputed")
        self.assertEqual(reconcile_receipts(first, replace(
            second, binding=replace(second.binding, comparison_basis="b" * 64))), "different_scope")
        self.assertEqual(capture_receipt(failed_bytes, certificate, binding).state, "held")
