"""Use the admitted S6/S3 delivery and recovery ports for a dated outward view."""
from dataclasses import dataclass

from crucis_causal.reporting.disclosure import ProjectionPolicy
from crucis_causal.reporting.publication import (
    DATED_PROFILE, prepare_carrier, prepare_release, publication_intent,
    reconcile_issued_receipt,
)
from crucis_causal.reporting.resolution import ResolutionError, whole


@dataclass(frozen=True, slots=True)
class Disclosure:
    policy: ProjectionPolicy
    protected_markers: tuple[bytes, ...] = ()

    def __post_init__(self):
        if not isinstance(self.policy, ProjectionPolicy):
            raise ValueError("disclosure_policy_required")
        if any(type(marker) is not bytes or not marker for marker in self.protected_markers):
            raise ValueError("protected_marker_required")


def prepare_handoff(account, release, verifier, disclosure, carrier_context, *,
                    policies, source_builder, outer_builder, destination, operation_id):
    if not isinstance(disclosure, Disclosure):
        raise ResolutionError("outward_policy_required")
    target = whole(account.reader(), release, "s6.release")
    if target.value["payload"]["profile"] != DATED_PROFILE:
        raise ResolutionError("dated_release_required")
    # The policy pins the complete outward closure. Check permitted bytes before
    # creating a carrier, including fields that do not appear in a render map.
    allowed = dict(disclosure.policy.approved_packages)
    supplied = tuple(raw for identity, raw in account.supplied.items() if identity in allowed)
    artifacts = tuple(raw for (identity, _), raw in account.artifacts.items() if identity in allowed)
    for raw in (account.snapshot.source_bytes, *supplied, *artifacts):
        if any(marker in raw for marker in disclosure.protected_markers):
            raise ResolutionError("outward_protected_material")
    ready = prepare_release(account, release, verifier, disclosure_policy=disclosure.policy)
    carrier = prepare_carrier(ready, policies, carrier_context, source_builder=source_builder,
                              outer_builder=outer_builder)
    return publication_intent(carrier, destination, operation_id)


def recover_handoff(intent, observed_owner_result, read_context):
    return reconcile_issued_receipt(intent, observed_owner_result, read_context)
