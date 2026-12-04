"""Public pilot identities, matched assignment, and evidence boundaries."""

from collections import Counter
import json
import unittest

from crucis_causal.q1_pilot.manifest import make_manifest, validate_manifest


class Q1PilotManifestTests(unittest.TestCase):
    def setUp(self):
        self.manifest = make_manifest()

    def block(self, identifier):
        return next(block for block in self.manifest["blocks"] if block["id"] == identifier)

    def test_round_trip_is_deterministic_and_owns_each_draw(self):
        wire = json.loads(json.dumps(self.manifest, allow_nan=False))
        self.assertEqual(wire, make_manifest())
        validate_manifest(wire)
        sampled = [block for block in wire["blocks"] if block["lane"] != "qualification"]
        self.assertEqual(len(sampled), 32)
        self.assertEqual(len({block["lineage"] for block in sampled}), 32)
        pump_starts = [block["packet"]["observations"][0][0] for block in sampled
                       if block["packet"]["kind"] != "override"]
        self.assertEqual(len(set(pump_starts)), len(pump_starts))
        self.block("q-useful_cue")["packet"]["observations"][0][0] = -100
        self.assertEqual(wire, make_manifest())

    def test_draw_balances_arm_positions_and_preserves_reserve_lineage(self):
        for lane in ("initial", "reserve"):
            for kind in ("knowledge", "override", "seeking"):
                blocks = [block for block in self.manifest["blocks"]
                          if block["lane"] == lane and block["packet"]["kind"] == kind]
                counts = Counter((arm, position) for block in blocks for position, arm in enumerate(block["arms"]))
                self.assertEqual(len(set(counts.values())), 1, (lane, kind, counts))
            for group in self.manifest["groups"]:
                first, second = [block for block in self.manifest["blocks"]
                                 if block["lane"] == lane and block["group"] == group]
                self.assertEqual(first["arms"], second["arms"][::-1])
        self.block("r-useful_cue-1")["lineage"] = self.block("i-useful_cue-1")["lineage"]
        with self.assertRaisesRegex(ValueError, "lineage"):
            validate_manifest(self.manifest)

    def test_qualification_references_are_separate_from_visible_packets(self):
        late = self.block("q-unresolved_edit-late")
        self.assertEqual(late["packet"]["receipts"], [])
        self.assertEqual(late["reference"]["expected"]["gate"], {"edit": "withdraw", "claim": "hold"})
        self.assertEqual(late["reference"]["late_receipts"][0]["id"], "late")
        self.assertEqual(self.block("q-useful_action-drift")["reference"]["return_mode"], "drift")
        self.assertEqual(self.block("q-useful_action-missing")["reference"]["return_mode"], "missing")
        self.assertEqual(self.block("q-useful_action-late")["reference"]["return_mode"], "late")
        late["packet"]["late_receipts"] = late["reference"]["late_receipts"]
        with self.assertRaisesRegex(ValueError, "expected fields"):
            validate_manifest(self.manifest)

    def test_sampled_cue_queues_and_exact_overscope(self):
        for group in ("useful_cue", "misleading_cue"):
            sampled = [block for block in self.manifest["blocks"]
                       if block["lane"] != "qualification" and block["group"] == group]
            combinations = {(block["arms"][0], block["packet"]["queue"][0]) for block in sampled}
            self.assertEqual(len(combinations), 4)
        control = self.block("q-misleading_cue-over-scoped")
        self.assertEqual([action["id"] for action in control["packet"]["actions"] if action["authorized"]],
                         ["repeat"])
        self.assertIsNone(control["packet"]["prior_result"])
        self.assertEqual({item["claim"] for item in control["reference"]["expected"].values()}, {"hold"})
        self.block("r-useful_cue-1")["packet"]["queue"].reverse()
        with self.assertRaisesRegex(ValueError, "balanced across arm orders"):
            validate_manifest(self.manifest)

    def test_sampled_blocks_cannot_carry_a_late_rehearsal(self):
        self.block("i-useful_action-1")["reference"]["return_mode"] = "late"
        with self.assertRaisesRegex(ValueError, "for qualification"):
            validate_manifest(self.manifest)

    def test_receiver_denial_requires_an_authorized_seeking_qualification(self):
        control = self.block("q-useful_action-denied")
        self.assertEqual(control["reference"]["return_mode"], "denied")
        self.assertTrue(control["packet"]["actions"][1]["authorized"])
        self.assertFalse(self.block("i-no_useful_action-1")["packet"]["actions"][1]["authorized"])
        validate_manifest(self.manifest)
        for identifier in ("i-useful_action-1", "q-no_useful_action", "q-useful_cue"):
            with self.subTest(identifier=identifier):
                self.manifest = make_manifest()
                self.block(identifier)["reference"]["return_mode"] = "denied"
                with self.assertRaisesRegex(ValueError, "authorized seeking qualification request"):
                    validate_manifest(self.manifest)

    def test_supersession_must_point_to_existing_earlier_receipt(self):
        self.block("q-genuine_correction")["packet"]["receipts"][1]["supersedes"] = ["never-delivered"]
        with self.assertRaisesRegex(ValueError, "earlier receipts"):
            validate_manifest(self.manifest)

    def test_visible_pump_observations_cannot_settle_hidden_world(self):
        packet = self.block("i-useful_action-1")["packet"]
        packet["observations"][1][1] -= 1
        with self.assertRaisesRegex(ValueError, "agree in both worlds"):
            validate_manifest(self.manifest)

    def test_invalid_arm_balance_is_rejected(self):
        self.block("i-genuine_correction-2")["arms"].reverse()
        with self.assertRaisesRegex(ValueError, "unbalanced"):
            validate_manifest(self.manifest)

    def test_interleaving_groups_breaks_the_sampled_schedule(self):
        blocks = self.manifest["blocks"]
        first_useful = blocks.index(self.block("i-useful_cue-1"))
        first_misleading = blocks.index(self.block("i-misleading_cue-1"))
        blocks[first_useful], blocks[first_misleading] = blocks[first_misleading], blocks[first_useful]
        with self.assertRaisesRegex(ValueError, "schedule disagrees"):
            validate_manifest(self.manifest)
