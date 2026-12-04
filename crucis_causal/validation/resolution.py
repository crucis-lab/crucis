"""Resolve exact supplied S7 and predecessor bytes under read authority."""
from dataclasses import dataclass

from crucis_causal.execution.api import ReadCapability
from crucis_causal.execution.model import canonical
from crucis_causal.measurement.resolution import ResolvedRecord, ResolutionError as PriorError
from crucis_causal.reporting import resolution as reporting
from crucis_causal.reporting import codec as report_codec

from . import codec


class ResolutionError(ValueError):
    def __init__(self, code):
        self.code = "s7." + code.split(".")[-1]
        super().__init__(self.code)


@dataclass(frozen=True, slots=True)
class ResolvedScope:
    snapshot: codec.Snapshot
    supplied: object
    access: ReadCapability
    artifacts: object
    limits: codec.Limits

    def reader(self):
        return Reader(self)


def resolve(snapshot, supplied_dependencies, read_context, limits=codec.Limits(), *, artifacts=None):
    if not isinstance(snapshot, codec.Snapshot):
        raise ResolutionError("verified_snapshot_required")
    if not isinstance(read_context, ReadCapability) or not read_context.permits(snapshot.snapshot_id):
        raise ResolutionError("read_denied")
    if codec.inspect(snapshot.source_bytes, limits) != snapshot:
        raise ResolutionError("snapshot_identity_mismatch")
    try:
        supplied = reporting._bytes_map(supplied_dependencies, limits.wire.external_snapshots,
                                        limits.wire.closure_bytes)
        content = reporting._bytes_map({} if artifacts is None else artifacts,
                                        limits.wire.records, limits.all_artifact_bytes)
    except reporting.ResolutionError as exc:
        raise ResolutionError(exc.code) from exc
    if any(type(key) is not str for key in supplied):
        raise ResolutionError("invalid_package_key")
    if any(type(key) is not tuple or len(key) != 2 or any(type(item) is not str for item in key)
           for key in content):
        raise ResolutionError("invalid_artifact_key")
    if snapshot.snapshot_id in supplied and supplied[snapshot.snapshot_id] != snapshot.source_bytes:
        raise ResolutionError("package_identity_conflict")
    return ResolvedScope(snapshot, supplied, read_context, content, limits)


def _normalize(package):
    if package.format["name"] == codec.FORMAT:
        for row in package.dependencies.values():
            pin = row["pin"]
            if "value" in pin:
                row["pin"] = {"digest": pin["value"], "length": pin["length"]}


def identity(record):
    return record.package_id, record.package_digest, record.record_id


def whole(reader, ref, name, anchor=None):
    result = reader.read(ref, anchor)
    if not isinstance(result, ResolvedRecord) or "selector" in ref or result.contract["name"] != name:
        raise ResolutionError("role_contract")
    return result


class Reader(reporting.Reader):
    _formats = reporting.Reader._formats | {codec.FORMAT}
    _wire_errors = reporting.Reader._wire_errors + (codec.WireError,)

    def __init__(self, account):
        super().__init__(account)
        _normalize(self._loaded[account.snapshot.snapshot_id])

    def _inspect_snapshot(self, raw, limits):
        return codec.inspect(raw, self.account.limits)

    def _decode_snapshot(self, raw, name):
        if name == codec.FORMAT:
            return self._inspect_snapshot(raw, self.account.limits.wire)
        return super()._decode_snapshot(raw, name)

    def _dependency(self, owner, key):
        target = super()._dependency(owner, key)
        _normalize(target)
        return target

    def read(self, reference, anchor=None):
        anchor = anchor or self.account.snapshot.snapshot_id
        owner = self._loaded.get(anchor)
        if owner is None:
            raise ResolutionError("reference_anchor_required")
        try:
            if owner.format["name"] != codec.FORMAT:
                return super().read(reference, anchor)
            codec.check_reference(reference)
            if reference["ref_kind"] == "artifact":
                package, record = self._record(reference["artifact_record"], owner)
                return self._s6_artifact(package, record, reference["content_pin"])
            package, record = self._record(reference, owner)
            selected = self._select(package, record, reference["selector"]) if "selector" in reference else record
            return ResolvedRecord(package.identity, package.digest, record["id"],
                                  canonical(record["contract"]), canonical(selected))
        except (reporting.ResolutionError, codec.WireError) as exc:
            raise ResolutionError(exc.code) from exc
        except PriorError as exc:
            raise ResolutionError(exc.issue.code) from exc

    def _select(self, package, record, selector):
        kind = record.get("kind", record.get("record_type"))
        member = selector["expected_member"]
        if kind == "s6.presentation_map" and member == codec.contract("s7.member.s6.map_realization"):
            return self._map_occurrence(package, record, selector["key"])
        role = {
            "s7.study_roster": ("opportunities", "s7.member.opportunity"),
            "s7.gate": ("rows", "s7.member.gate_row"),
            "s7.assessment": ("profiles", "s7.member.profile_result"),
        }.get(kind)
        if role and member == codec.contract(role[1]):
            return reporting._member(record["payload"][role[0]], selector["key"])
        return reporting._part(record, selector)

    def _map_occurrence(self, package, record, key):
        body = record["payload"]
        row = reporting._member(body["realizations"], key)
        artifact = whole(self, body["artifact"], "s6.artifact", package.identity)
        plan = whole(self, body["plan"], "s6.render_plan", package.identity)
        occurrence = reporting._member(plan.value["payload"]["occurrences"], key)
        view = whole(self, plan.value["payload"]["view"], "s6.view", plan.package_id)
        actual_plan = whole(self, artifact.value["payload"]["plan"], "s6.render_plan", artifact.package_id)
        if identity(actual_plan) != identity(plan):
            raise ResolutionError("map_plan_mismatch")
        data = self.read({"ref_kind": "artifact", "artifact_record": body["artifact"],
                          "content_pin": artifact.value["payload"]["pin"]}, package.identity)
        locator = row["locator"]
        if locator["locator_kind"] == "utf8_span":
            start, end = int(locator["start"]), int(locator["end_exclusive"])
            try:
                if not 0 <= start < end <= len(data.source_bytes):
                    raise ValueError("span outside artifact")
                data.source_bytes[:start].decode("utf-8")
                data.source_bytes[start:end].decode("utf-8")
            except (UnicodeError, ValueError) as exc:
                raise ResolutionError("map_locator_unestablished") from exc
        else:
            from crucis_causal.execution.codec import loads
            from crucis_causal.execution.model import ExecutionError
            try:
                found = loads(data.source_bytes, self.account.limits.wire.execution_limits())
                for part in locator["keys"]:
                    if not isinstance(found, dict):
                        raise ValueError("non-object locator")
                    found = found[part]
            except (KeyError, ValueError, ExecutionError) as exc:
                raise ResolutionError("map_locator_unestablished") from exc
        return {"realization": row, "occurrence": occurrence, "view_id": view.record_id,
                "plan_id": plan.record_id, "artifact_id": artifact.record_id,
                "artifact_pin": report_codec.pin(data.source_bytes)}

    def verified_closure(self):
        try:
            return super().verified_closure()
        except reporting.ResolutionError as exc:
            raise ResolutionError(exc.code) from exc
