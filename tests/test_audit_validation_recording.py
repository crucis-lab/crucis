"""Cold journal reconciliation and immutable reassessment binding."""
from dataclasses import replace
import json
import unittest

from crucis_causal.execution.api import supplied_read
from crucis_causal.execution.authority import Authority
from crucis_causal.execution.journal import Journal
from crucis_causal.execution.model import identity
from crucis_causal.validation import codec
from crucis_causal.validation.recording import append, recover, prepare_record
from crucis_causal.validation.recording import authority_binding, prepare_reassessment, revision_binding
from crucis_causal.validation.resolution import ResolutionError, resolve
from s7_wire_examples import Example
from test_audit_measurement_work import work_fixture
from test_audit_reporting_selection import actual_private


class ValidationRecording(unittest.TestCase):
    def test_lost_append_reconciles_exact_bytes_in_new_journal_instance(self):
        example = Example("record")
        snapshot = example.package(example.assessment())
        with work_fixture() as (root, journal, account, context):
            intent = prepare_record(snapshot, journal.head(account, context).value, identity())

            def dropped(label):
                if label == "after_journal_commit":
                    raise OSError("lost reply")

            self.assertEqual(append(intent, journal, replace(context, fault=dropped)).state, "unknown")
            reopened = Journal(root)
            cold = replace(context, control=reopened.control(account))
            self.assertEqual(recover(intent, reopened, cold).state, "committed")
            self.assertEqual(append(intent, reopened, cold).state, "committed")
            self.assertEqual(reopened.head(account, cold).value.revision, "2")

    def test_revision_requires_same_opportunity_new_frontier_and_live_authority(self):
        _, supplied, _, _, _ = actual_private()
        raw, owner = next((raw, view) for raw in supplied.values() for view in (json.loads(raw),)
                          if any(row.get("record_type") == "s3.audience" for row in view["records"]))
        audience = next(r for r in owner["records"] if r["record_type"] == "s3.audience")
        key = "real-custody"
        before = Example("revision")
        before.dependencies[key] = {"key": key, "package_id": owner["package_id"], "format": owner["format"],
                                    "pin": codec.pin(raw)}
        before.audience = codec.external(key, audience["id"], audience["contract"]["name"],
                                        audience["contract"]["version"])
        prior = before.package(before.assessment())
        after = Example("revision.next")
        after.dependencies[key] = before.dependencies[key]
        after.audience = before.audience
        after.opportunity = after.prior("original", prior, "opportunity", "opportunity")
        after.records["roster"]["payload"]["opportunities"][0]["ref"] = after.opportunity
        after.records["frontier"]["payload"]["scope"] = after.prior("original", prior, "scope", "scope")
        predecessor = after.prior("original", prior)
        revision = {"predecessor": predecessor, "change": "association", "basis": [after.frontier]}
        successor = after.assessment(revision=revision)
        snapshot = after.package(successor)
        sources = {prior.snapshot_id: prior.source_bytes, owner["package_id"]: raw}
        reader = resolve(snapshot, sources, supplied_read({snapshot.snapshot_id, *sources})).reader()
        binding = revision_binding(reader, successor)
        self.assertNotEqual(binding.new_frontier, binding.old_frontier)
        authority = Authority()
        with self.assertRaisesRegex(ResolutionError, "adjudication_denied"):
            prepare_reassessment(reader, successor, authority, None, lambda _: True)
        grant = authority.issue(authority_binding(binding))
        self.assertEqual(prepare_reassessment(reader, successor, authority, grant, lambda _: True), binding)
        with self.assertRaisesRegex(ResolutionError, "basis_unqualified"):
            prepare_reassessment(reader, successor, authority, grant, lambda _: False)

    def test_precommit_failure_and_stale_head_preserve_original_snapshot(self):
        example = Example("stale")
        snapshot = example.package(example.assessment())
        with work_fixture() as (_, journal, account, context):
            head = journal.head(account, context).value
            first = prepare_record(snapshot, head, identity())

            def stopped(label):
                if label == "before_journal_commit":
                    raise OSError("fixture interrupted before commit")

            self.assertEqual(append(first, journal, replace(context, fault=stopped)).state, "unknown")
            self.assertEqual(recover(first, journal, context).state, "not_committed")
            intervening = prepare_record(snapshot, head, identity())
            self.assertEqual(append(intervening, journal, context).state, "committed")
            self.assertEqual(append(first, journal, context).state, "conflict")
            new = prepare_record(snapshot, journal.head(account, context).value, identity())
            self.assertEqual(append(new, journal, context).state, "committed")
            self.assertEqual(recover(new, journal, context).state, "committed")
