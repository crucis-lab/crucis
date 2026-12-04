"""Pinned-layout Copilot syntax, without causal meaning or native repair (DLV-08/09).

Cell conventions follow the source reviewed for D00. A decoded arrow is not by
itself a qualified underlying-SCM direct claim. Raw and converted objects retain
their own identities in the caller's custody records.
"""
from dataclasses import dataclass
import math
from numbers import Real

from crucis_causal.execution.model import ExecutionError

CONVERTED = {'name': 'crucis.copilot.converted_cells', 'version': '0.1.0-design.2'}
RAW_FCI = {'name': 'crucis.copilot.raw_fci_endpoints', 'version': '0.1.0-design.2'}
LOCAL = {'name': 'crucis.copilot.literal_direct_response', 'version': '0.1.0-design.2'}


@dataclass(frozen=True, slots=True)
class PairCells:
    left: str
    right: str
    left_right_cell: int
    right_left_cell: int
    family: str
    reported_adjacency: str
    directed_entries: tuple


@dataclass(frozen=True, slots=True)
class DecodedCells:
    contract: dict
    order: tuple
    dtype: str
    cells: tuple
    pairs: tuple
    diagonal: tuple


def _matrix(matrix, order, codes):
    order = tuple(order)
    if not 1 <= len(order) <= 64 or any(not isinstance(k, str) or not k or '\x00' in k for k in order) or len(set(order)) != len(order):
        raise ExecutionError('crucis.native_order_unqualified')
    try:
        if len(matrix) != len(order) or any(len(row) != len(order) for row in matrix):
            raise ExecutionError('crucis.native_square_matrix_required')
    except TypeError as exc: raise ExecutionError('crucis.native_matrix_required') from exc
    dtype_value = getattr(matrix, 'dtype', None)
    if dtype_value is not None and getattr(dtype_value, 'kind', '') not in ('i', 'u', 'f'):
        raise ExecutionError('crucis.native_dtype_unqualified')
    cells = []
    for row in matrix:
        converted = []
        for value in row:
            if isinstance(value, bool) or type(value).__name__ == 'bool_' or not isinstance(value, Real) or not math.isfinite(value) or value != int(value) or int(value) not in codes:
                raise ExecutionError('crucis.native_cell_layout_unqualified')
            converted.append(int(value))
        cells.append(tuple(converted))
    dtype = str(getattr(matrix, 'dtype', 'python_numeric_sequence'))
    return order, tuple(cells), dtype


def decode_converted(matrix, order):
    order, cells, dtype = _matrix(matrix, order, set(range(8)))
    pairs = []
    for i, left in enumerate(order):
        for j in range(i + 1, len(order)):
            right, a, b = order[j], cells[i][j], cells[j][i]
            direct = tuple(x for yes, x in ((a == 1, (right, left)), (b == 1, (left, right))) if yes)
            if a == b == 0: family = 'absent'
            elif (a, b) in ((1, 0), (0, 1)): family = 'directed_entry'
            elif (a, b) in ((2, 0), (0, 2), (2, 2)): family = 'undirected_entry'
            elif (a, b) in ((3, 0), (0, 3), (3, 3)): family = 'bidirected_entry'
            elif (a, b) in ((4, 0), (0, 4)): family = 'circle_arrow_entry'
            elif (a, b) in ((5, 0), (0, 5)): family = 'circle_tail_entry'
            elif (a, b) in ((6, 0), (0, 6), (6, 6)): family = 'circle_circle_entry'
            elif (a, b) in ((7, 0), (0, 7), (7, 7)): family = 'associated_entry'
            else: family = 'mixed_unqualified'
            pairs.append(PairCells(left, right, a, b, family, 'no' if family == 'absent' else 'yes', direct))
    return DecodedCells(CONVERTED, order, dtype, cells, tuple(pairs), tuple(cells[i][i] for i in range(len(order))))


def decode_raw_fci(matrix, order):
    order, cells, dtype = _matrix(matrix, order, {-1, 0, 1, 2})
    pairs = []
    for i, left in enumerate(order):
        for j in range(i + 1, len(order)):
            right, a, b = order[j], cells[i][j], cells[j][i]
            if a == b == 0: family, adjacency = 'absent', 'no'
            elif a == 0 or b == 0: family, adjacency = 'incomplete_endpoint_pair', 'unresolved'
            else: family, adjacency = 'raw_endpoints', 'yes'
            pairs.append(PairCells(left, right, a, b, family, adjacency, ()))
    return DecodedCells(RAW_FCI, order, dtype, cells, tuple(pairs), tuple(cells[i][i] for i in range(len(order))))


def conversion_differences(raw, converted):
    """Compare two captured views; never substitute the raw view for the native one."""
    if raw.contract != RAW_FCI or converted.contract != CONVERTED or raw.order != converted.order:
        raise ExecutionError('crucis.native_correspondence_scope_mismatch')
    return tuple((a.left, a.right, a.reported_adjacency, b.reported_adjacency)
        for a, b in zip(raw.pairs, converted.pairs) if a.reported_adjacency != b.reported_adjacency)


def local_pair(token, left, right, *, c_scope_qualified):
    """Literal selected token only. Missing/failed parsing is never native D."""
    if not isinstance(left, str) or not isinstance(right, str) or left == right:
        raise ExecutionError('crucis.local_pair_scope')
    if token == 'A': return {(left, right): 'yes', (right, left): 'unreported'}
    if token == 'B': return {(left, right): 'unreported', (right, left): 'yes'}
    if token == 'C' and c_scope_qualified is True: return {(left, right): 'no', (right, left): 'no'}
    if token == 'D': return {(left, right): 'abstain', (right, left): 'abstain'}
    return {(left, right): 'unresolved', (right, left): 'unresolved'}


def competing_local_answers(observations):
    """Retain duplicate occurrences but never apply an implicit last-wins rule."""
    observations = tuple(observations)
    if len(observations) > 4096: raise ExecutionError('crucis.local_observation_limit')
    ids = [row[0] for row in observations]
    if len(ids) != len(set(ids)): raise ExecutionError('crucis.duplicate_local_occurrence')
    by_pair = {}
    for occurrence, pair, value in observations:
        if value not in ('yes', 'no', 'abstain', 'unreported', 'unresolved'):
            raise ExecutionError('crucis.local_disposition')
        by_pair.setdefault(pair, []).append((occurrence, value))
    return {pair: {'occurrences': tuple(rows),
        'disposition': rows[0][1] if len({v for _, v in rows}) == 1 else 'unresolved',
        'conflicting': len({v for _, v in rows}) > 1} for pair, rows in by_pair.items()}
