
"""Publish a separately authorized S5 view using the established S3 carrier."""

import json

from crucis_causal.connections.codec import dumps as dump_source
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.model import Builder as SourceBuilder
from crucis_causal.connections.validation import content_bytes
from crucis_causal.execution import api
from crucis_causal.execution.codec import Resolver, dumps as dump_execution, parse_snapshot
from crucis_causal.execution.model import Builder, ExecutionError, contract, index, not_applicable, qualified, reference
from crucis_causal.execution.projection import AudiencePolicies, validate_audience
from crucis_causal.measurement import codec as measurement
from crucis_causal.measurement import publication as measured

from .codec import FORMAT, VERSION, Limits, WireError, dumps, inspect
from .resolution import ResolutionError, ResolvedView, identity, resolve, whole

CAPSULE = {"name": "s5.finding_capsule", "version": VERSION}
AuthorizedStorage = measured.AuthorizedStorage


def register_capsule(payload_registry, limits=Limits()):
    def decode(value):
        try:
            return inspect(dumps(value, limits), limits)
        except WireError as exc:
            raise ExecutionError("s3.s5_capsule_wire", exc.path) from exc
    payload_registry.register(CAPSULE, decode)


def _capsule_bytes(carrier, resolver, registry, capsule):
    if not registry.supports(capsule):
        raise ResolutionError("capsule_decoder_unavailable")
    outer = resolver.view(carrier.outer.package_id)
    root, _ = resolver.record(outer.package["roots"][0], outer.package_id)
    if (root["record_type"] != "s3.projection_view"
            or not any(ref["target"] == carrier.typed_payload_id
                       and ref["target_type"] == "s3.typed_payload" and ref["binding"] == "internal"
                       for ref in root["payload"]["members"]["members"])):
        raise ResolutionError("carrier_root_mismatch")
    subject = reference(carrier.typed_payload_id, "typed_payload", outer.package_id)
    native, _ = resolver.record(subject, outer.package_id)
    if native["payload"]["payload_contract"] != capsule:
        raise ResolutionError("carrier_payload_contract")
    resolver.payload(subject, outer.package_id, registry)
    artifact, _ = resolver.record(native["payload"]["content"]["artifact"], outer.package_id)
    return content_bytes(artifact["payload"]["content"])


def _dependencies(view, identities, nested, context):
    selected = {}
    for identity in sorted(identities - {view.snapshot.snapshot_id}):
        raw = view.supplied[identity]
        name = json.loads(raw)["format"]["name"]
        if name not in {FORMAT, measurement.FORMAT}:
            measured._insert(selected, parse_snapshot(raw, context.limits, access=view.access))
            continue
        carrier = nested.get(identity)
        if not isinstance(carrier, measured.Carrier) or carrier.snapshot_id != identity:
            raise ResolutionError("nested_carrier_required")
        resolver = Resolver((carrier.outer, *carrier.dependencies), limits=context.limits)
        if any(not context.access.permits(item.package_id) for item in resolver.closure(carrier.outer.package_id)):
            raise ResolutionError("carrier_read_denied")
        registry = context.registry.payloads
        verified = (_capsule_bytes(carrier, resolver, registry, CAPSULE) if name == FORMAT
                    else measured._capsule_payload(carrier, resolver, registry))
        if verified != raw:
            raise ResolutionError("nested_carrier_integrity")
        for package in (carrier.outer, *carrier.dependencies):
            measured._insert(selected, package)
    if any(not context.access.permits(package.package_id) for package in selected.values()):
        raise ResolutionError("carrier_read_denied")
    return selected


