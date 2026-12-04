"""Durable local scheduling for the Q1 development pilot (DLV-08/09/10)."""

from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from crucis_causal.execution.model import canonical

from .manifest import validate_manifest


POLICY_SECONDS = 120
ACTION_SECONDS = 60
RECEIPT_SECONDS = 60
WAVE_SECONDS = 180 * 60
SETTLEMENT_SECONDS = 15 * 60


class PilotError(ValueError):
    """The requested pilot cannot be bound to this journal."""


class _Hold(Exception):
    pass


class _NoTime(Exception):
    pass


def _json(value):
    return canonical(value).decode("utf-8")


def _digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _permits_action(block, arm):
    return block["packet"]["kind"] in ("knowledge", "seeking") and arm in (
        "withhold", "proposal", "routine", "selective",
    )


def _validate(manifest, qualification, block_ids):
    validate_manifest(manifest)
    blocks = manifest["blocks"]
    lane = "qualification" if qualification else "initial"
    available = [block["id"] for block in blocks if block["lane"] == lane]
    if block_ids is None:
        selection = available
    elif qualification and isinstance(block_ids, (list, tuple)):
        selection = list(block_ids)
        if not selection or len(set(selection)) != len(selection) or not set(selection) <= set(available):
            raise PilotError("qualification selection must name distinct known-answer blocks")
    else:
        raise PilotError("selection is available only for qualification")
    return blocks, selection


