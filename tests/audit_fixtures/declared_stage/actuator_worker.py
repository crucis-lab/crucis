"""Synthetic actual child for private native-actuator recovery controls only."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace

p = argparse.ArgumentParser(); p.add_argument('--gate',default='normal'); p.add_argument('--oracle',required=True)
a = p.parse_args()
root = Path(__file__).resolve().parents[3]
def load(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
actor = load('mechanical_actor',root/'crucis_causal/execution/private_actuator.py')
native = load('native_live_list',root/'crucis_causal/systems/copilot_live_list.py')
state = SimpleNamespace(user_data=SimpleNamespace(knowledge_docs=['Generated'],
    processed_data=SimpleNamespace(columns=['V1','V2','V3','V4','V5'])))
accessor = native.LiveKnowledgeList(state,state.user_data.processed_data.columns)
append = accessor.append
def audited_append(document):
    if a.gate == 'before_append':
        Path(a.oracle+'.ready').write_text('before_append')
        while True: time.sleep(.01)
    append(document)
    with Path(a.oracle).open('a') as f: f.write(json.dumps({'event':'append','document':document})+'\n')
    if a.gate == 'after_append':
        Path(a.oracle+'.ready').write_text('after_append')
        while True: time.sleep(.01)
accessor.append = audited_append
source = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
outgoing=sys.stdout.buffer
if a.gate == 'os_noise':
    log=Path(a.oracle+'.native.log').open('x',encoding='utf-8',buffering=1)
    outgoing=actor.redirect_native_output(log)
    sys.stdout=log; sys.stderr=log
    os.write(1,b'NATIVE-LIBRARY-STDOUT\n'); os.write(2,b'NATIVE-LIBRARY-STDERR\n')
if a.gate == 'wrong_pin': source = '0'*64
if a.gate == 'bad_read':
    sys.stdout.buffer.write(actor.wire({'profile':actor.PROFILE,'kind':'ready','channel':'owned-test-channel',
        'source_sha256':source,'snapshot':accessor.read()})); sys.stdout.buffer.flush()
    request=actor.decode(sys.stdin.buffer.readline(actor.FRAME_BYTES+1))
    sys.stdout.buffer.write(actor.wire({'profile':actor.PROFILE,'kind':'reply','request':request['request'],
        'ok':True,'value':{'invalid_native_read':True}})); sys.stdout.buffer.flush()
    while True: time.sleep(.01)
actor.serve(accessor,sys.stdin.buffer,outgoing,source,time.monotonic()+60)
with Path(a.oracle).open('a') as f: f.write('{"event":"callback_return"}\n')
if a.gate == 'remain_alive':
    while True: time.sleep(.01)
