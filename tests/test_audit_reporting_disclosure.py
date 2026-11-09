"""Audience-closed S6 outward snapshots and correction controls."""
from dataclasses import replace
import unittest

from crucis_causal.execution.api import supplied_read
from crucis_causal.reporting import codec
from crucis_causal.reporting.disclosure import ProjectionPolicy, project
from crucis_causal.reporting.resolution import ResolutionError, identity, resolve, whole
from s6_wire_examples import Case
from test_audit_measurement_planning import predecessor_bytes
from test_audit_reporting_selection import bind


def custody():
    packages, _ = predecessor_bytes()
    run, _, ids = packages["execution"]
    supplied = {pkg.get("package_id", pkg.get("snapshot_id")): raw for pkg, raw, _ in packages.values()}
    return run, ids, supplied


def outward(source, previous=None, *, leak=False, wrong_key=False):
    run, ids, supplied = source
    supplied = dict(supplied)
    case = Case("outward.a2" if previous is None else "outward.notice")
    raw = supplied[run["package_id"]]
    case.audience = bind(case, "custody", raw, ids["audience"])
    component = next(row for row in run["records"] if row["record_type"] == "s3.component")
    case.origin = bind(case, "custody", raw, component["id"])
    case.records["frontier"]["payload"]["entries"][0]["position"] = case.audience
    case.records["disclosure"]["payload"].update(audience=case.audience, basis=[case.origin])
    if previous is None:
        statement = case.statement("The audit team reported that R1 was met.")
        claims = {"reported": case.claim("claim.reported", "attributed", "reported", {"statement": statement})}
    else:
        prior, prior_inputs, _, prior_policy = previous
        supplied.update(prior_inputs.supplied)
        supplied[prior.snapshot_id] = prior.source_bytes
        statement = case.statement("The earlier A2 report is superseded.")
        target = case.dependency("prior", prior, "release", "release")
        status = case.add("status", "status", relation={"kind": "superseded"}, affected=target,
                          affected_keys=["private-role" if wrong_key else "reported"], basis=statement)
        claims = {"notice": case.claim("claim.notice", "status", "superseded", {"status": status})}
    view, selection = case.view(claims)
    certificate, bindings = case.render(view, claims, ["markdown"])
    release = case.release(view, certificate, bindings)
    if leak:
        case.source("protected", "hidden", "s5.assessment", codec.VERSION)
    snapshot = case.snapshot(selection=selection, release=release)
    artifacts = dict(case.artifacts)
    if previous is not None:
        artifacts.update(prior_inputs.artifacts)
    account = resolve(snapshot, supplied, supplied_read({snapshot.snapshot_id, *supplied}), artifacts=artifacts)
    reader = account.reader()
    audience = whole(reader, case.audience, "s3.audience")
    origin = whole(reader, statement, "s6.statement")
    approved = tuple((key, codec.pin(value)["value"]) for key, value in supplied.items())
    policy = ProjectionPolicy(identity(audience), ((snapshot.snapshot_id, snapshot.digest), *approved),
                              (identity(origin),), "s6.policy.report", codec.VERSION)
    return snapshot, account, view, policy


class ReportingDisclosure(unittest.TestCase):
    def test_dated_summary_and_status_only_notice(self):
        source = custody()
        previous = outward(source)
        prior, account, view, policy = previous
        self.assertEqual(project(account, view, policy).view.package_id, prior.snapshot_id)
        notice, account, view, policy = outward(source, previous)
        self.assertEqual(project(account, view, policy).view.package_id, notice.snapshot_id)
        self.assertNotIn(b"replacement", notice.source_bytes)

    def test_deny_undeclared_public_approval_or_unapproved_statement(self):
        snapshot, account, view, policy = outward(custody(), leak=True)
        with self.assertRaisesRegex(ResolutionError, "outward_dependency_not_approved"):
            project(account, view, policy)
        snapshot, account, view, policy = outward(custody())
        with self.assertRaisesRegex(ResolutionError, "outward_statement_not_approved"):
            project(account, view, replace(policy, approved_statements=()))

    def test_notice_cannot_claim_an_unapproved_role_of_the_old_report(self):
        source = custody()
        _, account, view, policy = outward(source, outward(source), wrong_key=True)
        with self.assertRaisesRegex(ResolutionError, "status_affected_scope_mismatch"):
            project(account, view, policy)
