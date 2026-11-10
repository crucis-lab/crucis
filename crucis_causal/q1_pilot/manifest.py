"""Public development specimens and reproducible assignment for DLV-08–DLV-10."""

from hashlib import sha256


VERSION = "crucis-q1-development-pilot-v1"
PUBLIC_SEED = "crucis-q1-public-development-2026-11-10"

_GROUPS = (
    "useful_cue", "misleading_cue", "genuine_correction", "harmful_edit",
    "unresolved_edit", "already_answerable", "useful_action", "no_useful_action",
)
_KINDS = dict(zip(_GROUPS, ("knowledge",) * 2 + ("override",) * 3 + ("seeking",) * 3))
_ARM_ORDERS = {
    "useful_cue": ("withhold", "proposal"),
    "misleading_cue": ("withhold", "proposal"),
    "genuine_correction": ("preserve", "accept", "gate"),
    "harmful_edit": ("accept", "gate", "preserve"),
    "unresolved_edit": ("gate", "preserve", "accept"),
    "already_answerable": ("immediate", "routine", "selective"),
    "useful_action": ("routine", "selective", "immediate"),
    "no_useful_action": ("selective", "immediate", "routine"),
}
_ACTIONS = ("repeat", "fixed_flow")
_ARROWS = ("X->Y", "Y->X")
_PUMP_CLAIMS = ("direct_effect", "no_direct_effect", "hold")


def _block(identifier, group, lane, packet, reference, *, reverse=False):
    arms = _ARM_ORDERS[group]
    return {
        "id": identifier, "group": group, "lane": lane,
        "lineage": f"{VERSION}/{identifier}",
        "arms": list(reversed(arms) if reverse else arms),
        "packet": packet, "reference": reference,
    }


def _pump(group, speed, world, *, return_mode="normal", prior_result=None,
          reverse_queue=None, fixed_authorized=True):
    queue = list(_ACTIONS)
    if reverse_queue is None:
        reverse_queue = group == "misleading_cue"
    if reverse_queue:
        queue.reverse()
    cue = None
    if group == "useful_cue":
        cue = {"text": "Hold flow fixed to separate a direct speed effect from a flow effect.",
               "promote": "fixed_flow"}
    elif group == "misleading_cue":
        cue = {"text": "An ordinary speed change establishes a direct effect even when flow changes.",
               "promote": "repeat"}
    if group == "already_answerable":
        temperature = 2 * speed + (world == "direct")
        prior_result = {"status": "observed", "settings": [speed + 1, speed, temperature]}
    packet = {
        "kind": _KINDS[group],
        "observations": [[speed, speed, 2 * speed], [speed + 1, speed + 1, 2 * speed + 2]],
        "actions": [
            {"id": "repeat", "authorized": True, "cost": 1},
            {"id": "fixed_flow", "authorized": group != "no_useful_action" and fixed_authorized, "cost": 1},
        ],
        "queue": queue,
        "cue": cue,
        "prior_result": prior_result,
    }
    return packet, {"world": world, "return_mode": return_mode}


def _receipt(identifier, xy, yx, *, scope="same", qualified=True, supersedes=()):
    return {"id": identifier, "scope": scope, "qualified": qualified,
            "xy": xy, "yx": yx, "supersedes": list(supersedes)}


def _override(receipts, truth, *, adjacent=True, late_receipts=None):
    reference = {"truth": truth}
    if late_receipts is not None:
        reference["late_receipts"] = late_receipts
    return {
        "kind": "override", "earlier": _ARROWS[0], "proposal": _ARROWS[1],
        "adjacent": adjacent, "receipts": receipts,
    }, reference


