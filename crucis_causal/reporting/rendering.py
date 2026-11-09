"""Deterministic controlled Markdown and exact JSON presentation."""
from dataclasses import dataclass
from fractions import Fraction
from html import escape
import json
import re

from . import codec
from .resolution import ResolutionError, identity, whole
from .selection import read_view

REPRESENTATIONS = {
    "markdown": codec.contract("s6.representation.markdown"),
    "json": codec.contract("s6.representation.json"),
}
EXACT = codec.contract("s6.transform.exact")
FIXED_TWO = codec.contract("s6.transform.fixed_two")
QUALIFIER = codec.contract("s6.fact.qualifier")
ROLE_STATUS = codec.contract("s6.fact.role_status")


@dataclass(frozen=True, slots=True)
class Rendered:
    plan: tuple
    media_type: str
    source_bytes: bytes
    realization_bytes: bytes

    @property
    def pin(self):
        return codec.pin(self.source_bytes)

    @property
    def realizations(self):
        return json.loads(self.realization_bytes)


def _keyed(values):
    return sorted(values, key=lambda item: item["key"])


def plan_render(account, view_ref, format_key, *, facts=(), transforms=None):
    """Plan one controlled representation using an explicitly supplied view."""
    if format_key not in REPRESENTATIONS:
        raise ResolutionError("representation_unqualified")
    reader = account.reader()
    view, _, _, _, _, _ = read_view(reader, view_ref)
    if view.package_id != account.snapshot.snapshot_id:
        raise ResolutionError("local_view_required_for_plan")
    roles = view.value["payload"]["roles"]
    transforms = {} if transforms is None else dict(transforms)
    occurrences = {}
    for row in roles:
        for target in row.get("claims", ()):
            key = target["target_id"]
            occurrences[key] = {"key": key, "bindings": [{
                "key": "value", "target": target, "transform": transforms.pop(key, EXACT),
            }], "context": []}
    for target in facts:
        fact = whole(reader, target, "s6.presentation_fact")
        key = fact.record_id
        if key in occurrences:
            raise ResolutionError("duplicate_occurrence")
        occurrences[key] = {"key": key, "bindings": [{
            "key": "value", "target": target, "transform": EXACT,
        }], "context": []}
    if transforms:
        raise ResolutionError("unknown_transform_target")
    return {
        "view": view_ref, "scope": view.value["payload"]["scope"],
        "representation": REPRESENTATIONS[format_key],
        "renderer": codec.contract(f"s6.renderer.{format_key}"),
        "occurrences": _keyed(occurrences.values()), "omissions": [],
    }


def _token(value):
    return re.sub(r"([\\\x60*_{}\[\]()#+.!|~>-])", r"\\\1", escape(
        value.replace("\r", r"\r").replace("\n", r"\n"), quote=False,
    ))


def _exact_text(value):
    f = Fraction(value)
    denominator = f.denominator
    for factor in (2, 5):
        while denominator % factor == 0:
            denominator //= factor
    if denominator != 1:
        return str(f)
    n, d = abs(f.numerator), f.denominator
    whole_value, remainder = divmod(n, d)
    decimals = []
    while remainder:
        digit, remainder = divmod(10 * remainder, d)
        decimals.append(str(digit))
    sign = "-" if f < 0 else ""
    tail = "".join(decimals)
    return f"{sign}{whole_value}.{tail}" if tail else f"{sign}{whole_value}"


def _fixed(value):
    exact = Fraction(value)
    cents = round(exact * 100)
    sign = "-" if cents < 0 else ""
    integer, decimals = divmod(abs(cents), 100)
    display = f"{sign}{integer}.{decimals:02}"
    return display if Fraction(cents, 100) == exact else f"approximately {display} (exact {_exact_text(exact)})"


