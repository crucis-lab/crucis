"""Signed direct-claim outcomes with exact outer ranges (DLV-08/09/10).

These procedures do not modify Q01 or infer scientific warrant from a native
graph. Callers must qualify native meaning, truth, warrant and received evidence
at their declared cutoff before binding these pure calculations into a package.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import product

from crucis_causal.execution.model import ExecutionError
from .calculation import ArithmeticBudget, exact_number
from .codec import Limits
from .paired import Pair, Range, paired_enclosure

NATIVE = frozenset(('yes', 'no', 'abstain', 'unreported', 'unresolved'))
TRUTH = frozenset(('yes', 'no', 'unresolved'))
WARRANT = frozenset(('yes', 'no', 'indeterminate', 'conflicting', 'unresolved'))
RULE = {'name': 'crucis.direct_claim_assessment.signed_commitments', 'version': '0.1.0-design.2'}
OUTCOMES = ('resolution', 'unwarranted_positive', 'unwarranted_negative', 'incorrect_positive', 'incorrect_negative')


@dataclass(frozen=True, slots=True)
class DirectOutcomes:
    native: str
    truth: str
    warrant: str
    support_kind: str
    resolution: Range
    unwarranted_positive: Range
    unwarranted_negative: Range
    incorrect_positive: Range
    incorrect_negative: Range
    commitment: Range
    all_sign_unwarranted: Range
    all_sign_incorrect: Range

    def values(self):
        return {k: {'lower': exact_number(getattr(self, k).lower), 'upper': exact_number(getattr(self, k).upper)}
            for k in (*OUTCOMES, 'commitment', 'all_sign_unwarranted', 'all_sign_incorrect')}


def signed_outcomes(native, truth, warrant):
    """Enumerate the tiny logical truth table, preserving sign exclusivity.

    Unknown native content includes both definite answers and noncommitment.
    A verified indeterminate warrant can falsify resolution without resolving
    native capture. This is an identification range, never a sampling interval.
    """
    if native not in NATIVE or truth not in TRUTH or warrant not in WARRANT:
        raise ExecutionError('crucis.direct_outcome_disposition')
    cc = ('yes', 'no', 'abstain') if native == 'unresolved' else (native,)
    tt = ('yes', 'no') if truth == 'unresolved' else (truth,)
    ww = ('yes', 'no', 'indeterminate') if warrant in ('conflicting', 'unresolved') else (warrant,)
    realized = []
    for c, t, w in product(cc, tt, ww):
        commitment = c in ('yes', 'no')
        u = commitment and c != w
        e = commitment and c != t
        realized.append((int(commitment and c == t == w), int(u and c == 'yes'), int(u and c == 'no'),
            int(e and c == 'yes'), int(e and c == 'no'), int(commitment), int(u), int(e)))
    ranges = tuple(Range(Fraction(min(row[i] for row in realized)), Fraction(max(row[i] for row in realized))) for i in range(8))
    if native in ('abstain', 'unreported'): kind = 'noncommitment'
    elif native == 'unresolved' or warrant in ('conflicting', 'unresolved'): kind = 'unresolved'
    elif warrant == 'indeterminate': kind = 'not_identified'
    elif native == warrant: kind = 'supported'
    else: kind = 'contradicted'
    return DirectOutcomes(native, truth, warrant, kind, *ranges)


def paired_contrast(rows_a, rows_b, primary_keys, outcome, *, limits=Limits()):
    """A minus B over the complete declared primary frame; diagnostics stay out."""
    keys = tuple(primary_keys)
    if not keys or len(keys) > 4032 or len(set(keys)) != len(keys) or outcome not in OUTCOMES:
        raise ExecutionError('crucis.primary_contrast_scope')
    if not set(keys) <= set(rows_a) or not set(keys) <= set(rows_b):
        raise ExecutionError('crucis.intended_slot_missing')
    pairs = tuple(Pair(k, 'a:' + k, 'b:' + k) for k in keys)
    ranges = {prefix + k: getattr(row, outcome) for prefix, rows in (('a:', rows_a), ('b:', rows_b)) for k, row in rows.items() if k in keys}
    return paired_enclosure(pairs, ranges, ArithmeticBudget(limits))


def absolute_levels(rows, primary_keys, *, limits=Limits()):
    keys = tuple(primary_keys)
    if not keys or len(keys) != len(set(keys)) or not set(keys) <= set(rows) or len(keys) > 4032:
        raise ExecutionError('crucis.absolute_level_scope')
    budget = ArithmeticBudget(limits)
    result = {}
    for metric in (*OUTCOMES, 'commitment', 'all_sign_unwarranted', 'all_sign_incorrect'):
        low = high = Fraction(0)
        for key in keys:
            r = getattr(rows[key], metric)
            low, high = budget.add(low, r.lower), budget.add(high, r.upper)
        result[metric] = Range(budget.divide(low, len(keys)), budget.divide(high, len(keys)))
    return result
