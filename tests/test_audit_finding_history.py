
"""B07 exact predecessor, corrections, disputes and cutoff selection."""

from copy import deepcopy
import unittest

from crucis_causal.finding import FORMAT, dumps
from crucis_causal.finding.history import HistoryPolicy, prepare_history, select

from test_audit_finding_planning import case, view
from test_audit_finding_wire import contract, dep, external, local, payload, record


def correction(kind="correction"):
    prior, supplied, _ = case(held=True)
    prior["snapshot_id"] = "snapshot.prior"
    original = dumps(prior)
    current = deepcopy(prior)
    current["snapshot_id"] = "snapshot.current"
    current["dependencies"].append(dep("prior", prior["snapshot_id"], contract(FORMAT), original))
    current["dependencies"].sort(key=lambda row: row["key"])
    supplied[prior["snapshot_id"]] = original
    current["records"] = [row for row in current["records"] if row["id"] not in ("question", "rule")]
    for ident in ("assessment", "basis"):
        p = payload(current, ident)
        p["question"] = external("prior", "question", "s5.question")
        p["rule"] = external("prior", "rule", "s5.rule")
    subject = local("assessment", "assessment")
    related = [external("prior", "assessment", "s5.assessment")]
    kwargs = {"adjudication": [current["audience"]]} if kind in {"correction", "retraction"} else {}
    current["records"].append(record("history", "history", subject=subject, related=related,
                                     relationship=kind, dimensions=["basis", "decision"], **kwargs))
    current["records"].sort(key=lambda row: row["id"])
    payload(current, "account")["history"] = [local("history", "history")]
    return prior, current, supplied


class FindingHistoryCases(unittest.TestCase):
    def test_corrected_and_earlier_views_remain_distinct(self):
        prior, updated, supplied = correction()
        old = view(prior, supplied)
        new = view(updated, supplied)

        def authorized(reader, successor, predecessors, evidence):
            return (successor.package_id == "snapshot.current"
                    and predecessors[0].package_id == "snapshot.prior"
                    and evidence[0].contract["name"] == "s3.audience")

        policy = HistoryPolicy("fixture.history", "1", authorized)
        draft = prepare_history(local("history", "history"), new, policy, new.access)
        self.assertEqual(draft.state, "established", draft.issue)
        old_selection = select(old, policy, prior["frontier"], old.access)
        new_selection = select(new, policy, updated["frontier"], new.access)
        self.assertEqual(old_selection.assessments[0][0], "snapshot.prior")
        self.assertEqual(new_selection.assessments[0][0], "snapshot.current")
        self.assertEqual((old_selection.state, new_selection.state), ("selected", "selected"))

    def test_unauthorized_or_wrong_scope_cannot_replace_prior(self):
        _, current, supplied = correction()
        v = view(current, supplied)
        rejected = HistoryPolicy("fixture.history", "1", lambda *_: False)
        result = prepare_history(local("history", "history"), v, rejected, v.access)
        self.assertEqual(result.issue, "s5.history_adjudication_unestablished")
        self.assertEqual(select(v, rejected, current["frontier"], v.access).state, "held")
        payload(current, "history")["relationship"] = "alternative_rule"
        payload(current, "history").pop("adjudication")
        v = view(current, supplied)
        self.assertEqual(prepare_history(local("history", "history"), v, rejected, v.access).issue,
                         "s5.history_alternative_rule_mismatch")
        self.assertEqual(select(v, rejected, [], v.access).issue, "s5.history_cutoff_unestablished")

    def test_open_dispute_has_no_selected_replacement(self):
        prior, current, supplied = correction()
        peer = deepcopy(current)
        peer["snapshot_id"] = "snapshot.peer"
        peer["records"] = [row for row in peer["records"] if row["id"] != "history"]
        payload(peer, "account").pop("history")
        raw = dumps(peer)
        current["dependencies"].append(dep("peer", peer["snapshot_id"], contract(FORMAT), raw))
        current["dependencies"].sort(key=lambda item: item["key"])
        supplied[peer["snapshot_id"]] = raw
        item = payload(current, "history")
        item.pop("adjudication")
        item["relationship"] = "dispute"
        item["related"] = [external("peer", "assessment", "s5.assessment"),
                           external("prior", "assessment", "s5.assessment")]
        v = view(current, supplied)
        policy = HistoryPolicy("fixture.history", "1", lambda *_: False)
        self.assertEqual(prepare_history(local("history", "history"), v, policy, v.access).state,
                         "established")
        self.assertEqual(select(v, policy, current["frontier"], v.access).state, "disputed")

    def test_retraction_preserves_a_held_replacement(self):
        _, current, supplied = correction("retraction")
        v = view(current, supplied)
        authority = HistoryPolicy("fixture.history", "1", lambda *_: True)
        draft = prepare_history(local("history", "history"), v, authority, v.access)
        self.assertEqual((draft.state, draft.relationship), ("established", "retraction"))
        self.assertEqual(v.read(local("assessment", "assessment")).value["payload"]["decision"]["state"], "held")
