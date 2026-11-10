"""Actual candidate work and lost-result reply recovery on an owned S3 journal."""
from dataclasses import replace
import unittest

from crucis_causal.execution.authority import Authority
from crucis_causal.execution.journal import Journal
from crucis_causal.validation.planning import prepare
from crucis_causal.validation.work import candidate_configuration, candidate_digest, LocalWork, prepare_work
from test_audit_measurement_work import work_fixture
from test_audit_validation_oracle import panel


def work_plan():
    return prepare("fixture", candidate_digest(), candidate_configuration(), "c"*64, optional_nine=True)


class ValidationWork(unittest.TestCase):
    def test_actual_candidate_and_recovered_reply(self):
        pairs = panel("k10.strong")
        intent = prepare_work(work_plan(), "k10.strong", pairs, "run")
        with work_fixture() as (root, journal, account, context):
            authority = Authority()
            grant = authority.issue(intent.binding)
            calls = 0

            def lose_result(label):
                nonlocal calls
                if label == "after_journal_commit":
                    calls += 1
                    if calls == 3:
                        raise OSError("lost result reply")

            work = LocalWork(journal, account, replace(context, fault=lose_result), authority, root)
            self.assertEqual(work.issue(intent, pairs, None).state, "denied")
            self.assertEqual(work.issue(intent, pairs, grant).state, "unknown")
            reopened = Journal(root)
            cold = LocalWork(reopened, account, replace(context, control=reopened.control(account)), authority, root)
            recovered = cold.recover(intent)
            self.assertEqual((recovered.state, recovered.findings["K10"]["verdict"]), ("completed", "fires"))
            self.assertEqual(cold.issue(intent, pairs, grant).occurrence, recovered.occurrence)
            self.assertEqual(reopened.head(account, cold.context).value.revision, "4")
            changed = prepare_work(work_plan(), "k10.clean", panel("k10.clean"), "run")
            self.assertEqual(cold.recover(changed).state, "disputed")

    def test_entry_uncertainty_stays_visible_without_repeat(self):
        pairs = panel("k12.balanced")
        intent = prepare_work(work_plan(), "k12.balanced", pairs, "entry")
        with work_fixture() as (root, journal, account, context):
            authority = Authority()
            grant = authority.issue(intent.binding)

            calls = 0

            def lose_entry(label):
                nonlocal calls
                if label == "after_journal_commit":
                    calls += 1
                    if calls == 2:
                        raise OSError("lost entry reply")

            work = LocalWork(journal, account, replace(context, fault=lose_entry), authority, root)
            self.assertEqual(work.issue(intent, pairs, grant).state, "unknown")
            self.assertEqual(work.recover(intent).state, "entry_observed")
            self.assertIsNone(work.issue(intent, pairs, grant).findings)

    def test_lost_intent_reply_does_not_establish_entry(self):
        pairs = panel("k12.balanced")
        intent = prepare_work(work_plan(), "k12.balanced", pairs, "intent")
        with work_fixture() as (root, journal, account, context):
            authority = Authority()
            grant = authority.issue(intent.binding)

            def lose_intent(label):
                if label == "after_journal_commit":
                    raise OSError("lost intent reply")

            work = LocalWork(journal, account, replace(context, fault=lose_intent), authority, root)
            self.assertEqual(work.issue(intent, pairs, grant).state, "unknown")
            recovered = work.recover(intent)
            self.assertEqual(recovered.state, "intent_observed")
            self.assertIsNone(recovered.occurrence)
            self.assertIsNone(work.issue(intent, pairs, grant).findings)
