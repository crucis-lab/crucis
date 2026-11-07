
"""B06 scoped temporal decisions and missing registration evidence."""

from dataclasses import replace
import unittest

from crucis_causal.execution.api import supplied_read
from crucis_causal.finding.registration import (
    RegistrationFacts, RegistrationPolicy, TimeWindow, assess_registration, chronology,
)
from crucis_causal.finding.resolution import pin

from test_audit_finding_planning import REQUEST, case, view


def at(h, clock="fixture.clock"):
    stamp = f"2026-11-06T{h:02}:00:00Z"
    return TimeWindow(clock, stamp, stamp)


class FindingRegistrationCases(unittest.TestCase):
    def test_prior_late_and_incomparable_evidence(self):
        prior = RegistrationFacts((), (), at(9), at(11), "established")
        self.assertEqual(chronology(prior)[0], "confirmatory")
        self.assertEqual(chronology(replace(prior, commitment=at(12)))[0], "exploratory")
        self.assertEqual(chronology(replace(prior, commitment=at(11)))[0], "unresolved")
        self.assertEqual(chronology(replace(prior, exposure=at(11, "native")))[0], "unresolved")
        self.assertEqual(chronology(replace(prior, conformance="contradicted"))[0], "disputed")

    def test_permitted_amendment_and_overlapping_windows(self):
        facts = RegistrationFacts((), (), at(9), at(11), "established", "established")
        self.assertEqual(chronology(facts)[0], "confirmatory")
        self.assertEqual(chronology(replace(facts, allowed_amendment="unresolved"))[0], "unresolved")
        overlap = TimeWindow("fixture.clock", at(9).first, at(12).last)
        self.assertEqual(chronology(replace(facts, commitment=overlap))[0], "unresolved")

    def test_exact_target_and_access_are_required(self):
        package, supplied, _ = case()
        v = view(package, supplied)
        target = {"assessment": REQUEST, "evidence": [package["audience"]]}
        access = supplied_read({v.snapshot.snapshot_id, *supplied})

        def authenticate(reader, question, rule, evidence):
            self.assertEqual(evidence[0].contract["name"], "s3.audience")
            return RegistrationFacts(pin(rule), pin(question), at(9), at(11), "established")

        policy = RegistrationPolicy("fixture.registration", "1", authenticate)
        got = assess_registration(target, policy, v, access)
        self.assertEqual(got.status, "confirmatory")
        denied = assess_registration(target, policy, v, supplied_read({v.snapshot.snapshot_id}))
        self.assertEqual(denied.reason, "s5.read_denied")
        bad = RegistrationPolicy("fixture.registration", "1",
                                 lambda *_: RegistrationFacts((), (), at(9), at(11), "established"))
        self.assertEqual(assess_registration(target, bad, v, access).reason,
                         "registration_scope_unestablished")
