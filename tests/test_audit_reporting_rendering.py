"""Independent display and occurrence checks for the controlled formats."""
from fractions import Fraction
import json
import unittest

from crucis_causal.execution.api import supplied_read
from crucis_causal.reporting import codec
from crucis_causal.reporting.rendering import FIXED_TWO, check_fidelity, plan_render, render
from crucis_causal.reporting.resolution import ResolutionError, resolve
from test_audit_reporting_selection import actual_private
from test_audit_reporting_wire import payload


def record(package, identifier, kind, data):
    name = "s6." + kind
    package["records"].append({"id": identifier, "kind": name, "contract": codec.contract(name), "payload": data})
    package["records"].sort(key=lambda row: row["id"])
    return codec.local(identifier, name)


def resolved(package, supplied, artifacts=None):
    snapshot = codec.inspect(codec.dumps(package))
    return resolve(snapshot, supplied, supplied_read({snapshot.snapshot_id, *supplied}), artifacts=artifacts)


def rendered_fixture(name, *, value=Fraction(3, 25), transform=None):
    snap, supplied, _, view, _ = actual_private(value=value)
    package = snap.package
    transforms = None if transform is None else {"claim.contrast": transform}
    plan = record(package, "render", "render_plan",
                  plan_render(resolved(package, supplied), view, name, transforms=transforms))
    rendering = render(resolved(package, supplied), plan)
    artifact = record(package, "rendered", "artifact", {
        "plan": plan, "media_type": rendering.media_type, "pin": rendering.pin,
    })
    mapping = record(package, "map", "presentation_map", {
        "plan": plan, "artifact": artifact, "realizations": rendering.realizations,
    })
    artifact_ref = {"ref_kind": "artifact", "artifact_record": artifact, "content_pin": rendering.pin}
    supplied_artifacts = {(snap.snapshot_id, "rendered"): rendering.source_bytes}
    return package, supplied, supplied_artifacts, plan, artifact_ref, mapping


class ReportingRendering(unittest.TestCase):
    def test_separate_artifact_maps_and_exact_values(self):
        for format_key in ("markdown", "json"):
            package, supplied, artifacts, plan, artifact, mapping = rendered_fixture(format_key)
            context = resolved(package, supplied, artifacts)
            value = check_fidelity(context, artifact, mapping)
            self.assertEqual(render(context, plan), value)
            locator = value.realizations[0]["locator"]
            if format_key == "json":
                entry = json.loads(value.source_bytes)["claims"]["claim.contrast"]["bindings"]["value"]
                self.assertEqual(entry["value"]["number"],
                                 {"number_kind": "rational", "numerator": "3", "denominator": "25"})
                self.assertEqual(locator["keys"], ["claims", "claim.contrast"])
            else:
                self.assertIn(b"0\\.12", value.source_bytes)
                self.assertEqual(locator["locator_kind"], "utf8_span")

    def test_rounded_value_has_explicit_exact_context(self):
        package, supplied, artifacts, _, artifact, mapping = rendered_fixture(
            "json", value=Fraction(249, 2500), transform=FIXED_TWO)
        result = check_fidelity(resolved(package, supplied, artifacts), artifact, mapping)
        entry = json.loads(result.source_bytes)["claims"]["claim.contrast"]["bindings"]["value"]
        self.assertIn("approximately 0.10 (exact 0.0996)", entry["display"])
        self.assertEqual(codec.read_number(entry["value"]["number"]), Fraction(249, 2500))

    def test_wrong_map_dropped_occurrence_and_misleading_bytes_fail(self):
        package, supplied, artifacts, plan, artifact, mapping = rendered_fixture("json")
        row = payload(package, "map")["realizations"][0]
        row["locator"]["keys"][-1] = "elsewhere"
        with self.assertRaisesRegex(ResolutionError, "realization_fidelity_mismatch"):
            check_fidelity(resolved(package, supplied, artifacts), artifact, mapping)
        original = artifacts[(package["snapshot_id"], "rendered")]
        replacement = original.replace(b"0.12", b"0.09")
        self.assertNotEqual(original, replacement)
        artifacts[(package["snapshot_id"], "rendered")] = replacement
        payload(package, "rendered")["pin"] = artifact["content_pin"] = codec.pin(replacement)
        with self.assertRaisesRegex(ResolutionError, "artifact_fidelity_mismatch"):
            check_fidelity(resolved(package, supplied, artifacts), artifact, mapping)
        payload(package, "render")["occurrences"] = []
        with self.assertRaisesRegex(ResolutionError, "render_coverage_mismatch"):
            render(resolved(package, supplied, artifacts), plan)
