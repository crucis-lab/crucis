"""Owned physical receiver fault fixture; not Copilot, an SCM or a provider."""
import copy
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
from test_audit_execution_wire import implementation
from crucis_causal.execution import api, codec
from crucis_causal.execution.model import canonical, known, unknown
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.stage_receiver import StageAccessor, StageReceiver
from crucis_causal.execution.owned_stage_pipe import StagePipeServer, FRAME_BYTES

raw = sys.stdin.buffer.readline(FRAME_BYTES + 1)
config = codec.loads(raw, api.Limits(max_manifest_bytes=str(FRAME_BYTES)))
if set(config) != {'before', 'bounds', 'ledger', 'oracle', 'create', 'gate', 'memory_available'}:
    raise ValueError('Closed owned fixture bootstrap required')
pin = implementation(Path(__file__).read_bytes())
server = None


class Memory:
    def __init__(self): self.state = copy.deepcopy(config['before'])
    def read(self):
        if not config['memory_available']: raise RuntimeError('Destroyed memory is not a checkpoint')
        return copy.deepcopy(self.state)
    def checkpoint(self, phase):
        server.checkpoint(phase)
        # Controlled fault fixture: parent kills this exact child while blocked.
        # No recovery/replay follows from receiving an incomplete control stream.
        sys.stdin.buffer.readline(FRAME_BYTES + 1)
    def oracle(self, event):
        with Path(config['oracle']).open('ab') as f:
            f.write(canonical({'event': event}) + b'\n'); f.flush(); os.fsync(f.fileno())
    def append(self, document):
        if not config['memory_available']: raise RuntimeError('Destroyed memory is not a checkpoint')
        if config['gate'] == 'before_append': self.checkpoint('before_append')
        self.state['documents'].append(document); self.oracle('append')
        if config['gate'] == 'after_append': self.checkpoint('after_append')
    def advance(self):
        if not config['memory_available']: raise RuntimeError('Destroyed memory is not a checkpoint')
        self.oracle('advance')
    def guard(self, operation, command, before):
        # The supplied private pipe and receiver-issued live channel bind this
        # controlled peer. This does not replace the parent's actual S3 gate.
        return before == config['before']
    def clock(self): return api.ClockReading(known(config['before']['captured_at']), unknown(), api.RecordDelta())


class FaultServer(StagePipeServer):
    def _dispatch(self, value):
        if value.get('operation') == 'insert' and config['gate'] == 'after_send': memory.checkpoint('after_send')
        result = super()._dispatch(value)
        if value.get('operation') == 'insert' and config['gate'] == 'after_commit': memory.checkpoint('after_commit')
        return result


memory = Memory()
receiver = StageReceiver(config['ledger'], config['before'], config['bounds'], 'one_by_policy',
    StageAccessor(pin, supplied_callable(memory.read), supplied_callable(memory.append), supplied_callable(memory.advance)),
    supplied_callable(memory.guard), supplied_callable(memory.clock), create=config['create'])
server = FaultServer(receiver, sys.stdin.buffer, sys.stdout.buffer, pin)
server.run()