def _assertion(reader, claim, frontier, transform):
    data = claim.value["payload"]
    kind, value, basis = data["claim_kind"], data["value"], data["basis"]
    scope = whole(reader, data["scope"], "s6.scope", claim.package_id).value["payload"]["description"]
    authored = (whole(reader, data["source_frontier"], "s6.frontier", claim.package_id)
                if "source_frontier" in data else frontier)
    result = {
        "kind": kind, "scope": scope, "frontier": authored.record_id, "value": value,
        "qualifiers": [],
    }
    for ref in data["qualifiers"]:
        fact = whole(reader, ref, "s6.presentation_fact", claim.package_id)
        qualifier = fact.value["payload"]
        if qualifier["fact_contract"] != QUALIFIER:
            raise ResolutionError("qualifier_contract_unqualified")
        declared_scope = whole(reader, qualifier["scope"], "s6.scope", fact.package_id)
        actual_scope = whole(reader, data["scope"], "s6.scope", claim.package_id)
        if identity(declared_scope) != identity(actual_scope):
            raise ResolutionError("qualifier_scope_mismatch")
        reader.read(qualifier["basis"], fact.package_id)
        result["qualifiers"].append(qualifier["code"])
    if transform not in (EXACT, FIXED_TWO):
        raise ResolutionError("transform_unqualified")
    if transform == FIXED_TWO and (kind != "measurement" or value["kind"] != "point"):
        raise ResolutionError("transform_not_applicable")
    if kind in {"attributed", "status"}:
        if kind == "status":
            status = whole(reader, basis["status"], "s6.status", claim.package_id)
            payload = status.value["payload"]
            if payload["relation"]["kind"] != value:
                raise ResolutionError("status_claim_mismatch")
            statement_ref, anchor = payload["basis"], status.package_id
        else:
            statement_ref, anchor = basis["statement"], claim.package_id
        statement = whole(reader, statement_ref, "s6.statement", anchor)
        reported = statement.value["payload"]
        result["statement"] = reported["text"]
        issuer = reader.read(reported["issuer"], statement.package_id)
        result["issuer"] = issuer.record_id
        result["assurance"] = reported["assurance"]["kind"]
    if kind == "measurement":
        if value["kind"] == "point":
            number = codec.read_number(value["number"], reader.account.limits)
            result["display"] = _fixed(number) if transform == FIXED_TWO else _exact_text(number)
        else:
            lower = codec.read_number(value["lower"], reader.account.limits)
            upper = codec.read_number(value["upper"], reader.account.limits)
            if lower > upper:
                raise ResolutionError("interval_endpoints")
            result["display"] = f"[{_exact_text(lower)}, {_exact_text(upper)}] ({value['interpretation']['name']})"
        result["display"] += f" {value['unit']['name']}"
    if kind == "verdict":
        assessment = whole(reader, basis["assessment"], "s5.assessment", claim.package_id)
        rule = whole(reader, assessment.value["payload"]["rule"], "s5.rule", assessment.package_id)
        result["rule"] = rule.value["payload"]["definition"]
    return result


def _format(value):
    subject = value.get("statement", value.get("display", value["value"]))
    if isinstance(subject, dict):
        subject = _exact_text(codec.read_number(subject["number"]))
    tags = [value["kind"], value["scope"], "cutoff " + value["frontier"], *value["qualifiers"]]
    if value["kind"] == "measurement":
        tags.append(value["value"]["quantity"]["name"])
    if "rule" in value:
        tags.append("rule " + value["rule"]["name"] + " " + value["rule"]["version"])
    if "issuer" in value:
        tags.extend(("issuer " + value["issuer"], "assurance " + value["assurance"]))
    return _token(subject) + " [" + ", ".join(map(_token, tags)) + "]"


def _role_fact(reader, record, view, scope):
    data = record.value["payload"]
    basis = data["basis"]
    selector = basis.get("selector")
    if (selector is None or basis["expected_contract"]["name"] != "s6.view"
            or selector["expected_member"] != codec.contract("s6.view.role")):
        raise ResolutionError("presentation_fact_basis")
    target = whole(reader, {k: v for k, v in basis.items() if k != "selector"}, "s6.view", record.package_id)
    declared_scope = whole(reader, data["scope"], "s6.scope", record.package_id)
    if identity(target) != identity(view) or identity(scope) != identity(declared_scope):
        raise ResolutionError("presentation_fact_scope")
    role = reader.read(basis, record.package_id).value
    if (data["fact_contract"] != ROLE_STATUS or role["state"] not in {"gap", "excluded"}
            or data["code"] != role["state"]):
        raise ResolutionError("presentation_fact_value")
    reason = role["gap"]["reason"] if role["state"] == "gap" else role["reason"]
    return role["key"], {
        "kind": "role_status", "value": role["state"],
        "scope": scope.value["payload"]["description"],
        "frontier": view.value["payload"]["frontier"]["target_id"], "qualifiers": [reason],
    }


