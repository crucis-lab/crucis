"""Exercise the fixed local S7 cases across their authorized boundaries."""
from dataclasses import replace
from hashlib import sha256
import unittest

from crucis_causal.execution.authority import Authority
from crucis_causal.execution.journal import Journal
from crucis_causal.execution.model import identity
from crucis_causal.protocol.kinds import BY_ID
from crucis_causal.reporting import codec
from crucis_causal.reporting.rendering import plan_render, render
from crucis_causal.validation.comparison import compare, compare_reporting
from crucis_causal.validation.gates import Assessment, assess_gate, selection_binding
from crucis_causal.validation.legacy import Association, capture_legacy, qualify_observation
from crucis_causal.validation.oracle import qualify
from crucis_causal.validation.planning import ROUTE
from crucis_causal.validation.recording import append, prepare_record, recover
from crucis_causal.validation.suite import evaluate_case
from crucis_causal.validation.work import LocalWork, prepare_work
from s6_wire_examples import Case
from s7_wire_examples import Example
from test_audit_finding_legacy import attribution, report
from test_audit_measurement_work import work_fixture
from test_audit_reporting_disclosure import custody
from test_audit_reporting_rendering import record, resolved
from test_audit_reporting_selection import bind
from test_audit_reporting_wire import payload
from test_audit_validation_oracle import panel, INDEPENDENT, verify_delivery
from test_audit_validation_work import work_plan


def assessed(plan, key, verdict, *, identifier, disposition, reason, qualified=True):
    return Assessment(identifier * 64, plan.pin, key, "f" * 64,
                      "qualified" if qualified else "failed",
                      "qualified" if qualified else "unresolved",
                      verdict, disposition, reason)


def presentations(observation, *, outward=False):
    """Bind both private presentations to one observed legacy decision."""
    decision = observation.findings["K12"]
    if decision["verdict"] != "fires":
        raise ValueError("directional_alarm_required")
    run, ids, supplied = custody()
    case = Case("s7.outward" if outward else "s7.private")
    source = supplied[run["package_id"]]
    case.audience = bind(case, "custody", source, ids["audience"])
    actor = next(row for row in run["records"] if row["record_type"] == "s3.component")
    case.origin = bind(case, "custody", source, actor["id"])
    case.records["frontier"]["payload"]["entries"][0]["position"] = case.audience
    case.records["disclosure"]["payload"].update(audience=case.audience, basis=[case.origin])
    statement = case.statement("The audit team reported a K12 alarm for directional reversals.")
    claim = case.claim("claim.reported", "attributed", "reported", {"statement": statement})
    view, selection = case.view({"reported": claim})
    package = case.snapshot(selection=selection).package
    if not outward:
        # The private fixture records the exact decision occurrence in the view scope.
        payload(package, "scope")["description"] = "Decision occurrence " + observation.occurrence
    for kind in ("markdown", "json"):
        plan = record(package, "plan", "render_plan",
                      plan_render(resolved(package, supplied), view, kind))
        result = render(resolved(package, supplied), plan)
        raw = result.source_bytes
        if kind == "markdown" and not outward:
            raw = raw.replace(b"directional reversals", b"adjacency loss")
        pin = codec.pin(raw)
        artifact = record(package, "artifact", "artifact", {
            "plan": plan, "media_type": result.media_type, "pin": pin,
        })
        mapping = record(package, "map", "presentation_map", {
            "plan": plan, "artifact": artifact, "realizations": result.realizations,
        })
        artifacts = {(package["snapshot_id"], "artifact"): raw}
        ref = {"ref_kind": "artifact", "artifact_record": artifact, "content_pin": pin}
        yield kind, raw, compare_reporting(resolved(package, supplied, artifacts), ref, mapping)
        package["records"] = [row for row in package["records"] if row["id"] not in {"plan", "artifact", "map"}]


