"""Bounded private child-process control for the cooperative stage profile.

DLV-08/09/10. The caller supplies an already-owned binary Popen pipe pair. This
module neither launches code nor authenticates a PID/URL from metadata. Qualify
the actual bootstrap, exclusive handles, source and network boundary separately.
Channel names index real receiver-issued objects; they are not S3 grants and
have no authority outside this already admitted private process connection.
"""
import copy
import json
import queue
import subprocess
import threading
import time

from . import api, codec
from crucis_causal._support.native_json import loads as native_json
from .model import ExecutionError, canonical, digest, identity
from .registry import _verify_implementation

PROFILE = {'name': 'crucis.declared_stage_document.private_process_pipe', 'version': '0.1.0-design.2'}
FRAME_BYTES = 2 * 1048576 + 131072
TRANSCRIPT_BYTES = 16 * 1048576
_LIMITS = api.Limits(max_manifest_bytes=str(FRAME_BYTES))


class PipeError(ExecutionError):
    def __init__(self, code, raw=None):
        super().__init__(code)
        self.raw = raw


class OwnedStagePipe:
    """One request in flight; no reconnect/resend/launch on any exception.

    `timeout` is a smaller per-read bound, not permission to extend the job's
    original deadline. The common receiver and its live clock keep those bounds.
    Closing observation never calls terminate/kill and proves no native stop.
    """
    def __init__(self, process, worker_pin, *, timeout=10):
        if not isinstance(process, subprocess.Popen) or process.stdin is None or process.stdout is None:
            raise ExecutionError('crucis.actual_owned_binary_pipe_required')
        if process.text_mode or type(timeout) not in (int, float) or not 0 < timeout <= 30:
            raise ExecutionError('crucis.bounded_binary_pipe_required')
        _verify_implementation(worker_pin)
        self.process, self.worker_pin, self.timeout = process, worker_pin, timeout
        self.lock = threading.RLock(); self.frames = queue.Queue(maxsize=8)
        self.notices = queue.Queue(maxsize=8)
        self._transcript, self._bytes, self._calls = [], 0, 0
        self._channel, self._ready, self._closed = None, None, False
        self._reader = threading.Thread(target=self._read, daemon=True); self._reader.start()

    def __reduce__(self): raise TypeError('Actual owned process/pipe binding is not serializable')
    def __copy__(self): raise TypeError('Actual owned process/pipe binding is not copyable')
    def __deepcopy__(self, memo): raise TypeError('Actual owned process/pipe binding is not copyable')

    @property
    def transcript(self): return tuple((direction, raw) for direction, raw in self._transcript)

    def _read(self):
        try:
            while True:
                raw = self.process.stdout.readline(FRAME_BYTES + 1)
                if not raw:
                    self.frames.put(PipeError('crucis.stage_pipe_eof'), timeout=1); return
                if len(raw) > FRAME_BYTES or not raw.endswith(b'\n'):
                    self.frames.put(PipeError('crucis.stage_pipe_frame_bound'), timeout=1); return
                self.frames.put(raw, timeout=1)
        except Exception:
            try: self.frames.put_nowait(PipeError('crucis.stage_pipe_reader_unavailable'))
            except queue.Full: pass

    def _retain(self, direction, raw):
        if self._bytes + len(raw) > TRANSCRIPT_BYTES: raise PipeError('crucis.stage_pipe_transcript_bound')
        self._transcript.append((direction, raw)); self._bytes += len(raw)

    def _next(self, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0: raise PipeError('crucis.stage_pipe_read_timeout')
        try: raw = self.frames.get(timeout=remaining)
        except queue.Empty as exc: raise PipeError('crucis.stage_pipe_read_timeout') from exc
        if isinstance(raw, PipeError): raise raw
        self._retain('received', raw)
        try: value = native_json(raw, _LIMITS, nullable=('/value/delivery_command',))
        except ExecutionError as exc: raise PipeError('crucis.stage_pipe_json_unqualified', raw) from exc
        if not isinstance(value, dict): raise PipeError('crucis.stage_pipe_frame_grammar', raw)
        return raw, value

    def ready(self):
        with self.lock:
            if self._ready is not None: return copy.deepcopy(self._ready)
            raw, value = self._next(time.monotonic() + self.timeout)
            if set(value) != {'contract', 'kind', 'channel', 'before', 'worker_source'} or value['contract'] != PROFILE or value['kind'] != 'ready' or value['worker_source'] != self.worker_pin.content_digest or not isinstance(value['channel'], str):
                raise PipeError('crucis.stage_pipe_ready_binding', raw)
            from .stage_boundary import decode_before
            decode_before(canonical(value['before']))
            self._ready, self._channel = copy.deepcopy(value), value['channel']
            return copy.deepcopy(value)

    def _call(self, operation, arguments):
        with self.lock:
            if self._closed or self.process.poll() is not None: raise PipeError('crucis.stage_pipe_unavailable')
            self.ready()
            if self._calls >= 32: raise PipeError('crucis.stage_pipe_call_bound')
            request_id = identity()
            request = {'contract': PROFILE, 'request_id': request_id, 'channel': self._channel,
                'operation': operation, 'arguments': arguments}
            raw = canonical(request) + b'\n'
            if len(raw) > FRAME_BYTES or self._bytes + len(raw) + FRAME_BYTES > TRANSCRIPT_BYTES:
                raise PipeError('crucis.stage_pipe_request_bound')
            self._calls += 1; self._retain('sent', raw)
            try: self.process.stdin.write(raw); self.process.stdin.flush()
            except (OSError, ValueError) as exc: raise PipeError('crucis.stage_pipe_send_unconfirmed') from exc
            deadline = time.monotonic() + self.timeout
            for _ in range(16):
                response, value = self._next(deadline)
                if value.get('kind') == 'checkpoint' and set(value) == {'contract', 'kind', 'request_id', 'phase'} and value['contract'] == PROFILE and value['request_id'] == request_id:
                    try: self.notices.put_nowait(copy.deepcopy(value))
                    except queue.Full as exc: raise PipeError('crucis.stage_pipe_notice_bound', response) from exc
                    continue
                if set(value) != {'contract', 'kind', 'request_id', 'ok', 'value'} or value['contract'] != PROFILE or value['kind'] != 'reply' or value['request_id'] != request_id or type(value['ok']) is not bool:
                    raise PipeError('crucis.stage_pipe_reply_correlation', response)
                if value['ok'] is not True: raise PipeError('crucis.stage_pipe_receiver_unconfirmed', response)
                return value['value']
            raise PipeError('crucis.stage_pipe_message_bound')

    def insert(self, command, stage, before, document):
        value = self._call('insert', {'command': command, 'stage_occurrence': stage['stage_occurrence'],
            'before_digest': digest(canonical(before)), 'document': document})
        return canonical(value)

    def lookup(self, command, stage):
        return canonical(self._call('lookup', {'command': command, 'stage_occurrence': stage['stage_occurrence']}))

    def advance(self, command, stage, delivery_command=None):
        return self._call('advance', {'command': command, 'stage_occurrence': stage['stage_occurrence'], 'delivery_command': delivery_command})

    def takeover(self, stage):
        value = self._call('takeover', {'stage_occurrence': stage['stage_occurrence']})
        if not isinstance(value, dict) or set(value) != {'channel'} or not isinstance(value['channel'], str):
            raise PipeError('crucis.stage_pipe_takeover_binding')
        self._channel = value['channel']
        return copy.deepcopy(value)

    def close_observation(self):
        self._closed = True

    def release_after_exit(self):
        if self.process.poll() is None: raise PipeError('crucis.worker_exit_not_observed')
        self._closed = True
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            if stream is not None: stream.close()
        self._reader.join(timeout=5)
        if self._reader.is_alive(): raise PipeError('crucis.stage_pipe_reader_cleanup_unconfirmed')


class StagePipeServer:
    """Serve only an owner's explicitly supplied streams and receiver object."""
    def __init__(self, receiver, incoming, outgoing, worker_pin):
        _verify_implementation(worker_pin)
        self.receiver, self.incoming, self.outgoing, self.worker_pin = receiver, incoming, outgoing, worker_pin
        self.channels = {}; self.channel = self._new_channel(receiver.open_channel())
        self.current_request = None

    def _new_channel(self, actual):
        name = identity(); self.channels[name] = actual; return name

    def _emit(self, value):
        raw = canonical(value) + b'\n'
        if len(raw) > FRAME_BYTES: raise ExecutionError('crucis.stage_pipe_frame_bound')
        self.outgoing.write(raw); self.outgoing.flush()

    def ready(self):
        self._emit({'contract': PROFILE, 'kind': 'ready', 'channel': self.channel,
            'before': self.receiver.before, 'worker_source': self.worker_pin.content_digest})

    def checkpoint(self, phase):
        """Explicit controlled-fixture hook; contains no permission/effect claim."""
        self._emit({'contract': PROFILE, 'kind': 'checkpoint', 'request_id': self.current_request, 'phase': phase})

    def _dispatch(self, value):
        if set(value) != {'contract', 'request_id', 'channel', 'operation', 'arguments'} or value['contract'] != PROFILE or value['channel'] not in self.channels:
            raise ExecutionError('crucis.stage_pipe_request_grammar')
        from .schema import validate_value
        validate_value(value['request_id'], 'ID')
        channel = self.channels[value['channel']]; op, args = value['operation'], value['arguments']
        shapes = {'insert': {'command', 'stage_occurrence', 'before_digest', 'document'},
            'lookup': {'command', 'stage_occurrence'}, 'advance': {'command', 'stage_occurrence', 'delivery_command'},
            'takeover': {'stage_occurrence'}}
        if op not in shapes or not isinstance(args, dict) or set(args) != shapes[op] or args['stage_occurrence'] != self.receiver.before['stage_occurrence']:
            raise ExecutionError('crucis.stage_pipe_stage_binding')
        if op == 'insert':
            if args['before_digest'] != digest(canonical(self.receiver.before)): raise ExecutionError('crucis.stage_pipe_before_changed')
            return self.receiver.insert_document_once(channel, args['command'], args['document'])
        if op == 'lookup': return self.receiver.lookup_insertion(channel, args['command'])
        if op == 'advance':
            return self.receiver.advance_without_document(channel, args['command']) if args['delivery_command'] is None else self.receiver.advance_after_delivery(channel, args['command'], args['delivery_command'])
        self.channel = self._new_channel(self.receiver.takeover(channel))
        return {'channel': self.channel}

    def run(self):
        self.ready()
        for _ in range(32):
            raw = self.incoming.readline(FRAME_BYTES + 1)
            if not raw: return 'control_eof'
            if len(raw) > FRAME_BYTES or not raw.endswith(b'\n'): raise ExecutionError('crucis.stage_pipe_frame_bound')
            value = native_json(raw, _LIMITS, nullable=('/arguments/delivery_command',))
            if not isinstance(value, dict): raise ExecutionError('crucis.stage_pipe_request_grammar')
            self.current_request = value.get('request_id')
            try: result, ok = self._dispatch(value), True
            except Exception as exc:
                result, ok = {'code': exc.code if isinstance(exc, ExecutionError) else 'crucis.stage_receiver_callback_unconfirmed'}, False
            self._emit({'contract': PROFILE, 'kind': 'reply', 'request_id': self.current_request, 'ok': ok, 'value': result})
        return 'control_call_bound'
