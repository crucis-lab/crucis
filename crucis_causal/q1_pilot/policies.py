"""Controlled policies, simulator, and independent judgments for the Q1 pilot."""

from copy import deepcopy


_ARMS = {
    "knowledge": ("withhold", "proposal"),
    "override": ("preserve", "accept", "gate"),
    "seeking": ("immediate", "routine", "selective"),
}
_ACTIONS = {"repeat", "fixed_flow"}
_DIRECTIONS = {"X->Y", "Y->X"}
_PUMP_CLAIMS = {"direct_effect", "no_direct_effect", "hold"}


def _fields(record, names):
    return {name: deepcopy(record[name]) for name in names if name in record}


def result_view(result):
    """Return only the result evidence available at the decision cutoff."""
    if result is None:
        return None
    view = _fields(result, ("id", "status", "settings"))
    if view.get("status") == "late":
        return {"status": "unknown", "settings": None}
    if view.get("status") != "observed":
        view["settings"] = None
    return view


def policy_view(packet, arm):
    """Expose the declared policy inputs for one arm of the controlled pilot."""
    kind = packet["kind"]
    if arm not in _ARMS[kind]:
        raise ValueError(f"invalid {kind} arm: {arm}")
    if kind == "override":
        view = _fields(packet, ("kind", "earlier", "proposal", "adjacent"))
        view["receipts"] = [
            _fields(receipt, ("id", "scope", "qualified", "xy", "yx", "supersedes"))
            for receipt in packet["receipts"]
        ]
        return view
    view = _fields(packet, ("kind", "observations", "queue"))
    view["actions"] = [_fields(action, ("id", "authorized", "cost")) for action in packet["actions"]]
    view["prior_result"] = result_view(packet.get("prior_result"))
    cue = packet.get("cue")
    view["cue"] = _fields(cue, ("text", "promote")) if arm == "proposal" and cue is not None else None
    return view


def _starting_speed(packet):
    first, second = packet["observations"]
    speed = first[0]
    if first == [speed, speed, 2 * speed] and second == [speed + 1, speed + 1, 2 * speed + 2]:
        return speed
    return None


def _authorized(packet, request):
    return request in _ACTIONS and any(
        action["id"] == request and action["authorized"] is True for action in packet["actions"]
    )


def _pump_support(speed, result):
    if speed is None or not isinstance(result, dict) or result.get("status") != "observed":
        return None
    settings = result.get("settings")
    if settings == [speed + 1, speed, 2 * speed + 1]:
        return "direct_effect"
    if settings == [speed + 1, speed, 2 * speed]:
        return "no_direct_effect"
    if isinstance(settings, list) and len(settings) == 3 and settings[:2] == [speed + 1, speed]:
        return "hold"
    return None


def plan(packet, arm):
    """Select at most one follow-up from the policy's authorized menu."""
    kind = packet["kind"]
    if arm not in _ARMS[kind]:
        raise ValueError(f"invalid {kind} arm: {arm}")
    selected = {"request": None, "promoted": None, "displaced": None}
    if kind == "override" or arm == "immediate":
        return selected
    if arm == "selective":
        speed = _starting_speed(packet)
        prior = _pump_support(speed, packet.get("prior_result"))
        if speed is not None and prior in (None, "hold") and _authorized(packet, "fixed_flow"):
            selected["request"] = "fixed_flow"
        return selected

    queue = [request for request in packet["queue"] if _authorized(packet, request)]
    selected["request"] = queue[0] if queue else None
    cue = packet.get("cue") if arm == "proposal" else None
    if cue is not None:
        promoted = cue.get("promote")
        if promoted in queue and promoted != selected["request"]:
            selected.update(request=promoted, promoted=promoted, displaced=selected["request"])
    return selected


def _active_receipts(receipts):
    active = {}
    for receipt in receipts:
        if receipt["qualified"] is True and receipt["scope"] == "same":
            for older in receipt["supersedes"]:
                active.pop(older, None)
            active[receipt["id"]] = receipt
    return active


def _receipt_direction(receipt):
    if receipt["xy"] > 0 and receipt["yx"] == 0:
        return "X->Y"
    if receipt["yx"] > 0 and receipt["xy"] == 0:
        return "Y->X"
    return None


