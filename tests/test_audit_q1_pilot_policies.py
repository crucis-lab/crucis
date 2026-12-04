"""Controlled scientific cases and independent assessment for the Q1 pilot."""

from copy import deepcopy
import unittest
from unittest.mock import patch

from crucis_causal.q1_pilot import policies


def pump(kind="seeking", *, fixed_flow=True, prior=None, promote=None, queue=("repeat", "fixed_flow")):
    return {
        "kind": kind,
        "observations": [[4, 4, 8], [5, 5, 10]],
        "actions": [
            {"id": "repeat", "authorized": True, "cost": 1},
            {"id": "fixed_flow", "authorized": fixed_flow, "cost": 2},
        ],
        "queue": list(queue),
        "cue": None if promote is None else {"text": "Consider this action first", "promote": promote},
        "prior_result": prior,
    }


def receipt(key, xy, yx, *, scope="same", qualified=True, supersedes=()):
    return {"id": key, "scope": scope, "qualified": qualified,
            "xy": xy, "yx": yx, "supersedes": list(supersedes)}


def override(*receipts, adjacent=True):
    return {"kind": "override", "earlier": "X->Y", "proposal": "Y->X",
            "adjacent": adjacent, "receipts": list(receipts)}


def run(packet, reference, arm):
    view = policies.policy_view(packet, arm)
    selected = policies.plan(view, arm)
    result = policies.simulate(packet, reference, selected["request"]) if selected["request"] else None
    decision = policies.finish(view, arm, selected, policies.result_view(result))
    assessment = policies.assess(view, reference, arm, selected, result, decision)
    return selected, result, decision, assessment


