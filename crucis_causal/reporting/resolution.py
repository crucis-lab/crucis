"""Capability-checked resolution of exact supplied S6 and upstream bytes."""
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType, SimpleNamespace

from crucis_causal.connections.validation import content_bytes
from crucis_causal.execution.api import ReadCapability
from crucis_causal.execution.codec import Resolver, parse_snapshot
from crucis_causal.execution.model import ExecutionError, canonical
from crucis_causal.finding import codec as finding
from crucis_causal.measurement import codec as measurement
from crucis_causal.measurement.resolution import (
    Reader as SuppliedReader, ResolutionError as PriorError, ResolvedArtifact, ResolvedRecord,
)

from . import codec


class ResolutionError(ValueError):
    def __init__(self, reason, scope=""):
        self.code = "s6." + reason.removeprefix("s4.").removeprefix("s6.")
        self.scope = scope
        super().__init__(self.code)


@dataclass(frozen=True, slots=True)
class ResolvedAccount:
    snapshot: codec.Snapshot
    supplied: Mapping
    access: ReadCapability
    artifacts: Mapping
    limits: codec.Limits

    def reader(self):
        return Reader(self)


def _bytes_map(values, count, maximum):
    if not isinstance(values, Mapping) or len(values) > count:
        raise ResolutionError("supplied_mapping_limit")
    copy = dict(values)
    if any(type(raw) is not bytes for raw in copy.values()):
        raise ResolutionError("supplied_bytes_required")
    if sum(map(len, copy.values())) > maximum:
        raise ResolutionError("supplied_byte_limit")
    return MappingProxyType(copy)


def resolve(snapshot, supplied_views, read_capability, limits=codec.Limits(), *, artifacts=None):
    if not isinstance(snapshot, codec.Snapshot):
        raise ResolutionError("verified_snapshot_required")
    if not isinstance(read_capability, ReadCapability) or not read_capability.permits(snapshot.snapshot_id):
        raise ResolutionError("read_denied")
    if codec.inspect(snapshot.source_bytes, limits) != snapshot:
        raise ResolutionError("snapshot_identity_mismatch")
    supplied = _bytes_map(supplied_views, limits.wire.external_snapshots, limits.wire.closure_bytes)
    if any(not isinstance(key, str) for key in supplied):
        raise ResolutionError("invalid_supplied_package_key")
    if snapshot.snapshot_id in supplied and supplied[snapshot.snapshot_id] != snapshot.source_bytes:
        raise ResolutionError("package_identity_conflict")
    blobs = _bytes_map({} if artifacts is None else artifacts, limits.wire.records, limits.all_artifact_bytes)
    if any(not isinstance(key, tuple) or len(key) != 2
           or not all(isinstance(part, str) for part in key) for key in blobs):
        raise ResolutionError("invalid_supplied_artifact_key")
    return ResolvedAccount(snapshot, supplied, read_capability, blobs, limits)


def _normalize_descriptor(package):
    if package.format["name"] != codec.FORMAT:
        return
    for descriptor in package.dependencies.values():
        pin = descriptor["pin"]
        if "digest" not in pin:
            descriptor["pin"] = {"digest": pin["value"], "length": pin["length"]}


def _part(record, selector):
    name = record.get("kind")
    key = selector["key"]
    expected = selector["expected_member"]
    payload = record["payload"]
    if name == "s6.request" and expected == codec.contract("s6.request.roster") and key == "roster":
        return payload["roster"]
    if name == "s6.view" and expected == codec.contract("s6.view.role"):
        return _member(payload["roles"], key)
    if name == "s6.check_plan" and expected == codec.contract("s6.check_plan.entry"):
        return _member(payload["checks"], key)
    if name == "s4.result" and expected == codec.contract("s4.result.paired_contrast", measurement.VERSION):
        if key != "paired-contrast" or payload["outcome"]["tag"] != "defined":
            raise ResolutionError("selector_target")
        value = payload["outcome"]["value"]
        if value.get("value_kind") == "keyed":
            return _member(value["entries"], key)
        if value.get("number_kind") in {"int", "rational"}:
            return value
    if name == "s5.decision" and expected == codec.contract("s5.decision.clause", finding.VERSION):
        return _member(payload["trace"], key)
    raise ResolutionError("selector_target")


def _member(entries, key):
    matches = [row for row in entries if row["key"] == key]
    if len(matches) != 1:
        raise ResolutionError("selector_target")
    return matches[0]


