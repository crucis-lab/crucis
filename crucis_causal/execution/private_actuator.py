"""Bounded mechanical stdio actor, with no launch, policy or grant decoding.

DLV-08/09/10. This stdlib-only module can be explicitly staged in an owned
native worker without exposing the evaluator. Its channel is an actual private
Popen stream pair, not a PID/endpoint read from metadata. The host StageReceiver
owns admission, durable command fences and live owner checks. This cooperative
profile does not claim hostile isolation or distributed exactly-once effects.
"""
import copy
import hashlib
import json
import math
import os
import queue
import subprocess
import sys
import threading
import time
import uuid

PROFILE = 'crucis.private_mechanical_actuator/1'
FRAME_BYTES = 2 * 1048576 + 131072
TRANSCRIPT_BYTES = 16 * 1048576
CALLS = 32


class ActuatorError(RuntimeError):
    pass


def redirect_native_output(log):
    """Duplicate the actual control output, then redirect OS stdout/stderr.

    Call only in the already-owned worker. The caller retains/limits the log,
    updates its Python text streams and closes the returned private stream.
    Library writes to fd1/fd2 cannot become protocol frames afterward.
    """
    private=os.fdopen(os.dup(sys.stdout.fileno()),'wb',buffering=0)
    try:
        os.dup2(log.fileno(),sys.stdout.fileno()); os.dup2(log.fileno(),sys.stderr.fileno())
    except BaseException:
        private.close(); raise
    return private


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
        allow_nan=False).encode('ascii') + b'\n'


def decode(raw):
    if type(raw) is not bytes or len(raw) > FRAME_BYTES or not raw.endswith(b'\n'):
        raise ActuatorError('actuator.frame_bound')
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: raise ActuatorError('actuator.duplicate_key')
            result[key] = value
        return result
    def number(_): raise ActuatorError('actuator.number_forbidden')
    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_int=number,
            parse_float=number, parse_constant=number)
        # Flat protocol and bounded string lists only; this is not a generic
        # native-value decoder or an extension of any subsystem wire format.
        def check(item, depth=0):
            if depth > 5: raise ActuatorError('actuator.depth')
            if type(item) is str:
                if len(item.encode('utf-8')) > 1048576: raise ActuatorError('actuator.scalar_bound')
            elif type(item) is bool: pass
            elif type(item) is list:
                if len(item) > 65: raise ActuatorError('actuator.collection_bound')
                for child in item: check(child, depth+1)
            elif type(item) is dict:
                if len(item) > 16: raise ActuatorError('actuator.collection_bound')
                for key, child in item.items(): check(key,depth+1); check(child,depth+1)
            else: raise ActuatorError('actuator.value_type')
        check(value)
        return value
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ActuatorError('actuator.invalid_json') from exc


def snapshot(value):
    if type(value) is not dict or set(value) != {'state_identity','documents','domain_order'}:
        raise ActuatorError('actuator.snapshot_shape')
    if type(value['state_identity']) is not str or not value['state_identity']:
        raise ActuatorError('actuator.state_identity')
    documents, order = value['documents'], value['domain_order']
    if type(documents) is not list or len(documents) > 65 or any(type(x) is not str for x in documents):
        raise ActuatorError('actuator.documents')
    if sum(len(x.encode('utf-8')) for x in documents) > 1048576+16384:
        raise ActuatorError('actuator.document_bytes')
    if type(order) is not list or not 1 <= len(order) <= 64 or any(type(x) is not str or not x for x in order) or len(set(order)) != len(order):
        raise ActuatorError('actuator.domain_order')
    return copy.deepcopy(value)