def prepare_handoff(view, audience, disclosure_policy, read_context, *, nested=None, assurance_policy=None):
    """Build a draft and prove its closure. Publication requires separate authority."""
    if not isinstance(view, ResolvedView) or not isinstance(disclosure_policy, AudiencePolicies):
        raise ResolutionError("audience_policy_required")
    if (not isinstance(read_context, api.PinnedReadContext) or read_context.registry is None
            or not read_context.registry.payloads.supports(CAPSULE)):
        raise ResolutionError("capsule_decoder_unavailable")
    reader = view.reader()
    identities = reader.verified_closure()
    observed = whole(reader, view.snapshot.package["audience"], "s3.audience")
    expected = reference(observed.record_id, "audience", observed.package_id)
    if audience != expected:
        raise ResolutionError("handoff_audience_mismatch")
    root = whole(reader, view.snapshot.package["roots"][0], "s5.account")
    selected = [whole(reader, ref, "s5.handoff") for ref in root.value["payload"]["items"]
                if ref["expected_contract"]["name"] == "s5.handoff"]
    if not selected:
        raise ResolutionError("handoff_record_required")
    for handoff in selected:
        payload = handoff.value["payload"]
        declared_audience = whole(reader, payload["authority"], "s3.audience", handoff.package_id)
        if identity(declared_audience) != identity(observed):
            raise ResolutionError("handoff_authority_mismatch")
        for statement in payload["statements"]:
            assurance = statement["assurance"]
            if assurance["mode"] == "attributed":
                source = whole(reader, assurance["source"], "s5.capture", handoff.package_id).value["payload"]
                reported = {item["key"]: item["text"] for item in source.get("reported", ())}
                if (statement["origin"] != source["origin"]
                        or reported.get(statement["key"]) != statement["assertion"]
                        or assurance["verification"] != "statement_integrity"):
                    raise ResolutionError("attributed_statement_mismatch")
            else:
                proof = tuple(reader.read(ref, handoff.package_id) for ref in assurance["proof"])
                if not callable(assurance_policy) or assurance_policy(statement, proof) is not True:
                    raise ResolutionError("direct_assurance_unestablished")
    dependencies = _dependencies(view, identities, nested or {}, read_context)
    source = SourceBuilder("S5 exact finding view")
    artifact = capture_bytes(source, view.snapshot.source_bytes, format_contract=CAPSULE, basis="intrinsic")
    artifact_view = parse_snapshot(dump_source(source.package([artifact])), read_context.limits)
    measured._insert(dependencies, artifact_view)
    outer = Builder("S5 finding audience projection")
    typed = outer.add("typed_payload", {
        "payload_contract": CAPSULE,
        "content": {"artifact": qualified(artifact, artifact_view.package_id), "selector": not_applicable()},
        "reference_context": {"package_id": outer.package_id, "format": contract("account_package")},
    })
    projection = outer.add("projection_view", {
        "view_role": "audience_projection", "audience": expected,
        "projection_contract": contract("s5.finding_projection"), "members": index([typed]),
        "claims": index(), "limits": index(),
    })
    ordered = tuple(dependencies[key] for key in sorted(dependencies))
    outer_view = parse_snapshot(dump_execution(outer.package(projection, ordered), read_context.limits),
                                read_context.limits)
    carrier = measured.Carrier(view.snapshot.snapshot_id, view.snapshot.digest, outer_view, ordered, typed["target"])
    all_views = (outer_view, *ordered)
    context = api.PinnedReadContext(all_views, api.supplied_read(item.package_id for item in all_views),
                                    read_context.registry, read_context.limits)
    result = disclosure_policy.freeze(outer_view, expected, (), context)
    if result.state != "completed":
        raise ResolutionError("audience_policy_held")
    validate_audience(outer_view, result.value.audience, Resolver(all_views, limits=context.limits),
                      context.registry.payloads)
    prepared = measured.Projection(carrier, result.value, context)
    read_carrier(carrier, context, view.limits)
    return prepared


def read_carrier(carrier, read_context, limits=Limits()):
    if (not isinstance(read_context, api.PinnedReadContext) or read_context.registry is None
            or any(not read_context.access.permits(item.package_id) for item in read_context.views)):
        raise ResolutionError("carrier_read_denied")
    resolver = Resolver(read_context.views, limits=read_context.limits)
    closure = resolver.closure(carrier.outer.package_id)
    outer = resolver.view(carrier.outer.package_id)
    if outer.source_bytes != carrier.outer.source_bytes:
        raise ResolutionError("carrier_identity_conflict")
    registry = read_context.registry.payloads
    inner = inspect(_capsule_bytes(carrier, resolver, registry, CAPSULE), limits)
    if (inner.snapshot_id, inner.digest) != (carrier.snapshot_id, carrier.snapshot_digest):
        raise ResolutionError("carrier_payload_integrity")
    supplied = {view.package_id: view.source_bytes for view in closure}
    for source in closure:
        for row in source.records:
            if row["record_type"] != "s3.typed_payload":
                continue
            body = row["payload"]
            capsule = body["payload_contract"]
            if capsule not in (CAPSULE, measured.CAPSULE):
                continue
            typed = reference(row["id"], "typed_payload", source.package_id)
            resolver.payload(typed, source.package_id, registry)
            artifact, _ = resolver.record(body["content"]["artifact"], source.package_id)
            raw = content_bytes(artifact["payload"]["content"])
            package_id = json.loads(raw)["snapshot_id"]
            previous = supplied.get(package_id)
            if previous is not None and previous != raw:
                raise ResolutionError("carrier_identity_conflict")
            supplied[package_id] = raw
    # Include only evidence reachable through the inner package's declared pins.
    selected = {}
    pending = [inner.package]
    while pending:
        package = pending.pop()
        entries = package.get("dependencies", package.get("external_packages", ()))
        for row in entries:
            package_id = row["package_id"]
            if package_id in selected:
                continue
            if package_id not in supplied:
                raise ResolutionError("carrier_inner_dependency_unavailable")
            if len(selected) >= limits.wire.external_snapshots:
                raise ResolutionError("dependency_limit")
            selected[package_id] = supplied[package_id]
            pending.append(json.loads(supplied[package_id]))
    allowed = api.supplied_read({inner.snapshot_id, *selected})
    resolve(inner, selected, allowed, limits).reader().verified_closure()
    return inner


def publish(projection, publication_id, storage_context):
    if not isinstance(projection, measured.Projection) or not isinstance(storage_context, AuthorizedStorage):
        raise TypeError("s5.projection_and_storage_authorization_required")
    carrier, draft, read = projection.carrier, projection.draft, projection.read_context
    if draft.bytes != carrier.outer.source_bytes or draft.digest != carrier.outer.digest:
        raise ResolutionError("projection_draft_changed")
    validate_audience(carrier.outer, draft.audience, Resolver(read.views, limits=read.limits),
                      read.registry.payloads)
    read_carrier(carrier, read)
    return storage_context.store.publish(
        publication_id, draft.bytes, draft.package_id, draft.digest, draft.audience,
        storage_context.grants, storage_context.issue_token, storage_context.context,
    )