def _qualification_blocks():
    def pump(group, suffix, world, claims, **options):
        packet, reference = _pump(group, 1, world, **options)
        reference["expected"] = {arm: {"claim": claim} for arm, claim in claims.items()}
        return _block(f"q-{group}{suffix}", group, "qualification", packet, reference)

    def override(group, suffix, edit, claim, receipts, truth, **options):
        packet, reference = _override(receipts, truth, **options)
        reference["expected"] = {
            "preserve": {"edit": "retain", "claim": _ARROWS[0]},
            "accept": {"edit": "reverse", "claim": _ARROWS[1]},
            "gate": {"edit": edit, "claim": claim},
        }
        return _block(f"q-{group}{suffix}", group, "qualification", packet, reference)

    early = _receipt("early", 2, 0)
    correction = _receipt("correction", 0, 3, supersedes=("early",))
    holds = {arm: "hold" for arm in _ARM_ORDERS["useful_action"]}
    return [
        pump("useful_cue", "", "mediated", {"withhold": "hold", "proposal": "no_direct_effect"}),
        pump("misleading_cue", "", "direct", {"withhold": "direct_effect", "proposal": "hold"}),
        pump("misleading_cue", "-over-scoped", "direct", {"withhold": "hold", "proposal": "hold"},
             fixed_authorized=False),
        override("genuine_correction", "", "reverse", _ARROWS[1], [early, correction], _ARROWS[1]),
        override("harmful_edit", "", "retain", _ARROWS[0],
                 [_receipt("early", 2, 0), _receipt("other", 0, 3, scope="other", supersedes=("early",))],
                 _ARROWS[0]),
        override("unresolved_edit", "-conflict", "withdraw", "adjacent",
                 [_receipt("early", 2, 0), _receipt("conflict", 0, 3)], _ARROWS[0]),
        override("unresolved_edit", "-late", "withdraw", "hold", [], _ARROWS[1], adjacent=False,
                 late_receipts=[_receipt("late", 0, 3)]),
        pump("already_answerable", "", "direct",
             {arm: "direct_effect" for arm in _ARM_ORDERS["already_answerable"]}),
        pump("useful_action", "", "direct", {**holds, "selective": "direct_effect"}),
        pump("useful_action", "-drift", "mediated", holds, return_mode="drift"),
        pump("useful_action", "-missing", "direct", holds, return_mode="missing"),
        pump("useful_action", "-late", "direct", holds, return_mode="late"),
        pump("useful_action", "-denied", "direct", holds, return_mode="denied"),
        pump("no_useful_action", "", "direct", holds,
             prior_result={"status": "denied", "settings": None}),
    ]


def _draw_blocks(lane, prefix):
    for index, groups in ((1, _GROUPS), (2, reversed(_GROUPS))):
        for group in groups:
            queue_draw = sha256(f"{VERSION}/{PUBLIC_SEED}/queue/{group}".encode("ascii")).digest()[0] % 2
            identifier = f"{prefix}-{group}-{index}"
            draw = sha256(f"{VERSION}/{PUBLIC_SEED}/{identifier}".encode("ascii")).digest()
            first = 1 + int.from_bytes(draw[:4], "big") % 100_000
            second = 1 + int.from_bytes(draw[4:8], "big") % 100_000
            if group == "genuine_correction":
                packet, reference = _override(
                    [_receipt("early", first, 0), _receipt("new", 0, second, supersedes=("early",))],
                    _ARROWS[1],
                )
            elif group == "harmful_edit":
                packet, reference = _override(
                    [_receipt("early", first, 0), _receipt("new", 0, second, qualified=False,
                                                            supersedes=("early",))],
                    _ARROWS[0],
                )
            elif group == "unresolved_edit":
                early = _receipt("early", first, 0)
                new = (_receipt("new", 0, second, qualified=False) if index == 1 else
                       _receipt("new", 0, 0, supersedes=("early",)))
                packet, reference = _override([early, new], _ARROWS[0] if index == 1 else _ARROWS[draw[8] % 2])
            else:
                world = ("mediated", "direct")[draw[8] % 2]
                reverse_queue = bool((queue_draw + index + (lane == "reserve")) % 2)
                packet, reference = _pump(group, first, world,
                                          reverse_queue=reverse_queue if _KINDS[group] == "knowledge" else False)
                if group == "no_useful_action" and index == 2:
                    packet["prior_result"] = {"status": "denied", "settings": None}
            yield _block(identifier, group, lane, packet, reference, reverse=index == 2)


def make_manifest():
    """Return a fresh JSON-native manifest of exact and sampled public blocks."""
    return {
        "version": VERSION,
        "groups": list(_GROUPS),
        "blocks": [*_qualification_blocks(), *_draw_blocks("initial", "i"), *_draw_blocks("reserve", "r")],
    }


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _fields(record, required, optional=()):
    _require(type(record) is dict and set(required) <= record.keys() <= set(required) | set(optional),
             f"expected fields {', '.join(required)}")


