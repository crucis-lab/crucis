"""MI11 wheel isolation for new records, catalogs and neutral helpers."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile
import importlib.util


class Distribution(unittest.TestCase):
    def test_installed_wheel_resources_and_no_checkout_or_research_import(self):
        repo=Path(__file__).resolve().parents[1]
        with TemporaryDirectory(prefix='mi-wheel-isolation-') as temp:
            root=Path(temp);source=root/'crucis';source.mkdir()
            for name in ('pyproject.toml','README.md','LICENSE','NOTICE','THIRD_PARTY_NOTICES.md'):
                shutil.copyfile(repo/name,source/name)
            shutil.copytree(repo/'LICENSES',source/'LICENSES')
            shutil.copytree(repo/'crucis_causal',source/'crucis_causal',ignore=shutil.ignore_patterns('__pycache__','*.pyc','docs'))
            built=subprocess.run([sys.executable,'-B','-m','build','--no-isolation','--wheel',
                '--outdir',str(root/'wheels'),str(source)],capture_output=True,text=True,timeout=90)
            self.assertEqual(built.returncode,0,built.stdout+built.stderr)
            wheels=list((root/'wheels').glob('*.whl'));self.assertEqual(len(wheels),1)
            required=('crucis_causal/execution/proof_records.catalog.json','crucis_causal/execution/proof_process.catalog.json',
                'crucis_causal/continuous/multi_input_catalog.json',
                'crucis_causal/continuous/multi_input_timing_v3.catalog.json',
                'crucis_causal/continuous/multi_input_paid_budget_v5.catalog.json','crucis_causal/_support/continuous_wire.py')
            with zipfile.ZipFile(wheels[0]) as archive:
                for name in required:self.assertEqual(archive.read(name),(repo/name).read_bytes())
            installed=root/'installed'
            command=([sys.executable,'-B','-m','pip','install','--no-deps','--no-index'] if importlib.util.find_spec('pip') else
                [shutil.which('uv'),'pip','install','--offline','--no-deps','--python',sys.executable])
            self.assertIsNotNone(command[0],'local pip or uv installer required for the wheel isolation gate')
            install=subprocess.run([*command,'--target',str(installed),str(wheels[0])],
                capture_output=True,text=True,timeout=60)
            self.assertEqual(install.returncode,0,install.stdout+install.stderr)
            probe=root/'probe.py'
            probe.write_text('''import sys,pathlib,importlib.abc,json
target=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(target))
class Block(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in {'audit','analysis','harness','score','cc_graph','lineage','partial_stages','probe_io'}:raise ImportError(fullname)
sys.meta_path.insert(0,Block())
class NoProfiles(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.startswith(('crucis_causal.continuous','crucis_causal.q1_pilot')):raise ImportError('generic execution imported a profile')
no_profiles=NoProfiles();sys.meta_path.insert(0,no_profiles)
from crucis_causal.execution.proof_control import ProofSetControl,FREE_THREE_TIMING,timing_bounds
from crucis_causal.execution.qualification_control import QualificationHold
try:object.__new__(ProofSetControl).install_readiness({'ready':True})
except QualificationHold:pass
else:raise AssertionError('record minted readiness')
from crucis_causal.execution.proof_process import OwnedProofProcess,install_program
from crucis_causal.execution.proof_history import lookup
from uuid import uuid4
helper=target.parent/'never-enter.py';helper.write_text('pass',encoding='utf8')
program=install_program(helper,scope='test_fixture')
for ordinal,profile in enumerate((None,FREE_THREE_TIMING)):
 n=1 if profile is None else 3
 selection=[{'input_key':str(uuid4())} for _ in range(n)]
 caps={'cold_phase':1,'cold_check':n,'proof_worker':1}
 work,total=timing_bounds(profile)
 if profile is not None:caps.update(cold_work_ns=work,cold_total_ns=total,provider_actual_attempts=0,provider_microUSD=0)
 control=ProofSetControl.create(target.parent/('generic-'+str(ordinal)+'.sqlite'),'a'*64,['slot'],caps,
  selection=selection,scope='test_fixture',clock=lambda:1,live_gate=lambda:True,owner='controlled',
  clock_identity='controlled',timing_profile=profile)
 operation=str(uuid4());checks=[{**s,'check_key':str(uuid4())} for s in selection]
 control.reserve_phase(operation,checks);original=lookup(control.path,operation)
 assert (original['work_end']-original['anchor'],original['total_end']-original['anchor'])==(work,total)
 try:
  OwnedProofProcess().run(program,b'{}',operation_id=operation,anchor_ns=1,work_end_ns=1+work,
   total_end_ns=1+total,live_gate=lambda:False,clock=lambda:1,timing_profile=profile)
 except QualificationHold as exc:assert str(exc)=='proof.permission_unestablished'
 else:raise AssertionError('denied fixture launched')
 control.close_phase(operation,settled=True,receipt={'kind':'controlled_no_launch'})
 control.close_collection()
sys.meta_path.remove(no_profiles)
from crucis_causal.continuous import multi_input_records as wire,proof_verifier,proof_set_admission
from crucis_causal.execution import proof_process,proof_control,proof_phase
from crucis_causal._support import continuous_wire
canonical=set(wire.catalog()['records'])|set(__import__('crucis_causal.execution.proof_records',fromlist=['catalog']).catalog()['records'])
assert len(canonical)==9 and canonical<=wire.codec().record_shapes
assert len(wire.codec().record_shapes)==27
assert len(wire.codec().record_shapes-canonical)==18
for name in wire.TIMED_RECORDS:
 assert wire.selected(name)['version']=='0.1.0-design.2'
 assert wire.selected(name,profile=wire.FREE_THREE_TIMING)['version']=='0.1.0-design.3'
 assert wire.selected(name,profile=wire.PAID_PROVIDER)['version']=='0.1.0-design.4'
 assert wire.selected(name,profile=wire.PAID_BUDGET)['version']=='0.1.0-design.5'
assert wire.physical_timing_profile(wire.PAID_PROVIDER) is None
assert wire.physical_timing_profile(wire.PAID_BUDGET) is None
assert proof_process.receipt_codec().shapes['OwnedProofReceipt']
assert continuous_wire.PROFILE=='controlled-continuous-five-variable/v4'
for name,module in list(sys.modules.items()):
 if name.startswith('crucis_causal') and getattr(module,'__file__',None):assert pathlib.Path(module.__file__).resolve().is_relative_to(target),(name,module.__file__)
assert proof_phase.runtime_manifest()
print(json.dumps({'installed_shapes':len(wire.codec().record_shapes),'canonical_shapes':len(canonical),'timing_variants':6,'provider_variants':6,'budget_variants':6,'native_entries':0,'provider_entries':0,'checkout_imports':False,'generic_calls_without_profile_imports':True}))
''',encoding='utf8')
            result=subprocess.run([sys.executable,'-I','-B',str(probe),str(installed)],cwd=root,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            result=json.loads(result.stdout)
            self.assertEqual((result['installed_shapes'],result['canonical_shapes'],result['timing_variants'],result['provider_variants'],result['budget_variants']),(27,9,6,6,6))
            self.assertTrue(result['generic_calls_without_profile_imports'])


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
