"""Actual finite-input controlled actor; not Copilot or a scientific result."""
import argparse,csv,hashlib,importlib.util,json,sys,time
from pathlib import Path
from types import SimpleNamespace
p=argparse.ArgumentParser(); p.add_argument('--root',required=True); p.add_argument('--repo',required=True); a=p.parse_args()
root=Path(a.root); repo=Path(a.repo)
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
actor=load('actual_control_actor',repo/'crucis_causal/execution/private_actuator.py')
native=load('actual_native_list',repo/'crucis_causal/systems/copilot_live_list.py')
raw=(root/'input.csv').read_bytes(); rows=list(csv.reader(raw.decode().splitlines())); query=(root/'query.txt').read_bytes()
if rows[0]!=['V1','V2','V3','V4','V5'] or len(rows)!=3: raise RuntimeError('Literal controlled input required')
state=SimpleNamespace(user_data=SimpleNamespace(knowledge_docs=['Controlled original text'],processed_data=SimpleNamespace(columns=rows[0])))
accessor=native.LiveKnowledgeList(state,rows[0])
(root/'actual-inputs.json').write_text(json.dumps({'input_sha256':hashlib.sha256(raw).hexdigest(),'query_sha256':hashlib.sha256(query).hexdigest(),'rows':len(rows)-1}))
def pause():
 actor.serve(accessor,sys.stdin.buffer,sys.stdout.buffer,hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),time.monotonic()+120)
pause()
(root/'actual-after.json').write_text(json.dumps({'documents':state.user_data.knowledge_docs,'callback_returned':True,'graph_product':'missing_intentionally_in_protocol_control'}))
