"""Authorized release and actual local S3 delivery recovery controls."""
import unittest

from crucis_causal.connections.model import Builder as SourceBuilder
from crucis_causal.execution.model import Builder, identity as operation_id
from crucis_causal.reporting import codec
from crucis_causal.reporting.disclosure import ProjectionPolicy
from crucis_causal.reporting.publication import (
    prepare_carrier, prepare_release, publication_intent, read_carrier, reconcile_issued_receipt, register_capsule,
)
from crucis_causal.reporting.rendering import plan_render, render
from crucis_causal.reporting.resolution import ResolutionError, identity, whole
from crucis_causal.reporting.verification import prepare_certificate
from s6_wire_examples import Case
from test_audit_execution_journal import scratch
from test_audit_execution_publication import oracle
from test_audit_measurement_publication import s3_case
from test_audit_reporting_rendering import record, resolved
from test_audit_reporting_selection import bind
from test_audit_reporting_verification import check
from test_audit_reporting_wire import payload


def package_for(env, *, omit_map=False, name="dated.a2", custody=None, previous=None):
    owner_view, audience = env.target() if custody is None else custody
    case = Case(name)
    case.audience = bind(case, "custody", owner_view.source_bytes, audience["target"])
    actor = next(row for row in owner_view.records if row["record_type"] == "s3.component")
    case.origin = bind(case, "custody", owner_view.source_bytes, actor["id"])
    case.records["frontier"]["payload"]["entries"][0]["position"] = case.audience
    case.records["disclosure"]["payload"].update(audience=case.audience, basis=[case.origin])
    if previous is None:
        statement = case.statement("The audit team reported that R1 was met.")
        claim = case.claim("claim.attributed", "attributed", "reported", {"statement": statement})
    else:
        statement = case.statement("The A2 release has been superseded.")
        prior = case.dependency("public-a2", previous.release.account.snapshot, "release", "release")
        status = case.add("status", "status", relation={"kind": "superseded"}, affected=prior,
                          affected_keys=["reported"], basis=statement)
        claim = case.claim("claim.status", "status", "superseded", {"status": status})
    view, selection = case.view({"reported": claim})
    package = case.snapshot(selection=selection).package
    supplied = {item.package_id: item.source_bytes for item in env.context.read.views
                if item.package_id in {owner_view.package_id, *(d["package_id"] for d in owner_view.package["external_packages"])}}
    if previous is not None:
        prior_account = previous.release.account
        supplied.update(prior_account.supplied)
        supplied[prior_account.snapshot.snapshot_id] = prior_account.snapshot.source_bytes
    plan = record(package, "render", "render_plan",
                  plan_render(resolved(package, supplied), view, "markdown"))
    rendered = render(resolved(package, supplied), plan)
    artifact = record(package, "artifact", "artifact", {
        "plan": plan, "media_type": rendered.media_type, "pin": rendered.pin,
    })
    mapping = record(package, "map", "presentation_map", {
        "plan": plan, "artifact": artifact, "realizations": rendered.realizations,
    })
    artifact_ref = {"ref_kind": "artifact", "artifact_record": artifact, "content_pin": rendered.pin}
    blobs = {(package["snapshot_id"], "artifact"): rendered.source_bytes}
    if previous is not None:
        blobs.update(prior_account.artifacts)
    cp = record(package, "checks", "check_plan", {"view": view, "checks": [
        check("attribution", "attributed_statement", {"kind": "record", "ref": claim},
              {"mode": "authorized_attribution"}),
        check("fidelity", "fidelity", {"kind": "artifact", "ref": artifact_ref},
              {"representation": codec.contract("s6.representation.markdown"), "strategy": "canonical_rebuild"}),
    ]})
    cert = record(package, "cert", "certificate", prepare_certificate(
        resolved(package, supplied, blobs), view, cp,
        [{"key": "report", "artifact": artifact_ref, "map": mapping}],
    ))

    def record_bytes(ref):
        target = next(row for row in package["records"] if row["id"] == ref["target_id"])
        return {"kind": "record_bytes", "ref": ref, "pin": codec.pin(codec.canonical(target))}

    members = [{"key": "certificate", "role": "certificate", "subject": record_bytes(cert)},
               {"key": "report", "role": "artifact", "subject": artifact_ref}]
    if not omit_map:
        members.insert(1, {"key": "map", "role": "map", "subject": record_bytes(mapping)})
    release = record(package, "release", "release", {
        "view": view, "audience": case.audience, "profile": codec.contract("s6.release.dated"),
        "members": members,
    })
    payload(package, "account")["entries"].insert(0, {"key": "release", "entry": release})
    account = resolved(package, supplied, blobs)
    reader = account.reader()
    scope = case.scope
    verify = {"verifier": case.origin, "boundary": {
        "boundary_kind": "source_position", "position": case.audience,
    }, "access_scope": scope}
    policy = ProjectionPolicy(identity(whole(reader, case.audience, "s3.audience")),
                              ((account.snapshot.snapshot_id, account.snapshot.digest), *(
                                  (key, codec.pin(raw)["value"]) for key, raw in supplied.items()
                              )), (identity(whole(reader, statement, "s6.statement")),),
                              "s6.policy.report", codec.VERSION)
    return account, release, verify, policy


def prepare(env, **options):
    account, release, verify, policy = package_for(env, **options)
    ready = prepare_release(account, release, verify, disclosure_policy=policy)
    register_capsule(env.registry.payloads)
    carrier = prepare_carrier(
        ready, env.coordinator.audience_policies, env.context.read,
        source_builder=SourceBuilder("Explicit S6 delivered bytes"),
        outer_builder=Builder("S6 fixture release"),
    )
    env.include(*carrier.context.views)
    return carrier


class ReportingPublication(unittest.TestCase):
    def test_missing_required_map_blocks_delivery(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            account, release, verify, policy = package_for(env, omit_map=True)
            with self.assertRaisesRegex(ResolutionError, "required_release_inventory_unestablished"):
                prepare_release(account, release, verify, disclosure_policy=policy)
            self.assertEqual(oracle(env)["publications"], [])

    def test_local_carrier_and_lost_commit_reply_reconcile(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            carrier = prepare(env)
            publication = operation_id()
            intent = publication_intent(carrier, env.store.namespace, publication)
            self.assertEqual(read_carrier(carrier), carrier.release.account.snapshot)
            request = env.publish_request(carrier.draft, publication_id=publication)
            planned = env.plan(request)
            self.assertEqual(planned.state, "completed", planned.issues)

            def dropped(label):
                if label == "publication_after_commit":
                    raise OSError("fixture commit reply lost")

            env.store_fault = dropped
            admitted = env.admit(planned.value)
            result = env.issue(admitted.value)
            self.assertEqual(reconcile_issued_receipt(intent, result, env.context.read).state, "unknown")
            self.assertEqual(len(oracle(env)["publications"]), 1)
            env.store_fault = None
            found = env.run(env.lookup_request(planned.value.command, carrier.draft, publication))
            self.assertEqual(found.state, "completed", found.issues)
            recovered = reconcile_issued_receipt(intent, found, env.context.read)
            self.assertEqual(recovered.state, "committed", recovered.issue)
            self.assertEqual(recovered.release, carrier.release.release)
            self.assertEqual(len(oracle(env)["publications"]), 1)