class PrivateActuator:
    """One actual owned child. No automatic resend, reconnect or termination.

    Any failed exchange poisons this connection. The host's durable applying
    fence then retains unknown effect, rather than trying the mutation again.
    Closing observation leaves native work running; cleanup is explicit.
    """
    def __init__(self, process, source_sha256, *, timeout=10):
        if not isinstance(process, subprocess.Popen) or process.text_mode or process.stdin is None or process.stdout is None:
            raise ActuatorError('actuator.actual_binary_process_required')
        if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0 < timeout <= 30:
            raise ActuatorError('actuator.timeout_bound')
        if type(source_sha256) is not str or len(source_sha256) != 64 or any(c not in '0123456789abcdef' for c in source_sha256):
            raise ActuatorError('actuator.explicit_source_pin')
        self.process, self.source, self.timeout = process, source_sha256, timeout
        self.lock = threading.RLock(); self.frames = queue.Queue(maxsize=4)
        self.transcript, self.bytes, self.calls = [], 0, 0
        self.failed, self.closed, self.initial, self.channel = False, False, None, None
        self.reader = threading.Thread(target=self._read,daemon=True); self.reader.start()

    def __reduce__(self): raise TypeError('Owned actuator is not serializable')
    def __copy__(self): raise TypeError('Owned actuator is not copyable')
    def __deepcopy__(self,memo): raise TypeError('Owned actuator is not copyable')

    def _read(self):
        try:
            while True:
                raw = self.process.stdout.readline(FRAME_BYTES+1)
                if not raw: raise ActuatorError('actuator.eof')
                if len(raw) > FRAME_BYTES or not raw.endswith(b'\n'): raise ActuatorError('actuator.frame_bound')
                self.frames.put(raw,timeout=1)
        except Exception as exc:
            try: self.frames.put_nowait(ActuatorError(str(exc) if isinstance(exc,ActuatorError) else 'actuator.reader_unavailable'))
            except queue.Full: pass

    def _retain(self,direction,raw):
        if self.bytes+len(raw) > TRANSCRIPT_BYTES: raise ActuatorError('actuator.transcript_bound')
        self.transcript.append((direction,raw)); self.bytes += len(raw)

    def _next(self):
        try: raw = self.frames.get(timeout=self.timeout)
        except queue.Empty as exc: raise ActuatorError('actuator.timeout') from exc
        if isinstance(raw,Exception): raise raw
        self._retain('received',raw)
        return decode(raw)

    def ready(self):
        with self.lock:
            if self.closed or self.failed: raise ActuatorError('actuator.connection_unavailable')
            if self.initial is not None: return copy.deepcopy(self.initial)
            try:
                value = self._next()
                if type(value) is not dict or set(value) != {'profile','kind','channel','source_sha256','snapshot'} or value['profile'] != PROFILE or value['kind'] != 'ready' or value['source_sha256'] != self.source or type(value['channel']) is not str or not value['channel']:
                    raise ActuatorError('actuator.ready_binding')
                self.initial, self.channel = snapshot(value['snapshot']), value['channel']
                return copy.deepcopy(self.initial)
            except Exception:
                self.failed = True; raise

    def _call(self,operation,arguments):
        with self.lock:
            try:
                self.ready()
                if self.calls >= CALLS or self.process.poll() is not None: raise ActuatorError('actuator.unavailable_or_call_bound')
                request = str(uuid.uuid4())
                raw = wire({'profile':PROFILE,'request':request,'channel':self.channel,'operation':operation,'arguments':arguments})
                if len(raw) > FRAME_BYTES or self.bytes+len(raw)+FRAME_BYTES > TRANSCRIPT_BYTES:
                    raise ActuatorError('actuator.request_bound')
                self.calls += 1; self._retain('sent',raw)
                self.process.stdin.write(raw); self.process.stdin.flush()
                reply = self._next()
                if type(reply) is not dict or set(reply) != {'profile','kind','request','ok','value'} or reply['profile'] != PROFILE or reply['kind'] != 'reply' or reply['request'] != request or type(reply['ok']) is not bool:
                    raise ActuatorError('actuator.reply_binding')
                if not reply['ok']: raise ActuatorError('actuator.remote_refusal')
                return reply['value']
            except Exception:
                self.failed = True; raise

    def read(self):
        try: return snapshot(self._call('read',{}))
        except Exception:
            self.failed=True; raise
    def append(self,document):
        if type(document) is not str or len(document.encode('utf-8')) > 16384: raise ActuatorError('actuator.document_bound')
        try: return snapshot(self._call('append',{'document':document}))
        except Exception:
            self.failed=True; raise
    def advance(self):
        value = self._call('advance',{})
        if value != {'callback_release':'observed','native_completion':'unestablished'}:
            self.failed = True; raise ActuatorError('actuator.advance_reply')
        return value
    def close_observation(self): self.closed = True
    def release_after_exit(self):
        if self.process.poll() is None: raise ActuatorError('actuator.exit_not_observed')
        self.closed = True
        for stream in (self.process.stdin,self.process.stdout,self.process.stderr):
            if stream is not None: stream.close()
        self.reader.join(timeout=5)
        if self.reader.is_alive(): raise ActuatorError('actuator.reader_not_settled')


