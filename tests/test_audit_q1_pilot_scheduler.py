"""Local accounting and recovery checks for the Q1 development pilot."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from crucis_causal.q1_pilot.manifest import make_manifest
from crucis_causal.q1_pilot.scheduler import PilotError, read_journal, run_pilot


class Clock:
    def __init__(self):
        self.time = 1000

    def __call__(self):
        return self.time


def reply(stage, payload):
    if stage == "plan":
        arm = payload["arm"]
        request = "repeat" if arm in ("withhold", "proposal", "routine", "selective") else None
        return {"status": "ok", "plan": {"request": request}}
    if stage == "simulate":
        return {"status": "ok", "result": {"status": "observed", "settings": [2, 1, 3]}}
    return {"status": "ok", "decision": {"claim": "hold"}}


def events(view, kind):
    return [event for event in view["events"] if event["kind"] == kind]


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name) / "pilot.sqlite3"
        self.clock = Clock()
        self.manifest = make_manifest()

    def run_scheduler(self, runner, **kwargs):
        return run_pilot(self.manifest, self.path, runner, clock=self.clock, **kwargs)

    def test_fixed_initial_assignment_and_read_only_receipt(self):
        def runner(stage, payload, timeout):
            self.assertEqual("reference" in payload["block"], stage == "simulate")
            self.assertLessEqual(timeout, 60 if stage == "simulate" else 120)
            return reply(stage, payload)

        result = self.run_scheduler(runner)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["counts"], {
            "assigned_blocks": 16, "dispatched_arms": 44, "debited_actions": 20,
        })
        self.assertEqual(result, read_journal(self.path))
        self.assertEqual(self.run_scheduler(lambda *_: self.fail("already complete")), result)
        self.assertEqual([event["seq"] for event in result["events"]], list(range(1, len(result["events"]) + 1)))
        self.assertEqual({block["status"] for block in result["blocks"].values() if block["assigned"]},
                         {"adjudicable"})
        db = sqlite3.connect(self.path)
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE events SET at = 0 WHERE seq = 1")
        finally:
            db.close()

    def test_extension_assigns_both_spares_only_for_one_settled_gap(self):
        def runner(stage, payload, _timeout):
            block, arm = payload["block"], payload["arm"]
            if stage == "plan" and arm == block["arms"][0] and block["id"] in (
                "i-useful_cue-1", "i-harmful_edit-1", "i-harmful_edit-2",
            ):
                return {"status": "recoverable_gap", "settled": True, "reason": "terminated_timeout"}
            return reply(stage, payload)

        result = self.run_scheduler(runner)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["waves"]["reserve"]["block_ids"], ["r-useful_cue-1", "r-useful_cue-2"])
        self.assertEqual(result["counts"]["assigned_blocks"], 18)
        self.assertEqual(result["counts"]["dispatched_arms"], 48)
        self.assertEqual(result["blocks"]["i-harmful_edit-2"]["status"], "recoverable_gap")
        self.assertFalse(result["blocks"]["r-harmful_edit-1"]["assigned"])

    def test_all_eligible_extensions_stay_inside_frozen_caps(self):
        def runner(stage, payload, _timeout):
            block, arm = payload["block"], payload["arm"]
            if stage == "finish" and block["lane"] == "initial" and (
                block["id"].endswith("-1") and arm == block["arms"][0]
            ):
                return {"status": "recoverable_gap", "settled": True, "reason": "terminated_timeout"}
            return reply(stage, payload)

        result = self.run_scheduler(runner)
        self.assertEqual(result["counts"], {
            "assigned_blocks": 32, "dispatched_arms": 88, "debited_actions": 40,
        })
        self.assertEqual(len(events(result, "wave_started")), 2)

    def test_qualification_action_authority_and_scientific_hold(self):
        selected = ["q-no_useful_action", "q-harmful_edit"]

        def runner(stage, payload, _timeout):
            if stage == "plan":
                request = "repeat" if payload["arm"] == "routine" else "fixed_flow"
                return {"status": "ok", "plan": {"request": request}}
            if stage == "simulate":
                self.assertEqual(payload["arm"], "routine")
                return {"status": "ok", "result": {"status": "unknown", "settings": None}}
            self.assertEqual(payload["simulation"]["status"],
                             "unknown" if payload["arm"] == "routine" else "denied")
            return reply(stage, payload)

        result = self.run_scheduler(runner, qualification=True, block_ids=selected)
        self.assertEqual(result["selection"], selected)
        self.assertEqual(result["mode"], "qualification")
        self.assertEqual(result["counts"], {
            "assigned_blocks": 2, "dispatched_arms": 6, "debited_actions": 2,
        })
        self.assertEqual(result["blocks"][selected[0]]["status"], "adjudicable")
        self.assertEqual(len(events(result, "request_denied")), 5)
        self.assertFalse(result["blocks"]["i-useful_cue-1"]["assigned"])
        with self.assertRaises(PilotError):
            self.run_scheduler(runner, qualification=True, block_ids=[selected[0]])

    def test_independent_assessment_controls_block_eligibility(self):
        checks = []

        def assess(block, arm, plan, simulation, decision):
            checks.append((block["id"], arm))
            self.assertIn("reference", block)
            self.assertEqual(plan["request"], "repeat")
            self.assertEqual(simulation["status"], "observed")
            self.assertEqual(decision["claim"], "hold")
            return arm == "withhold"

        result = self.run_scheduler(lambda stage, payload, _: reply(stage, payload), adjudicate=assess)
        self.assertEqual(result["status"], "held")
        self.assertEqual(result["counts"]["dispatched_arms"], 2)
        self.assertEqual(checks, [("i-useful_cue-1", "withhold"), ("i-useful_cue-1", "proposal")])
        self.assertEqual(result["blocks"]["i-useful_cue-1"]["status"], "held")
        self.assertNotIn("reserve", result["waves"])
        with self.assertRaises(PilotError):
            self.run_scheduler(lambda *_: self.fail("assessment binding changed"))

    def test_interrupt_reconciles_action_under_original_identity(self):
        selected = ["q-useful_action"]
        calls = []

        def runner(stage, payload, timeout):
            arm = payload["arm"]
            calls.append((stage, arm, payload["attempt_id"], timeout))
            if stage == "plan" and arm == "routine":
                self.clock.time += 40
            if stage == "simulate" and arm == "routine":
                raise KeyboardInterrupt
            return reply(stage, payload)

        with self.assertRaises(KeyboardInterrupt):
            self.run_scheduler(runner, qualification=True, block_ids=selected)
        pending = read_journal(self.path)
        original_deadline = pending["waves"]["qualification"]["deadline"]
        action_id = calls[-1][2]
        self.assertEqual(pending["counts"]["debited_actions"], 1)
        held = self.run_scheduler(runner, qualification=True, block_ids=selected)
        self.assertEqual(held["status"], "held")
        self.assertEqual(len(calls), 2)

        def reconcile(stage, payload, _timeout):
            self.assertEqual((stage, payload["arm"], payload["attempt_id"]), ("simulate", "routine", action_id))
            return reply(stage, payload)

        self.clock.time += 20
        result = self.run_scheduler(runner, reconcile=reconcile, qualification=True, block_ids=selected)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["waves"]["qualification"]["deadline"], original_deadline)
        self.assertEqual(len([call for call in calls if call[:2] == ("simulate", "routine")]), 1)
        self.assertEqual(next(call[3] for call in calls if call[:2] == ("finish", "routine")), 80)
        receipt = next(event for event in events(result, "step_result") if event["attempt_id"] == action_id)
        self.assertEqual(receipt["via"], "reconciliation")

    def test_unconfirmed_transport_and_late_read_only_reconciliation(self):
        selected = ["q-useful_action"]
        seen = []

        def runner(stage, payload, _timeout):
            if stage == "simulate" and payload["arm"] == "routine":
                seen.append(payload["attempt_id"])
                return {"status": "unconfirmed", "reason": "lost_ack"}
            return reply(stage, payload)

        result = self.run_scheduler(runner, qualification=True, block_ids=selected)
        self.assertEqual(result["status"], "held")
        self.clock.time += 61
        result = self.run_scheduler(
            runner, reconcile=lambda stage, payload, _timeout: reply(stage, payload),
            qualification=True, block_ids=selected,
        )
        self.assertEqual(len(seen), 1)
        self.assertEqual(result["blocks"][selected[0]]["status"], "recoverable_gap")
        receipt = next(event for event in events(result, "step_result") if event["attempt_id"] == seen[0])
        self.assertTrue(receipt["late"])
        self.assertEqual(receipt["output"]["result"]["status"], "observed")

    def test_cap_retains_assigned_unstarted_slots(self):
        calls = []

        def runner(stage, payload, _timeout):
            calls.append(stage)
            self.clock.time += 165 * 60
            return reply(stage, payload)

        result = self.run_scheduler(runner)
        self.assertEqual(calls, ["plan"])
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["counts"], {
            "assigned_blocks": 16, "dispatched_arms": 1, "debited_actions": 0,
        })
        self.assertEqual(len([slot for slot in result["blocks"].values() if slot["status"] == "unstarted"]), 15)
        self.assertNotIn("reserve", result["waves"])

    def test_read_only_reconciliation_after_wave_expiry(self):
        selected = ["q-useful_action"]

        def runner(stage, payload, _timeout):
            if stage == "simulate":
                return {"status": "unconfirmed", "reason": "lost_ack"}
            return reply(stage, payload)

        held = self.run_scheduler(runner, qualification=True, block_ids=selected)
        self.clock.time = held["waves"]["qualification"]["deadline"] + 1
        result = self.run_scheduler(
            lambda *_: self.fail("wave expired"),
            reconcile=lambda stage, payload, _timeout: reply(stage, payload),
            qualification=True, block_ids=selected,
        )
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["counts"]["debited_actions"], 1)
        receipt = next(event for event in events(result, "step_result") if event["stage"] == "simulate")
        self.assertTrue(receipt["outside_wave"])
        self.assertEqual(receipt["status"], "recoverable_gap")
        self.assertEqual(result["blocks"][selected[0]]["arms"]["selective"]["status"], "unstarted")

    def test_clock_regression_holds_and_preserves_raw_reply(self):
        def runner(stage, payload, _timeout):
            self.clock.time -= 1
            return reply(stage, payload)

        result = self.run_scheduler(runner)
        self.assertEqual(result["reason"], "clock_unreliable")
        self.assertEqual(events(result, "step_unknown")[0]["output"]["status"], "ok")
        self.clock.time += 100
        self.assertEqual(self.run_scheduler(lambda *_: self.fail("clock hold is terminal")), result)

    def test_a_second_coordinator_cannot_dispatch(self):
        def runner(stage, payload, _timeout):
            with self.assertRaisesRegex(PilotError, "already has a coordinator"):
                self.run_scheduler(lambda *_: self.fail("competing dispatch"))
            return reply(stage, payload)

        result = self.run_scheduler(runner, qualification=True, block_ids=["q-useful_action"])
        self.assertEqual(result["status"], "complete")


if __name__ == "__main__":
    unittest.main()
