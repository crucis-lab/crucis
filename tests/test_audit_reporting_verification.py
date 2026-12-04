"""Verification states remain scoped to the exact plan and observed basis."""
import unittest

from crucis_causal.reporting import codec
from crucis_causal.reporting.verification import prepare_certificate, verify_supplied
from test_audit_reporting_rendering import record, rendered_fixture, resolved
from test_audit_reporting_wire import payload


def check(key, method, subject, parameters, *, dependencies=(), prerequisites=(), required=True):
    contract = codec.contract("s6.check." + method)
    return {
        "key": key, "subject": subject, "method": contract, "required": required,
        "criterion": {"contract": contract, "parameters": parameters},
        "dependencies": list(dependencies), "prerequisites": list(prerequisites),
    }


def certification(*, missing_map=False, wrong_prerequisite=False):
    package, supplied, blobs, plan, artifact, mapping = rendered_fixture("json")
    art_subject = {"kind": "artifact", "ref": artifact}
    claim = codec.local("claim.contrast", "s6.claim")
    subject = {"kind": "record", "ref": claim}
    checks = [
        check("fidelity", "fidelity", art_subject, {
            "representation": codec.contract("s6.representation.json"), "strategy": "canonical_rebuild",
        }, prerequisites=["lineage"] if wrong_prerequisite else []),
        check("integrity", "integrity", art_subject, {"extent": "whole"}),
        check("lineage", "lineage", subject, {"scope": "selected_claim"}),
        check("replay", "decision_replay", subject, {"comparison": "exact_trace", "roles": ["outcome"]}, required=False),
    ]
    view = codec.local("view", "s6.view")
    check_plan = record(package, "checks", "check_plan", {"view": view, "checks": checks})
    binding = {"key": "json", "artifact": artifact}
    if not missing_map:
        binding["map"] = mapping
    certificate = record(package, "cert", "certificate", prepare_certificate(
        resolved(package, supplied, blobs), view, check_plan, [binding],
    ))
    verifier = payload(package, "request")["origin"]
    scope = codec.local("scope", "s6.scope")
    position = payload(package, "frontier")["entries"][0]["position"]
    context = {"verifier": verifier, "boundary": {"boundary_kind": "source_position", "position": position},
               "access_scope": scope}
    return package, supplied, blobs, certificate, context


class ReportingVerification(unittest.TestCase):
    def test_declaration_and_observed_checks_are_separate(self):
        package, supplied, blobs, certificate, context = certification()
        account = resolved(package, supplied, blobs)
        self.assertNotIn("outcome", payload(package, "cert"))
        for key in ("integrity", "fidelity"):
            draft = verify_supplied(account, certificate, key, **context)
            self.assertEqual(draft.state, "passed", draft.issue)
            self.assertEqual(draft.payload["certificate"], certificate)
        selected = verify_supplied(account, certificate, "lineage",
                                   qualification=lambda *_: True, **context)
        self.assertEqual(selected.state, "passed", selected.issue)
        unrun = verify_supplied(account, certificate, "replay", **context)
        self.assertEqual(unrun.state, "unperformed")

    def test_missing_map_does_not_change_artifact_integrity(self):
        package, supplied, blobs, certificate, context = certification(missing_map=True)
        account = resolved(package, supplied, blobs)
        result = verify_supplied(account, certificate, "fidelity", **context)
        self.assertEqual(result.payload["outcome"]["state"], "unavailable")
        self.assertIn("map_unavailable", result.issue)
        self.assertEqual(verify_supplied(account, certificate, "integrity", **context).state, "passed")

    def test_failed_and_blocked_checks_are_distinct(self):
        package, supplied, blobs, certificate, context = certification(wrong_prerequisite=True)
        artifact = (package["snapshot_id"], "rendered")
        blobs[artifact] = blobs[artifact] + b"!"
        account = resolved(package, supplied, blobs)
        failed = verify_supplied(account, certificate, "integrity", **context)
        self.assertEqual(failed.state, "failed")
        held = verify_supplied(account, certificate, "fidelity", **context)
        self.assertEqual(held.state, "unavailable")
        self.assertEqual(held.issue, "check_prerequisite_unestablished")
