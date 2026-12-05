"""DLV-08/09/10: verify pinned, already obtained Q1 source snapshots offline.

Includes the bound report/source release. No clone, checkout, dependency install,
model request, or Native execution.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import time
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def git_environment():
    env = os.environ.copy()
    exact = {'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR',
             'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_PREFIX',
             'GIT_CEILING_DIRECTORIES', 'GIT_CONFIG_PARAMETERS', 'GIT_CONFIG_COUNT'}
    for name in list(env):
        if name in exact or name.startswith(('GIT_CONFIG_KEY_', 'GIT_CONFIG_VALUE_')):
            env.pop(name, None)
    return env


def qualify_checkout(path, expected=None, required=()):
    if (path / '.git').exists():
        actual = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'],
                                         text=True, env=git_environment()).strip()
        if expected is not None and actual != expected:
            raise ValueError('source revision differs from the Q1 manifest: ' + path.name)
        changed = subprocess.run(['git', '-C', str(path), 'diff', '--quiet', 'HEAD', '--'],
                                 env=git_environment())
        if changed.returncode:
            raise ValueError('tracked source differs from its commit: ' + path.name)
        for name in required:
            subprocess.run(['git', '-C', str(path), 'cat-file', '-e', 'HEAD:'+name],
                           env=git_environment(), check=True, stderr=subprocess.DEVNULL)
    else:
        # Extracted course ZIPs bind bytes through the supplied source manifest.
        manifest = json.loads((path.parent / 'MANIFEST.json').read_text(encoding='utf-8'))
        actual = manifest['snapshots'][path.name]
        if expected is not None and actual != expected:
            raise ValueError('archive revision differs from the Q1 manifest: ' + path.name)
        prefix = path.name + '/'
        members = {n: pin for n, pin in manifest['members'].items() if n.startswith(prefix)}
        if not members or any(prefix+n not in members for n in required):
            raise ValueError('archive source members are missing: ' + path.name)
        for name, pin in members.items():
            relative = PurePosixPath(name[len(prefix):])
            target = path / str(relative)
            if relative.is_absolute() or '..' in relative.parts or '\\' in name:
                raise ValueError('unsafe archive source member')
            if not target.resolve().is_relative_to(path.resolve()):
                raise ValueError('archive source escapes its snapshot')
            if hashlib.sha256(target.read_bytes()).hexdigest() != pin:
                raise ValueError('archive source bytes differ: ' + name)
    return actual


def execute_check(cwd, command):
    started = time.monotonic()
    row = {'repository': cwd.name, 'command': [sys.executable, '-I', '-B', *command],
           'timeout_seconds': 180}
    env = os.environ.copy()
    for name in ('PYTHONPATH', 'PYTHONHOME', 'CRUCIS_DATA_ROOT', 'CAUSAL_AUDIT_DATA_ROOT'):
        env.pop(name, None)
    try:
        run = subprocess.run(row['command'], cwd=cwd, capture_output=True,
                             text=True, encoding='utf-8', timeout=180, env=env)
        row.update(returncode=run.returncode, timed_out=False,
                   stdout=run.stdout, stderr=run.stderr)
    except subprocess.TimeoutExpired as error:
        def decoded(value):
            return value.decode('utf-8', errors='replace') if isinstance(value, bytes) else value or ''
        row.update(returncode=None, timed_out=True, stdout=decoded(error.stdout),
                   stderr=decoded(error.stderr))
    row['seconds'] = round(time.monotonic()-started, 3)
    return row


def materialize_snapshot(source, destination, commit, calculation_only=False):
    """Execute only committed/manifest-bound files, never unlisted local code."""
    destination.mkdir(parents=True)
    if (source / '.git').exists():
        raw = subprocess.check_output(['git', '-C', str(source), 'archive', '--format=zip', commit],
                                      env=git_environment())
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            rows = [(entry.filename, archive.read(entry)) for entry in archive.infolist()
                    if not entry.is_dir()]
    else:
        manifest = json.loads((source.parent / 'MANIFEST.json').read_text(encoding='utf-8'))
        if manifest['snapshots'][source.name] != commit:
            raise ValueError('archive identity changed before materialization')
        prefix = source.name + '/'
        rows = []
        for name, pin in manifest['members'].items():
            if not name.startswith(prefix):
                continue
            relative = name[len(prefix):]
            path = PurePosixPath(relative)
            if path.is_absolute() or '..' in path.parts or '\\' in relative:
                raise ValueError('unsafe archive source member')
            contents = (source / relative).read_bytes()
            if hashlib.sha256(contents).hexdigest() != pin:
                raise ValueError('source changed before materialization: '+name)
            rows.append((relative, contents))
    if calculation_only:
        indexed = dict(rows)
        prefix = 'docs/paper/final/'
        manifest_name = prefix + 'calculation-files.json'
        inputs = json.loads(indexed[manifest_name])['files']
        release_list = prefix+'release-files.json'
        release_inputs = json.loads(indexed[release_list])['files']
        selected = sorted(set(['tools/check_final_ci.py', manifest_name, release_list,
                               *[prefix+n for n in inputs], *release_inputs]))
        rows = [(name, indexed[name]) for name in selected]
    for name, contents in rows:
        relative = PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts or '\\' in name:
            raise ValueError('unsafe snapshot member')
        target = destination / str(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--research', type=Path, default=ROOT.parent / 'cc-research')
    parser.add_argument('--companion', type=Path, default=ROOT.parent / 'causal-copilot-q1')
    parser.add_argument('--out', type=Path, required=True, help='new receipt path; never overwritten')
    parser.add_argument('--scratch-dir', type=Path, help='optional short writable directory for Windows path limits')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('receipt already exists; choose a new --out path')
    manifest = json.loads((ROOT / 'provenance/q1-code-release.json').read_text(encoding='utf-8'))
    receipt = {'schema': 'crucis.q1.offline_verification/v1',
               'created_utc': datetime.now(timezone.utc).isoformat(),
               'scope': 'pinned portable calculations, report/source binding and companion retained-graph reproduction; not raw-source authentication or new Native execution',
               'final_manuscript_binding': manifest['final_manuscript_binding'], 'python': sys.version,
               'checks': [], 'status': 'failed', 'source_commits': {},
               'execution_inputs': 'fresh committed/manifest-only snapshots; unlisted local files excluded',
               'release_manifest_sha256': hashlib.sha256((ROOT / 'provenance/q1-code-release.json').read_bytes()).hexdigest()}
    try:
        research = args.research.resolve()
        companion = args.companion.resolve()
        receipt['source_commits']['framework'] = qualify_checkout(
            ROOT, required=('tools/verify_q1.py', 'provenance/q1-code-release.json'))
        receipt['source_commits']['research'] = qualify_checkout(research, manifest['sources']['research']['commit'])
        receipt['source_commits']['companion'] = qualify_checkout(companion, manifest['sources']['companion']['commit'])
        if args.scratch_dir:
            args.scratch_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='q1-offline-', dir=args.scratch_dir) as tmp:
            research_run = Path(tmp) / 'cc-research'
            companion_run = Path(tmp) / 'causal-copilot-q1'
            materialize_snapshot(research, research_run, receipt['source_commits']['research'], calculation_only=True)
            materialize_snapshot(companion, companion_run, receipt['source_commits']['companion'])
            descriptor = json.loads((research_run/'docs/Q1_REPORT_RELEASE.json').read_text(encoding='utf-8'))
            if descriptor['manifest_sha256'] != manifest['final_report']['manifest_sha256']:
                raise ValueError('research report manifest differs from framework release binding')
            commands = [(research_run, ['tools/check_final_ci.py']),
                        (research_run, ['tools/verify_final_report.py']),
                        (companion_run, ['run.py', 'reproduce']), (companion_run, ['run.py', 'test'])]
            for cwd, command in commands:
                row = execute_check(cwd, command)
                receipt['checks'].append(row)
                if row['returncode'] != 0:
                    raise ValueError('offline check failed: ' + ' '.join(command))
                if command == ['tools/verify_final_report.py']:
                    report = json.loads(row['stdout'])
                    if report['pdf_sha256'] != manifest['final_report']['pdf_sha256'] or report['source_zip_sha256'] != manifest['final_report']['source_zip_sha256']:
                        raise ValueError('report artifacts differ from framework release binding')
                    receipt['final_report'] = report
        receipt['status'] = 'passed'
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        receipt['error'] = str(error)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8') as stream:
        json.dump(receipt, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'status': receipt['status'], 'checks': len(receipt['checks']),
                      'scope': receipt['scope'], 'receipt': str(args.out)}))
    return 0 if receipt['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