class Reader(SuppliedReader):
    """Reuse the upstream byte/read budgets; adapt the S6 descriptor and role dialect."""

    _formats = frozenset({codec.FORMAT, finding.FORMAT, measurement.FORMAT})
    _wire_errors = (codec.WireError, finding.WireError, measurement.WireError)

    def __init__(self, account):
        self.account = account
        self._artifacts_read = 0
        super().__init__(SimpleNamespace(
            snapshot=account.snapshot, limits=account.limits.wire,
            _supplied=account.supplied, _access=account.access,
        ))
        _normalize_descriptor(self._loaded[account.snapshot.snapshot_id])

    def _inspect_snapshot(self, raw, limits):
        return codec.inspect(raw, self.account.limits)

    def _decode_snapshot(self, raw, name):
        if name == codec.FORMAT:
            return codec.inspect(raw, self.account.limits)
        if name == finding.FORMAT:
            return finding.inspect(raw, finding.Limits(wire=self.account.limits.wire))
        return measurement.inspect(raw, self.account.limits.wire)

    def _dependency(self, owner, key):
        target = super()._dependency(owner, key)
        _normalize_descriptor(target)
        return target

    def read(self, reference, anchor=None):
        anchor = anchor or self.account.snapshot.snapshot_id
        owner = self._loaded.get(anchor)
        if owner is None:
            raise ResolutionError("reference_anchor_required")
        try:
            if owner.format["name"] != codec.FORMAT:
                if owner.format["name"] == finding.FORMAT:
                    finding.check_reference(reference, finding.Limits(wire=self.account.limits.wire))
                return super().read(reference, anchor)
            codec.check_reference(reference)
            if reference["ref_kind"] == "artifact":
                package, record = self._record(reference["artifact_record"], owner)
                return self._s6_artifact(package, record, reference["content_pin"])
            package, record = self._record(reference, owner)
            selected = _part(record, reference["selector"]) if "selector" in reference else record
            return ResolvedRecord(package.identity, package.digest, record["id"],
                                  canonical(record["contract"]), canonical(selected))
        except PriorError as exc:
            raise ResolutionError(exc.issue.code, exc.issue.scope) from exc
        except self._wire_errors as exc:
            raise ResolutionError("invalid_reference") from exc

    def _s6_artifact(self, package, record, expected):
        name = record.get("kind", record.get("record_type"))
        if name == "s6.artifact":
            if record["payload"]["pin"] != expected:
                raise ResolutionError("artifact_integrity_mismatch")
            raw = self.account.artifacts.get((package.identity, record["id"]))
        elif name == "s1.artifact_snapshot":
            try:
                raw = content_bytes(record["payload"]["content"])
            except (OSError, ValueError) as exc:
                raise ResolutionError("artifact_unavailable") from exc
        else:
            raise ResolutionError("artifact_target_contract")
        if raw is None:
            raise ResolutionError("artifact_unavailable")
        self._artifacts_read += len(raw)
        if len(raw) > self.account.limits.artifact_bytes or self._artifacts_read > self.account.limits.all_artifact_bytes:
            raise ResolutionError("artifact_byte_limit")
        if codec.pin(raw) != expected:
            raise ResolutionError("artifact_integrity_mismatch")
        return ResolvedArtifact(package.identity, package.digest, record["id"], raw, expected["value"])

    def verified_closure(self):
        try:
            identities = super().verified_closure()
            native = [identity for identity in identities if self._loaded[identity].format["name"] not in self._formats]
            if native:
                limits = self.account.limits.wire.execution_limits()
                views = [
                    parse_snapshot(self.account.supplied[identity], limits, access=self.account.access)
                    for identity in native
                ]
                resolver = Resolver(views, limits=limits)
                for identity in native:
                    self._visit()
                    resolver.closure(identity)
            return identities
        except PriorError as exc:
            raise ResolutionError(exc.issue.code, exc.issue.scope) from exc
        except ExecutionError as exc:
            raise ResolutionError(exc.code.removeprefix("s3."), exc.path) from exc


def identity(record):
    return record.package_id, record.package_digest, record.record_id


def whole(reader, ref, kind, anchor=None):
    if ref.get("selector") is not None or ref.get("ref_kind") == "artifact":
        raise ResolutionError("whole_record_required")
    record = reader.read(ref, anchor)
    if record.contract["name"] != kind:
        raise ResolutionError("role_contract")
    return record