@contextmanager
def _exclusive(path):
    """Hold one coordinator lock for dispatch and settlement on the local host."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(path.name + ".lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise PilotError("pilot journal already has a coordinator") from exc
        yield


def _events(db):
    return [
        {"seq": seq, "kind": kind, "at": at, **json.loads(body)}
        for seq, kind, at, body in db.execute(
            "SELECT seq, kind, at, body FROM events ORDER BY seq"
        )
    ]


class _State:
    def __init__(self, events):
        self.view = {
            "events": [], "blocks": {}, "waves": {}, "status": "ready",
            "counts": {"assigned_blocks": 0, "dispatched_arms": 0, "debited_actions": 0},
        }
        for event in events:
            self.apply(event)

    def apply(self, event):
        view = self.view
        view["events"].append(event)
        kind = event["kind"]
        if kind == "journal_bound":
            for key in ("manifest_sha256", "mode", "selection", "run_id", "adjudication", "admission"):
                view[key] = event[key]
            for slot in event["slots"]:
                view["blocks"][slot["id"]] = {
                    **slot, "assigned": False, "status": "unassigned",
                    "arms": {
                        arm: {"status": "unstarted", "steps": {}, "request": None}
                        for arm in slot["arms"]
                    },
                }
        elif kind == "wave_started":
            view["waves"][event["wave"]] = {
                "started_at": event["at"], "deadline": event["deadline"],
                "dispatch_deadline": event["dispatch_deadline"], "disposition": "open",
                "block_ids": event["block_ids"],
            }
            for block_id in event["block_ids"]:
                block = view["blocks"][block_id]
                block.update(assigned=True, status="unstarted")
            view["counts"]["assigned_blocks"] += len(event["block_ids"])
            view["status"] = "running"
        elif kind == "wave_closed":
            view["waves"][event["wave"]].update(
                disposition=event["disposition"], reason=event.get("reason")
            )
        elif kind in ("run_held", "clock_failure"):
            view["status"] = "held"
            view["reason"] = event["reason"]
        elif kind == "run_finished":
            view["status"] = event["status"]
            view.pop("reason", None)
        elif "block_id" in event:
            self._apply_block(view["blocks"][event["block_id"]], event)

    def _apply_block(self, block, event):
        kind = event["kind"]
        counts = self.view["counts"]
        if kind == "block_started":
            block["status"] = "running"
        elif kind == "block_receipt_started":
            block["receipt_deadline"] = event["deadline"]
        elif kind == "block_receipt_written":
            block["receipt_candidate"] = event["status"]
        elif kind == "block_result":
            block["status"] = event["status"]
        else:
            arm = block["arms"][event["arm"]]
            if kind == "step_started":
                stage = event["stage"]
                arm["steps"][stage] = {
                    "attempt_id": event["attempt_id"], "started_at": event["at"],
                    "deadline": event["deadline"], "status": "pending", "output": None,
                }
                arm["status"] = "running"
                if stage == "plan":
                    counts["dispatched_arms"] += 1
                if stage == "simulate":
                    arm["request"] = event["request"]
                    counts["debited_actions"] += 1
            elif kind in ("step_result", "step_unknown"):
                arm["steps"][event["stage"]].update(
                    status=event["status"], output=event["output"], received_at=event["at"]
                )
            elif kind == "request_denied":
                arm["request"] = event["request"]
                counts["debited_actions"] += int(event["debited"])
            elif kind == "arm_result":
                arm["status"] = event["status"]
            elif kind == "arm_assessed":
                arm["assessment"] = event["status"]
                if event["status"] == "withheld":
                    arm["status"] = "held"


class _Journal:
    def __init__(self, db, clock):
        self.db = db
        self.clock = clock
        self.state = _State(_events(db))
        events = self.view["events"]
        self.last_clock = events[-1]["at"] if events else 0

    @property
    def view(self):
        return self.state.view

    def now(self):
        value = self.clock()
        if not _valid_clock(value) or value < self.last_clock:
            self.add("clock_failure", self.last_clock, reason="clock_unreliable")
            raise _Hold("clock_unreliable")
        self.last_clock = value
        return value

    def add(self, kind, at, **body):
        at = float(at)
        seq = self.db.execute(
            "INSERT INTO events(kind, at, body) VALUES (?, ?, ?)",
            (kind, at, _json(body)),
        ).lastrowid
        self.state.apply({"seq": seq, "kind": kind, "at": at, **body})
        self.last_clock = max(self.last_clock, at)


def _valid_clock(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def _open(path):
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    try:
        mode = db.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
        db.execute("PRAGMA synchronous=FULL")
        if mode.lower() != "delete" or db.execute("PRAGMA synchronous").fetchone()[0] != 2:
            raise PilotError("durable pilot journal profile unavailable")
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, at REAL NOT NULL,
                body TEXT NOT NULL
            );
            CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
                BEGIN SELECT RAISE(ABORT, 'pilot events are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
                BEGIN SELECT RAISE(ABORT, 'pilot events are immutable'); END;
            """
        )
    except BaseException:
        db.close()
        raise
    return db


def read_journal(journal_path):
    """Read the ordered journal and its projection without opening a coordinator."""
    uri = Path(journal_path).resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    try:
        return _State(_events(db)).view
    finally:
        db.close()


def _wave_budget(block):
    actions = sum(_permits_action(block, arm) for arm in block["arms"])
    return len(block["arms"]) * POLICY_SECONDS + actions * ACTION_SECONDS + RECEIPT_SECONDS


def _call(callback, stage, payload, timeout):
    try:
        value = callback(stage, payload, timeout)
    except Exception as exc:
        return {"status": "unconfirmed", "reason": type(exc).__name__}
    if not isinstance(value, dict):
        return {"status": "invalid_output"}
    try:
        return json.loads(_json(value))
    except (TypeError, ValueError):
        return {"status": "invalid_output"}


def _output_status(stage, output):
    status = output.get("status")
    if status == "unconfirmed":
        return "unconfirmed"
    if status == "recoverable_gap":
        if output.get("settled") is not True:
            return "unconfirmed"
        reason = output.get("reason")
        return "recoverable_gap" if isinstance(reason, str) and reason.strip() else "failed"
    if status != "ok":
        return "failed"
    field = {"plan": "plan", "simulate": "result", "finish": "decision"}[stage]
    inner = output.get(field)
    if not isinstance(inner, dict):
        return "failed"
    if stage == "plan" and inner.get("request") is not None and not isinstance(inner["request"], str):
        return "failed"
    if stage == "simulate" and inner.get("status") not in ("observed", "denied", "unknown", "late"):
        return "failed"
    return "ok"


