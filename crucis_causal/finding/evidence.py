
"""Materialize recorded decision evidence without evaluating again."""

from dataclasses import dataclass
import json

from crucis_causal.execution.api import supplied_read

from .binding import Dependencies, contract as _contract, local as _local, record as _record
from .codec import FORMAT, dumps, inspect
from .planning import prepare
from .resolution import ResolutionError, pin, resolve


@dataclass(frozen=True, slots=True)
class RecordedFinding:
    view: object
    assessment: dict


def materialize_recorded(ref, view, registry, coordinator, invocation, basis_digest, snapshot_id):
    """Freeze a new assessment linked to its exact authorized work evidence."""
    planned = prepare(ref, view, registry)
    if planned.basis_digest != basis_digest or planned.assessment is None:
        raise ResolutionError("recorded_basis_unestablished")
    recovered = coordinator.recover(invocation, basis_digest)
    if recovered.state not in {"recorded", "committed"} or recovered.journal_view is None:
        raise ResolutionError("recorded_work_unavailable")
    event = json.loads(recovered.event_bytes)
    if event["assessment"] != list(pin(planned.assessment)):
        raise ResolutionError("recorded_assessment_pin_mismatch")
    deps = Dependencies(view)
    journal = recovered.journal_view
    deps.add(journal.package_id, journal.source_bytes)
    observed = next(record for record in journal.records if record["id"] == recovered.event_id)
    work = deps.reference(journal.package_id, observed["id"], observed["contract"])
    observer = next(record for record in journal.records if record["id"] == observed["producer"]["target"])
    origin = {"mode": "observed", "observer": deps.reference(journal.package_id, observer["id"],
                                                             observer["contract"])}
    original = planned.assessment.value["payload"]
    binding = {"question": deps.selected(planned.question), "rule": deps.selected(planned.rule),
               "basis": deps.selected(planned.basis)}
    reader = view.reader()
    audience = deps.selected(reader.read(view.snapshot.package["audience"]))
    rows = []

    def disposition(name):
        axis = original[name]
        if "basis" not in axis:
            return axis
        target = reader.read(axis["basis"], planned.assessment.package_id)
        return {**axis, "basis": deps.selected(target, axis["basis"].get("selector"))}

    if event["phase"] == "hold":
        reason = event["reasons"][0].removeprefix("s5.")
        decision = {"state": "held", "reason": reason, "basis": binding["basis"]}
        sufficiency = {"state": "held", "reason": reason, "basis": binding["basis"]}
    else:
        value = event["decision"]
        if value["state"] in {"met", "missed", "inconclusive"}:
            entries = {item.key for item in planned.selection}
            traces = []
            for item in value["trace"]:
                evidence = [deps.selected(planned.basis, {"selector_kind": "member", "key": key})
                            for key in item["operands"] if key in entries]
                row = {"key": item["key"], "state": item["state"]}
                if evidence:
                    from crucis_causal.execution.model import canonical
                    row["evidence"] = sorted(evidence, key=canonical)
                if "reason" in item:
                    row["reason"] = item["reason"].removeprefix("s5.")
                traces.append(row)
            outcome = {key: value[key] for key in ("state", "branch") if key in value}
            rows.append(_record("decision", "decision", **binding, work=work, outcome=outcome, trace=traces))
            decision = {"state": "completed", "decision": _local("decision", "decision")}
            sufficiency = {"state": "sufficient", "basis": binding["basis"]}
        else:
            reason = value.get("reason", "rule_evaluation_unresolved").removeprefix("s5.")
            decision = {"state": "held", "reason": reason, "basis": binding["basis"]}
            sufficiency = {"state": "held", "reason": reason, "basis": binding["basis"]}
    assessment = _local("assessment", "assessment")
    rows.extend([
        _record("account", "account", origin=origin, items=[assessment]),
        _record("assessment", "assessment", **binding, origin=origin,
                applicability=disposition("applicability"), execution=disposition("execution"),
                sufficiency=sufficiency, decision=decision, registration={"state": "unrequested"}),
    ])
    package = {"format": _contract(FORMAT), "account_id": view.snapshot.account_id,
               "snapshot_id": snapshot_id, "audience": audience,
               "frontier": [{"key": "work", "position": work}],
               "roots": [_local("account", "account")], "records": sorted(rows, key=lambda row: row["id"]),
               "dependencies": sorted(deps.descriptors.values(), key=lambda row: row["key"])}
    frozen = inspect(dumps(package, view.limits), view.limits)
    access = supplied_read({frozen.snapshot_id, *deps.supplied})
    return RecordedFinding(resolve(frozen, deps.supplied, access, view.limits), assessment)
