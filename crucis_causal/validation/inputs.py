"""Immutable stage pair inputs shared by candidate and independent readers."""
from dataclasses import dataclass

from crucis_causal.execution.model import canonical

from .codec import pin
from .planning import digest, key

Edge = tuple[int, int]
Edges = tuple[Edge, ...]


def adjacency(edges):
    return {tuple(sorted(edge)) for edge in edges}


def _edges(edges):
    if type(edges) is not tuple or any(type(edge) is not tuple or len(edge) != 2
            or any(type(vertex) is not int or not 0 <= vertex <= 127 for vertex in edge)
            or edge[0] == edge[1] for edge in edges):
        raise ValueError("invalid_edge_ledger")
    if tuple(sorted(edges)) != edges or len(adjacency(edges)) != len(edges):
        raise ValueError("noncanonical_or_ambiguous_edge_ledger")
    return edges


@dataclass(frozen=True, slots=True)
class Pair:
    scenario: str
    truth: Edges
    initial: Edges
    output: Edges | None
    visibility: str = "delivered"
    receipt: str | None = None

    def __post_init__(self):
        key(self.scenario)
        _edges(self.truth)
        _edges(self.initial)
        if self.visibility == "delivered":
            _edges(self.output)
        elif self.visibility not in {"withheld", "unavailable", "denied"} or self.output is not None:
            raise ValueError("invalid_pair_visibility")
        if self.receipt is not None:
            digest(self.receipt)
        if self.visibility == "withheld" and self.receipt is None:
            raise ValueError("withholding_receipt_required")
        if len(self.truth) != 6:
            raise ValueError("complete_six_edge_reference_required")
        # The first grid uses forests, so every orientation remains acyclic.
        labels = {v: v for edge in self.truth for v in edge}
        for a, b in self.truth:
            left, right = labels[a], labels[b]
            if left == right:
                raise ValueError("reference_forest_required")
            labels = {v: left if parent == right else parent for v, parent in labels.items()}


def panel_pin(pairs):
    return pin(canonical([{
        "scenario": row.scenario,
        "truth": [[str(a), str(b)] for a, b in row.truth],
        "initial": [[str(a), str(b)] for a, b in row.initial],
        "output": [[str(a), str(b)] for a, b in row.output] if row.output is not None else [],
        "visibility": row.visibility, "receipt": row.receipt or "",
    } for row in pairs]))["value"]
