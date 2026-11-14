"""Bounded subprocess adapter for the owned Q1 pilot policies and simulator."""

from hashlib import sha256
import json
import math
import sys

from crucis_causal.execution.model import canonical

from .policies import policy_view, result_view
from .timing import run_owned, seconds_ns, source_pins, _capture_value


def step_input(stage, payload):
    """Materialize exactly what crosses the subprocess boundary."""
    block = payload['block']
    arm = payload['arm']
    if stage == 'collect_late':
        return {'stage': stage, 'arm': arm, 'attempt_id': payload['attempt_id'],
                'receipts': block['reference']['late_receipts']}
    record = {'stage': stage, 'arm': arm, 'attempt_id': payload['attempt_id'],
              'packet': policy_view(block['packet'], arm)}
    if stage == 'plan':
        return record
    record['plan'] = payload['plan']
    if stage == 'simulate':
        record['reference'] = {'world': block['reference']['world'],
                               'return_mode': block['reference']['return_mode']}
    elif stage == 'finish':
        record['result'] = result_view(payload.get('simulation'))
    else:
        raise ValueError(f'Unknown local pilot step {stage!r}')
    return record


class LocalRunner:
    """Each step runs in a new process with its own input and a hard timeout."""

    def __init__(self, *, slow_step=None, timeout_limit=None, collection_context=None):
        self.slow_step = slow_step
        self.timeout_limit = timeout_limit
        self.collection_context = collection_context

    def __call__(self, stage, payload, timeout_seconds):
        request = step_input(stage, payload)
        timeout = timeout_seconds
        is_slow = (payload['block']['id'], payload['arm'], stage) == self.slow_step
        if is_slow:
            if self.timeout_limit is not None:
                timeout = min(timeout, self.timeout_limit)
            request['delay_seconds'] = math.ceil(timeout) + 2

        data = canonical(request)
        command = [sys.executable, '-B', '-m', 'crucis_causal.q1_pilot.worker']
        timing = run_owned(command, data, attempt_id=payload['attempt_id'], stage=stage,
            work_ns=seconds_ns(timeout), collection_context=self.collection_context,
            program={'kind': 'owned_q1_worker', 'source_sha256': source_pins()['worker.py'],
                     'command_sha256': sha256(canonical(command)).hexdigest()})
        settled = timing['settlement'] == 'settled'
        if not settled or timing['disposition'] in ('unresolved', 'creation_failed'):
            result = {'status': 'unconfirmed', 'settled': settled, 'reason': 'local_cleanup_unconfirmed'}
        elif timing['disposition'] == 'deadline_timeout':
            result = {'status': 'recoverable_gap', 'settled': True,
                      'reason': 'local_subprocess_timeout'}
        elif timing['disposition'] == 'guard_abort':
            result = {'status': 'recoverable_gap', 'settled': True, 'reason': 'local_' + timing['reason']}
        else:
            code = next(e['returncode'] for e in timing['events'] if e['kind'] == 'exit_observed')
            if int(code):
                result = {'status': 'failed', 'settled': True,
                          'reason': 'local_subprocess_error', 'returncode': int(code)}
            else:
                try:
                    def unique(pairs):
                        value = dict(pairs)
                        if len(value) != len(pairs): raise ValueError('Duplicate worker field')
                        return value
                    body = json.loads(_capture_value(timing['stdout']), object_pairs_hook=unique)
                    if not isinstance(body, dict) or body.get('status') != 'ok':
                        raise ValueError('Invalid local worker response')
                    result = body
                except ValueError:
                    result = {'status': 'failed', 'settled': True,
                              'reason': 'invalid_local_subprocess_response'}
            finish = timing['events'][-1]['stamp']
            if result['status'] == 'ok' and (finish['state'] != 'known' or int(finish['value']) > int(timing['limits']['work_ns'])):
                result = {'status': 'recoverable_gap', 'settled': True, 'reason': 'local_result_late', 'observed_body': result}

        finish = timing['events'][-1]['stamp']
        elapsed = (int(finish['value']) + 999999) // 1000000 if finish['state'] == 'known' and int(finish['value']) >= 0 else None
        return {**result, 'input_sha256': sha256(data).hexdigest(),
                'elapsed_ms': elapsed, 'timeout_ms': int(timing['limits']['work_ns']) // 1000000,
                'test_delay_seconds': request.get('delay_seconds'), 'timing_receipt': timing}
