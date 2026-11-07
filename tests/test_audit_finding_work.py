
"""B03 actual S3 journal admission, record and interruption evidence."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import unittest

from crucis_causal.execution.journal import Journal
from crucis_causal.execution.model import canonical
from crucis_causal.finding.planning import prepare
from crucis_causal.finding.work import Coordinator, Evaluator

from test_audit_finding_planning import CODE, REQUEST, case, view
from test_audit_finding_wire import payload
from test_audit_measurement_work import DroppedReply, work_fixture


def input_case(*, held=False):
    package, supplied, registry = case(held=held)
    snapshot = view(package, supplied)
    calls = []

    def evaluate(prepared):
        calls.append(prepared.basis_digest)
        return canonical({"state": "met", "trace": [{"key": "limit", "state": "true", "operands": ["full-frame"]}]})

    descriptor = registry.get(payload(package, "rule")["definition"])
    return snapshot, registry, Evaluator(descriptor, CODE, evaluate), calls


class FindingWorkCases(unittest.TestCase):
    def test_lost_commit_reply_and_cold_record_recovery(self):
        evidence, _, evaluator, calls = input_case()
        with work_fixture() as (root, journal, account, context):
            effects = 0

            def lost(label):
                nonlocal effects
                if label == "after_journal_commit":
                    effects += 1
                    if effects == 3:
                        raise DroppedReply()

            coordinator = Coordinator(journal, account, replace(context, fault=lost), [evaluator])
            work = coordinator.execute(REQUEST, "lost", evidence)
            self.assertEqual(work.state, "evaluated")
            self.assertEqual(coordinator.record(work).state, "unresolved")
            reopened = Journal(root)
            cold = Coordinator(reopened, account, replace(context, control=reopened.control(account)), [])
            recovery = cold.recover("lost", work.basis_digest)
            self.assertEqual(recovery.state, "recorded")
            self.assertEqual(json.loads(recovery.event_bytes)["occurrence"], work.occurrence)
            self.assertEqual(cold.record(work).state, "committed")
            self.assertEqual(len(calls), 1)

    def test_held_preflight_records_no_evaluator_work(self):
        evidence, registry, evaluator, calls = input_case(held=True)
        with work_fixture() as (_, journal, account, context):
            coordinator = Coordinator(journal, account, context, [evaluator])
            self.assertEqual(coordinator.execute(REQUEST, "held", evidence).state, "held")
            effect = coordinator.record_hold(REQUEST, "held", evidence)
            self.assertEqual(effect.state, "committed", effect.issue)
            prepared = prepare(REQUEST, evidence, registry)
            recovery = coordinator.recover("held", prepared.basis_digest)
            self.assertEqual(json.loads(recovery.event_bytes)["phase"], "hold")
            self.assertEqual(calls, [])

    def test_lost_intent_or_entry_reply_preserves_the_exact_frontier(self):
        evidence, registry, evaluator, calls = input_case()
        basis = prepare(REQUEST, evidence, registry).basis_digest
        for lost_at, observed in ((1, "intent_observed"), (2, "entry_observed")):
            with self.subTest(lost_at=lost_at), work_fixture() as (_, journal, account, context):
                commits = 0

                def fault(label):
                    nonlocal commits
                    if label == "after_journal_commit":
                        commits += 1
                        if commits == lost_at:
                            raise DroppedReply()

                coordinator = Coordinator(journal, account, replace(context, fault=fault), [evaluator])
                first = coordinator.execute(REQUEST, "lost-start", evidence)
                self.assertEqual(first.state, "unresolved")
                self.assertEqual(coordinator.recover("lost-start", basis).state, observed)
                self.assertEqual(coordinator.execute(REQUEST, "lost-start", evidence).state, "held")
                self.assertEqual(calls, [])

    def test_interrupted_entry_does_not_reexecute(self):
        evidence, registry, evaluator, calls = input_case()
        with work_fixture() as (_, journal, account, context):
            def stop(label):
                if label == "after_entry":
                    raise DroppedReply()

            coordinator = Coordinator(journal, account, context, [evaluator], checkpoint=stop)
            with self.assertRaises(DroppedReply):
                coordinator.execute(REQUEST, "interrupted", evidence)
            self.assertEqual(coordinator.execute(REQUEST, "interrupted", evidence).state, "held")
            digest = prepare(REQUEST, evidence, registry).basis_digest
            recovery = coordinator.recover("interrupted", digest)
            self.assertEqual(recovery.state, "entry_observed")
            self.assertEqual(calls, [])

    def test_stale_head_reprepare_preserves_occurrence(self):
        evidence, _, evaluator, calls = input_case()
        with work_fixture() as (_, journal, account, context):
            coordinator = Coordinator(journal, account, context, [evaluator])
            first = coordinator.execute(REQUEST, "first", evidence)
            second = coordinator.execute(REQUEST, "second", evidence)
            self.assertEqual(coordinator.record(first).issue, "s3.stale_journal_revision")
            rebound = coordinator.reprepare_record(first)
            self.assertEqual(first.occurrence, rebound.occurrence)
            self.assertNotEqual(first.event_bytes, rebound.event_bytes)
            self.assertEqual(coordinator.record(rebound).state, "committed")
            self.assertEqual(coordinator.record(second).state, "held")
            self.assertEqual(len(calls), 2)

    def test_concurrent_claim_and_forged_report_hold(self):
        evidence, _, evaluator, calls = input_case()
        with work_fixture() as (_, journal, account, context):
            services = [Coordinator(journal, account, context, [evaluator]) for _ in range(2)]
            with ThreadPoolExecutor(max_workers=2) as pool:
                reports = list(pool.map(lambda item: item.execute(REQUEST, "shared", evidence), services))
            self.assertEqual(sum(report.state == "evaluated" for report in reports), 1)
            winner = next(i for i, report in enumerate(reports) if report.state == "evaluated")
            work = reports[winner]
            service = services[winner]
            self.assertEqual(service.record(replace(work)).state, "held")
            self.assertEqual(service.record(work).state, "committed")
            self.assertEqual(service.recover("shared", "0" * 64).state, "disputed")
            self.assertEqual(len(calls), 1)

    def test_failed_work_has_an_observation_without_a_decision(self):
        evidence, registry, evaluator, calls = input_case()

        def fail(_):
            calls.append("failure")
            raise RuntimeError("private native exception")

        with work_fixture() as (_, journal, account, context):
            service = Coordinator(journal, account, context,
                                  [Evaluator(evaluator.descriptor, evaluator.implementation, fail)])
            work = service.execute(REQUEST, "failure", evidence)
            self.assertEqual(work.state, "failed")
            self.assertNotIn(b"private native exception", work.event_bytes)
            self.assertEqual(service.record(work).state, "committed")
            event = json.loads(service.recover("failure", work.basis_digest).event_bytes)
            self.assertEqual(event["decision"], {"state": "failed", "reason": "evaluator_failed"})
            self.assertEqual(calls, ["failure"])

    def test_read_authority_does_not_admit_evaluation(self):
        evidence, _, evaluator, calls = input_case()
        with work_fixture() as (_, journal, account, context):
            readonly = replace(context, control=journal.control(account, rights=("read",)))
            service = Coordinator(journal, account, readonly, [evaluator])
            self.assertEqual(service.execute(REQUEST, "denied", evidence).state, "held")
            self.assertEqual(calls, [])
