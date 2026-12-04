"""Exact S6/S3 outward release and lost owner-reply reconciliation."""
import unittest

from crucis_causal.connections.model import Builder as SourceBuilder
from crucis_causal.execution.model import Builder, identity
from crucis_causal.reporting.publication import register_capsule
from crucis_causal.reporting.resolution import ResolutionError
from crucis_causal.validation.handoff import Disclosure, prepare_handoff, recover_handoff
from test_audit_execution_journal import scratch
from test_audit_execution_publication import oracle
from test_audit_measurement_publication import s3_case
from test_audit_reporting_publication import package_for


class ValidationHandoff(unittest.TestCase):
    def test_authorized_dated_release_and_original_binding_recovery(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            account, release, verifier, policy = package_for(env)
            register_capsule(env.registry.payloads)
            operation = identity()

            def prepare(disclosure):
                return prepare_handoff(account, release, verifier, disclosure, env.context.read,
                                       policies=env.coordinator.audience_policies,
                                       source_builder=SourceBuilder("S7 outward evidence"),
                                       outer_builder=Builder("S7 dated fixture"), destination=env.store.namespace,
                                       operation_id=operation)

            with self.assertRaisesRegex(ResolutionError, "outward_protected_material"):
                prepare(Disclosure(policy, (b"The audit team reported",)))
            intent = prepare(Disclosure(policy, (b"private-panel-unpublished",)))
            env.include(*intent.carrier.context.views)
            request = env.publish_request(intent.carrier.draft, publication_id=operation)
            planned = env.plan(request)
            self.assertEqual(planned.state, "completed", planned.issues)

            def dropped(label):
                if label == "publication_after_commit":
                    raise OSError("fixture lost reply")

            env.store_fault = dropped
            result = env.issue(env.admit(planned.value).value)
            self.assertEqual(recover_handoff(intent, result, env.context.read).state, "unknown")
            env.store_fault = None
            recovered = env.run(env.lookup_request(planned.value.command, intent.carrier.draft, operation))
            self.assertEqual(recover_handoff(intent, recovered, env.context.read).state, "committed")
            self.assertEqual(len(oracle(env)["publications"]), 1)
