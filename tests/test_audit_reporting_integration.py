"""Cross-subsystem S6 reporting and offline entry point conformance."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

from crucis_causal.finding import dumps as dump_finding
from crucis_causal.finding.evidence import materialize_recorded
from crucis_causal.finding.work import Coordinator
from crucis_causal.reporting import codec
from crucis_causal.reporting.rendering import plan_render, render
from crucis_causal.reporting.selection import check_lineage, select
from test_audit_finding_integration import qualified_plan
from test_audit_finding_planning import REQUEST, view as prior_view
from test_audit_finding_wire import rational
from test_audit_measurement_work import work_fixture
from test_audit_reporting_rendering import record, resolved
from test_audit_reporting_selection import actual_private, bind
from test_audit_reporting_wire import FIXTURES, payload, specimen


def evaluated_report(value, prepared, material, name):
    snapshot, supplied, selected, view, contrast = actual_private(value=value, prepared=prepared, name=name)
    package = snapshot.package
    upstream = material.view.snapshot.package
    upstream["snapshot_id"] += ".registration-unresolved"
    assessment = payload(upstream, "assessment")
    assessment["registration"] = {
        "state": "unresolved", "reason": "ordering_unresolved", "basis": assessment["basis"],
    }
    raw_s5 = dump_finding(upstream)
    supplied.update(material.view.supplied)
    supplied[upstream["snapshot_id"]] = raw_s5
    holder = type("DependencyHolder", (), {})()
    holder.dependencies = {row["key"]: row for row in package["dependencies"]}
    actual = bind(holder, "decision", raw_s5, "assessment")
    decision = bind(holder, "decision", raw_s5, "decision")
    ref = assessment["question"]
    question_package = next(item for item in upstream["dependencies"] if item["key"] == ref["dependency_key"])
    question = bind(holder, "question", supplied[question_package["package_id"]], ref["target_id"])
    package["dependencies"] = sorted(holder.dependencies.values(), key=lambda row: row["key"])
    scope = codec.local("scope", "s6.scope")
    p = payload(package, "scope")
    p["subjects"] = sorted([*p["subjects"], question], key=codec.canonical)
    result = payload(upstream, "decision")["outcome"]["state"]
    verdict = record(package, "claim.verdict", "claim", {
        "subject": scope, "scope": scope, "claim_kind": "verdict", "value": result,
        "basis": {"assessment": actual, "decision": decision}, "qualifiers": [],
    })
    registration = record(package, "claim.registration", "claim", {
        "subject": scope, "scope": scope, "claim_kind": "registration", "value": "unresolved",
        "basis": {"assessment": actual, "support": {
            "state": "gap", "reason": "ordering_unresolved", "scope": scope,
        }}, "qualifiers": [],
    })
    payload(package, "request")["roster"]["keys"] = ["contrast", "registration", "verdict"]
    payload(package, "view")["roles"].extend([
        {"key": "registration", "state": "claims", "claims": [registration]},
        {"key": "verdict", "state": "claims", "claims": [verdict]},
    ])
    account = resolved(package, supplied)
    return package, supplied, selected, view, (contrast, registration, verdict), account


class ReportingIntegration(unittest.TestCase):
    def test_private_a2_and_corrected_basis_keep_original_and_new_verdict(self):
        evidence = []
        with work_fixture() as (_, journal, account, context):
            for name, value in (("initial", Fraction(3, 25)), ("corrected", Fraction(9, 100))):
                prepared = qualified_plan(rational(value.numerator, value.denominator), name=name)
                intent, supplied, registry, evaluator = prepared
                original = prior_view(intent, supplied)
                coordinator = Coordinator(journal, account, context, [evaluator])
                work = coordinator.execute(REQUEST, name, original)
                self.assertEqual(coordinator.record(work).state, "committed")
                material = materialize_recorded(REQUEST, original, registry, coordinator, name,
                                                work.basis_digest, "finding." + name)
                evidence.append(evaluated_report(value, prepared, material, name))
            checked = []
            for package, supplied, selected, view, claims, report in evidence:
                self.assertEqual(select(report, selected).state, "selected")
                values = []
                for claim in claims:
                    def scope_qualified(reader, view, item, source, support, frontier):
                        kind = item.value["payload"]["claim_kind"]
                        return (frontier.record_id == "frontier" and (
                            kind == "measurement" and source.contract["name"] == "s4.result" and bool(support)
                            or kind in {"registration", "verdict"} and source.contract["name"] == "s5.assessment"))
                    values.append(check_lineage(report.reader(), view, claim, scope_qualified).value["payload"]["value"])
                checked.append(values)
                for mode in ("markdown", "json"):
                    plan = record(package, "plan." + mode, "render_plan", plan_render(report, view, mode))
                    rendered = render(resolved(package, supplied), plan)
                    self.assertTrue(rendered.source_bytes)
            self.assertEqual([row[2] for row in checked], ["met", "missed"])
            self.assertEqual([codec.read_number(row[0]["number"]) for row in checked],
                             [Fraction(3, 25), Fraction(9, 100)])
            self.assertEqual([row[1] for row in checked], ["unresolved", "unresolved"])

    def test_cli_inspection_reports_only_wire_syntax(self):
        for name in ("private-a2", "public-a2", "public-notice", "interrupted-c"):
            with self.subTest(name=name):
                result = subprocess.run([sys.executable, "-B", "-m", "crucis_causal.reporting", "inspect",
                                         str(FIXTURES / (name + ".json"))], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), {
                    "snapshot_id": specimen(name).snapshot_id, "account_id": specimen(name).account_id,
                    "sha256": specimen(name).digest, "scope": "wire_syntax",
                })