class _Coordinator:
    def __init__(self, journal, blocks, runner, reconcile, adjudicate):
        self.journal = journal
        self.blocks = {block["id"]: block for block in blocks}
        self.runner = runner
        self.reconcile = reconcile
        self.adjudicate = adjudicate

    def _step(self, stage, block, arm, wave, allowance, *, plan=None, simulation=None):
        journal = self.journal
        block_id = block["id"]
        existing = journal.view["blocks"][block_id]["arms"][arm]["steps"].get(stage)
        if existing and existing["status"] not in ("pending", "unconfirmed"):
            return existing
        attempt_id = _digest([journal.view["run_id"], block_id, arm, stage])
        key = {"block_id": block_id, "arm": arm, "stage": stage, "attempt_id": attempt_id}
        now = journal.now()
        outside_wave = now >= wave["deadline"]
        if existing:
            if self.reconcile is None:
                raise _Hold("pending_step_requires_reconciliation")
            deadline = existing["deadline"]
            timeout = RECEIPT_SECONDS if outside_wave else min(RECEIPT_SECONDS, wave["deadline"] - now)
            callback, via = self.reconcile, "reconciliation"
        else:
            timeout = min(allowance, wave["dispatch_deadline"] - now)
            if timeout <= 0:
                raise _NoTime("dispatch_deadline")
            deadline = now + timeout
            fields = {"request": plan["request"]} if stage == "simulate" else {}
            journal.add("step_started", now, **key, deadline=deadline, **fields)
            callback, via = self.runner, "runner"
        visible_block = {
            name: value for name, value in block.items() if name != "reference" or stage == "simulate"
        }
        payload = {
            "attempt_id": attempt_id, "block": visible_block, "arm": arm,
            "plan": plan, "simulation": simulation,
        }
        call_start = journal.now()
        timeout -= call_start - now
        if timeout <= 0 and via == "reconciliation":
            raise _Hold("pending_step_requires_reconciliation")
        if timeout <= 0:
            output = {"status": "recoverable_gap", "settled": True, "reason": "dispatch_window_elapsed"}
        else:
            output = _call(callback, stage, json.loads(_json(payload)), timeout)
        try:
            end = journal.now()
        except _Hold:
            end = journal.view["events"][-1]["at"]
            journal.add(
                "step_unknown", end, **key, output=output, status="unconfirmed",
                via=via, late=None, outside_wave=outside_wave,
            )
            raise
        status = _output_status(stage, output)
        if end > deadline and status == "ok":
            status = "recoverable_gap"
        kind = "step_unknown" if status == "unconfirmed" else "step_result"
        journal.add(
            kind, end, **key, output=output, status=status, via=via,
            late=end > deadline, outside_wave=outside_wave,
        )
        if status == "unconfirmed":
            raise _Hold("pending_step_requires_reconciliation")
        return journal.view["blocks"][block_id]["arms"][arm]["steps"][stage]

    def _arm(self, block, arm, wave):
        journal = self.journal
        block_id = block["id"]
        view = journal.view["blocks"][block_id]["arms"][arm]
        if view["status"] in ("adjudicable", "recoverable_gap"):
            return
        if view["status"] == "held":
            raise _Hold("arm_failed")
        first = self._step("plan", block, arm, wave, POLICY_SECONDS)
        status = first["status"]
        reason = {}
        if status == "ok":
            remaining = POLICY_SECONDS - (first["received_at"] - first["started_at"])
            if remaining <= 0 and "finish" not in view["steps"]:
                status = "recoverable_gap"
                reason = {"reason": "policy_budget_exhausted"}
        if status == "ok":
            plan = first["output"]["plan"]
            simulation = None
            request = plan.get("request")
            if request is not None:
                permitted = _permits_action(block, arm)
                ids = {
                    action["id"] for action in block["packet"].get("actions", [])
                    if action["authorized"] is True
                }
                if not permitted or request not in ids:
                    if view["request"] is None:
                        journal.add(
                            "request_denied", journal.now(), block_id=block_id, arm=arm,
                            request=request, debited=permitted,
                            reason="action_not_in_menu" if permitted else "arm_has_no_action_authority",
                        )
                    simulation = {"status": "denied", "settings": None}
                else:
                    follow_up = self._step(
                        "simulate", block, arm, wave, ACTION_SECONDS, plan=plan
                    )
                    status = follow_up["status"]
                    if status == "ok":
                        simulation = follow_up["output"]["result"]
            if status == "ok":
                last = self._step(
                    "finish", block, arm, wave, remaining, plan=plan, simulation=simulation
                )
                status = last["status"]
        disposition = {"ok": "adjudicable", "recoverable_gap": "recoverable_gap"}.get(status, "held")
        journal.add("arm_result", journal.now(), block_id=block_id, arm=arm, status=disposition, **reason)
        if disposition == "held":
            raise _Hold("arm_failed")

    def _assess_arms(self, block, view):
        if self.adjudicate is None:
            return
        journal = self.journal
        for arm, state in view["arms"].items():
            if state["status"] != "adjudicable" or "assessment" in state:
                continue
            if journal.now() >= view["receipt_deadline"]:
                return
            steps = state["steps"]
            plan = steps["plan"]["output"]["plan"]
            decision = steps["finish"]["output"]["decision"]
            simulation = None
            if "simulate" in steps:
                simulation = steps["simulate"]["output"]["result"]
            elif state["request"] is not None:
                simulation = {"status": "denied", "settings": None}
            try:
                arguments = json.loads(_json([block, arm, plan, simulation, decision]))
                qualified = self.adjudicate(*arguments) is True
            except Exception:
                qualified = False
            journal.add(
                "arm_assessed", journal.now(), block_id=block["id"], arm=arm,
                status="adjudicable" if qualified else "withheld",
            )

    def _block(self, block, wave_name, wave):
        journal = self.journal
        block_id = block["id"]
        view = journal.view["blocks"][block_id]
        if view["status"] in ("adjudicable", "recoverable_gap"):
            return
        if view["status"] == "held":
            raise _Hold("block_receipt_failed")
        if view["status"] == "unstarted":
            now = journal.now()
            if now + _wave_budget(block) > wave["dispatch_deadline"]:
                raise _NoTime("whole_block_does_not_fit")
            journal.add("block_started", now, block_id=block_id, wave=wave_name)
        if "receipt_deadline" not in view:
            for arm in block["arms"]:
                self._arm(block, arm, wave)
            now = journal.now()
            if now > wave["deadline"]:
                raise _NoTime("wave_deadline")
            journal.add(
                "block_receipt_started", now, block_id=block_id, wave=wave_name,
                deadline=min(now + RECEIPT_SECONDS, wave["deadline"]),
            )
        if "receipt_candidate" not in view:
            self._assess_arms(block, view)
            statuses = {arm["status"] for arm in view["arms"].values()}
            status = "recoverable_gap" if "recoverable_gap" in statuses else "adjudicable"
            if "held" in statuses or (
                self.adjudicate is not None
                and any(arm["status"] == "adjudicable" and "assessment" not in arm
                        for arm in view["arms"].values())
            ):
                status = "held"
            journal.add("block_receipt_written", journal.now(), block_id=block_id, wave=wave_name, status=status)
        end = journal.now()
        status = "held" if end > view["receipt_deadline"] else view["receipt_candidate"]
        journal.add("block_result", end, block_id=block_id, wave=wave_name, status=status)
        if status == "held":
            raise _Hold("block_receipt_failed")

    def wave(self, name, selection):
        journal = self.journal
        view = journal.view["waves"].get(name)
        if view is None:
            now = journal.now()
            journal.add(
                "wave_started", now, wave=name, block_ids=selection,
                dispatch_deadline=now + WAVE_SECONDS - SETTLEMENT_SECONDS,
                deadline=now + WAVE_SECONDS,
            )
            view = journal.view["waves"][name]
        if view["disposition"] != "open":
            return view["disposition"]
        try:
            for block_id in view["block_ids"]:
                self._block(self.blocks[block_id], name, view)
        except _NoTime as exc:
            journal.add("wave_closed", journal.now(), wave=name, disposition="stopped", reason=str(exc))
            return "stopped"
        journal.add("wave_closed", journal.now(), wave=name, disposition="complete")
        return "complete"

    def reserves(self):
        journal = self.journal
        by_group = {}
        for block in journal.view["blocks"].values():
            if block["lane"] == "initial":
                by_group.setdefault(block["group"], []).append(block["status"])
        eligible = {
            group for group, statuses in by_group.items()
            if sorted(statuses) == ["adjudicable", "recoverable_gap"]
        }
        reserves = [
            block["id"] for block in self.blocks.values()
            if block["lane"] == "reserve" and block["group"] in eligible
        ]
        if reserves and sum(_wave_budget(self.blocks[block_id]) for block_id in reserves) > (
            WAVE_SECONDS - SETTLEMENT_SECONDS
        ):
            raise PilotError("selected reserve wave exceeds the total dispatch allowance")
        return reserves


