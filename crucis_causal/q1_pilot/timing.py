"""Versioned evidence for the owned local pilot child (DLV-08/09/10).

This driver has no native-system, network, study-admission or authority resolver.
Its policy fingerprints identify policies; live collection context is injected.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import sys
import threading
import time
import uuid

from crucis_causal.execution.model import canonical

RECEIPT = {'name': 'crucis.q1_pilot.local_deadline_receipt', 'version': '1.0.1'}
LEGACY_RECEIPT = {**RECEIPT, 'version': '1.0.0'}
REHEARSAL = {'name': 'crucis.q1_pilot.timing_rehearsal', 'version': '1.0.1'}
POLICIES = {
    'work_only': {'name': 'crucis.q1_pilot.work_only_collection', 'version': '1.0.0'},
    'owned_qualification_window': {'name': 'crucis.q1_pilot.owned_qualification_collection',
        'version': '1.0.0', 'window_ns': '900000000000', 'max_launches': '256',
        'automatic_retries': '0', 'provider_requests': '0'},
}
POLICY_HASHES = {k: hashlib.sha256(canonical(v)).hexdigest() for k, v in POLICIES.items()}
CAPTURE_CAP, INPUT_CAP, RECEIPT_CAP = 8192, 262144, 65536
TOTAL_NS = 120_000_000_000
_SHA = re.compile(r'[0-9a-f]{64}\Z')
_CODE = re.compile(r'[a-z][a-z0-9_]{0,63}\Z')
_NAT = re.compile(r'(0|[1-9][0-9]*)\Z')
_INT = re.compile(r'(0|-?[1-9][0-9]*)\Z')
_EVENT_FIELDS = {
    'creation_started': (), 'creation_finished': ('pid',), 'input_started': (),
    'input_finished': ('bytes',), 'wait_started': ('phase', 'allowance_ns'),
    'wait_finished': ('outcome', 'reason'), 'deadline_observed': ('process_alive',),
    'cancel_requested': ('trigger', 'reason'), 'exit_observed': ('returncode',),
    'reaped': (), 'streams_closed': (), 'guard': ('reason',), 'finished': (),
}
_REASONS = {
    'completed': {'completed', 'result_late', 'subprocess_error', 'invalid_response'},
    'deadline_timeout': {'deadline_reached'},
    'guard_abort': {'input_limit', 'output_limit', 'wait_limit', 'trace_limit',
        'clock_unqualified', 'clock_regression', 'collection_exhausted', 'creation_overshoot'},
    'creation_failed': {'creation_error'},
    'unresolved': {'creation_unconfirmed', 'cleanup_unconfirmed', 'clock_unavailable',
        'clock_changed', 'timestamp_unavailable', 'receipt_unavailable', 'authority_unavailable'},
}


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def runtime_identity():
    """Preserve the historical pilot runtime identity algorithm exactly."""
    return _hash(canonical([platform.node(), platform.system(), platform.machine(),
        sys.version, str(Path(sys.executable).resolve())]))


def source_pins():
    root = Path(__file__).parent
    return {name: _hash((root / name).read_bytes()) for name in ('runner.py', 'timing.py', 'worker.py')}


@dataclass(frozen=True)
class CollectionContext:
    basis_sha256: str
    remaining_ns: object

    def remaining(self):
        if self.basis_sha256 != POLICY_HASHES['owned_qualification_window'] or not callable(self.remaining_ns):
            raise ValueError('local_collection_context_unqualified')
        value = self.remaining_ns()
        if type(value) is not int or not 0 <= value < 2**64:
            raise ValueError('local_collection_remaining_invalid')
        return value


def seconds_ns(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError('local_work_allowance_invalid')
    exact = Fraction(value)
    result = exact.numerator * 1_000_000_000 // exact.denominator
    if not 1 <= result <= TOTAL_NS:
        raise ValueError('local_work_allowance_invalid')
    return result


def _seconds(ns):
    value = ns / 1_000_000_000
    if Fraction(value) > Fraction(ns, 1_000_000_000):
        value = math.nextafter(value, 0.0)
    return max(0.0, value)


def clock_properties():
    info = time.get_clock_info('perf_counter')
    fraction = Fraction(info.resolution) * 1_000_000_000
    return {'scope': str(uuid.uuid4()), 'name': 'perf_counter_ns',
        'implementation': info.implementation, 'monotonic': info.monotonic,
        'adjustable': info.adjustable, 'resolution_ns': str(math.ceil(fraction))}


def _keys(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError('local_timing_fields')


def _number(value, signed=False, low=0, high=2**64-1):
    if type(value) is not str or len(value) > 20 or not (_INT if signed else _NAT).fullmatch(value):
        raise ValueError('local_timing_integer')
    number = int(value)
    if not low <= number <= high:
        raise ValueError('local_timing_integer_bound')
    return number


def _sha(value):
    if type(value) is not str or not _SHA.fullmatch(value):
        raise ValueError('local_timing_digest')


def _code(value):
    if type(value) is not str or not _CODE.fullmatch(value):
        raise ValueError('local_timing_code')


def _uuid(value):
    if type(value) is not str or str(uuid.UUID(value)) != value:
        raise ValueError('local_timing_uuid')


def _capture_value(value):
    if type(value) is not dict:
        raise ValueError('local_capture_object')
    state = value.get('state')
    if state == 'unavailable':
        _keys(value, ('state', 'reason')); _code(value['reason']); return None
    if state not in ('complete', 'prefix'):
        raise ValueError('local_capture_state')
    _keys(value, ('state', 'base64', 'bytes', 'sha256') + (('reason',) if state == 'prefix' else ()))
    text = value['base64']
    if type(text) is not str or len(text) > 10924:
        raise ValueError('local_capture_bound')
    try:
        data = base64.b64decode(text, validate=True)
    except (ValueError, TypeError) as error:
        raise ValueError('local_capture_base64') from error
    if len(data) > CAPTURE_CAP or base64.b64encode(data).decode('ascii') != text:
        raise ValueError('local_capture_canonical')
    if _number(value['bytes'], high=CAPTURE_CAP) != len(data) or value['sha256'] != _hash(data):
        raise ValueError('local_capture_identity')
    if state == 'prefix': _code(value['reason'])
    return data


def _stamp(value):
    if type(value) is not dict:
        raise ValueError('local_stamp_object')
    if value.get('state') == 'known':
        _keys(value, ('state', 'value'))
        return _number(value['value'], True, -(2**63), 2**63-1)
    if value.get('state') not in ('unknown', 'unavailable', 'not_applicable'):
        raise ValueError('local_stamp_state')
    _keys(value, ('state', 'reason')); _code(value['reason'])
    return None


def validate_timing_receipt(value):
    _keys(value, ('contract', 'execution_id', 'attempt_id', 'stage', 'input_sha256',
        'runtime_sha256', 'runner_sha256', 'timing_sha256', 'program', 'clock', 'limits',
        'input_bytes', 'creation_state', 'events', 'stdout', 'stderr', 'disposition',
        'reason', 'settlement', 'collection_policy'))
    if value['contract'] not in (RECEIPT, LEGACY_RECEIPT): raise ValueError('local_timing_version')
    _uuid(value['execution_id'])
    for name in ('input_sha256', 'runtime_sha256', 'runner_sha256', 'timing_sha256'): _sha(value[name])
    if value['stage'] not in ('plan', 'simulate', 'finish', 'collect_late'): raise ValueError('local_timing_stage')
    if value['contract'] == RECEIPT and value['stage'] == 'collect_late':
        if type(value['attempt_id']) is not str or not re.fullmatch(r'[0-9a-f]{64}/later-evidence', value['attempt_id']):
            raise ValueError('local_timing_collection_identity')
    else:
        _sha(value['attempt_id'])
    program = value['program']; _keys(program, ('kind', 'source_sha256', 'command_sha256'))
    if program['kind'] not in ('owned_q1_worker', 'controlled_helper'): raise ValueError('local_timing_program')
    _sha(program['source_sha256']); _sha(program['command_sha256'])
    clock = value['clock']; _keys(clock, ('scope', 'name', 'implementation', 'monotonic', 'adjustable', 'resolution_ns'))
    _uuid(clock['scope'])
    if clock['name'] != 'perf_counter_ns' or type(clock['implementation']) is not str or not 1 <= len(clock['implementation'].encode()) <= 256 or any(ord(c) < 32 or ord(c) == 127 for c in clock['implementation']):
        raise ValueError('local_timing_clock')
    if type(clock['monotonic']) is not bool or type(clock['adjustable']) is not bool: raise ValueError('local_timing_clock_bool')
    _number(clock['resolution_ns'])
    limits = value['limits']; _keys(limits, ('work_ns', 'settlement_ns', 'max_waits', 'input_byte_cap', 'stream_capture_byte_cap', 'receipt_byte_cap'))
    work = _number(limits['work_ns'], low=1, high=60_000_000_000 if value['stage'] == 'simulate' else TOTAL_NS)
    _number(limits['settlement_ns'], low=work, high=TOTAL_NS)
    for name, expected in [('max_waits', '64'), ('input_byte_cap', '262144'), ('stream_capture_byte_cap', '8192'), ('receipt_byte_cap', '65536')]:
        if limits[name] != expected: raise ValueError('local_timing_limits')
    _number(value['input_bytes'])
    policy = value['collection_policy']; _keys(policy, ('kind', 'basis_sha256'))
    if policy['kind'] not in POLICIES or policy['basis_sha256'] != POLICY_HASHES[policy['kind']]: raise ValueError('local_collection_policy')
    if value['creation_state'] not in ('not_entered', 'handle_observed', 'unconfirmed'): raise ValueError('local_creation_state')
    events = value['events']
    if type(events) is not list or not 1 <= len(events) <= 256: raise ValueError('local_timing_events')
    for i, event in enumerate(events):
        kind = event.get('kind') if type(event) is dict else None
        if kind not in _EVENT_FIELDS: raise ValueError('local_timing_event_kind')
        _keys(event, ('seq', 'kind', 'stamp', *_EVENT_FIELDS[kind]))
        if _number(event['seq'], high=255) != i: raise ValueError('local_timing_event_order')
        _stamp(event['stamp'])
        if kind == 'creation_finished': _number(event['pid'], low=1)
        if kind == 'input_finished': _number(event['bytes'], high=INPUT_CAP)
        if kind == 'wait_started':
            if event['phase'] not in ('work', 'cleanup'): raise ValueError('local_timing_wait_phase')
            _number(event['allowance_ns'], low=1, high=TOTAL_NS)
        if kind == 'wait_finished':
            if event['outcome'] not in ('completed', 'timer_expired', 'error'): raise ValueError('local_timing_wait_result')
            _code(event['reason'])
        if kind == 'deadline_observed' and type(event['process_alive']) is not bool: raise ValueError('local_timing_alive')
        if kind == 'cancel_requested':
            if event['trigger'] not in ('deadline', 'guard'): raise ValueError('local_timing_cancel_trigger')
            _code(event['reason'])
        if kind == 'exit_observed': _number(event['returncode'], True, -(2**31), 2**32-1)
        if kind == 'guard': _code(event['reason'])
    if value['disposition'] not in _REASONS or value['settlement'] not in ('settled', 'unconfirmed'): raise ValueError('local_timing_disposition')
    _code(value['reason']); _capture_value(value['stdout']); _capture_value(value['stderr'])
    return value


def decode_timing_receipt(raw):
    if type(raw) is not bytes or len(raw) > RECEIPT_CAP: raise ValueError('local_timing_byte_cap')
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs): raise ValueError('local_timing_duplicate_key')
        return result
    def no_float(value): raise ValueError('local_timing_float')
    try:
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
            parse_float=no_float, parse_constant=no_float)
    except (UnicodeError, RecursionError, json.JSONDecodeError) as error:
        raise ValueError('local_timing_json') from error
    count = 0
    def visit(node, depth):
        nonlocal count
        count += 1
        if count > 4096 or depth > 12: raise ValueError('local_timing_decode_bound')
        if type(node) is dict:
            for child in node.values(): visit(child, depth + 1)
        elif type(node) is list:
            for child in node: visit(child, depth + 1)
    visit(value, 0)
    return validate_timing_receipt(value)


@dataclass(frozen=True)
class TimingAssessment:
    integrity: str
    deadline: str
    on_time: str
    settlement: str
    reasons: tuple


def verify_timing_receipt(receipt, *, expected_attempt_id, expected_stage,
        expected_input_sha256, expected_runtime_sha256, expected_build,
        expected_program, expected_collection_basis):
    """Pure checks of pinned evidence, never a launch or authority decision."""
    try:
        r = decode_timing_receipt(canonical(receipt))
        if r['contract'] != RECEIPT: raise ValueError('local_timing_legacy_not_admissible')
        if (r['attempt_id'] != expected_attempt_id or r['stage'] != expected_stage
                or r['input_sha256'] != expected_input_sha256 or r['runtime_sha256'] != expected_runtime_sha256
                or r['runner_sha256'] != expected_build['runner.py'] or r['timing_sha256'] != expected_build['timing.py']
                or r['program'] != expected_program or r['collection_policy']['basis_sha256'] != expected_collection_basis):
            raise ValueError('local_timing_binding')
        events = r['events']; kinds = [e['kind'] for e in events]
        one = {kind: [e for e in events if e['kind'] == kind] for kind in _EVENT_FIELDS}
        for kind in set(_EVENT_FIELDS) - {'wait_started', 'wait_finished', 'guard'}:
            if len(one[kind]) > 1: raise ValueError('local_timing_duplicate_effect')
        if kinds[-1] != 'finished' or len(one['finished']) != 1: raise ValueError('local_timing_finish')
        pending = None; waits = 0
        work, cap = int(r['limits']['work_ns']), int(r['limits']['settlement_ns'])
        previous = 0; clock_bad = False
        for e in events:
            stamp = _stamp(e['stamp'])
            if stamp is None or stamp < previous: clock_bad = True
            if stamp is not None: previous = stamp
            if e['kind'] == 'wait_started':
                if pending is not None: raise ValueError('local_timing_overlapping_wait')
                pending = e; waits += 1
                if stamp is not None and int(e['allowance_ns']) > (work if e['phase'] == 'work' else cap) - stamp:
                    raise ValueError('local_timing_wait_extension')
            elif e['kind'] == 'wait_finished':
                if pending is None: raise ValueError('local_timing_unpaired_wait')
                pending = None
        if pending is not None or waits > 64: raise ValueError('local_timing_wait_count')
        if r['reason'] not in _REASONS[r['disposition']]: raise ValueError('local_timing_reason_unqualified')
        entered = bool(one['creation_started']); created = bool(one['creation_finished'])
        if created and (not entered or kinds.index('creation_finished') < kinds.index('creation_started')): raise ValueError('local_timing_creation_order')
        creation = 'handle_observed' if created else 'unconfirmed' if entered else 'not_entered'
        if r['creation_state'] != creation: raise ValueError('local_timing_creation_claim')
        native_events = {'creation_finished','input_started','input_finished','wait_started',
            'wait_finished','deadline_observed','cancel_requested','exit_observed','reaped','streams_closed'}
        if not created and any(k in native_events for k in kinds):
            raise ValueError('local_timing_effect_without_handle')
        if entered and int(r['input_bytes']) > INPUT_CAP:
            raise ValueError('local_timing_oversized_input_entered')
        if one['input_started'] and (not created or kinds.index('input_started') < kinds.index('creation_finished')): raise ValueError('local_timing_input_order')
        if one['input_finished'] and (not one['input_started']
                or kinds.index('input_finished') < kinds.index('input_started')
                or int(one['input_finished'][0]['bytes']) != int(r['input_bytes'])):
            raise ValueError('local_timing_input_claim')
        settled = not entered or bool(one['exit_observed'] and one['reaped'] and one['streams_closed'])
        if settled and entered and not kinds.index('exit_observed') < kinds.index('reaped') < kinds.index('streams_closed'):
            raise ValueError('local_timing_settlement_order')
        if r['settlement'] != ('settled' if settled else 'unconfirmed'): raise ValueError('local_timing_false_settlement')
        reached = bool(one['deadline_observed'])
        if reached:
            e = one['deadline_observed'][0]; stamp = _stamp(e['stamp'])
            if stamp is None or stamp < work: raise ValueError('local_timing_early_deadline')
        if one['cancel_requested']:
            cancel = one['cancel_requested'][0]
            if not created: raise ValueError('local_timing_cancel_without_handle')
            if cancel['trigger'] == 'deadline' and (not reached or kinds.index('cancel_requested') < kinds.index('deadline_observed')):
                raise ValueError('local_timing_early_cancellation')
        timeout = reached and one['deadline_observed'][0]['process_alive'] is True
        if timeout and one['exit_observed'] and kinds.index('exit_observed') < kinds.index('deadline_observed'): raise ValueError('local_timing_completed_before_timeout')
        if r['disposition'] == 'deadline_timeout' and not timeout: raise ValueError('local_timing_false_timeout')
        if r['disposition'] == 'completed' and (not created or not settled
                or not one['exit_observed'] or not one['reaped'] or not one['streams_closed']
                or any(r[k]['state'] != 'complete' for k in ('stdout', 'stderr'))):
            raise ValueError('local_timing_false_completion')
        clock = r['clock']
        clock_bad |= not clock['monotonic'] or clock['adjustable'] or not 0 < int(clock['resolution_ns']) <= 1000
        finish = _stamp(one['finished'][0]['stamp'])
        if clock_bad: return TimingAssessment('unresolved', 'unresolved', 'unresolved', r['settlement'], ('local_clock_unqualified',))
        if finish is None or finish > cap: return TimingAssessment('unresolved', 'reached' if reached else 'not_reached', 'no', r['settlement'], ('local_collection_exhausted',))
        return TimingAssessment('verified', 'reached' if reached else 'not_reached',
            'yes' if r['disposition'] == 'completed' and finish <= work else 'no',
            r['settlement'], ('local_trace_checked',))
    except (ValueError, KeyError, TypeError) as error:
        reason = str(error)
        if not _CODE.fullmatch(reason): reason = 'local_timing_verification_input'
        return TimingAssessment('rejected', 'unresolved', 'unresolved', 'unconfirmed', (reason,))


def _capture(data, eof):
    return {'state': 'complete' if eof else 'prefix', 'base64': base64.b64encode(data).decode('ascii'),
        'bytes': str(len(data)), 'sha256': _hash(data),
        **({} if eof else {'reason': 'output_limit' if len(data) == CAPTURE_CAP else 'capture_incomplete'})}


def run_owned(command, data, *, attempt_id, stage, work_ns, collection_context=None,
        program, read_ns=time.perf_counter_ns, properties=None, process_factory=subprocess.Popen):
    """One trusted owned child, bounded capture threads and explicit deadline.

    Injected clock/process adapters are test-only trusted Python dependencies.
    Serialized receipt data never selects these dependencies.
    """
    if type(data) is not bytes or not 1 <= work_ns <= (60_000_000_000 if stage == 'simulate' else TOTAL_NS):
        raise ValueError('local_work_input_invalid')
    initial = collection_context.remaining() if collection_context else work_ns
    cap = min(TOTAL_NS, initial)
    if cap < work_ns: raise ValueError('local_collection_insufficient')
    pins = source_pins(); clock = properties or clock_properties()
    origin = read_ns(); last = 0; clock_bad = False
    r = {'contract': dict(RECEIPT), 'execution_id': str(uuid.uuid4()), 'attempt_id': attempt_id,
        'stage': stage, 'input_sha256': _hash(data), 'runtime_sha256': runtime_identity(),
        'runner_sha256': pins['runner.py'], 'timing_sha256': pins['timing.py'], 'program': dict(program),
        'clock': dict(clock), 'limits': {'work_ns': str(work_ns), 'settlement_ns': str(cap),
            'max_waits': '64', 'input_byte_cap': '262144', 'stream_capture_byte_cap': '8192', 'receipt_byte_cap': '65536'},
        'input_bytes': str(len(data)), 'creation_state': 'not_entered', 'events': [],
        'stdout': {'state': 'unavailable', 'reason': 'process_not_created'},
        'stderr': {'state': 'unavailable', 'reason': 'process_not_created'},
        'disposition': 'guard_abort', 'reason': 'clock_unqualified', 'settlement': 'settled',
        'collection_policy': {'kind': 'owned_qualification_window' if collection_context else 'work_only',
            'basis_sha256': collection_context.basis_sha256 if collection_context else POLICY_HASHES['work_only']}}
    def sample():
        nonlocal last, clock_bad
        try:
            now = read_ns() - origin
            if type(now) is not int or not -(2**63) <= now < 2**63: raise ValueError()
            if now < last: clock_bad = True
            last = now
            return {'state': 'known', 'value': str(now)}
        except Exception:
            clock_bad = True
            return {'state': 'unavailable', 'reason': 'clock_unavailable'}
    def event(kind, **fields):
        if len(r['events']) >= 256: raise RuntimeError('local_timing_trace_cap')
        e = {'seq': str(len(r['events'])), 'kind': kind, 'stamp': sample(), **fields}
        r['events'].append(e)
        return e
    def remaining(limit):
        nonlocal clock_bad
        sample()
        if clock_bad: return 0
        left = max(0, limit - last)
        if collection_context:
            try: left = min(left, collection_context.remaining())
            except Exception: return 0
        return left
    if (not clock['monotonic'] or clock['adjustable'] or not 0 < int(clock['resolution_ns']) <= 1000 or len(data) > INPUT_CAP):
        r['reason'] = 'input_limit' if len(data) > INPUT_CAP else 'clock_unqualified'
        event('guard', reason=r['reason']); event('finished')
        return decode_timing_receipt(canonical(r))
    event('creation_started'); r['creation_state'] = 'unconfirmed'; r['settlement'] = 'unconfirmed'
    try:
        process = process_factory(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, bufsize=0)
    except Exception:
        r.update(disposition='creation_failed', reason='creation_error')
        event('guard', reason='creation_error'); event('finished')
        return decode_timing_receipt(canonical(r))
    r['creation_state'] = 'handle_observed'; event('creation_finished', pid=str(process.pid))
    signal = threading.Event(); overflow = threading.Event()
    states = {name: {'data': bytearray(), 'eof': False, 'done': threading.Event()} for name in ('stdout', 'stderr')}
    writer_done = threading.Event(); writer_ok = threading.Event(); watcher_done = threading.Event()
    def reader(name):
        state = states[name]; stream = getattr(process, name)
        try:
            while len(state['data']) <= CAPTURE_CAP:
                chunk = stream.read(CAPTURE_CAP + 1 - len(state['data']))
                if not chunk: state['eof'] = True; break
                state['data'].extend(chunk)
                if len(state['data']) > CAPTURE_CAP: overflow.set(); break
        except (OSError, ValueError): pass
        finally:
            try: stream.close()
            except (OSError, ValueError): pass
            state['done'].set(); signal.set()
    def writer():
        try:
            view = memoryview(data); sent = 0
            while sent < len(view):
                size = process.stdin.write(view[sent:])
                if not size: break
                sent += size
            if sent == len(view): writer_ok.set()
        except (OSError, ValueError): pass
        finally:
            try: process.stdin.close()
            except (OSError, ValueError): pass
            writer_done.set(); signal.set()
    def watcher():
        try:
            left = max(0, cap - (read_ns() - origin))
            if collection_context: left = min(left, collection_context.remaining())
            if left: process.wait(timeout=_seconds(left))
        except (subprocess.TimeoutExpired, OSError, ValueError): pass
        finally: watcher_done.set(); signal.set()
    threads = [threading.Thread(target=reader, args=(name,), daemon=True) for name in states]
    threads.append(threading.Thread(target=watcher, daemon=True))
    for thread in threads: thread.start()
    input_recorded = False; input_done_recorded = False; exit_recorded = False
    waits = 0; cancelled = False; deadline = False; creation_overshoot = last >= work_ns
    if not creation_overshoot:
        event('input_started'); input_recorded = True
        thread = threading.Thread(target=writer, daemon=True); threads.append(thread); thread.start()
    else:
        try: process.stdin.close()
        except (OSError, ValueError): pass
        writer_done.set()
    guard = 'creation_overshoot' if creation_overshoot else None
    while True:
        signal.clear(); sample()
        if overflow.is_set(): guard = 'output_limit'
        if writer_ok.is_set() and not input_done_recorded:
            event('input_finished', bytes=str(len(data))); input_done_recorded = True
        code = process.poll()
        if code is not None and not exit_recorded:
            event('exit_observed', returncode=str(code)); exit_recorded = True
        all_done = writer_done.is_set() and watcher_done.is_set() and all(s['done'].is_set() for s in states.values())
        if code is not None and all_done:
            event('reaped')
            handle = getattr(process, '_handle', None)
            try:
                if handle is not None: handle.Close()
            except OSError:
                guard = 'cleanup_unconfirmed'; break
            event('streams_closed'); r['settlement'] = 'settled'; break
        if clock_bad: guard = 'clock_regression'
        if overflow.is_set(): guard = 'output_limit'
        if waits >= 64: guard = 'wait_limit'
        if len(r['events']) >= 236: guard = 'trace_limit'
        if not deadline and not guard and last >= work_ns:
            if code is None:
                event('deadline_observed', process_alive=True); deadline = True
            else: guard = 'result_late'
        if (deadline or guard) and not cancelled and code is None:
            event('cancel_requested', trigger='deadline' if deadline else 'guard', reason='deadline_reached' if deadline else guard)
            cancelled = True
            try: process.kill()
            except OSError: pass
        limit = cap if deadline or guard else work_ns
        left = remaining(limit)
        if not left:
            if limit == work_ns and not guard and not deadline: continue
            break
        if waits >= 64: break
        start = event('wait_started', phase='cleanup' if deadline or guard else 'work', allowance_ns='1')
        left = min(left, max(0, limit - last))
        if not left:
            r['events'].pop()
            continue
        start['allowance_ns'] = str(left)
        notified = signal.wait(_seconds(left)); waits += 1
        event('wait_finished', outcome='completed' if notified else 'timer_expired', reason='notification' if notified else 'timer_expired')
    for name, state in states.items():
        r[name] = _capture(bytes(state['data'][:CAPTURE_CAP]), state['eof'] and state['done'].is_set())
    if deadline:
        r.update(disposition='deadline_timeout', reason='deadline_reached')
    elif guard == 'result_late' and r['settlement'] == 'settled' and all(r[n]['state'] == 'complete' for n in states):
        r.update(disposition='completed', reason='result_late')
    elif guard:
        if guard in _REASONS['guard_abort']: r.update(disposition='guard_abort', reason=guard)
        else: r.update(disposition='unresolved', reason='cleanup_unconfirmed')
        event('guard', reason=guard)
    elif r['settlement'] == 'settled' and all(r[n]['state'] == 'complete' for n in states):
        r.update(disposition='completed', reason='completed' if last <= work_ns else 'result_late')
    else:
        r.update(disposition='unresolved', reason='cleanup_unconfirmed')
    event('finished')
    return decode_timing_receipt(canonical(r))
