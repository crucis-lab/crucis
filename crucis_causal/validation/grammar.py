"""Closed S7 wire grammar (DLV-08, DLV-09, DLV-10)."""
from crucis_causal.reporting.grammar import (
    DEFS as REPORT_DEFS, KEY, TEXT, array, choice, entry, enum, object_shape,
    ref_to, use, variant,
)

VERSION = "0.1.0-proposal.1"
FORMAT = "s7.validation_package"
CONTRACT = use("contract")
REF = use("ref")
REFS = array(REF)
BASIS = array(REF, 1)
SLOT = use("slot")
GAP = use("gap")
CONCLUSION = use("conclusion")
NUMBER = use("number")
DEFINITION = use("definition_use")
ROLE = entry(evidence=SLOT)
ROLES = array(ROLE)
KEY_REFS = array(entry(ref=REF))
AUDIENCE = ref_to("s3.audience", whole=True, version="0.1.0-proposal.3")
SCOPE = ref_to("s7.scope", whole=True)
FRONTIER = ref_to("s7.frontier", whole=True)
CASE = ref_to("s7.assigned_case", whole=True)
OPPORTUNITY = ref_to("s7.opportunity", whole=True)
ASSESSMENT = ref_to("s7.assessment", whole=True)
CHECK = ref_to("s7.check", whole=True)
REALIZATION = ref_to("s7.realization", whole=True)
EVALUATION = ref_to("s7.evaluation", whole=True)
EXPECTATION = ref_to("s7.expectation", whole=True)
ROSTER = ref_to("s7.study_roster", whole=True)
ACCOUNT = ref_to("s7.account", whole=True)
COUNT = object_shape({"number_kind": enum("int"), "text": REPORT_DEFS["pin"]["properties"]["length"]})
RESPONSE_VALUE = choice(NUMBER, object_shape({"harm": COUNT, "repair": COUNT}),
                        enum("fires", "clear", "inconclusive", "not_checkable"))

DEFS = {name: REPORT_DEFS[name] for name in
        ("contract", "pin", "number", "selector", "ref", "artifact", "boundary")}
DEFS["contract"] = object_shape({
    key: {"type": "string", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,127}\Z"}
    for key in ("name", "version")
})
DEFS.update({
    "gap": object_shape({"scope": SCOPE, "basis": REFS, "reason": enum(
        "unavailable", "unassociated", "uninspected", "not_performed", "inapplicable",
        "unsupported", "restricted", "unresolved", "budget_exceeded")}),
    "slot": choice(
        variant("state", "bound", {"ref": choice(REF, use("artifact"))}),
        variant("state", "gap", {"gap": GAP}),
        variant("state", "disputed", {"scope": SCOPE, "alternatives": array(REF, 2)}),
    ),
    "conclusion": choice(
        *(variant("state", state, {"code": KEY, "basis": BASIS})
          for state in ("passed", "failed", "out_of_scope")),
        variant("state", "unresolved", {"evidence": {"allOf": [
            SLOT, {"properties": {"state": enum("gap", "disputed")}},
        ]}}),
    ),
    # The first route takes comparison operands through typed input roles.
    "definition_use": object_shape({"contract": CONTRACT, "parameters": object_shape({})}),
    "coverage": choice(
        variant("state", "countable", {"unit": REF, "basis": BASIS}),
        variant("state", "excluded", {"reason": KEY, "basis": BASIS}),
        variant("state", "unresolved", {"evidence": {"allOf": [
            SLOT, {"properties": {"state": enum("gap", "disputed")}},
        ]}}),
    ),
    "response": choice(
        variant("kind", "exact", {"value": RESPONSE_VALUE}),
        variant("kind", "allowed_set", {"values": array(RESPONSE_VALUE, 1)}),
        variant("kind", "range", {"lower": NUMBER, "upper": NUMBER, "interval_contract": CONTRACT}),
        variant("kind", "hold", {"response": enum("inconclusive", "not_checkable"),
                                  "reason": KEY, "criterion": CONTRACT}),
    ),
})

