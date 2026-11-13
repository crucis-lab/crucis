"""Fixed analytic-premise rendering, excluding evaluator-only fields (DLV-08/09)."""
from . import stage_records as records
from .model import ExecutionError

RENDERING = {'name': 'crucis.declared_document_rendering', 'version': records.VERSION}


def render_document(record, comment_bytes, *, variables=None, values=None):
    record = records.validate('AnalyticRecord', record)
    if not isinstance(comment_bytes, bytes): raise ExecutionError('crucis.comment_bytes_required')
    try: comment = comment_bytes.decode('utf-8')
    except UnicodeError as exc: raise ExecutionError('crucis.comment_utf8') from exc
    if not comment or '\x00' in comment or len(comment_bytes) > 8192:
        raise ExecutionError('crucis.comment_bounds')
    def variable(key):
        try: result = key if variables is None else variables[key]
        except (KeyError, TypeError) as exc: raise ExecutionError('crucis.render_variable_map') from exc
        if not isinstance(result, str) or not result or '\x00' in result: raise ExecutionError('crucis.render_variable_map')
        return result
    def level(key, category):
        try: result = category if values is None else values[key][category]
        except (KeyError, TypeError) as exc: raise ExecutionError('crucis.render_value_map') from exc
        if not isinstance(result, str) or not result or '\x00' in result: raise ExecutionError('crucis.render_value_map')
        return result
    cause, outcome = variable(record['cause']), variable(record['outcome'])
    intervention = record['intervention']
    if intervention['kind'] == 'all_other_endogenous_clamped':
        scope = 'Every other endogenous variable is held fixed: ' + ', '.join(
            variable(r['variable']) + '=' + level(r['variable'], r['value']) for r in intervention['clamps']) + '.'
    else:
        scope = 'All remaining mechanisms operate naturally; no other variable is held fixed.'
    p, q = [str(records.exact(x)) for x in record['event_probabilities']]
    text = ('The following is an investigator-admitted analytic premise for this controlled system. '
        'It is an intervention statement, not an observational conditional probability. '
        'The interpretive comment may be mistaken and is not an additional premise.\n'
        + scope + '\n'
        + f'For outcome event {outcome}={level(record["outcome"], record["outcome_event"])}, '
        + f'intervening to set {cause}={level(record["cause"], record["cause_values"][0])} gives probability {p}; '
        + f'setting {cause}={level(record["cause"], record["cause_values"][1])} gives probability {q}. '
        + f'The ordered difference is {records.exact(record["contrast"])}.\n'
        + 'Interpretive comment (may be mistaken): ' + comment)
    if len(text.encode('utf-8')) > 16384: raise ExecutionError('crucis.supplement_size')
    return text