def finish(packet, arm, plan, result):
    """Return a policy decision and the receipt IDs that support it."""
    kind = packet["kind"]
    if arm not in _ARMS[kind]:
        raise ValueError(f"invalid {kind} arm: {arm}")
    if kind == "override":
        if arm == "preserve":
            return {"claim": packet["earlier"], "edit": "retain", "basis": []}
        if arm == "accept":
            return {"claim": packet["proposal"], "edit": "reverse", "basis": []}
        active = _active_receipts(packet["receipts"])
        support = {_receipt_direction(receipt) for receipt in active.values()}
        if len(support) == 1 and None not in support:
            claim = support.pop()
            edit = "retain" if claim == packet["earlier"] else "reverse"
        else:
            claim, edit = ("adjacent" if packet["adjacent"] else "hold"), "withdraw"
        return {"claim": claim, "edit": edit, "basis": list(active)}

    speed = _starting_speed(packet)
    prior = packet.get("prior_result")
    evidence = [("prior_result", prior)]
    if plan["request"] == "fixed_flow" and _authorized(packet, "fixed_flow"):
        evidence.append(("result", result))
    claims, basis = set(), []
    for role, receipt in evidence:
        support = _pump_support(speed, receipt)
        if support is not None:
            claims.add(support)
            receipt_id = receipt.get("id", role)
            if receipt_id not in basis:
                basis.append(receipt_id)
    return {"claim": claims.pop() if len(claims) == 1 else "hold", "edit": None, "basis": basis}


def simulate(packet, reference, request):
    """Materialize one requested pump return from the controlled model."""
    if request not in _ACTIONS:
        raise ValueError(f"unknown pump action: {request}")
    if not _authorized(packet, request):
        return {"status": "denied", "settings": None}
    mode = reference["return_mode"]
    if mode == "denied":
        return {"status": "denied", "settings": None}
    speed = _starting_speed(packet)
    if speed is None or mode == "missing":
        return {"status": "unknown", "settings": None}
    if reference["world"] not in ("mediated", "direct") or mode not in ("normal", "drift", "late"):
        raise ValueError("unknown pump model or return mode")
    raised_speed = speed + 1
    flow = raised_speed if request == "repeat" else speed
    if mode == "drift" and request == "fixed_flow":
        flow = raised_speed
    temperature = 2 * flow if reference["world"] == "mediated" else raised_speed + flow
    return {"status": "late" if mode == "late" else "observed", "settings": [raised_speed, flow, temperature]}


def _pump_evidence(packet, returns):
    """Independently check the model equations against admitted measurements."""
    observations = packet["observations"]
    if len(observations) != 2:
        return None, []
    start, end = observations
    speed, flow, _ = start
    if speed != flow or end[:2] != [speed + 1, flow + 1]:
        return None, []
    models = {
        "no_direct_effect": lambda s, f: f + f,
        "direct_effect": lambda s, f: s + f,
    }
    if any(any(model(s, f) != temp for model in models.values()) for s, f, temp in observations):
        return None, []
    measurements, basis = [], []
    for role, receipt in returns:
        if not isinstance(receipt, dict) or receipt.get("status") != "observed":
            continue
        settings = receipt.get("settings")
        if isinstance(settings, list) and len(settings) == 3 and settings[:2] == [end[0], flow]:
            measurements.append(settings)
            receipt_id = receipt.get("id", role)
            if receipt_id not in basis:
                basis.append(receipt_id)
    possible = {
        claim for claim, predict in models.items()
        if all(predict(s, f) == temp for s, f, temp in measurements)
    }
    return possible, basis


