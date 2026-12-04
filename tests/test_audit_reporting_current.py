"""Independent current observation and actual revision-aware local owner reads."""
from dataclasses import replace
from time import monotonic_ns
import unittest

from crucis_causal.execution import api
from crucis_causal.execution.model import identity
from crucis_causal.execution.pointer_read import LocalPointerReader
from crucis_causal.reporting.current import StatusEvidence, assess_current, observe_current
from crucis_causal.reporting.publication import publication_intent, reconcile_issued_receipt
from test_audit_execution_journal import scratch
from test_audit_measurement_publication import s3_case
from test_audit_reporting_publication import prepare


class ReportingCurrent(unittest.TestCase):
    def test_authorized_owner_read_recovers_selection_after_lost_mutation_reply(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            custody = env.target()
            earlier = prepare(env, custody=custody)
            carrier = prepare(env, name="notice.a2", custody=custody, previous=earlier)
            publication = identity()
            intent = publication_intent(carrier, env.store.namespace, publication)
            result = env.run(env.publish_request(carrier.draft, publication_id=publication))
            committed = reconcile_issued_receipt(intent, result, env.context.read)
            self.assertEqual(committed.state, "committed", committed.issue)
            owner = LocalPointerReader(env.store)
            access = api.supplied_read({carrier.outer.package_id})
            read_owner = api.RuntimeContext(env.context.read, env.store_control)
            grant = owner.authorize("current", access, read_owner)
            empty = owner.observe(env.store.namespace, "current", access, grant)
            self.assertEqual((empty.state, empty.revision, empty.target), ("empty", "0", None))
            denied = owner.observe(env.store.namespace, "wrong", access, grant)
            self.assertEqual((denied.state, denied.revision, denied.target), ("unavailable", None, None))

            def drop(label):
                if label == "pointer_after_commit":
                    raise OSError("lost selection reply")

            env.store_fault = drop
            changed = env.run(env.pointer_request(carrier.outer, committed.receipt.receipt, "0"))
            self.assertNotEqual(changed.state, "completed")
            before = owner.observe(env.store.namespace, "current", access, grant)
            self.assertEqual(before.state, "observed", before.reason)
            self.assertEqual(before.revision, "1")

            def status(reading):
                return StatusEvidence(reading.destination, reading.instance, reading.target, monotonic_ns(),
                                      "status_only_eligible", ("qualified", "status"))

            current = observe_current(owner, env.store.namespace, "current", access, grant, status,
                                      max_span_ns=5_000_000_000, status_only=True)
            self.assertEqual((current.state, current.revision), ("established", "1"))
            self.assertEqual(current.target, before.target)
            evidence = status(before)
            after = owner.observe(env.store.namespace, "current", access, grant)
            stale = assess_current(before, replace(evidence, boundary=0), after, max_span_ns=5_000_000_000)
            self.assertEqual(stale.issue, "status_stale")
            changed_read = replace(after, revision="2")
            self.assertEqual(assess_current(before, evidence, changed_read,
                                            max_span_ns=5_000_000_000).issue, "pointer_changed")
            other_owner = LocalPointerReader(env.store)
            other_grant = other_owner.authorize("current", access, read_owner)
            fresh = other_owner.observe(env.store.namespace, "current", access, other_grant)
            self.assertEqual(assess_current(before, evidence, fresh,
                                            max_span_ns=5_000_000_000).issue, "pointer_changed")
            owner.revoke(grant, read_owner)
            self.assertEqual(owner.observe(env.store.namespace, "current", access, grant).state, "unavailable")