PAIR = entry(input=REF, output=choice(
    variant("state", "available", {"ref": REF}),
    variant("state", "withheld", {"receipts": BASIS}),
    variant("state", "gap", {"gap": GAP}),
))
REVISION = object_shape({
    "predecessor": ASSESSMENT, "basis": BASIS,
    "change": enum("evidence_added", "association", "oracle_correction"),
})
PAYLOADS = {
    "account": object_shape({"account_id": KEY, "origin": REF,
                             "entries": array(entry(ref=REF), 1), "navigation": REFS}),
    "definition_binding": object_shape({"definition_contract": CONTRACT, "definition": REF}),
    "scope": object_shape({"scope_contract": CONTRACT, "subjects": REFS, "description": TEXT}),
    "frontier": object_shape({"scope": SCOPE, "sources": array(choice(
        entry(boundary=use("boundary")), entry(gap=GAP),
    ))}, {"empty_basis": REF}),
    "question": object_shape({"target": CONTRACT, "criterion": DEFINITION, "route": CONTRACT,
                              "guarantee_scope": SCOPE, "case_scope": SCOPE},
                             {"parent": ref_to("s7.question", whole=True)}),
    "assigned_case": object_shape({
        "base": REF, "condition": DEFINITION, "planned_visibility": REF, "randomization": ROLES,
        "assignment": choice(variant("kind", "dose", {"value": NUMBER}),
                             variant("kind", "boundary", {"code": KEY})),
        "reference": choice(variant("kind", "reference", {"ref": REF}),
                            variant("kind", "reference_free", {"basis": REF})),
    }),
    "study_roster": object_shape({"study": REF, "scope": SCOPE, "selection_policy": CONTRACT,
                                  "freeze_exposure": REF, "opportunities": array(entry(ref=OPPORTUNITY), 1)}),
    "opportunity": object_shape({"question": ref_to("s7.question", whole=True), "assigned_case": CASE,
                                 "role": KEY, "cluster": REF, "candidate": REF, "configuration": REF,
                                 "intended_route": CONTRACT, "expectation_policy": CONTRACT,
                                 "counterparts": array(entry(case=CASE, cluster=REF))}),
    "capture": object_shape({"origin": SLOT, "frontier": FRONTIER, "scope": SCOPE,
                             "availability": SLOT, "artifacts": array(use("artifact")), "sources": REFS}),
    "realization": object_shape({"assigned_case": CASE, "scope": SCOPE, "frontier": FRONTIER,
                                 "disposition": CONCLUSION, "evidence": ROLES, "pairs": array(PAIR)}),
    "evaluation": object_shape({"opportunity": OPPORTUNITY, "candidate": REF, "configuration": REF,
                                "observed_route": CONTRACT, "occurrence": REF,
                                "frontier": FRONTIER, "evidence": ROLES}, {"realization": REALIZATION}),
    "expectation": object_shape({"question": ref_to("s7.question", whole=True), "basis_scope": SCOPE,
                                 "method": DEFINITION, "independence": REF, "response": use("response"),
                                 "frontier": FRONTIER, "basis": array(ROLE, 1)}, {"exposure": REF}),
    "assessment": object_shape({"opportunity": OPPORTUNITY, "frontier": FRONTIER, "audience": AUDIENCE,
                                "adjudication": CONTRACT, "realization": SLOT, "applicability": SLOT,
                                "expected": SLOT, "observed": SLOT, "comparison": CONCLUSION,
                                "coverage": use("coverage"), "profiles": array(entry(ref=CHECK)),
                                "supporting": REFS}, {"evaluation": EVALUATION, "revision": REVISION}),
    "check": object_shape({"profile": CONTRACT, "scope": SCOPE, "frontier": FRONTIER,
                           "audience": AUDIENCE, "method": DEFINITION, "criterion": DEFINITION,
                           "inputs": ROLES, "outcome": CONCLUSION}),
    "gate": object_shape({"criterion": DEFINITION, "roster": ROSTER, "counting_policy": CONTRACT,
                          "frontier": FRONTIER, "audience": AUDIENCE, "rows": ROLES,
                          "disposition": CONCLUSION}),
}
ENVELOPE = object_shape({
    "format": {"const": {"name": FORMAT, "version": VERSION}}, "account_id": KEY, "snapshot_id": KEY,
    "audience": AUDIENCE, "root": ACCOUNT,
    "records": array(object_shape({"id": KEY, "kind": TEXT, "contract": CONTRACT, "payload": {"type": "object"}}), 1),
    "dependencies": array(entry(package_id=TEXT, format=CONTRACT, pin=use("pin"))),
})