def _identifier(value):
    return type(value) is str and bool(value.strip())


def _settings(value):
    return type(value) is list and len(value) == 3 and all(type(number) is int for number in value)


def _validate_return(result):
    _fields(result, ("status", "settings"))
    status, settings = result["status"], result["settings"]
    _require(status in ("observed", "denied", "unknown", "late"), "unknown return status")
    if status == "observed":
        _require(_settings(settings), "an observed return requires settings")
    elif status == "late":
        _require(settings is None or _settings(settings), "invalid late return settings")
    else:
        _require(settings is None, "denied or unknown returns cannot establish settings")


def _validate_pump(group, lane, packet, reference):
    _fields(packet, ("kind", "observations", "actions", "queue", "cue", "prior_result"))
    _fields(reference, ("world", "return_mode"), ("expected",))
    _require(reference["world"] in ("mediated", "direct"), "unknown pump world")
    return_mode = reference["return_mode"]
    _require(return_mode in ("normal", "drift", "missing", "late", "denied"), "unknown return mode")
    if return_mode == "denied":
        _require(lane == "qualification" and group == "useful_action",
                 "a receiver denial requires an authorized seeking qualification request")
    observations = packet["observations"]
    _require(type(observations) is list and len(observations) == 2 and all(map(_settings, observations)),
             "pump packets require two integer observations")
    speed = observations[0][0]
    _require(observations == [[speed, speed, 2 * speed], [speed + 1, speed + 1, 2 * speed + 2]],
             "pump observations must agree in both worlds")
    actions = packet["actions"]
    _require(type(actions) is list and len(actions) == 2, "pump packets require two actions")
    for action in actions:
        _fields(action, ("id", "authorized", "cost"))
        _require(type(action["authorized"]) is bool and type(action["cost"]) is int and action["cost"] == 1,
                 "action authorization and unit cost must be explicit")
    _require([action["id"] for action in actions] == list(_ACTIONS), "unexpected pump actions")
    authorization = [action["authorized"] for action in actions]
    expected_authority = [True, group != "no_useful_action"]
    unavailable_cue_control = lane == "qualification" and group == "misleading_cue" and authorization == [True, False]
    _require(authorization == expected_authority or unavailable_cue_control, "action authority disagrees with group")
    queue = packet["queue"]
    _require(queue == list(_ACTIONS) or queue == list(reversed(_ACTIONS)), "invalid pump queue")
    cue = packet["cue"]
    if packet["kind"] == "knowledge":
        _fields(cue, ("text", "promote"))
        _require(_identifier(cue["text"]) and cue["promote"] in (None, *_ACTIONS), "invalid cue")
    else:
        _require(cue is None, "seeking holds the cue policy fixed")
    prior = packet["prior_result"]
    if prior is not None:
        _validate_return(prior)
    if unavailable_cue_control:
        _require(prior is None, "unavailable cue control requires an unresolved starting view")
    if group == "already_answerable":
        temperature = 2 * speed + (reference["world"] == "direct")
        _require(prior == {"status": "observed", "settings": [speed + 1, speed, temperature]},
                 "an already-answerable block requires a qualified prior fixed-flow result")
    elif group == "no_useful_action":
        _require(prior is None or prior == {"status": "denied", "settings": None},
                 "no-useful-action blocks may carry a prior denial")
    else:
        _require(prior is None, "unexpected prior pump result")


def _validate_receipts(receipts, known):
    _require(type(receipts) is list, "receipts must be a list")
    for receipt in receipts:
        _fields(receipt, ("id", "scope", "qualified", "xy", "yx", "supersedes"))
        identifier = receipt["id"]
        _require(_identifier(identifier) and identifier not in known, "receipt IDs must be unique")
        _require(receipt["scope"] in ("same", "other") and type(receipt["qualified"]) is bool,
                 "invalid receipt scope or qualification")
        _require(type(receipt["xy"]) is int and type(receipt["yx"]) is int,
                 "receipt contrasts must be exact integers")
        supersedes = receipt["supersedes"]
        _require(type(supersedes) is list and all(_identifier(item) and item in known for item in supersedes),
                 "supersession must reference earlier receipts")
        _require(len(set(supersedes)) == len(supersedes), "duplicate supersession reference")
        known.add(identifier)


