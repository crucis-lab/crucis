"""Actual cooperative continuation worker; synthetic launch, no native science."""
import copy
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'tests'))
from test_audit_execution_wire import implementation
from crucis_causal.execution import api,codec
from crucis_causal.execution.model import canonical,known,unknown
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.stage_receiver import StageAccessor,StageReceiver
from crucis_causal.execution.owned_stage_pipe import StagePipeServer,FRAME_BYTES

config=codec.loads(sys.stdin.buffer.readline(FRAME_BYTES+1),api.Limits(max_manifest_bytes=str(FRAME_BYTES)))
if set(config)!={'before','bounds','ledger','oracle'}: raise ValueError('Closed fixture bootstrap required')
pin=implementation(Path(__file__).read_bytes())


class Memory:
    def __init__(self): self.state=copy.deepcopy(config['before'])
    def read(self): return copy.deepcopy(self.state)
    def event(self,label):
        with Path(config['oracle']).open('ab') as f:
            f.write(canonical({'event':label})+b'\n'); f.flush(); os.fsync(f.fileno())
    def append(self,document):
        self.state['documents'].append(document); self.event('append')
    def advance(self): self.event('advance')
    def guard(self,operation,command,before): return before==config['before']
    def clock(self): return api.ClockReading(known(config['before']['captured_at']),unknown(),api.RecordDelta())


memory=Memory()
receiver=StageReceiver(config['ledger'],config['before'],config['bounds'],'none_by_condition',
    StageAccessor(pin,supplied_callable(memory.read),supplied_callable(memory.append),supplied_callable(memory.advance)),
    supplied_callable(memory.guard),supplied_callable(memory.clock),create=True)
StagePipeServer(receiver,sys.stdin.buffer,sys.stdout.buffer,pin).run()
