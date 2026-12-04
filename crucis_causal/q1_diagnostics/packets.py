"""QDA E1 exact records and E2 sample summaries, not causal-test verdicts."""
from copy import deepcopy
from itertools import combinations
import csv
import io
import math
import numpy as np

from crucis_causal.execution.model import canonical, digest
from .contracts import VERSION, domain, envelope, fields, link, require

LIMITATION = ('Unconditional finite-sample descriptive summaries. No p-values, '
    'independence decisions, direct-causation claims, noise-law identification, '
    'or recommended algorithm are supplied.')


def _number(x):
    require(math.isfinite(float(x)), 'nonfinite_summary')
    return '0' if x == 0 else format(float(x), '.17g')


def _value(x):
    return {'state': 'defined', 'value': _number(x)}


def _centered_distance(x):
    a = np.abs(x[:, None] - x[None, :])
    return a - a.mean(axis=1)[:, None] - a.mean(axis=0)[None, :] + a.mean()


def summaries(values, names):
    """Biased empirical distance correlation, with explicit constant-column holds.

    Definition 5, Szekely/Rizzo/Bakirov (2007), doi:10.1214/009053607000000505.
    No significance test or population independence inference is performed.
    """
    domain(names)
    try:
        if isinstance(values, np.ndarray):
            require(values.ndim == 2 and 3 <= values.shape[0] <= 600
                    and values.shape[1] == len(names), 'numeric_data_shape')
        else:
            require(type(values) in (list, tuple) and 3 <= len(values) <= 600 and
                    all(type(row) in (list, tuple) and len(row) == len(names) for row in values), 'numeric_data_shape')
            require(all(not isinstance(x, (bool, np.bool_)) and isinstance(x, (int, float, np.integer, np.floating))
                        for row in values for x in row), 'numeric_data_shape')
        a = np.asarray(values)
        require(a.dtype.kind in 'fiu' and a.ndim == 2 and 3 <= a.shape[0] <= 600
                and a.shape[1] == len(names), 'numeric_data_shape')
        a = a.astype(float)
    except (ValueError, TypeError, OverflowError) as exc:
        from crucis_causal.execution.model import ExecutionError
        raise ExecutionError('qda.numeric_data_shape') from exc
    require(np.isfinite(a).all(), 'nonfinite_data')
    # Independent positive per-column scaling preserves both reported statistics
    # and bounds arithmetic for very large or very small finite observations.
    scale = np.max(np.abs(a), axis=0)
    x = a / np.where(scale == 0, 1, scale)
    centered = x - x.mean(axis=0)
    variance = np.mean(centered ** 2, axis=0)
    constant = [np.ptp(a[:, j]) == 0 for j in range(len(names))]
    pairs = []
    for i, j in combinations(range(len(names)), 2):
        if constant[i] or constant[j]:
            p = d = {'state': 'undefined_constant_column'}
        else:
            require(variance[i] > 0 and variance[j] > 0, 'numerical_degeneracy')
            p = _value(np.clip(np.mean(centered[:, i] * centered[:, j]) /
                math.sqrt(variance[i] * variance[j]), -1, 1))
            # Keep at most one pair's distance matrices, not an O(p*n*n) cache.
            aa, bb = _centered_distance(x[:, i]), _centered_distance(x[:, j])
            denominator = math.sqrt(float(np.mean(aa * aa) * np.mean(bb * bb)))
            require(denominator > 0, 'numerical_degeneracy')
            d = _value(math.sqrt(float(np.clip(np.mean(aa * bb) / denominator, 0, 1))))
        pairs.append({'left': names[i], 'right': names[j], 'pearson_r': p, 'distance_correlation': d})
    return {'sample_size': int(a.shape[0]), 'pairs': pairs}


def e1(*, names, observed_record, comment, basis):
    return validate({'format': {'name': 'crucis.qda.packet', 'version': VERSION},
        'question': 'E1', 'domain': list(names), 'observed_record': observed_record,
        'comment': comment, 'basis': list(basis)})


