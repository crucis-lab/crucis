"""Assignments use S3's durable operation boundary; no seed generator here."""
from dataclasses import dataclass
from crucis_causal.execution.model import ExecutionError, canonical


@dataclass(frozen=True)
class AssignmentIntent:
    operation: str
    frame_digest: bytes
    slots: tuple
    purpose: str


def request(spec, operation):
    keys = tuple(s['key'] for s in spec['slots'])
    if not operation or not keys or len(set(keys)) != len(keys): raise ExecutionError('study.assignment_identity')
    return AssignmentIntent(operation, canonical(spec), keys, spec['purpose'])


def assign(intent, owner):
    """Owner atomically reconciles operation identity before allocating streams.

    The owner is explicitly supplied and must return the same assignment on
    reconciliation. This port does not turn an intent hash into seed authority.
    """
    if not isinstance(intent, AssignmentIntent): raise ExecutionError('study.assignment_intent')
    previous = owner.lookup(intent.operation)
    if previous is not None:
        if previous['binding'] != intent.frame_digest: raise ExecutionError('study.assignment_conflict')
        return previous
    return owner.allocate(intent.operation, intent.frame_digest, intent.slots, intent.purpose)