def serve(accessor,incoming,outgoing,source_sha256,deadline):
    """Block the native return callback on explicitly supplied private streams.

    `accessor` owns actual native objects and read/append methods. No serialized
    value installs it. The original monotonic deadline is never refreshed.
    Return after exactly one observed release, without declaring native success.
    """
    if type(deadline) not in (int,float) or not math.isfinite(deadline): raise ActuatorError('actuator.deadline')
    channel = str(uuid.uuid4()); initial = snapshot(accessor.read()); appended = False
    used = 0; seen = set()
    def emit(value):
        nonlocal used
        raw = wire(value)
        if len(raw) > FRAME_BYTES or used+len(raw) > TRANSCRIPT_BYTES: raise ActuatorError('actuator.output_bound')
        used += len(raw); outgoing.write(raw); outgoing.flush()
    emit({'profile':PROFILE,'kind':'ready','channel':channel,'source_sha256':source_sha256,'snapshot':initial})
    for _ in range(CALLS):
        # Host process deadline/cleanup complements this cooperative check. A
        # blocked stdin read alone is not a native termination guarantee.
        if time.monotonic() >= deadline: raise ActuatorError('actuator.original_deadline')
        raw = incoming.readline(FRAME_BYTES+1); used += len(raw)
        if used > TRANSCRIPT_BYTES: raise ActuatorError('actuator.input_bound')
        value = decode(raw)
        if type(value) is not dict or set(value) != {'profile','request','channel','operation','arguments'} or value['profile'] != PROFILE or value['channel'] != channel or type(value['request']) is not str or not value['request'] or value['request'] in seen:
            raise ActuatorError('actuator.request_binding')
        seen.add(value['request'])
        if time.monotonic() >= deadline: raise ActuatorError('actuator.original_deadline')
        op, args = value['operation'], value['arguments']
        if op == 'read' and args == {}: result = snapshot(accessor.read())
        elif op == 'append' and type(args) is dict and set(args) == {'document'} and type(args['document']) is str and len(args['document'].encode('utf-8')) <= 16384 and not appended:
            before = snapshot(accessor.read())
            if before != initial: raise ActuatorError('actuator.before_changed')
            # Set the in-memory fence before calling the native mutation.
            appended = True; accessor.append(args['document'])
            result = snapshot(accessor.read())
            if result != {**initial,'documents':initial['documents']+[args['document']]}:
                raise ActuatorError('actuator.append_projection')
        elif op == 'advance' and args == {}:
            snapshot(accessor.read())
            emit({'profile':PROFILE,'kind':'reply','request':value['request'],'ok':True,
                'value':{'callback_release':'observed','native_completion':'unestablished'}})
            return
        else: raise ActuatorError('actuator.operation_refused')
        emit({'profile':PROFILE,'kind':'reply','request':value['request'],'ok':True,'value':result})
    raise ActuatorError('actuator.call_bound')
