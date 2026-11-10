"""Compose the controlled local study without treating missing work as a result."""
from dataclasses import dataclass

from .comparison import compare
from .oracle import qualify
from .work import WorkObservation, prepare_work


@dataclass(frozen=True, slots=True)
class CaseResult:
    qualification: object
    work: WorkObservation
    comparisons: object


def evaluate_case(plan, opportunity, pairs, independent_basis, work, grant_for, *, invocation, verify_delivery=None):
    """The caller supplies the roster, exact inputs, oracle basis and live issuer."""
    pairs = tuple(pairs)
    row = plan.select(opportunity)
    qualification = qualify(row, pairs, independent_basis=independent_basis,
                            verify_delivery=verify_delivery)
    intent = prepare_work(plan, opportunity, pairs, invocation)
    if qualification.state != "qualified":
        observed = WorkObservation("not_performed", intent, issue=qualification.reason)
    else:
        observed = work.issue(intent, pairs, grant_for(intent))
    return CaseResult(qualification, observed, compare(plan, qualification, observed))
