"""Inspect built distributions and probe the installed wheel without checkout imports.

Tickets: DLV-09, DLV-10. No data downloads, native model execution or API calls.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_EXAMPLES = {
    'crucis_causal/docs/system-connections-sc1-example-2026-11-01.json',
    'crucis_causal/docs/subsystem2-review-traceability-2026-11-02.json',
    'crucis_causal/docs/subsystem3-methodology-index-2026-11-03.json',
}


def check_names(names, *, source):
    for name in names:
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or '\\' in name:
            raise ValueError('Unsafe distribution path: ' + name)
        if name.startswith('crucis/'):
            raise ValueError('Old conflicting import namespace in distribution: ' + name)
        if 'crucis_causal/docs/' in name and (not source or name not in SOURCE_EXAMPLES):
            raise ValueError('Development planning document in distribution: ' + name)
        if any(p in path.parts for p in ('external', 'runs', 'sealed', '.git', '__pycache__')):
            raise ValueError('Excluded material in distribution: ' + name)
        if path.name.startswith('.env') or path.name == 'SECRET_seeds.json' or path.suffix in ('.key', '.pem', '.pyc'):
            raise ValueError('Excluded material in distribution: ' + name)


PROBE = r'''
import hashlib, importlib.abc, json, pathlib, sys
checkout = pathlib.Path(sys.argv[1]).resolve()
installed_root = sys.argv[2]
expected = json.loads(pathlib.Path(sys.argv[3]).read_bytes())
if installed_root:
    sys.path.insert(0, installed_root)
class BlockResearch(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'analysis','audit','harness','score','cc_graph','lineage','partial_stages','probe_io'}:
            raise ImportError('Research import forbidden: '+fullname)
sys.meta_path.insert(0, BlockResearch())
import crucis_causal
from crucis_causal.connections.schema import schema as sc1
from crucis_causal.experiments.schema import schema as sc2
from crucis_causal.execution.schema import _schema as sc3, _catalog as c3
from crucis_causal.execution.core import Core
from crucis_causal.measurement.codec import _validators as s4_validators
from crucis_causal.finding.codec import _validators as s5_validators
from crucis_causal.reporting.codec import _validator as s6_validator
from crucis_causal.core.graph import Graph
from crucis_causal.core.adapter import names
import crucis_causal.systems
module = pathlib.Path(crucis_causal.__file__).resolve()
assert not module.is_relative_to(checkout), 'Imported the source checkout'
if installed_root:
    assert module.is_relative_to(pathlib.Path(installed_root).resolve()), 'Did not import the explicit wheel installation'
assert sc3() and len(c3()['core_payloads']) == 38 and len(c3()['operations']) == 31 and Core()
assert sc1() and sc2() and Graph.from_edges(2, [(0,1)]).n == 2
assert s4_validators() and s5_validators() and s6_validator('envelope')
assert len(names()) == 8
base = module.parent.parent
for rel, sha in expected.items():
    assert hashlib.sha256((base/rel).read_bytes()).hexdigest() == sha, 'Installed bytes differ: '+rel
print(json.dumps({'module':str(module),'schemas':'pass','toy_graph':'pass','adapters':len(names()),
                  'runtime_files_verified':len(expected),'research_imports_blocked':True}))
'''


def run(dist_dir, installed_root=None):
    wheels = list(dist_dir.glob('*.whl'))
    sdists = list(dist_dir.glob('*.tar.gz'))
    if len(wheels) != 1 or len(sdists) != 1:
        raise ValueError('Expected exactly one wheel and one source distribution')
    with zipfile.ZipFile(wheels[0]) as archive:
        wheel_names = [i.filename for i in archive.infolist() if not i.is_dir()]
        check_names(wheel_names, source=False)
        for required in ('crucis_causal/connections/sc1.schema.json','crucis_causal/experiments/catalog.json',
                         'crucis_causal/measurement/wire.schema.json', 'crucis_causal/finding/wire.schema.json'):
            json.loads(archive.read(required))
        if not any(n.endswith('/licenses/LICENSES/NOTEARS-Apache-2.0.txt') for n in wheel_names):
            raise ValueError('Wheel is missing retained NOTEARS license')
        if not any(n.endswith('/licenses/THIRD_PARTY_NOTICES.md') for n in wheel_names):
            raise ValueError('Wheel is missing third-party attribution')
        for legal in ('LICENSE','NOTICE'):
            if not any(n.endswith('/licenses/'+legal) for n in wheel_names):
                raise ValueError('Wheel is missing project '+legal)
        expected = {n:hashlib.sha256(archive.read(n)).hexdigest() for n in wheel_names if n.startswith('crucis_causal/')}
    with tarfile.open(sdists[0], 'r:gz') as archive:
        source_names = [str(PurePosixPath(m.name).relative_to(PurePosixPath(m.name).parts[0]))
                        for m in archive.getmembers() if m.isfile()]
        check_names(source_names, source=True)
        if not SOURCE_EXAMPLES.issubset(source_names):
            raise ValueError('Source distribution lacks technical examples needed by tests')
        for required in ('tests/audit_fixtures/sc1/h1.json','tests/audit_fixtures/sc2/manifest.json',
                         'tests/fixtures/s4-wire/graph.json','tests/fixtures/s5-wire/held.json',
                         'tests/fixtures/s6-wire/private-a2.json',
                         'LICENSES/NOTEARS-Apache-2.0.txt','THIRD_PARTY_NOTICES.md',
                         'tests/data/continuous/pcg64-testset-1.csv',
                         'tests/data/continuous/pcg64-testset-2.csv',
                         'tests/data/continuous/NOTICE.md','tests/data/continuous/LICENSE.txt',
                         'AI_USE.md','docs/Q1_SUBMISSION.md','docs/Q1_REPRODUCIBILITY.md',
                         'provenance/q1-code-release.json'):
            if required not in source_names:
                raise ValueError('Source distribution lacks '+required)
        for name,expected_pin in {
            'tests/data/continuous/pcg64-testset-1.csv':'c41d340e99271944d30b10ebf4be9a368f47b3eb1fcc431b5124b8b75d534df1',
            'tests/data/continuous/pcg64-testset-2.csv':'3537734cabc6d94eff5b253f228414b4ccd4de412f0c7dfd0a09d1e95ce14e4c'}.items():
            member=next(m for m in archive.getmembers() if m.name.endswith('/'+name))
            if hashlib.sha256(archive.extractfile(member).read()).hexdigest()!=expected_pin:
                raise ValueError('Changed public test-vector bytes: '+name)
    with tempfile.TemporaryDirectory(prefix='crucis-sdist-numeric-') as scratch:
        unpacked = Path(scratch) / 'source'
        unpacked.mkdir()
        with tarfile.open(sdists[0], 'r:gz') as source_archive:
            for member in source_archive.getmembers():
                if not member.isfile():
                    continue
                rel = PurePosixPath(member.name).relative_to(PurePosixPath(member.name).parts[0])
                target = unpacked / str(rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source_archive.extractfile(member).read())
        vector_receipt = Path(scratch) / 'numeric-tests.json'
        subprocess.run([sys.executable, '-B', 'tests/run_tests.py', '--pattern',
                        'test_audit_continuous_numeric.py', '--out', str(vector_receipt)],
                       cwd=unpacked, check=True, stdout=subprocess.DEVNULL)
        numeric_tests = json.loads(vector_receipt.read_text(encoding='utf-8'))
    installed_root = str(installed_root.resolve()) if installed_root else ''
    with tempfile.TemporaryDirectory(prefix='crucis-wheel-probe-') as scratch:
        expected_file = Path(scratch) / 'wheel-hashes.json'
        expected_file.write_text(json.dumps(expected), encoding='utf-8')
        probe = subprocess.run([sys.executable,'-I','-B','-c',PROBE,str(ROOT),installed_root,str(expected_file)],
                               cwd=scratch,capture_output=True,text=True,check=True)
        installed = json.loads(probe.stdout)
        for module in ('crucis_causal','crucis_causal.connections','crucis_causal.experiments',
                       'crucis_causal.execution','crucis_causal.measurement','crucis_causal.finding',
                       'crucis_causal.reporting'):
            command = 'import sys,runpy; '
            if installed_root:
                command += 'sys.path.insert(0,'+repr(installed_root)+'); '
            command += 'sys.argv=['+repr(module)+',"--help"]; runpy.run_module('+repr(module)+',run_name="__main__")'
            subprocess.run([sys.executable,'-I','-B','-c',command],cwd=scratch,check=True,stdout=subprocess.DEVNULL)
    return {'tickets':['DLV-09','DLV-10'],'utc':datetime.now(timezone.utc).isoformat(),
            'wheel':{'file':wheels[0].name,'sha256':hashlib.sha256(wheels[0].read_bytes()).hexdigest(),'files':len(wheel_names)},
            'sdist':{'file':sdists[0].name,'sha256':hashlib.sha256(sdists[0].read_bytes()).hexdigest(),'files':len(source_names)},
            'sdist_numeric_tests':numeric_tests,'installed':installed,'isolated_cli':'pass','api_spend':False,'pass':True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dist-dir',type=Path,required=True)
    parser.add_argument('--installed-root',type=Path,help='Explicit wheel installation directory, never a source checkout')
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    receipt = run(args.dist_dir,args.installed_root)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt))
