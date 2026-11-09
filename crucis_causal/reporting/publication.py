"""S6 readiness, exact S3 carrier binding and local publication reconciliation."""
from dataclasses import dataclass
import json

from crucis_causal.connections.codec import dumps as dump_source
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.model import Builder as SourceBuilder
from crucis_causal.connections.validation import content_bytes
from crucis_causal.execution import api
from crucis_causal.execution.codec import Resolver, dumps as dump_execution, parse_snapshot
from crucis_causal.execution.model import (
    Builder, ExecutionError, canonical, contract, index, not_applicable, qualified, reference, walk,
)
from crucis_causal.execution.journal import resolve_binding
from crucis_causal.execution.projection import AudiencePolicies, validate_audience
from crucis_causal.execution.schema import validate_value
from crucis_causal.measurement.publication import AuthorizedStorage

from . import codec
from .disclosure import project
from .resolution import ResolutionError, identity, whole
from .selection import read_view
from .verification import verify_supplied

CAPSULE = codec.contract("s6.report_capsule")
DATED_PROFILE = codec.contract("s6.release.dated")


@dataclass(frozen=True, slots=True)
class ReleaseDraft:
    account: object
    release: tuple
    manifest: bytes
    audience: tuple
    members: tuple
    closure: frozenset
    checks: tuple


@dataclass(frozen=True, slots=True)
class CarrierDraft:
    release: ReleaseDraft
    outer: api.PinnedView
    draft: api.PackageDraft
    context: api.PinnedReadContext
    capsule: bytes
    assets: tuple


@dataclass(frozen=True, slots=True)
class PublicationIntent:
    carrier: CarrierDraft
    operation_id: str
    destination: str


@dataclass(frozen=True, slots=True)
class PublicationObservation:
    state: str
    release: tuple
    receipt: object = None
    issue: str = ""
    effects: tuple = ()


def register_capsule(registry, limits=codec.Limits()):
    def decode(value):
        try:
            return codec.inspect(codec.dumps(value, limits), limits)
        except codec.WireError as exc:
            raise ExecutionError("s3.s6_capsule_wire", exc.path) from exc

    if not registry.supports(CAPSULE):
        registry.register(CAPSULE, decode)


def _content(reader, member, anchor):
    if member.get("ref_kind") == "artifact":
        item = reader.read(member, anchor)
        return item.source_bytes, identity(item)
    item = reader.read(member["ref"], anchor)
    if codec.pin(item.selected_bytes) != member["pin"]:
        raise ResolutionError("release_member_pin_mismatch")
    return item.selected_bytes, identity(item)


def _local_ref(record, kind, package_id):
    if record.package_id != package_id:
        raise ResolutionError("release_local_subject_required")
    return codec.local(record.record_id, kind)


