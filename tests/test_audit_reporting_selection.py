"""S6 reference and claim selection using actual predecessor readers."""
from fractions import Fraction
import json
import unittest

from crucis_causal.execution.api import supplied_read
from crucis_causal.finding import dumps as dump_finding
from crucis_causal.reporting import codec
from crucis_causal.reporting.resolution import ResolutionError, identity, resolve
from crucis_causal.reporting.selection import check_lineage, select

from s6_wire_examples import Case
from test_audit_finding_integration import qualified_plan
from test_audit_finding_wire import rational


def bind(case, key, raw, target_id):
    package = json.loads(raw)
    identifier = package.get("snapshot_id", package.get("package_id"))
    record = next(record for record in package["records"] if record["id"] == target_id)
    same = next((row for row in case.dependencies.values() if row["package_id"] == identifier), None)
    if same is not None:
        assert same["pin"] == codec.pin(raw)
        key = same["key"]
    case.dependencies[key] = {
        "key": key, "package_id": identifier, "format": package["format"], "pin": codec.pin(raw),
    }
    return codec.external(key, target_id, record["contract"]["name"], record["contract"]["version"])


def actual_private(*, held=False, wrong_unit=False, value=Fraction(3, 25), contradicted=None,
                   prepared=None, name="reporting"):
    prior, source, _, _ = prepared or qualified_plan(rational(value.numerator, value.denominator), name=name)
    source = dict(source)
    raw_s5 = dump_finding(prior)
    run = next(entry for entry in prior["dependencies"] if entry["key"] == "run")
    raw_s3 = source[run["package_id"]]
    raw_s4 = source["measurement." + name]
    s4 = json.loads(raw_s4)
    basis = next(record["payload"] for record in prior["records"] if record["id"] == "basis")
    result_id = basis["entries"][1]["evidence"]["reference"]["target_id"]
    result = next(record["payload"] for record in s4["records"] if record["id"] == result_id)
    scope_id = result["scope"]["target_id"]
    measurement_scope = next(row["payload"] for row in s4["records"] if row["id"] == scope_id)

    case = Case("selected." + name)
    case.audience = bind(case, "custody", raw_s3, prior["audience"]["target_id"])
    # An explicitly attributed identity from the actual S1 package.
    observer = next(record["payload"]["subject"] for record in prior["records"] if record["id"] == "question")
    native = next(dep for dep in prior["dependencies"] if dep["key"] == observer["dependency_key"])
    case.origin = bind(case, "origin", source[native["package_id"]], observer["target_id"])
    case.position = case.audience
    case.records["frontier"]["payload"]["entries"][0]["position"] = case.position
    disclosure = case.records["disclosure"]["payload"]
    disclosure.update(audience=case.audience, basis=[case.origin])
    scope_ref = bind(case, "measurement", raw_s4, scope_id)
    result_ref = bind(case, "measurement", raw_s4, result_id)
    result_ref["selector"] = {
        "selector_kind": "member", "key": "paired-contrast",
        "expected_member": codec.contract("s4.result.paired_contrast"),
    }
    upstream = bind(case, "finding", raw_s5, "assessment")
    source[prior["snapshot_id"]] = raw_s5
    case.records["scope"]["payload"]["subjects"] = [scope_ref]
    point = {
        "kind": "point", "number": codec.exact_number(value if contradicted is None else contradicted),
        "quantity": measurement_scope["quantity"],
        "unit": codec.contract("fixture.wrong") if wrong_unit else measurement_scope["units"],
    }
    claim = case.claim("claim.contrast", "measurement", point,
                       {"result": result_ref, "qualification": [upstream]})
    view, selection = case.view({"contrast": claim})
    if held:
        case.records["selection"]["payload"]["result"] = {"state": "held", "gap": case.gap("missing_inputs")}
        del case.records["view"]
        del case.records["claim.contrast"]
    snapshot = case.snapshot(selection=selection)
    return snapshot, source, selection, view, claim


def account(snapshot, supplied, *, denied=()):
    cap = supplied_read({snapshot.snapshot_id, *set(supplied).difference(denied)})
    return resolve(snapshot, supplied, cap)


class ReportSelection(unittest.TestCase):
    def test_select_with_actual_predecessor_pins(self):
        snapshot, supplied, selection, view, claim = actual_private()
        context = account(snapshot, supplied)
        ready = select(context, selection)
        self.assertEqual(ready.state, "selected", ready.issue)
        self.assertEqual(len(ready.claims), 1)
        observations = []

        def qualify(reader, scope_view, target, source, support, frontier):
            observations.append((identity(scope_view), identity(target), source.contract["name"],
                                 support[0].contract["name"], frontier.record_id))
            return (source.package_id == "measurement.reporting"
                    and support[0].package_id == "intent.reporting"
                    and frontier.record_id == "frontier")

        verified = check_lineage(context.reader(), view, claim, qualify)
        self.assertEqual(verified.value["payload"]["value"]["number"], codec.exact_number(Fraction(3, 25)))
        self.assertEqual(observations[0][2:4], ("s4.result", "s5.assessment"))

    def test_hold_has_no_view_and_missing_proof_does_not_resolve(self):
        snapshot, supplied, selection, _, _ = actual_private(held=True)
        held = select(account(snapshot, supplied), selection)
        self.assertEqual((held.state, held.view, held.issue), ("held", None, "missing_inputs"))
        snapshot, supplied, _, view, claim = actual_private()
        denied = account(snapshot, supplied, denied={"measurement.reporting"})
        with self.assertRaisesRegex(ResolutionError, "read_denied"):
            check_lineage(denied.reader(), view, claim, lambda *_: True)
        removed = {key: raw for key, raw in supplied.items() if key != "measurement.reporting"}
        allowed = supplied_read({snapshot.snapshot_id, *supplied})
        absent = resolve(snapshot, removed, allowed)
        with self.assertRaisesRegex(ResolutionError, "dependency_unavailable"):
            check_lineage(absent.reader(), view, claim, lambda *_: True)

    def test_equal_number_does_not_cure_wrong_units_or_missing_qualification(self):
        snapshot, supplied, _, view, claim = actual_private(wrong_unit=True)
        with self.assertRaisesRegex(ResolutionError, "quantity_or_unit_mismatch"):
            check_lineage(account(snapshot, supplied).reader(), view, claim, lambda *_: True)
        snapshot, supplied, _, view, claim = actual_private()
        with self.assertRaisesRegex(ResolutionError, "lineage_qualification_unavailable"):
            check_lineage(account(snapshot, supplied).reader(), view, claim, None)

    def test_changed_value_or_bytes_do_not_satisfy_old_basis(self):
        snapshot, supplied, _, view, claim = actual_private(contradicted=Fraction(9, 100))
        with self.assertRaisesRegex(ResolutionError, "measurement_value_mismatch"):
            check_lineage(account(snapshot, supplied).reader(), view, claim, lambda *_: True)
        snapshot, supplied, _, view, claim = actual_private()
        raw = supplied["measurement.reporting"]
        supplied["measurement.reporting"] = raw[:-1] + b"x"
        with self.assertRaisesRegex(ResolutionError, "integrity_mismatch"):
            check_lineage(account(snapshot, supplied).reader(), view, claim, lambda *_: True)
