
"""Evidence-scoped profile checks. A wire assertion alone grants no profile."""

from dataclasses import dataclass
import json

from crucis_causal.execution.api import ReadCapability, supplied_read

from .resolution import ResolutionError, ResolvedView, pin, resolve, whole


_TARGET = {
    "preservation": "s5.capture",
    "scoped_assessment": "s5.assessment",
    "rule_decision": "s5.decision",
    "registration": "s5.registration",
    "history": "s5.history",
    "handoff": "s5.handoff",
}


@dataclass(frozen=True, slots=True)
class ProfileCriterion:
    name: str
    version: str
    profile: str
    check: object


@dataclass(frozen=True, slots=True)
class ProfileResult:
    state: str
    target: tuple | None = None
    issue: str | None = None


def assess_profile(profile_ref, view, criterion, read_context):
    """Check the declared evidence and the explicitly supplied scoped criterion."""
    if (not isinstance(view, ResolvedView) or not isinstance(criterion, ProfileCriterion)
            or not callable(criterion.check) or not isinstance(read_context, ReadCapability)):
        raise TypeError("s5.profile_criterion_and_read_context_required")
    try:
        access = supplied_read({key for key in read_context.packages
                                if read_context.permits(key) and view.access.permits(key)})
        reader = resolve(view.snapshot, view.supplied, access, view.limits).reader()
        claim = whole(reader, profile_ref, "s5.profile_claim")
        p = claim.value["payload"]
        if p["profile"] != criterion.profile or p["criterion"] != {
                "name": criterion.name, "version": criterion.version}:
            raise ResolutionError("profile_criterion_mismatch")
        target = whole(reader, p["target"], _TARGET[criterion.profile], claim.package_id)
        if p["outcome"]["state"] != "established":
            return ProfileResult(p["outcome"]["state"], pin(target), p["outcome"]["reason"])
        evidence = tuple(reader.read(ref, claim.package_id) for ref in p["outcome"]["evidence"])
        value = target.value["payload"]
        if criterion.profile == "rule_decision":
            work = whole(reader, value["work"], "s3.diagnostic", target.package_id).value["payload"]
            if work["code"] != "s5.work.result":
                raise ResolutionError("profile_observed_decision_required")
            event = json.loads(work["details"])
            outcome = event.get("decision", {})
            if event.get("state") != "evaluated" or any(
                    outcome.get(key) != expected for key, expected in value["outcome"].items()):
                raise ResolutionError("profile_observed_decision_mismatch")
        if criterion.profile == "handoff":
            reader.verified_closure()
        if criterion.check(reader, target, evidence) is not True:
            return ProfileResult("withheld", pin(target), "s5.profile_criterion_unestablished")
        return ProfileResult("established", pin(target))
    except ResolutionError as exc:
        return ProfileResult("withheld", issue=exc.code)
    except (TypeError, ValueError, KeyError):
        return ProfileResult("withheld", issue="s5.profile_evidence_invalid")