def prepare_release(account, release_ref, verification_context, *, disclosure_policy=None, qualification=None):
    """Qualify and freeze a declared inventory using exact supplied bytes."""
    reader = account.reader()
    release = whole(reader, release_ref, "s6.release")
    p = release.value["payload"]
    if p["profile"] != DATED_PROFILE or release.package_id != account.snapshot.snapshot_id:
        raise ResolutionError("release_profile_unqualified")
    view, _, _, _, audience, claims = read_view(reader, p["view"], release.package_id)
    declared = whole(reader, p["audience"], "s3.audience", release.package_id)
    if identity(audience) != identity(declared):
        raise ResolutionError("release_audience_mismatch")
    if any(item.value["payload"]["claim_kind"] in {"attributed", "status"} for item in claims):
        outward = project(account, p["view"], disclosure_policy)
        if identity(outward.view) != identity(view):
            raise ResolutionError("release_projection_mismatch")
    members, by_role = [], {}
    for row in p["members"]:
        raw, material = _content(reader, row["subject"], release.package_id)
        members.append((row["key"], raw, material))
        by_role.setdefault(row["role"], []).append((row, material))
    if set(by_role) != {"artifact", "certificate", "map"} or len(by_role["certificate"]) != 1:
        raise ResolutionError("required_release_inventory_unestablished")
    certificate_row = by_role["certificate"][0][0]
    certificate = whole(reader, certificate_row["subject"]["ref"], "s6.certificate", release.package_id)
    cp = certificate.value["payload"]
    declared_view = whole(reader, cp["view"], "s6.view", certificate.package_id)
    if identity(declared_view) != identity(view):
        raise ResolutionError("release_certificate_view_mismatch")
    plan = whole(reader, cp["check_plan"], "s6.check_plan", certificate.package_id)
    required = [row for row in plan.value["payload"]["checks"] if row["required"]]
    fidelity = set()
    lineage = set()
    for entry in required:
        method = entry["method"]["name"]
        subject = entry["subject"]
        if method == "s6.check.fidelity" and subject["kind"] == "artifact":
            fidelity.add(identity(reader.read(subject["ref"]["artifact_record"], plan.package_id)))
        if method in {"s6.check.lineage", "s6.check.attributed_statement"} and subject["kind"] == "record":
            lineage.add((method, identity(reader.read(subject["ref"], plan.package_id))))
    manifest_artifacts = {material for _, material in by_role["artifact"]}
    manifest_maps = {material for _, material in by_role["map"]}
    if not manifest_artifacts or fidelity != manifest_artifacts or len(manifest_maps) != len(manifest_artifacts):
        raise ResolutionError("required_fidelity_unestablished")
    bindings = set()
    bound_maps = set()
    for binding in cp["bindings"]:
        artifact = reader.read(binding["artifact"]["artifact_record"], certificate.package_id)
        if "map" not in binding:
            raise ResolutionError("required_map_unavailable")
        mapping = whole(reader, binding["map"], "s6.presentation_map", certificate.package_id)
        bindings.add(identity(artifact))
        bound_maps.add(identity(mapping))
    if bindings != manifest_artifacts or bound_maps != manifest_maps:
        raise ResolutionError("release_inventory_binding_mismatch")
    for claim in claims:
        kind = claim.value["payload"]["claim_kind"]
        method = ("s6.check.attributed_statement" if kind in {"attributed", "status"} else "s6.check.lineage")
        if (method, identity(claim)) not in lineage:
            raise ResolutionError("required_claim_check_unestablished")
    certificate_ref = _local_ref(certificate, "s6.certificate", account.snapshot.snapshot_id)
    checks = []
    for item in required:
        result = verify_supplied(account, certificate_ref, item["key"], qualification=qualification,
                                 disclosure_policy=disclosure_policy, **verification_context)
        if result.state != "passed":
            raise ResolutionError("release_check_held", result.issue)
        checks.append(result)
    return ReleaseDraft(account, identity(release), release.selected_bytes, identity(audience),
                        tuple(members), reader.verified_closure(), tuple(checks))


def _add_view(views, item):
    old = views.get(item.package_id)
    if old is not None and old.source_bytes != item.source_bytes:
        raise ResolutionError("carrier_identity_conflict")
    views[item.package_id] = item


def _delivery_inputs(prepared):
    account = prepared.account
    raw_members = {f"member.{key}": raw for key, raw, _ in prepared.members}
    included = {material for _, _, material in prepared.members}
    native = {}
    reader = account.reader()
    reader.closure()
    for key in sorted(prepared.closure):
        is_root = key == account.snapshot.snapshot_id
        raw = account.snapshot.source_bytes if is_root else account.supplied[key]
        document = json.loads(raw)
        fmt = document["format"]["name"]
        if fmt in {"s1.connection_package", "s2.experiment_package", "s3.account_package"}:
            native[key] = raw
            continue
        if not is_root:
            raw_members[f"proof.{key}"] = raw
        if fmt == codec.FORMAT:
            for _, value, _ in walk(document):
                if not isinstance(value, dict) or value.get("ref_kind") != "artifact":
                    continue
                artifact = reader.read(value, key)
                if identity(artifact) not in included:
                    if artifact.package_id == account.snapshot.snapshot_id:
                        raise ResolutionError("unlisted_local_release_artifact")
                    raw_members[f"prior-artifact:{artifact.package_id}:{artifact.record_id}"] = artifact.source_bytes
    return native, raw_members