class ValidationIntegration(unittest.TestCase):
    def test_failed_plant_and_intended_hold_keep_distinct_coverage(self):
        plan = work_plan()
        with work_fixture() as (root, journal, account, context):
            owner = Authority()
            worker = LocalWork(journal, account, context, owner, root)
            grant = lambda intent: owner.issue(intent.binding)
            failed = evaluate_case(plan, "k12.failed", panel("k12.failed"), INDEPENDENT,
                                   worker, grant, invocation="failed")
            self.assertEqual(failed.work.state, "not_performed")
            self.assertEqual(failed.comparisons.first_discrepancy, "construction")
            self.assertEqual(journal.head(account, context).value.revision, "1")
            wire = Example("integrated.failed")
            frozen = wire.package(wire.assessment())
            saved = prepare_record(frozen, journal.head(account, context).value, identity())

            def drop(label):
                if label == "after_journal_commit":
                    raise OSError("fixture reply loss")

            self.assertEqual(append(saved, journal, replace(context, fault=drop)).state, "unknown")
            cold = Journal(root)
            self.assertEqual(recover(saved, cold, replace(context, control=cold.control(account))).state,
                             "committed")
            hold = evaluate_case(plan, "k10.boundary", panel("k10.boundary"), INDEPENDENT,
                                 worker, grant, invocation="hold", verify_delivery=verify_delivery)
            self.assertEqual((hold.comparisons.measurement.state, hold.comparisons.decision.reason),
                             ("passed", "expected_hold"))
            self.assertIsNone(hold.work.findings["K10"]["reason"])
        gate = assess_gate(plan, [
            assessed(plan, "k12.failed", None, identifier="a", disposition="passed",
                     reason="failed_plant_recognized", qualified=False),
            assessed(plan, "k10.boundary", "inconclusive", identifier="b", disposition="passed",
                     reason="expected_hold"),
        ], "f"*64)
        self.assertEqual(gate.counts(kind="K12", stratum="positive").qualified, 0)
        self.assertEqual(gate.counts(kind="K10", stratum="boundary").holds, 1)

    def test_late_association_counts_once_with_competing_branch(self):
        plan = work_plan()
        pairs = panel("k12.balanced")
        expected = qualify(plan.select("k12.balanced"), pairs, independent_basis=INDEPENDENT)
        intent = prepare_work(plan, "k12.balanced", pairs, "summary")
        raw = report({"id": "K12", "kind": BY_ID["K12"]["kind"], "label": "exploratory",
                      "verdict": "fires", "stage": "initial -> final", "judged_on": "real",
                      "effect": {"right_to_wrong": 5, "wrong_to_right": 5, "net": 0,
                                 "units": 10, "sign_p": 319 / 512}})
        capture = capture_legacy(raw, attribution(raw), finding="K12")
        opening = qualify_observation(capture, intent, None, lambda *_: False)
        self.assertEqual(compare(plan, expected, opening).decision.state, "unresolved")
        receipt = b"controlled fixture, balanced association"
        assoc = Association(sha256(raw).hexdigest(), intent.input_pin, intent.opportunity,
                            "balanced", ROUTE, receipt)
        observed = qualify_observation(capture, intent, assoc, lambda binding, *_: binding.receipt == receipt)
        alarm = compare(plan, expected, observed)
        self.assertEqual(alarm.decision.state, "failed")
        self.assertIsNone(alarm.first_discrepancy)
        rows = [assessed(plan, "k12.balanced", "fires", identifier="c", disposition="failed", reason="false_alarm"),
                assessed(plan, "k12.balanced", None, identifier="d", disposition="unresolved", reason="wrong_arm")]
        disputed = assess_gate(plan, rows, "f"*64)
        self.assertEqual(disputed.counts(kind="K12", stratum="negative").qualified, 1)
        self.assertEqual(disputed.counts(kind="K12", stratum="negative").alarms, 0)
        choices = {"k12.balanced": rows[0].identity}
        authority = Authority()
        grant = authority.issue(selection_binding(plan, "f"*64, choices))
        chosen = assess_gate(plan, rows, "f"*64, choices=choices, authority=authority, grant=grant)
        self.assertEqual(chosen.counts(kind="K12", stratum="negative").alarms, 1)

    def test_private_and_outward_reporting_share_one_decision(self):
        plan = work_plan()
        with work_fixture() as (root, journal, account, context):
            owner = Authority()
            worker = LocalWork(journal, account, context, owner, root)
            result = evaluate_case(plan, "k12.strong", panel("k12.strong"), INDEPENDENT,
                                   worker, lambda intent: owner.issue(intent.binding), invocation="direction")
            self.assertEqual(result.comparisons.decision.state, "passed")
            private = list(presentations(result.work))
            outward = list(presentations(result.work, outward=True))
            self.assertEqual([checked.state for _, _, checked in private], ["failed", "passed"])
            self.assertEqual([checked.state for _, _, checked in outward], ["passed", "passed"])
            for _, artifact, _ in outward:
                self.assertNotIn(result.work.occurrence.encode(), artifact)
            self.assertEqual(journal.head(account, context).value.revision, "4")
