"""Authorized outward statement and status closure (DLV-08/09/10)."""
from dataclasses import dataclass

from crucis_causal.execution.api import supplied_read

from . import codec
from .resolution import ResolutionError, identity, resolve, whole
from .selection import _disclosure, _frontier, read_view


@dataclass(frozen=True, slots=True)
class ProjectionPolicy:
    """Installed disclosure decision, scoped to the exact outward bytes and dependencies."""

    audience: tuple
    approved_packages: tuple
    approved_statements: tuple
    contract_name: str
    contract_version: str

    @property
    def contract(self):
        return codec.contract(self.contract_name, self.contract_version)


@dataclass(frozen=True, slots=True)
class OutwardView:
    account: object
    view: object
    audience: tuple
    approved_packages: tuple


def _require_same(record, expected, reason):
    if identity(record) != identity(expected):
        raise ResolutionError(reason)


def authorized_statement(reader, statement_ref, view, scope, audience, policy, anchor):
    if not isinstance(policy, ProjectionPolicy) or identity(audience) != policy.audience:
        raise ResolutionError("outward_policy_required")
    statement = whole(reader, statement_ref, "s6.statement", anchor)
    if identity(statement) not in policy.approved_statements:
        raise ResolutionError("outward_statement_not_approved")
    data = statement.value["payload"]
    _require_same(whole(reader, data["scope"], "s6.scope", statement.package_id),
                  scope, "statement_scope_mismatch")
    frontier = _frontier(reader, data["frontier"], scope, statement.package_id)
    expected = whole(reader, view.value["payload"]["frontier"], "s6.frontier", view.package_id)
    _require_same(frontier, expected, "statement_frontier_mismatch")
    basis = _disclosure(reader, data["disclosure"], audience, scope, statement.package_id)
    if basis.value["payload"]["policy"] != policy.contract:
        raise ResolutionError("outward_policy_contract_mismatch")
    reader.read(data["issuer"], statement.package_id)
    if data["assurance"]["kind"] != "attributed":
        raise ResolutionError("outward_assurance_not_qualified")
    return statement


def _notice(reader, item, view, scope, audience, policy):
    value = item.value["payload"]
    status = whole(reader, value["basis"]["status"], "s6.status", item.package_id)
    data = status.value["payload"]
    if data["relation"]["kind"] not in {"superseded", "withdrawn"}:
        raise ResolutionError("unsupported_public_status_relation")
    if value["value"] != data["relation"]["kind"]:
        raise ResolutionError("status_claim_mismatch")
    prior = whole(reader, data["affected"], "s6.release", status.package_id)
    prior_data = prior.value["payload"]
    earlier_audience = whole(reader, prior_data["audience"], "s3.audience", prior.package_id)
    _require_same(earlier_audience, audience, "prior_release_audience_mismatch")
    _, _, _, _, _, prior_claims = read_view(reader, prior_data["view"], prior.package_id)
    prior_view = whole(reader, prior_data["view"], "s6.view", prior.package_id).value["payload"]
    if not prior_claims or not set(data["affected_keys"]) <= {role["key"] for role in prior_view["roles"]}:
        raise ResolutionError("status_affected_scope_mismatch")
    authorized_statement(reader, data["basis"], view, scope, audience, policy, status.package_id)


def project(account, view_ref, policy):
    """Verify the separately authored outward projection; never redact private bytes in place."""
    if not isinstance(policy, ProjectionPolicy):
        raise ResolutionError("outward_policy_required")
    allowed = dict(policy.approved_packages)
    if len(allowed) != len(policy.approved_packages):
        raise ResolutionError("outward_policy_duplicate_package")
    # Check pins before opening additional package content. A closure may
    # include a predecessor, never a hidden private package or its descriptor.
    for dependency in account.snapshot.package["dependencies"]:
        if allowed.get(dependency["package_id"]) != dependency["pin"]["value"]:
            raise ResolutionError("outward_dependency_not_approved")
    if allowed.get(account.snapshot.snapshot_id) != account.snapshot.digest:
        raise ResolutionError("outward_snapshot_not_approved")
    access = supplied_read({key for key in allowed if account.access.permits(key)})
    supplied = {key: raw for key, raw in account.supplied.items() if access.permits(key)}
    artifacts = {key: raw for key, raw in account.artifacts.items() if access.permits(key[0])}
    account = resolve(account.snapshot, supplied, access, account.limits, artifacts=artifacts)
    reader = account.reader()
    view, _, _, scope, audience, claims = read_view(reader, view_ref)
    if identity(audience) != policy.audience:
        raise ResolutionError("outward_audience_mismatch")
    closure = reader.verified_closure()
    for package_id in closure:
        raw = account.snapshot.source_bytes if package_id == account.snapshot.snapshot_id else account.supplied[package_id]
        if allowed.get(package_id) != codec.pin(raw)["value"]:
            raise ResolutionError("outward_dependency_not_approved")
    for claim in claims:
        data = claim.value["payload"]
        if data["claim_kind"] == "attributed":
            authorized_statement(reader, data["basis"]["statement"], view, scope, audience,
                                 policy, claim.package_id)
        elif data["claim_kind"] == "status":
            _notice(reader, claim, view, scope, audience, policy)
        else:
            raise ResolutionError("outward_claim_kind_not_qualified")
    return OutwardView(account, view, identity(audience), tuple(sorted(allowed.items())))