def prepare_carrier(prepared, policies, read_context, *, source_builder, outer_builder):
    """Wrap prepared supplied bytes using caller-owned S1 and S3 staging builders."""
    if not isinstance(prepared, ReleaseDraft) or not isinstance(policies, AudiencePolicies):
        raise ResolutionError("prepared_release_and_policy_required")
    if not isinstance(read_context, api.PinnedReadContext) or not read_context.registry.payloads.supports(CAPSULE):
        raise ResolutionError("report_capsule_decoder_unavailable")
    if not isinstance(source_builder, SourceBuilder) or not isinstance(outer_builder, Builder):
        raise ResolutionError("owned_carrier_builders_required")
    account = prepared.account
    views, captures = {}, []
    native, all_raw = _delivery_inputs(prepared)
    for raw in native.values():
        _add_view(views, parse_snapshot(raw, read_context.limits, access=read_context.access))
    snap = capture_bytes(source_builder, account.snapshot.source_bytes, format_contract=CAPSULE, basis="intrinsic")
    for key, raw in sorted(all_raw.items()):
        item = capture_bytes(source_builder, raw, basis="intrinsic")
        captures.append((key, item, codec.pin(raw)))
    source = parse_snapshot(dump_source(source_builder.package([snap, *(row[1] for row in captures)])),
                            read_context.limits)
    _add_view(views, source)
    capsule = outer_builder.add("typed_payload", {
        "payload_contract": CAPSULE,
        "content": {"artifact": qualified(snap, source.package_id), "selector": not_applicable()},
        "reference_context": {"package_id": outer_builder.package_id, "format": contract("account_package")},
    })
    assets = tuple((key, canonical(qualified(ref, source.package_id)), canonical(pin)) for key, ref, pin in captures)
    audience = reference(prepared.audience[2], "audience", prepared.audience[0])
    root = outer_builder.add("projection_view", {
        "view_role": "audience_projection", "audience": audience,
        "projection_contract": contract("s6.release_projection"),
        "members": index([capsule, *(json.loads(ref) for _, ref, _ in assets)]),
        "claims": index(), "limits": index(),
    })
    deps = tuple(views[key] for key in sorted(views))
    outer = parse_snapshot(dump_execution(outer_builder.package(root, deps), read_context.limits), read_context.limits)
    selected = (outer, *deps)
    context = api.PinnedReadContext(selected, api.supplied_read(v.package_id for v in selected),
                                    read_context.registry, read_context.limits)
    outcome = policies.freeze(outer, audience, (), context)
    if outcome.state != "completed":
        raise ResolutionError("carrier_disclosure_held")
    carrier = CarrierDraft(prepared, outer, outcome.value, context, canonical(capsule), assets)
    read_carrier(carrier)
    return carrier


def read_carrier(carrier):
    context = carrier.context
    if not all(context.access.permits(view.package_id) for view in context.views):
        raise ResolutionError("carrier_read_denied")
    resolver = Resolver(context.views, limits=context.limits)
    view = resolver.view(carrier.outer.package_id)
    if (view.package_id, view.source_bytes, view.digest) != (
            carrier.draft.package_id, carrier.draft.bytes, carrier.draft.digest):
        raise ResolutionError("carrier_pin_mismatch")
    validate_audience(view, carrier.draft.audience, resolver, context.registry.payloads)
    root, _ = resolver.record(view.package["roots"][0], view.package_id)
    capsule = json.loads(carrier.capsule)
    expected = {canonical(capsule), *(ref for _, ref, _ in carrier.assets)}
    if {canonical(ref) for ref in root["payload"]["members"]["members"]} != expected:
        raise ResolutionError("carrier_inventory_mismatch")
    typed, _ = resolver.record(capsule, view.package_id)
    if typed["payload"]["payload_contract"] != CAPSULE:
        raise ResolutionError("carrier_capsule_contract")
    resolver.payload(capsule, view.package_id, context.registry.payloads)
    record, _ = resolver.record(typed["payload"]["content"]["artifact"], view.package_id)
    raw = content_bytes(record["payload"]["content"])
    account = carrier.release.account
    snapshot = codec.inspect(raw, account.limits)
    if snapshot != account.snapshot:
        raise ResolutionError("carrier_snapshot_mismatch")
    native, members = _delivery_inputs(carrier.release)
    if any(resolver.view(key).source_bytes != value for key, value in native.items()):
        raise ResolutionError("carrier_predecessor_mismatch")
    keys = [key for key, _, _ in carrier.assets]
    if len(keys) != len(set(keys)) or set(keys) != members.keys():
        raise ResolutionError("carrier_inventory_mismatch")
    for key, ref, pin in carrier.assets:
        artifact, _ = resolver.record(json.loads(ref), view.package_id)
        raw = content_bytes(artifact["payload"]["content"])
        if raw != members.get(key) or codec.pin(raw) != json.loads(pin):
            raise ResolutionError("carrier_member_pin_mismatch")
    return snapshot


