"""Bounded subprocess adapter for the owned Q1 pilot policies and simulator."""

from hashlib import sha256
import json
import math
import subprocess
import sys
import time

from crucis_causal.execution.model import canonical

from .policies import policy_view, result_view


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

    def __init__(self, *, slow_step=None, timeout_limit=None):
        self.slow_step = slow_step
        self.timeout_limit = timeout_limit

    def __call__(self, stage, payload, timeout_seconds):
        request = step_input(stage, payload)
        timeout = timeout_seconds
        is_slow = (payload['block']['id'], payload['arm'], stage) == self.slow_step
        if is_slow:
            if self.timeout_limit is not None:
                timeout = min(timeout, self.timeout_limit)
            request['delay_seconds'] = math.ceil(timeout) + 2

        data = canonical(request)
        start = time.monotonic()
        try:
            process = subprocess.run(
                [sys.executable, '-B', '-m', 'crucis_causal.q1_pilot.worker'],
                input=data, capture_output=True, timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired:
            # subprocess.run kills the owned child and waits for it on timeout.
            result = {'status': 'recoverable_gap', 'settled': True,
                      'reason': 'local_subprocess_timeout'}
        else:
            if process.returncode:
                result = {'status': 'failed', 'settled': True,
                          'reason': 'local_subprocess_error', 'returncode': process.returncode}
            else:
                try:
                    body = json.loads(process.stdout)
                    if not isinstance(body, dict) or body.get('status') != 'ok':
                        raise ValueError('Invalid local worker response')
                    result = body
                except ValueError:
                    result = {'status': 'failed', 'settled': True,
                              'reason': 'invalid_local_subprocess_response'}

        return {**result, 'input_sha256': sha256(data).hexdigest(),
                'elapsed_ms': math.ceil((time.monotonic() - start) * 1000),
                'timeout_ms': math.floor(timeout * 1000),
                'test_delay_seconds': request.get('delay_seconds')}
