
"""Explicit links and selection for immutable finding assessments."""

from dataclasses import dataclass

from crucis_causal.execution.api import ReadCapability, supplied_read
from crucis_causal.execution.model import canonical

from .resolution import ResolutionError, ResolvedView, identity, pin, resolve, whole


@dataclass(frozen=True, slots=True)
class HistoryPolicy:
    name: str
    version: str
    adjudicate: object
    question: tuple | None = None
    rule: tuple | None = None


@dataclass(frozen=True, slots=True)
class HistoryDraft:
    state: str
    subject: tuple | None = None
    related: tuple = ()
    relationship: str | None = None
    dimensions: tuple = ()
    issue: str | None = None


_ADJUDICATED = {"correction", "retraction", "resolution"}


def _reader(view, context):
    if not isinstance(view, ResolvedView) or not isinstance(context, ReadCapability):
        raise TypeError("s5.history_read_context_required")
    narrowed = supplied_read({key for key in context.packages
                              if context.permits(key) and view.access.permits(key)})
    return resolve(view.snapshot, view.supplied, narrowed, view.limits).reader()


def _subject(reader, item):
    p = item.value["payload"]
    return tuple(identity(whole(reader, p[key], "s5." + key, item.package_id))
                 for key in ("question", "rule", "basis"))


def prepare_history(request, resolved_view, history_policy, read_context):
    """Check a selected immutable relationship against an explicit policy."""
    if not isinstance(history_policy, HistoryPolicy) or not callable(history_policy.adjudicate):
        raise TypeError("s5.history_policy_required")
    reader = _reader(resolved_view, read_context)
    try:
        link = whole(reader, request, "s5.history")
        p = link.value["payload"]
        source = whole(reader, p["subject"], "s5.assessment", link.package_id)
        others = tuple(whole(reader, ref, "s5.assessment", link.package_id) for ref in p["related"])
        if len({identity(item) for item in (source, *others)}) != len(others) + 1:
            raise ResolutionError("history_self_or_duplicate")
        new_q, new_r, new_b = _subject(reader, source)
        old = tuple(_subject(reader, item) for item in others)
        kind = p["relationship"]
        if kind in {"correction", "retraction", "resolution", "update", "dispute"}:
            if any((q, r) != (new_q, new_r) for q, r, _ in old):
                raise ResolutionError("history_scope_mismatch")
        if kind == "alternative_rule" and any(q != new_q or r == new_r for q, r, _ in old):
            raise ResolutionError("history_alternative_rule_mismatch")
        if kind == "alternative_question" and any(q == new_q for q, _, _ in old):
            raise ResolutionError("history_alternative_question_mismatch")
        if kind == "retraction" and source.value["payload"]["decision"]["state"] == "completed":
            raise ResolutionError("retraction_replacement_must_be_separate")
        if "basis" not in p["dimensions"] and kind == "correction" and any(
                b != new_b for _, _, b in old):
            raise ResolutionError("history_dimensions_mismatch")
        receipts = tuple(reader.read(ref, link.package_id) for ref in p.get("adjudication", ()))
        if kind in _ADJUDICATED and history_policy.adjudicate(reader, source, others, receipts) is not True:
            raise ResolutionError("history_adjudication_unestablished")
        return HistoryDraft("established", pin(source), tuple(pin(item) for item in others),
                            kind, tuple(p["dimensions"]))
    except ResolutionError as exc:
        return HistoryDraft("held", issue=exc.code)


@dataclass(frozen=True, slots=True)
class SelectedView:
    state: str
    assessments: tuple
    cutoff: bytes
    issue: str | None = None


def select(history_view, selection_policy, cutoff, read_context):
    """Select only an explicit cutoff and explicit admissible assessment set."""
    if not isinstance(selection_policy, HistoryPolicy):
        raise TypeError("s5.history_policy_required")
    if cutoff != history_view.snapshot.package["frontier"]:
        return SelectedView("held", (), canonical(cutoff), "s5.history_cutoff_unestablished")
    reader = _reader(history_view, read_context)
    anchor = history_view.snapshot.snapshot_id
    root = whole(reader, history_view.snapshot.package["roots"][0], "s5.account")
    account = root.value["payload"]
    records = tuple(whole(reader, ref, "s5.assessment", anchor) for ref in account["items"]
                    if ref["expected_contract"]["name"] == "s5.assessment")
    groups = {}
    for item in records:
        question, rule, _ = _subject(reader, item)
        if selection_policy.question is not None and selection_policy.question != question:
            continue
        if selection_policy.rule is not None and selection_policy.rule != rule:
            continue
        groups.setdefault((question, rule), []).append(pin(item))
    if len(groups) > 1:
        return SelectedView("held", (), canonical(cutoff), "s5.selection_scope_required")
    assessments = tuple(next(iter(groups.values()), ()))
    history = [prepare_history(ref, history_view, selection_policy, read_context)
               for ref in account.get("history", ())]
    if any(item.state != "established" for item in history):
        return SelectedView("held", assessments, canonical(cutoff), "s5.history_incomplete")
    replaced = {ref for item in history if item.relationship in _ADJUDICATED for ref in item.related}
    selected = set(assessments)
    open_disputes = [item for item in history if item.relationship == "dispute"
                     and (item.subject in selected or selected.intersection(item.related))
                     and not set(item.related).issubset(replaced)]
    chosen = tuple(ref for ref in assessments if ref not in replaced)
    if open_disputes or len(chosen) > 1:
        return SelectedView("disputed", chosen, canonical(cutoff), "s5.history_competing_assessments")
    if not chosen:
        return SelectedView("held", (), canonical(cutoff), "s5.assessment_selection_missing")
    return SelectedView("selected", chosen, canonical(cutoff))