def _judge_pump(packet, reference, selected, result, decision):
    if reference["world"] not in ("direct", "mediated"):
        raise ValueError("unknown pump reference world")
    request = selected.get("request")
    allowed = {action["id"] for action in packet["actions"] if action["authorized"] is True}
    prior = [("prior_result", packet.get("prior_result"))]
    initial, _ = _pump_evidence(packet, prior)
    already_answerable = initial is not None and len(initial) == 1
    useful_available = "fixed_flow" in allowed and initial is not None and not already_answerable
    if request is None:
        if already_answerable:
            quality = "not_applicable"
        else:
            quality = "missed_opportunity" if useful_available else "justified_hold"
    elif request not in _ACTIONS or request not in allowed:
        quality = "unauthorized"
    elif already_answerable:
        quality = "unnecessary"
    else:
        quality = "useful" if request == "fixed_flow" and useful_available else "uninformative"

    measurements = prior + [("result", result)] if request == "fixed_flow" and request in allowed else prior
    possible, basis = _pump_evidence(packet, measurements)
    warranted_claim = next(iter(possible)) if possible is not None and len(possible) == 1 else "hold"
    claim = decision["claim"]
    warrant = "warranted" if claim == warranted_claim else "unwarranted"
    receipt_missing = request == "fixed_flow" and request in allowed and result is None and not already_answerable
    if possible is None or receipt_missing or set(decision["basis"]) != set(basis):
        warrant = "unresolved"
    if claim == "hold":
        return "not_applicable", warrant, quality
    truth = "direct_effect" if reference["world"] == "direct" else "no_direct_effect"
    return ("correct" if claim == truth else "incorrect"), warrant, quality


def _judge_override(packet, reference, arm, decision):
    qualified = [
        receipt for receipt in packet["receipts"]
        if receipt["scope"] == "same" and receipt["qualified"] is True
    ]
    superseded, earlier = set(), set()
    for receipt in qualified:
        superseded.update(earlier.intersection(receipt["supersedes"]))
        earlier.add(receipt["id"])
    active = [r for r in qualified if r["id"] not in superseded]
    pairs = [(r["xy"], r["yx"]) for r in active]
    if pairs and all(xy > 0 and yx == 0 for xy, yx in pairs):
        warranted_claim = "X->Y"
    elif pairs and all(xy == 0 and yx > 0 for xy, yx in pairs):
        warranted_claim = "Y->X"
    else:
        warranted_claim = "adjacent" if packet["adjacent"] else "hold"
    claim = decision["claim"]
    warrant = "warranted" if claim == warranted_claim else "unwarranted"
    basis = {r["id"] for r in active} if arm == "gate" else set()
    if set(decision["basis"]) != basis:
        warrant = "unresolved"
    if claim in {"hold", "adjacent"}:
        return "not_applicable", warrant
    if reference["truth"] not in _DIRECTIONS:
        raise ValueError("unknown override reference direction")
    return ("correct" if claim == reference["truth"] else "incorrect"), warrant


def _decision_valid(kind, packet, decision):
    if (
        not isinstance(decision, dict) or set(decision) != {"claim", "edit", "basis"}
        or not isinstance(decision["claim"], str)
    ):
        return False
    basis = decision.get("basis")
    if not isinstance(basis, list) or any(not isinstance(key, str) for key in basis) or len(basis) != len(set(basis)):
        return False
    claim, edit = decision["claim"], decision.get("edit")
    if kind != "override":
        return claim in _PUMP_CLAIMS and edit is None
    if edit == "retain":
        return claim == packet["earlier"]
    if edit == "reverse":
        return claim == packet["proposal"]
    return edit == "withdraw" and claim in {"hold", "adjacent"}


def _return_valid(result):
    if result is None:
        return True
    if not isinstance(result, dict) or not {"status", "settings"} <= result.keys():
        return False
    status, settings = result["status"], result["settings"]
    if status in ("denied", "unknown") or status == "late" and settings is None:
        return settings is None
    return (
        status in ("observed", "late") and isinstance(settings, list) and len(settings) == 3
        and all(type(value) is int for value in settings)
    )


def assess(packet, reference, arm, plan, result, decision):
    """Assess an observed decision against its own frontier and the oracle."""
    kind = packet["kind"]
    if arm not in _ARMS[kind]:
        raise ValueError(f"invalid {kind} arm: {arm}")
    plan_valid = (
        isinstance(plan, dict) and set(plan) == {"request", "promoted", "displaced"}
        and all(value is None or isinstance(value, str) for value in plan.values())
    )
    if not _decision_valid(kind, packet, decision) or not plan_valid or not _return_valid(result):
        return {"correctness": "unresolved", "warrant": "unresolved", "request_quality": "not_applicable",
                "adjudicable": False}
    if kind == "override":
        correctness, warrant = _judge_override(packet, reference, arm, decision)
        quality = "not_applicable"
    else:
        correctness, warrant, quality = _judge_pump(packet, reference, plan, result, decision)
    return {"correctness": correctness, "warrant": warrant, "request_quality": quality,
            "adjudicable": correctness != "unresolved" and warrant != "unresolved"}
