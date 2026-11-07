
"""B08 exact S5 capsule, local storage and disclosure tests."""

import unittest

from crucis_causal.execution import api
from crucis_causal.execution.model import identity, qualified, reference
from crucis_causal.finding import dumps, inspect
from crucis_causal.finding.publication import prepare_handoff, read_carrier, register_capsule
from crucis_causal.finding.resolution import ResolutionError, resolve

from test_audit_execution_journal import scratch
from test_audit_execution_publication import oracle, receipts
from test_audit_finding_wire import dep, example, external, payload
from test_audit_measurement_publication import s3_case


def public_view(env, outer, audience, *, allow=True, direct=False):
    package = example("restricted")
    version = outer.format["version"]
    selected = external("run", audience["target"], "s3.audience", version)
    package["audience"] = selected
    package["frontier"][0]["position"] = selected
    payload(package, "public-view")["authority"] = selected
    payload(package, "statement")["availability"]["reference"] = selected
    payload(package, "statement")["reported"][0]["text"] = payload(package, "public-view")["statements"][0]["assertion"]
    package["dependencies"] = [dep("run", outer.package_id, outer.format, outer.source_bytes)]
    sources = {row.package_id: row.source_bytes for row in env.context.read.views}
    sources = {key: sources[key] for key in {outer.package_id, *(
        row["package_id"] for row in outer.package["external_packages"])}}
    if direct:
        payload(package, "public-view")["statements"][0]["assurance"] = {
            "mode": "direct", "proof": [selected],
        }
    frozen = inspect(dumps(package))
    return resolve(frozen, sources, api.supplied_read({frozen.snapshot_id, *(sources if allow else ())}))


class FindingPublicationCases(unittest.TestCase):
    def test_public_bytes_and_lost_reply_without_duplicate_commit(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            outer, audience = env.target()
            register_capsule(env.registry.payloads)
            view = public_view(env, outer, audience)
            draft = prepare_handoff(view, audience, env.coordinator.audience_policies, env.context.read)
            self.assertEqual(read_carrier(draft.carrier, draft.read_context).source_bytes,
                             view.snapshot.source_bytes)
            self.assertNotIn(b"fixture-measurement", view.snapshot.source_bytes)
            env.include(*draft.read_context.views)
            request = env.publish_request(draft.draft)
            publication_id = next(p["value"]["value"] for p in request.parameters if p["key"] == "publication_id")
            plan = env.plan(request)
            self.assertEqual(plan.state, "completed", plan.issues)
            group, transmission = identity(), identity()
            packet = s3_case.packet(env, plan.value, group, transmission)

            def lost(label):
                if label == "publication_after_commit":
                    raise OSError("fixture lost reply")

            env.store_fault = lost
            admitted = env.admit(plan.value, group=group)
            self.assertEqual(admitted.state, "completed", admitted.issues)
            self.assertNotEqual(env.issue(admitted.value, transmission=transmission).state, "completed")
            cold, _ = s3_case.reopen(packet)
            register_capsule(cold.registry.payloads)
            found = cold.run(cold.lookup_request(plan.value.command, draft.draft, publication_id))
            self.assertEqual(found.state, "completed", found.issues)
            self.assertEqual(cold.store.artifacts.read(draft.draft.digest), draft.draft.bytes)
            self.assertEqual(len(oracle(cold)["publications"]), 1)

    def test_direct_assurance_requires_an_explicit_scoped_check(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            outer, audience = env.target()
            register_capsule(env.registry.payloads)
            direct = public_view(env, outer, audience, direct=True)
            policies = env.coordinator.audience_policies
            with self.assertRaisesRegex(ResolutionError, "direct_assurance_unestablished"):
                prepare_handoff(direct, audience, policies, env.context.read)
            prepared = prepare_handoff(direct, audience, policies, env.context.read,
                                       assurance_policy=lambda statement, proof:
                                       proof[0].contract["name"] == "s3.audience"
                                       and statement["assurance"]["mode"] == "direct")
            self.assertEqual(read_carrier(prepared.carrier, prepared.read_context).source_bytes,
                             direct.snapshot.source_bytes)

    def test_denied_closure_and_stale_pointer_preserve_committed_bytes(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            outer, audience = env.target()
            register_capsule(env.registry.payloads)
            denied = public_view(env, outer, audience, allow=False)
            with self.assertRaisesRegex(ResolutionError, "read_denied"):
                prepare_handoff(denied, audience, env.coordinator.audience_policies, env.context.read)
            view = public_view(env, outer, audience)
            prepared = prepare_handoff(view, audience, env.coordinator.audience_policies, env.context.read)
            env.include(*prepared.read_context.views)
            outcome = env.run(env.publish_request(prepared.draft))
            self.assertEqual(outcome.state, "completed", outcome.issues)
            rec = receipts(outcome)[0]
            receipt_package = next(v.package_id for v in outcome.records.dependencies
                                   if any(r["id"] == rec["id"] for r in v.records))
            ref = qualified(reference(rec["id"], "publication_receipt"), receipt_package)
            carrier = prepared.carrier.outer
            self.assertEqual(env.run(env.pointer_request(carrier, ref, "0")).state, "completed")
            self.assertNotEqual(env.run(env.pointer_request(carrier, ref, "0")).state, "completed")
            self.assertEqual(env.store.artifacts.read(prepared.draft.digest), prepared.draft.bytes)