def run_pilot(
    manifest, journal_path, runner, *, clock=time.time, reconcile=None,
    qualification=False, block_ids=None, adjudicate=None, admission=None,
):
    """Run the frozen local assignment with optional read-only reconciliation and adjudication."""
    manifest = json.loads(_json(manifest))
    blocks, selection = _validate(manifest, qualification, block_ids)
    mode = "qualification" if qualification else "pilot"
    binding = {
        "manifest_sha256": _digest(manifest), "mode": mode, "selection": selection,
        "adjudication": "callback" if adjudicate is not None else "transport_only",
        "admission": json.loads(_json(admission)),
    }
    path = Path(journal_path).resolve()
    if str(path).startswith("\\\\"):
        raise PilotError("pilot journal requires local storage")
    with _exclusive(path):
        db = _open(path)
        try:
            journal = _Journal(db, clock)
            if not journal.view["events"]:
                slots = [
                    {key: block[key] for key in ("id", "group", "lane", "lineage", "arms")}
                    for block in blocks
                ]
                started = clock()
                journal.add(
                    "journal_bound", started if _valid_clock(started) else 0,
                    **binding, slots=slots, run_id=uuid4().hex,
                )
                if not _valid_clock(started):
                    journal.add("clock_failure", 0, reason="clock_unreliable")
            if any(journal.view.get(key) != value for key, value in binding.items()):
                raise PilotError("pilot journal binding differs from requested manifest, selection, or admission")
            if journal.view["status"] in ("complete", "stopped") or any(
                event["kind"] == "clock_failure" for event in journal.view["events"]
            ):
                return journal.view
            coordinator = _Coordinator(journal, blocks, runner, reconcile, adjudicate)
            try:
                wave = "qualification" if qualification else "initial"
                status = coordinator.wave(wave, selection)
                if status == "complete" and not qualification:
                    reserves = coordinator.reserves()
                    if reserves:
                        status = coordinator.wave("reserve", reserves)
                journal.add("run_finished", journal.now(), status=status)
            except _Hold as exc:
                reason = str(exc)
                last = journal.view["events"][-1]
                if (
                    last["kind"] not in ("run_held", "clock_failure") or last.get("reason") != reason
                    or last["at"] < journal.last_clock
                ):
                    journal.add("run_held", journal.last_clock, reason=reason)
            return journal.view
        finally:
            db.close()
