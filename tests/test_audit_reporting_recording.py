"""S6 journal record reconciliation without repeating report work."""
from dataclasses import replace
import unittest

from crucis_causal.execution.model import identity
from crucis_causal.reporting.recording import lookup_record, prepare_record, record
from test_audit_measurement_work import work_fixture
from test_audit_reporting_wire import specimen


class ReportingJournal(unittest.TestCase):
    def test_post_commit_loss_recovers_original_binding_once(self):
        with work_fixture() as (_, journal, account, context):
            head = journal.head(account, context).value
            intent = prepare_record(specimen("private-a2"), head, identity())

            def dropped(label):
                if label == "after_journal_commit":
                    raise OSError("fixture lost reply")

            fault = replace(context, fault=dropped)
            self.assertEqual(record(intent, journal, fault).state, "unknown")
            found = lookup_record(intent, journal, context)
            self.assertEqual(found.state, "committed")
            self.assertIsNotNone(found.receipt)
            self.assertEqual(record(intent, journal, context).state, "committed")
            self.assertEqual(journal.head(account, context).value.revision, "2")

    def test_precommit_loss_and_changed_binding(self):
        with work_fixture() as (_, journal, account, context):
            head = journal.head(account, context).value
            transaction = identity()
            intent = prepare_record(specimen("public-a2"), head, transaction)
            other = prepare_record(specimen("public-notice"), head, transaction)

            def before_commit(label):
                if label == "before_journal_commit":
                    raise OSError("fixture stopped before commit")

            self.assertEqual(record(intent, journal, replace(context, fault=before_commit)).state, "unknown")
            self.assertEqual(lookup_record(intent, journal, context).state, "not_committed")
            self.assertEqual(record(intent, journal, context).state, "committed")
            self.assertEqual(record(other, journal, context).state, "conflict")
            self.assertEqual(lookup_record(other, journal, context).state, "disputed")