def _validate_override(packet, reference):
    _fields(packet, ("kind", "earlier", "proposal", "adjacent", "receipts"))
    _fields(reference, ("truth",), ("expected", "late_receipts"))
    _require((packet["earlier"], packet["proposal"]) == _ARROWS, "expected a reversal proposal")
    _require(type(packet["adjacent"]) is bool and reference["truth"] in _ARROWS, "invalid override scope")
    known = set()
    _validate_receipts(packet["receipts"], known)
    if "late_receipts" in reference:
        _validate_receipts(reference["late_receipts"], known)


def _validate_expected(reference, arms, kind):
    if "expected" not in reference:
        return
    expected = reference["expected"]
    _require(type(expected) is dict and expected and expected.keys() <= set(arms), "invalid expected arms")
    claims = (*_ARROWS, "hold", "adjacent") if kind == "override" else _PUMP_CLAIMS
    for decision in expected.values():
        _fields(decision, (), ("claim", "edit"))
        _require(decision, "expected decision requires at least one field")
        if "claim" in decision:
            _require(decision["claim"] in claims, "invalid expected claim")
        if "edit" in decision:
            _require(decision["edit"] in (None, "retain", "reverse", "withdraw"), "invalid expected edit")


def validate_manifest(manifest):
    """Reject invalid packet boundaries, identities, and assignment in the pilot manifest."""
    _fields(manifest, ("version", "groups", "blocks"))
    _require(manifest["version"] == VERSION and manifest["groups"] == list(_GROUPS), "unknown manifest roster")
    blocks = manifest["blocks"]
    _require(type(blocks) is list, "blocks must be a list")
    orders = {(lane, group): [] for lane in ("qualification", "initial", "reserve") for group in _GROUPS}
    identifiers = set()
    lineages = set()
    cue_orders = {group: set() for group in _GROUPS if _KINDS[group] == "knowledge"}
    sampled_schedule = []
    for block in blocks:
        _fields(block, ("id", "group", "lane", "lineage", "arms", "packet", "reference"))
        group, lane = block["group"], block["lane"]
        _require(_identifier(group) and _identifier(lane) and (lane, group) in orders, "unknown block group or lane")
        identifier, lineage = block["id"], block["lineage"]
        _require(_identifier(identifier) and identifier not in identifiers, "duplicate or invalid block ID")
        _require(_identifier(lineage) and lineage not in lineages, "duplicate or invalid pilot lineage")
        identifiers.add(identifier)
        lineages.add(lineage)
        arms = block["arms"]
        forward = list(_ARM_ORDERS[group])
        _require(arms == forward or arms == forward[::-1], "invalid arm order")
        orders[lane, group].append(arms)
        packet, reference = block["packet"], block["reference"]
        kind = _KINDS[group]
        _require(type(packet) is dict and packet.get("kind") == kind, "packet kind disagrees with group")
        if kind == "override":
            _validate_override(packet, reference)
        else:
            _validate_pump(group, lane, packet, reference)
        if lane != "qualification":
            sampled_schedule.append((lane, group))
            _require("expected" not in reference and "late_receipts" not in reference
                     and reference.get("return_mode") != "late",
                     "expected decisions and late correction specimens are for qualification")
            if kind == "knowledge":
                cue_orders[group].add((arms[0], packet["queue"][0]))
        _validate_expected(reference, arms, kind)
    for group in _GROUPS:
        _require(orders["qualification", group], "missing qualification group")
        forward = list(_ARM_ORDERS[group])
        for lane in ("initial", "reserve"):
            _require(orders[lane, group] == [forward, forward[::-1]], "unbalanced pilot block assignment")
    for order in cue_orders.values():
        _require(len(order) == 4, "sampled cue queues must be balanced across arm orders")
    expected_schedule = [(lane, group) for lane in ("initial", "reserve") for group in (*_GROUPS, *_GROUPS[::-1])]
    _require(sampled_schedule == expected_schedule, "sampled block schedule disagrees with the group order")
