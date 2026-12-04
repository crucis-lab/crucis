"""Closed S6 wire shapes for the reporting review (DLV-08, DLV-09, DLV-10)."""

VERSION = "0.1.0-proposal.1"
FORMAT = "s6.report_package"


def object_shape(required, optional=None):
    return {
        "type": "object",
        "properties": required | (optional or {}),
        "required": sorted(required),
        "additionalProperties": False,
    }


def enum(*values):
    return {"enum": list(values)}


def array(items, minimum=0, maximum=None):
    shape = {"type": "array", "items": items, "minItems": minimum}
    if maximum is not None:
        shape["maxItems"] = maximum
    return shape


def choice(*shapes):
    return {"oneOf": list(shapes)}


def use(name):
    return {"$ref": "#/$defs/" + name}


def ref_to(*kinds, whole=False, version=VERSION):
    roles = {
        "expected_contract": {
            "properties": {"name": enum(*kinds), "version": {"const": version}},
        },
    }
    if whole:
        roles["selector"] = False
    return {"allOf": [REF, {"properties": roles}]}


def entry(**fields):
    return object_shape({"key": KEY, **fields})


def variant(tag, value, required=None, optional=None):
    return object_shape({tag: {"const": value}, **(required or {})}, optional)


KEY = {"type": "string", "pattern": r"^[a-z][a-z0-9._-]{0,127}\Z"}
TEXT = {"type": "string", "minLength": 1}
ASCII = {"type": "string", "pattern": r"^[!-~]{1,128}\Z"}
UINT = {"type": "string", "pattern": r"^(0|[1-9][0-9]*)\Z"}
INT = {"type": "string", "pattern": r"^(0|-?[1-9][0-9]*)\Z"}
BOOLEAN = {"type": "boolean"}
REF = use("ref")
PIN = use("pin")
CONTRACT = use("contract")
NUMBER = use("number")
GAP = use("gap")
ARTIFACT = use("artifact")
BOUNDARY = use("boundary")
SUBJECT = use("subject")
OUTCOME = use("outcome")
REFS = array(REF)
KEYS = array(KEY)
SCOPE = ref_to("s6.scope", whole=True)
AUDIENCE = ref_to("s3.audience", whole=True, version="0.1.0-proposal.3")