def e2(*, names, values, input_artifact, delivered):
    require(type(delivered) is bool, 'delivered_boolean')
    return validate({'format': {'name': 'crucis.qda.packet', 'version': VERSION},
        'question': 'E2', 'domain': list(names), 'input': input_artifact,
        'delivered': delivered, 'summaries': summaries(values, list(names)) if delivered else None,
        'limitation': LIMITATION})


def e2_from_csv(raw, input_artifact, *, delivered):
    """Bind the numeric view to exact captured UTF-8 CSV bytes; no file lookup."""
    require(type(raw) is bytes and len(raw) <= 1048576, 'CSV_byte_limit')
    require(digest(raw) == link(input_artifact)['digest'], 'CSV_content_mismatch')
    try:
        reader = csv.reader(io.StringIO(raw.decode('utf8'), newline=''), strict=True)
        names = next(reader); domain(names); values = []
        for row in reader:
            require(len(row) == len(names) and len(values) < 600, 'CSV_extent')
            values.append([float(x) for x in row])
    except (UnicodeError, ValueError, csv.Error, StopIteration) as exc:
        from crucis_causal.execution.model import ExecutionError
        raise ExecutionError('qda.CSV_decode') from exc
    # Validate numeric capture even for the control; only disclosure differs.
    calculated = summaries(values, names)
    return validate({'format': {'name': 'crucis.qda.packet', 'version': VERSION},
        'question': 'E2', 'domain': names, 'input': input_artifact,
        'delivered': delivered, 'summaries': calculated if delivered else None,
        'limitation': LIMITATION})


def _numeric(value, low, high):
    if value == {'state': 'undefined_constant_column'}:
        return
    fields(value, ('state', 'value'))
    require(value['state'] == 'defined' and type(value['value']) is str and len(value['value']) <= 32, 'summary_number')
    try:
        x = float(value['value'])
        require(math.isfinite(x) and low <= x <= high and _number(x) == value['value'], 'summary_number')
    except (ValueError, OverflowError) as exc:
        from crucis_causal.execution.model import ExecutionError
        raise ExecutionError('qda.summary_number') from exc


def validate(value):
    require(type(value) is dict, 'packet_object')
    envelope(value, 'packet')
    domain(value.get('domain'))
    if value.get('question') == 'E1':
        fields(value, ('format', 'question', 'domain', 'observed_record', 'comment', 'basis'))
        for key in ('observed_record', 'comment'):
            require(type(value[key]) is str and 0 < len(value[key].encode('utf8')) <= 32768 and '\x00' not in value[key], 'record_text')
        require(type(value['basis']) is list and 1 <= len(value['basis']) <= 8, 'basis')
        for item in value['basis']: link(item)
    else:
        fields(value, ('format', 'question', 'domain', 'input', 'delivered', 'summaries', 'limitation'))
        require(value['question'] == 'E2' and type(value['delivered']) is bool and value['limitation'] == LIMITATION, 'E2_contract')
        link(value['input'])
        if not value['delivered']:
            require(value['summaries'] is None, 'withheld_not_fake_numbers')
        else:
            s = value['summaries']; fields(s, ('sample_size', 'pairs'))
            require(type(s['sample_size']) is int and 3 <= s['sample_size'] <= 600, 'sample_size')
            expected = list(combinations(value['domain'], 2))
            require(type(s['pairs']) is list and len(s['pairs']) == len(expected), 'pair_coverage')
            for row, pair in zip(s['pairs'], expected):
                fields(row, ('left', 'right', 'pearson_r', 'distance_correlation'))
                require((row['left'], row['right']) == pair, 'pair_order')
                _numeric(row['pearson_r'], -1, 1); _numeric(row['distance_correlation'], 0, 1)
    return deepcopy(value)


def candidate_text(value):
    """Allowlisted visible content; evaluator source/reference roles are excluded."""
    value = validate(value)
    if value['question'] == 'E1':
        return value['observed_record'] + '\nInterpretive comment (may be mistaken): ' + value['comment']
    visible = {'format': 'crucis.qda.descriptive_packet/1.0.0', 'variables': value['domain'],
               'diagnostic': value['summaries'] if value['delivered'] else 'No diagnostic supplied.',
               'limitation': value['limitation']}
    return canonical(visible).decode('utf8')