def publication_intent(carrier, destination, operation_id):
    if not isinstance(carrier, CarrierDraft) or not destination or not operation_id:
        raise ResolutionError("publication_intent_binding_required")
    validate_value(destination, "ID")
    validate_value(operation_id, "ID")
    read_carrier(carrier)
    return PublicationIntent(carrier, operation_id, destination)


def _match_destination(intent, storage):
    if not isinstance(storage, AuthorizedStorage) or getattr(storage.store, "namespace", None) != intent.destination:
        raise ResolutionError("publication_owner_mismatch")


def observe_publication(intent, result):
    """Interpret an S3 call result only within its exact frozen carrier binding."""
    draft = intent.carrier.draft
    if result.state == "completed" and isinstance(result.value, api.PublicationReceipt):
        value = result.value
        if (value.package_id, value.digest, value.commit_state) == (draft.package_id, draft.digest, "committed"):
            return PublicationObservation("committed", intent.carrier.release.release, value, effects=result.effects)
        return PublicationObservation("disputed", intent.carrier.release.release, issue="s6.publication_pin_mismatch")
    issue = result.issues[0].code if result.issues else "s6.publication_unconfirmed"
    disputed = issue == "s3.publication_correlation_conflict"
    denied = bool(result.effects) and all(effect.boundary == "not_crossed" for effect in result.effects)
    return PublicationObservation("disputed" if disputed else "denied" if denied else "unknown",
                                  intent.carrier.release.release, issue=issue, effects=result.effects)


def publish(intent, storage):
    _match_destination(intent, storage)
    read_carrier(intent.carrier)
    draft = intent.carrier.draft
    result = storage.store.publish(intent.operation_id, draft.bytes, draft.package_id, draft.digest,
                                   draft.audience, storage.grants, storage.issue_token, storage.context)
    return observe_publication(intent, result)


def lookup_publication(intent, storage):
    _match_destination(intent, storage)
    draft = intent.carrier.draft
    result = storage.store.lookup_commit(intent.operation_id, draft.package_id, draft.digest,
                                         storage.grants, storage.issue_token, storage.context)
    return observe_lookup(intent, result)


def observe_lookup(intent, result):
    draft = intent.carrier.draft
    if result.state != "completed" or not isinstance(result.value, api.CommitLookup):
        issue = result.issues[0].code if result.issues else "s6.publication_lookup_unconfirmed"
        state = "disputed" if issue == "s3.publication_correlation_conflict" else "unknown"
        return PublicationObservation(state, intent.carrier.release.release, issue=issue)
    value = result.value
    if (value.package_id, value.digest) != (draft.package_id, draft.digest):
        return PublicationObservation("disputed", intent.carrier.release.release, issue="s6.lookup_pin_mismatch")
    if value.state == "committed":
        read_carrier(intent.carrier)
    return PublicationObservation(value.state, intent.carrier.release.release, value)


def reconcile_issued_receipt(intent, result, read_context):
    """Adapt actual S3 coordinator output without treating absence as noncommit."""
    if result.state != "completed":
        return observe_publication(intent, result)
    views = {item.package_id: item for item in read_context.views}
    for item in result.records.dependencies:
        _add_view(views, item)
    resolver = Resolver(views.values(), limits=read_context.limits)
    draft = intent.carrier.draft
    for view in result.records.dependencies:
        for record in view.records:
            if record["record_type"] != "s3.publication_receipt":
                continue
            payload = record["payload"]
            if payload["subject_package"] != draft.package_id or payload["digest"].get("value") != draft.digest:
                continue
            command, anchor = resolver.record(payload["operation"], view.package_id)
            command_binding = resolve_binding(command["payload"]["binding"], anchor, resolver)
            parameters = {row["key"]: row["value"].get("value") for row in command_binding.record["payload"]["parameters"]}
            if parameters.get("publication_id") != intent.operation_id:
                continue
            if payload["commit_status"] != "committed":
                continue
            read_carrier(intent.carrier)
            receipt = api.PublicationReceipt(reference(record["id"], "publication_receipt", view.package_id),
                                             draft.package_id, draft.digest, "committed")
            return PublicationObservation("committed", intent.carrier.release.release, receipt)
    return PublicationObservation("unknown", intent.carrier.release.release, issue="s6.matching_commit_unavailable")