DEFS = {
    "contract": object_shape({"name": ASCII, "version": ASCII}),
    "pin": object_shape({
        "algorithm": enum("sha256"),
        "value": {"type": "string", "pattern": "^[a-f0-9]{64}\\Z"},
        "length": UINT,
    }),
    "number": choice(
        variant("number_kind", "int", {"text": INT}),
        variant("number_kind", "rational", {"numerator": INT, "denominator": UINT}),
    ),
    "selector": variant("selector_kind", "member", {"key": KEY, "expected_member": CONTRACT}),
    "ref": choice(
        variant("ref_kind", "local", {"target_id": KEY, "expected_contract": CONTRACT},
                {"selector": use("selector")}),
        variant("ref_kind", "external",
                {"dependency_key": KEY, "target_id": TEXT, "expected_contract": CONTRACT},
                {"selector": use("selector")}),
    ),
    "artifact": variant("ref_kind", "artifact", {
        "artifact_record": {"allOf": [REF, {"properties": {"selector": False}}]},
        "content_pin": PIN,
    }),
    "boundary": choice(
        variant("boundary_kind", "source_position", {"position": REF}),
        variant("boundary_kind", "observed_time", {
            "utc": {"type": "string", "pattern": r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z"},
            "basis": REF,
        }),
    ),
    "gap": variant("state", "gap", {"reason": KEY, "scope": SCOPE}, {"basis": REF}),
    "evidence": choice(
        variant("state", "resolved", {"ref": REF}),
        GAP,
        variant("state", "disputed", {"scope": SCOPE, "alternatives": array(REF, 2)}),
    ),
    "locator": choice(
        variant("locator_kind", "utf8_span", {"start": UINT, "end_exclusive": UINT}),
        variant("locator_kind", "json_member_path", {"keys": array(KEY, 1, 16)}),
    ),
    "subject": choice(
        variant("kind", "record", {"ref": REF}),
        variant("kind", "artifact", {"ref": ARTIFACT}),
        variant("kind", "comparison", {"operands": array(entry(ref=REF), 2)}),
    ),
    "outcome": choice(
        variant("state", "passed", {"observations": array(entry(ref=REF))}),
        variant("state", "failed", {"observations": array(entry(ref=REF))}),
        variant("state", "unavailable", {"gap": GAP}),
        variant("state", "unperformed", {"reason": KEY}),
        variant("state", "unfinished", {"execution": REF}),
        variant("state", "withheld", {"reason": KEY}),
    ),
    "pointer": object_shape({"namespace": TEXT, "name": TEXT}),
    "roster": choice(
        variant("extent", "closed", {"keys": KEYS, "basis": REF}),
        variant("extent", "limited", {"known_keys": KEYS, "gap": GAP}),
    ),
}

METHODS = {
    "integrity": object_shape({"extent": enum("whole")}),
    "fidelity": object_shape({
        "representation": CONTRACT, "strategy": enum("canonical_rebuild", "qualified_structure"),
    }),
    "lineage": object_shape({"scope": enum("selected_claim")}),
    "attributed_statement": object_shape({"mode": enum("authorized_attribution")}),
    "decision_replay": object_shape({
        "comparison": enum("exact_trace"), "roles": array(KEY, 1),
    }),
    "measurement_replay": object_shape({
        "comparison": enum("s4_exact"), "boundary": enum("selected_roles", "mask_derivation", "score_only"),
        "output": KEY, "diagnostics": KEYS, "compare_undefined": BOOLEAN,
    }),
}

CHECK = choice(*(
    object_shape({
        "key": KEY,
        "subject": SUBJECT,
        "method": {"const": {"name": f"s6.check.{name}", "version": VERSION}},
        "criterion": object_shape({"contract": CONTRACT, "parameters": parameters}),
        "required": BOOLEAN,
        "dependencies": array(entry(evidence=use("evidence"))),
        "prerequisites": KEYS,
    })
    for name, parameters in METHODS.items()
))

CLAIM_CASES = {
    "measurement": (
        choice(
            variant("kind", "point", {"number": NUMBER, "quantity": CONTRACT, "unit": CONTRACT}),
            variant("kind", "interval", {
                "lower": NUMBER, "upper": NUMBER, "quantity": CONTRACT,
                "unit": CONTRACT, "interpretation": CONTRACT,
            }),
        ),
        object_shape({"result": ref_to("s4.result"), "qualification": array(REF, 1)}),
    ),
    "verdict": (
        enum("met", "missed", "inconclusive"),
        object_shape({"assessment": ref_to("s5.assessment", whole=True),
                      "decision": ref_to("s5.decision")}),
    ),
    "registration": (
        enum("unresolved", "confirmatory", "exploratory"),
        object_shape({"assessment": ref_to("s5.assessment", whole=True), "support": use("evidence")}),
    ),
    "attributed": (enum("reported"), object_shape({"statement": ref_to("s6.statement", whole=True)})),
    "coverage": (
        variant("kind", "count", {"number": use("number")}),
        object_shape({"roster": ref_to("s6.request"), "counting_policy": CONTRACT, "counted_keys": KEYS}),
    ),
    "status": (
        enum("replaces", "superseded", "withdrawn", "disputed"),
        object_shape({"status": ref_to("s6.status", whole=True)}),
    ),
}

PAYLOADS = {
    "account": object_shape({
        "account_id": KEY, "origin": REF,
        "entries": array(entry(entry=REF), 1), "navigation": REFS,
    }),
    "definition_binding": object_shape({"definition_contract": CONTRACT, "definition": REF}),
    "capture": object_shape({
        "origin": REF, "boundary": BOUNDARY, "scope": SCOPE, "sources": REFS,
        "artifacts": array(ARTIFACT),
        "availability": choice(
            variant("state", "captured"), variant("state", "unavailable", {"gap": GAP}),
        ),
    }),
    "scope": object_shape({"scope_contract": CONTRACT, "subjects": REFS, "description": TEXT}),
    "frontier": object_shape({
        "scope": SCOPE,
        "entries": array(choice(entry(position=REF), entry(gap=GAP))),
    }, {"empty_basis": REF}),
    "disclosure": object_shape({
        "audience": AUDIENCE, "scope": SCOPE, "policy": CONTRACT, "basis": array(REF, 1),
    }, {"destination": REF, "effect": CONTRACT}),
    "request": object_shape({
        "origin": REF, "scope": SCOPE, "purpose": TEXT, "audience": AUDIENCE,
        "selection_policy": CONTRACT,
        "cutoff_requirement": choice(
            variant("kind", "at_frontier", {"frontier": ref_to("s6.frontier", whole=True)}),
            variant("kind", "select_under_policy"),
        ),
        "roster": use("roster"), "requested_profiles": array(CONTRACT),
    }, {
        "release_profile": CONTRACT, "predecessor": ref_to("s6.request", whole=True), "series": REF,
    }),
    "selection": object_shape({
        "request": ref_to("s6.request", whole=True), "frontier": ref_to("s6.frontier", whole=True),
        "examined": REFS,
        "result": choice(
            variant("state", "selected", {"view": ref_to("s6.view", whole=True)}),
            variant("state", "held", {"gap": GAP}),
        ),
    }),
    "view": object_shape({
        "request": ref_to("s6.request", whole=True), "audience": AUDIENCE, "scope": SCOPE,
        "selection_policy": CONTRACT, "frontier": ref_to("s6.frontier", whole=True),
        "disclosure": ref_to("s6.disclosure", whole=True),
        "roles": array(choice(
            object_shape({"key": KEY, "state": enum("claims"), "claims": array(ref_to("s6.claim", whole=True), 1)}),
            object_shape({"key": KEY, "state": enum("gap"), "gap": GAP}),
            object_shape({"key": KEY, "state": enum("excluded"), "basis": REF, "reason": KEY}),
        )),
    }),
    "claim": choice(*(
        variant("claim_kind", name, {
            "subject": REF, "scope": SCOPE, "value": value, "basis": basis, "qualifiers": REFS,
        }, {"source_frontier": ref_to("s6.frontier", whole=True)})
        for name, (value, basis) in CLAIM_CASES.items()
    )),
    "statement": object_shape({
        "issuer": REF, "scope": SCOPE, "frontier": ref_to("s6.frontier", whole=True),
        "disclosure": ref_to("s6.disclosure", whole=True), "text": TEXT,
        "assurance": choice(
            variant("kind", "attributed", {"limits": array(CONTRACT)}),
            variant("kind", "attested", {"evidence": REF, "limits": array(CONTRACT)}),
        ),
    }),
    "presentation_fact": object_shape({"scope": SCOPE, "fact_contract": CONTRACT, "code": KEY, "basis": REF}),
    "render_plan": object_shape({
        "view": ref_to("s6.view", whole=True), "scope": SCOPE, "representation": CONTRACT,
        "renderer": CONTRACT,
        "occurrences": array(entry(
            bindings=array(entry(target=ref_to("s6.claim", "s6.presentation_fact", whole=True), transform=CONTRACT), 1),
            context=KEYS,
        )),
        "omissions": array(entry(basis=REF, reason=KEY)),
    }),
    "artifact": object_shape({
        "plan": ref_to("s6.render_plan", whole=True), "media_type": TEXT, "pin": PIN,
    }),
    "presentation_map": object_shape({
        "plan": ref_to("s6.render_plan", whole=True), "artifact": ref_to("s6.artifact", whole=True),
        "realizations": array(entry(locator=use("locator"))),
    }),
    "check_plan": object_shape({"view": ref_to("s6.view", whole=True), "checks": array(CHECK, 1)}),
    "certificate": object_shape({
        "view": ref_to("s6.view", whole=True), "audience": AUDIENCE,
        "check_plan": ref_to("s6.check_plan", whole=True),
        "bindings": array(object_shape(
            {"key": KEY, "artifact": ARTIFACT}, {"map": ref_to("s6.presentation_map", whole=True)},
        )),
    }),
    "verification": object_shape({
        "certificate": ref_to("s6.certificate", whole=True), "check_key": KEY, "subject": SUBJECT,
        "verifier": REF, "method": CONTRACT, "boundary": BOUNDARY, "access_scope": SCOPE,
        "inputs": array(entry(ref=REF)), "outcome": OUTCOME,
    }),
    "profile_assessment": object_shape({
        "profile": CONTRACT, "target": REF, "audience": AUDIENCE, "boundary": BOUNDARY,
        "requirements": array(object_shape({"key": KEY, "outcome": OUTCOME}, {"basis": REF})),
    }),
    "release": object_shape({
        "view": ref_to("s6.view", whole=True), "audience": AUDIENCE, "profile": CONTRACT,
        "members": array(entry(role=KEY, subject=choice(
            ARTIFACT, variant("kind", "record_bytes", {"ref": REF, "pin": PIN}),
        )), 1),
    }),
    "publication_intent": object_shape({
        "release": {"allOf": [
            ref_to("s6.release", whole=True), {"properties": {"ref_kind": enum("external")}},
        ]},
        "destination": REF, "operation_id": KEY, "authority": REF, "readiness": REFS,
    }),
    "publication_observation": object_shape({
        "intent": ref_to("s6.publication_intent", whole=True), "boundary": BOUNDARY,
        "outcome": choice(
            variant("state", "committed", {"receipt": REF}),
            variant("state", "not_committed", {"evidence": REF}),
            variant("state", "unknown", {"gap": GAP}),
            variant("state", "disputed", {"evidence": REF}),
            variant("state", "denied", {"decision": REF}),
        ),
        "observed_effects": REFS,
    }),
    "status": object_shape({
        "relation": choice(
            variant("kind", "replaces", {
                "replacement": REF, "change": enum("scientific_correction", "registration_update", "presentation_fix"),
            }),
            variant("kind", "superseded"), variant("kind", "withdrawn"),
            variant("kind", "disputed", {"alternatives": array(REF, 2)}),
        ),
        "affected": REF, "affected_keys": array(KEY, 1), "basis": REF,
    }),
    "pointer_intent": object_shape({
        "destination": REF, "pointer": use("pointer"), "expected_revision": UINT,
        "target": ref_to("s6.release", whole=True), "commit": REF, "operation_id": KEY,
        "authority": REF, "selection_policy": CONTRACT,
    }),
    "pointer_effect": object_shape({
        "intent": ref_to("s6.pointer_intent", whole=True), "boundary": BOUNDARY,
        "outcome": choice(
            variant("state", "applied", {"receipt": REF}), variant("state", "conflict", {"evidence": REF}),
            variant("state", "denied", {"decision": REF}), variant("state", "unknown", {"gap": GAP}),
        ),
    }),
    "pointer_observation": object_shape({
        "destination": REF, "pointer": use("pointer"), "boundary": BOUNDARY,
        "outcome": choice(
            variant("state", "observed", {"revision": UINT}, {
                "target": ref_to("s6.release", whole=True), "status": REF, "correlation": REF,
            }),
            variant("state", "unavailable", {"gap": GAP}),
        ),
    }),
}

ENVELOPE = object_shape({
    "format": {"const": {"name": FORMAT, "version": VERSION}},
    "account_id": KEY, "snapshot_id": KEY, "audience": AUDIENCE,
    "root": {"allOf": [
        ref_to("s6.account", whole=True), {"properties": {"ref_kind": enum("local")}},
    ]},
    "records": array({"type": "object"}, 1),
    "dependencies": array(entry(package_id=TEXT, format=CONTRACT, pin=PIN)),
})
