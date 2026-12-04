
"""Exact and bounded counts over distinct scientific units."""

from dataclasses import dataclass
from fractions import Fraction

from .rules import NumberEvidence


@dataclass(frozen=True, slots=True)
class Unit:
    identity: str
    status: str


def count_units(units, *, frame_closed, maximum=8192):
    """Count verified positives with unresolved units as possible positives."""
    if type(frame_closed) is not bool or type(maximum) is not int or not 0 < maximum <= 8192:
        raise ValueError("s5.count_policy")
    seen = set()
    lower = upper = 0
    for unit in units:
        if len(seen) >= maximum:
            raise ValueError("s5.count_unit_limit")
        if not isinstance(unit, Unit) or not unit.identity or unit.identity in seen:
            raise ValueError("s5.count_unit_identity")
        if unit.status not in {"positive", "negative", "unresolved"}:
            raise ValueError("s5.count_unit_status")
        seen.add(unit.identity)
        lower += unit.status == "positive"
        upper += unit.status != "negative"
    return NumberEvidence("count", Fraction(lower), Fraction(upper) if frame_closed else None)
