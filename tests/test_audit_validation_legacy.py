"""Historical source labels, extent, and exact association controls."""
from dataclasses import replace
from hashlib import sha256
import unittest

from crucis_causal.protocol.kinds import BY_ID
from crucis_causal.reporting.legacy import CERTIFICATE, ReceiptBinding
from crucis_causal.validation.comparison import compare
from crucis_causal.validation.legacy import Association, capture_legacy, capture_receipt, qualify_observation, reconcile_receipts
from crucis_causal.validation.planning import ROUTE
from crucis_causal.validation.work import prepare_work
from test_audit_finding_legacy import attribution, report
from test_audit_reporting_legacy import RECEIPT, SOURCE
from test_audit_validation_oracle import oracle, panel
from test_audit_validation_work import work_plan


class ValidationLegacy(unittest.TestCase):
    def test_qualified_historical_observation_needs_exact_binding(self):
        plan = work_plan()
        intent = prepare_work(plan, "k12.balanced", panel("k12.balanced"), "archive")
        row = {"id": "K12", "kind": BY_ID["K12"]["kind"], "label": "exploratory",
               "verdict": "clear", "stage": "initial -> final", "judged_on": "real",
               "effect": {"right_to_wrong": 5, "wrong_to_right": 5, "net": 0,
                          "units": 10, "sign_p": 319 / 512}}
        raw = report(row)
        capture = capture_legacy(raw, attribution(raw), finding="K12")
        self.assertEqual(capture.reported["finding"]["label"], "exploratory")
        self.assertEqual(qualify_observation(capture, intent, None, lambda *_: True).state, "unknown")
        assoc = Association(sha256(raw).hexdigest(), intent.input_pin, intent.opportunity,
                            "historical-occurrence", ROUTE, b"pinned comparison basis")
        wrong = qualify_observation(capture, intent, replace(assoc, opportunity="k12.strong"), lambda *_: True)
        self.assertEqual(wrong.state, "disputed")
        self.assertEqual(qualify_observation(capture, intent, assoc, lambda *_: False).state, "unknown")
        observed = qualify_observation(capture, intent, assoc, lambda *_: True)
        self.assertEqual(compare(plan, oracle("k12.balanced"), observed).decision.state, "passed")

    def test_original_verifier_tolerance_and_conflict_remain_scoped(self):
        source = capture_legacy(SOURCE, attribution(SOURCE, CERTIFICATE))
        binding = ReceiptBinding(source.digest, sha256(RECEIPT).hexdigest(), "stored check",
                                 "legacy.audit-certificate/1.verify", "a"*64)
        observed = capture_receipt(RECEIPT, source, binding)
        self.assertEqual((observed.state, observed.tolerance, observed.compared), ("passed", "0.001", 1))
        bad = RECEIPT.replace(b'"pass":true', b'"pass":false')
        other = capture_receipt(bad, source, replace(binding, receipt_digest=sha256(bad).hexdigest()))
        self.assertEqual(reconcile_receipts(observed, other), "disputed")