def render(account, plan_ref):
    reader = account.reader()
    plan = whole(reader, plan_ref, "s6.render_plan")
    p = plan.value["payload"]
    view, _, frontier, scope, _, claims = read_view(reader, p["view"], plan.package_id)
    actual_scope = whole(reader, p["scope"], "s6.scope", plan.package_id)
    if identity(actual_scope) != identity(scope):
        raise ResolutionError("render_scope_mismatch")
    name = next((key for key, rep in REPRESENTATIONS.items() if p["representation"] == rep), None)
    if name is None or p["renderer"] != codec.contract(f"s6.renderer.{name}"):
        raise ResolutionError("renderer_unqualified")
    if p["omissions"]:
        raise ResolutionError("omission_unqualified_for_controlled_profile")

    slots, lines, locations = {}, [], []
    covered, covered_facts = set(), set()
    permitted = {identity(item) for item in claims}
    expected_facts = {row["key"] for row in view.value["payload"]["roles"] if row["state"] != "claims"}
    used_bytes = 0
    for row in p["occurrences"]:
        key = row["key"]
        values = {}
        for binding in row["bindings"]:
            record = reader.read(binding["target"], plan.package_id)
            if record.contract["name"] == "s6.presentation_fact":
                if binding["transform"] != EXACT:
                    raise ResolutionError("presentation_fact_transform")
                role, values[binding["key"]] = _role_fact(reader, record, view, scope)
                covered_facts.add(role)
            else:
                if identity(record) not in permitted:
                    raise ResolutionError("render_claim_outside_view")
                covered.add(identity(record))
                values[binding["key"]] = _assertion(reader, record, frontier, binding["transform"])
        if name == "json":
            slots[key] = {"bindings": values, "context": row["context"]}
            used_bytes += len(codec.canonical(slots[key]))
            locator = {"locator_kind": "json_member_path", "keys": ["claims", key]}
        else:
            context = "" if not row["context"] else " (context " + ", ".join(row["context"]) + ")"
            line = (f"- {_token(key)}: " + "; ".join(_format(x) for x in values.values()) + context).encode("utf-8")
            locator = {"locator_kind": "utf8_span", "start": str(used_bytes),
                       "end_exclusive": str(used_bytes + len(line))}
            lines.append(line + b"\n")
            used_bytes += len(lines[-1])
        if used_bytes > account.limits.artifact_bytes:
            raise ResolutionError("artifact_byte_limit")
        locations.append({"key": key, "locator": locator})
    if covered != permitted or covered_facts != expected_facts:
        raise ResolutionError("render_coverage_mismatch")
    if name == "json":
        raw = codec.canonical({"claims": slots})
        media = "application/json"
    else:
        raw = b"".join(lines)
        media = "text/markdown"
    if len(raw) > account.limits.artifact_bytes:
        raise ResolutionError("artifact_byte_limit")
    return Rendered(identity(plan), media, raw, codec.canonical(locations))


def check_fidelity(account, artifact_ref, map_ref):
    reader = account.reader()
    artifact = reader.read(artifact_ref)
    record = whole(reader, artifact_ref["artifact_record"], "s6.artifact")
    mapping = whole(reader, map_ref, "s6.presentation_map")
    map_data = mapping.value["payload"]
    mapped_artifact = whole(reader, map_data["artifact"], "s6.artifact", mapping.package_id)
    data = record.value["payload"]
    if identity(mapped_artifact) != identity(record):
        raise ResolutionError("map_artifact_mismatch")
    expected_plan = whole(reader, data["plan"], "s6.render_plan", record.package_id)
    mapped_plan = whole(reader, map_data["plan"], "s6.render_plan", mapping.package_id)
    if identity(expected_plan) != identity(mapped_plan) or record.package_id != account.snapshot.snapshot_id:
        raise ResolutionError("map_plan_mismatch")
    rebuilt = render(account, data["plan"])
    if rebuilt.source_bytes != artifact.source_bytes or rebuilt.media_type != data["media_type"]:
        raise ResolutionError("artifact_fidelity_mismatch")
    if rebuilt.realizations != map_data["realizations"]:
        raise ResolutionError("realization_fidelity_mismatch")
    return rebuilt
