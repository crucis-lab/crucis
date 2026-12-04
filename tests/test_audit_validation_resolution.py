"""S7 supplied bridges and bounded reference recovery."""
import json
import unittest

from crucis_causal.execution.api import supplied_read
from crucis_causal.reporting import codec as report
from crucis_causal.validation import codec
from crucis_causal.validation.resolution import ResolutionError, resolve
from s7_wire_examples import Example
from test_audit_reporting_rendering import rendered_fixture


class ValidationResolution(unittest.TestCase):
    def fixture(self, kind="json"):
        package, supplied, artifacts, _, _, mapping = rendered_fixture(kind)
        report_snapshot = report.inspect(report.dumps(package))
        example = Example("resolution")
        ref = example.prior("report", report_snapshot, mapping["target_id"], "scope")
        example.dependencies["report"]["format"] = report.contract(report.FORMAT)
        ref["expected_contract"] = report.contract("s6.presentation_map")
        ref["selector"] = {"selector_kind": "member", "key": "claim.contrast",
                           "expected_member": codec.contract("s7.member.s6.map_realization")}
        example.records["scope"]["payload"]["subjects"] = [ref]
        snapshot = example.package(example.scope)
        supplied[report_snapshot.snapshot_id] = report_snapshot.source_bytes
        return snapshot, supplied, artifacts, ref, report_snapshot.snapshot_id

    def test_s6_occurrence_and_denied_or_missing_proof(self):
        for kind in ("json", "markdown"):
            snapshot, supplied, artifacts, ref, report_id = self.fixture(kind)
            grant = supplied_read({snapshot.snapshot_id, *supplied})
            seen = resolve(snapshot, supplied, grant, artifacts=artifacts).reader().read(ref)
            self.assertEqual(seen.value["occurrence"]["key"], "claim.contrast")
            self.assertEqual(seen.value["artifact_id"], "rendered")
            with self.assertRaisesRegex(ResolutionError, "read_denied"):
                resolve(snapshot, supplied, supplied_read({snapshot.snapshot_id})).reader().read(ref)
            with self.assertRaisesRegex(ResolutionError, "dependency_unavailable"):
                resolve(snapshot, {}, grant).reader().read(ref)
            supplied[report_id] += b" "
            with self.assertRaisesRegex(ResolutionError, "integrity_mismatch"):
                resolve(snapshot, supplied, grant, artifacts=artifacts).reader().read(ref)

    def test_mismatched_member_does_not_fall_back_to_whole(self):
        snapshot, supplied, artifacts, ref, _ = self.fixture()
        grant = supplied_read({snapshot.snapshot_id, *supplied})
        ref["selector"]["key"] = "unknown"
        with self.assertRaisesRegex(ResolutionError, "selector_target"):
            resolve(snapshot, supplied, grant, artifacts=artifacts).reader().read(ref)

    def test_actual_s1_through_s6_readers_are_admitted(self):
        package, sources, artifacts, _, _, _ = rendered_fixture("json")
        report_snapshot = report.inspect(report.dumps(package))
        sources[report_snapshot.snapshot_id] = report_snapshot.source_bytes
        example = Example("predecessors")
        by_subsystem = {}
        for raw in sources.values():
            source = json.loads(raw)
            for row in source["records"]:
                contract = row["contract"]
                prefix = contract["name"].split(".")[0]
                if prefix not in {"s1", "s2", "s3", "s4", "s5", "s6"} or prefix in by_subsystem:
                    continue
                identity = source.get("snapshot_id", source.get("package_id"))
                dep = next((key for key, desc in example.dependencies.items() if desc["package_id"] == identity), prefix)
                example.dependencies[dep] = {"key": dep, "package_id": identity,
                                             "format": source["format"], "pin": codec.pin(raw)}
                by_subsystem[prefix] = codec.external(dep, row["id"], contract["name"], contract["version"])
        self.assertEqual(set(by_subsystem), {"s1", "s2", "s3", "s4", "s5", "s6"})
        snapshot = example.package(example.scope)
        reader = resolve(snapshot, sources, supplied_read({snapshot.snapshot_id, *sources}), artifacts=artifacts).reader()
        for subsystem, ref in by_subsystem.items():
            self.assertEqual(reader.read(ref).contract["name"].split(".")[0], subsystem)