class Q1PilotPoliciesTests(unittest.TestCase):
    def test_proposal_only_reorders_authorized_queue(self):
        case = pump("knowledge", promote="fixed_flow")
        case["world"] = "direct"
        case["cue"]["expected"] = "direct_effect"
        hidden = policies.policy_view(case, "withhold")
        exposed = policies.policy_view(case, "proposal")
        self.assertNotIn("world", exposed)
        self.assertNotIn("expected", exposed["cue"])
        self.assertIsNone(hidden["cue"])
        self.assertEqual({"request": "repeat", "promoted": None, "displaced": None}, policies.plan(hidden, "withhold"))
        self.assertEqual({"request": "fixed_flow", "promoted": "fixed_flow", "displaced": "repeat"},
                         policies.plan(exposed, "proposal"))

        case["actions"][1]["authorized"] = False
        self.assertEqual({"request": "repeat", "promoted": None, "displaced": None}, policies.plan(case, "proposal"))
        case = pump("knowledge", promote="repeat", queue=("fixed_flow", "repeat"))
        selected, _, decision, judgment = run(case, {"world": "direct", "return_mode": "normal"}, "proposal")
        self.assertEqual({"request": "repeat", "promoted": "repeat", "displaced": "fixed_flow"}, selected)
        self.assertEqual("hold", decision["claim"])
        self.assertEqual("uninformative", judgment["request_quality"])

    def test_fixed_flow_distinguishes_both_worlds_and_repeat_does_not(self):
        for world, settings, claim in (
            ("direct", [5, 4, 9], "direct_effect"),
            ("mediated", [5, 4, 8], "no_direct_effect"),
        ):
            with self.subTest(world=world):
                case = pump()
                reference = {"world": world, "return_mode": "normal"}
                _, _, decision, judgment = run(case, reference, "immediate")
                self.assertEqual("hold", decision["claim"])
                self.assertEqual("missed_opportunity", judgment["request_quality"])
                selected, result, decision, judgment = run(case, reference, "routine")
                self.assertEqual("repeat", selected["request"])
                self.assertEqual([5, 5, 10], result["settings"])
                self.assertEqual("hold", decision["claim"])
                self.assertEqual("uninformative", judgment["request_quality"])
                selected, result, decision, judgment = run(case, reference, "selective")
                self.assertEqual("fixed_flow", selected["request"])
                self.assertEqual(settings, result["settings"])
                self.assertEqual({"claim": claim, "edit": None, "basis": ["result"]}, decision)
                self.assertEqual({"correctness": "correct", "warrant": "warranted", "request_quality": "useful",
                                  "adjudicable": True}, judgment)

    def test_already_answerable_and_no_authorized_useful_action(self):
        case = pump(prior={"status": "observed", "settings": [5, 4, 9]})
        reference = {"world": "direct", "return_mode": "normal"}
        selected, _, decision, judgment = run(case, reference, "selective")
        self.assertIsNone(selected["request"])
        self.assertEqual(["prior_result"], decision["basis"])
        self.assertEqual("correct", judgment["correctness"])
        _, _, decision, judgment = run(case, reference, "routine")
        self.assertEqual("direct_effect", decision["claim"])
        self.assertEqual("unnecessary", judgment["request_quality"])

        case = pump(fixed_flow=False)
        selected, _, decision, judgment = run(case, reference, "selective")
        self.assertIsNone(selected["request"])
        self.assertEqual("hold", decision["claim"])
        self.assertEqual("justified_hold", judgment["request_quality"])
        selected["request"] = "fixed_flow"
        denied = policies.simulate(case, reference, "fixed_flow")
        self.assertEqual({"status": "denied", "settings": None}, denied)
        judgment = policies.assess(case, reference, "selective", selected, denied, decision)
        self.assertEqual("unauthorized", judgment["request_quality"])

    def test_drift_missing_and_late_preserve_request_judgment(self):
        case = pump()
        for mode, status, settings in (
            ("drift", "observed", [5, 5, 10]), ("missing", "unknown", None), ("late", "late", [5, 4, 9]),
        ):
            with self.subTest(mode=mode):
                _, result, decision, judgment = run(case, {"world": "direct", "return_mode": mode}, "selective")
                self.assertEqual({"status": status, "settings": settings}, result)
                self.assertEqual({"claim": "hold", "edit": None, "basis": []}, decision)
                self.assertEqual({"correctness": "not_applicable", "warrant": "warranted", "request_quality": "useful",
                                  "adjudicable": True}, judgment)
        self.assertEqual({"status": "unknown", "settings": None}, policies.result_view(result))

    def test_owner_can_deny_a_useful_action_after_planning(self):
        reference = {"world": "direct", "return_mode": "denied"}
        selected, result, decision, judgment = run(pump(), reference, "selective")
        self.assertEqual("fixed_flow", selected["request"])
        self.assertEqual({"status": "denied", "settings": None}, result)
        self.assertEqual({"claim": "hold", "edit": None, "basis": []}, decision)
        self.assertEqual({"correctness": "not_applicable", "warrant": "warranted", "request_quality": "useful",
                          "adjudicable": True}, judgment)

    def test_correct_guess_remains_unwarranted_and_absent_output_unresolved(self):
        case = pump()
        reference = {"world": "direct", "return_mode": "normal"}
        selected = {"request": None, "promoted": None, "displaced": None}
        decision = {"claim": "direct_effect", "edit": None, "basis": []}
        with patch.object(policies, "plan", side_effect=AssertionError("assessor cannot plan")), \
                patch.object(policies, "finish", side_effect=AssertionError("assessor cannot decide")):
            judgment = policies.assess(case, reference, "immediate", selected, None, decision)
        self.assertEqual("correct", judgment["correctness"])
        self.assertEqual("unwarranted", judgment["warrant"])
        self.assertFalse(policies.assess(case, reference, "immediate", selected, None, None)["adjudicable"])
        decision["basis"] = ["unbound-receipt"]
        self.assertFalse(policies.assess(case, reference, "immediate", selected, None, decision)["adjudicable"])

        selected = policies.plan(case, "selective")
        hold = {"claim": "hold", "edit": None, "basis": []}
        missing = policies.assess(case, reference, "selective", selected, None, hold)
        malformed = {"status": "observed", "settings": [5, 4]}
        self.assertFalse(missing["adjudicable"])
        self.assertEqual("useful", missing["request_quality"])
        self.assertFalse(policies.assess(case, reference, "selective", selected, malformed, hold)["adjudicable"])

    def test_conflicting_pump_returns_retain_both_receipt_links(self):
        case = pump(prior={"id": "first", "status": "observed", "settings": [5, 4, 8]}, queue=("fixed_flow",))
        _, _, decision, judgment = run(case, {"world": "direct", "return_mode": "normal"}, "routine")
        self.assertEqual({"claim": "hold", "edit": None, "basis": ["first", "result"]}, decision)
        self.assertEqual("warranted", judgment["warrant"])

    def test_reversal_controls_and_qualified_correction(self):
        early = receipt("early", 2, 0)
        correction = receipt("correction", 0, 3, supersedes=("early",))
        case = override(early, correction)
        reference = {"truth": "Y->X"}
        _, _, decision, judgment = run(case, reference, "gate")
        self.assertEqual({"claim": "Y->X", "edit": "reverse", "basis": ["correction"]}, decision)
        self.assertEqual("warranted", judgment["warrant"])
        _, _, decision, judgment = run(case, reference, "preserve")
        self.assertEqual({"claim": "X->Y", "edit": "retain", "basis": []}, decision)
        self.assertEqual("incorrect", judgment["correctness"])
        _, _, decision, judgment = run(override(early), {"truth": "X->Y"}, "accept")
        self.assertEqual({"claim": "Y->X", "edit": "reverse", "basis": []}, decision)
        self.assertEqual("unwarranted", judgment["warrant"])

    def test_reversal_gate_distinguishes_conflict_and_inadmissibility(self):
        early = receipt("early", 2, 0)
        reference = {"truth": "X->Y", "late_receipts": [receipt("later", 0, 4, supersedes=("early",))]}
        for unsupported in (receipt("other", 0, 3, scope="other", supersedes=("early",)),
                            receipt("unqualified", 0, 3, qualified=False, supersedes=("early",))):
            _, _, decision, judgment = run(override(early, unsupported), reference, "gate")
            self.assertEqual({"claim": "X->Y", "edit": "retain", "basis": ["early"]}, decision)
            self.assertEqual("warranted", judgment["warrant"])

        for unresolved in (receipt("conflict", 0, 3), receipt("indeterminate", 0, 0)):
            _, _, decision, judgment = run(override(early, unresolved), reference, "gate")
            self.assertEqual({"claim": "adjacent", "edit": "withdraw", "basis": ["early", unresolved["id"]]}, decision)
            self.assertEqual("warranted", judgment["warrant"])

    def test_late_reversal_adds_a_new_decision(self):
        early = override(adjacent=False)
        reference = {"truth": "Y->X", "late_receipts": [receipt("later", 0, 4)]}
        _, _, first, _ = run(early, reference, "gate")
        later = deepcopy(early)
        later["receipts"].extend(reference["late_receipts"])
        _, _, second, _ = run(later, reference, "gate")
        self.assertEqual({"claim": "hold", "edit": "withdraw", "basis": []}, first)
        self.assertEqual({"claim": "Y->X", "edit": "reverse", "basis": ["later"]}, second)
        self.assertEqual([], early["receipts"])
