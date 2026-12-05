"""DLV-09/10: combine exact public source snapshots, never live workspaces."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import zipfile

from verify_q1 import ROOT, git_environment, qualify_checkout


def safe_member(name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError('unsafe archive member')
    if any(p in {'.git', '.tooling', '_repo_migration'} for p in path.parts):
        raise ValueError('excluded private workspace member')
    if path.name.startswith('.env') or path.suffix in {'.key', '.pem'}:
        raise ValueError('excluded credential/config member')
    return path.as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--research', type=Path, default=ROOT.parent / 'cc-research')
    parser.add_argument('--companion', type=Path, default=ROOT.parent / 'causal-copilot-q1')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('archive already exists; choose a new --out path')
    release = json.loads((ROOT / 'provenance/q1-code-release.json').read_text(encoding='utf-8'))
    framework = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                                        text=True, env=git_environment()).strip()
    sources = [('crucis', ROOT, framework),
               ('cc-research', args.research.resolve(), release['sources']['research']['commit']),
               ('causal-copilot-q1', args.companion.resolve(), release['sources']['companion']['commit'])]
    # Qualify every checkout before writing any archive.
    for name, path, commit in sources:
        if not (path / '.git').exists():
            parser.error('packaging needs Git clones; an extracted source ZIP can be verified directly')
        required = ('tools/verify_q1.py', 'tools/package_q1.py', 'provenance/q1-code-release.json') if name == 'crucis' else ()
        qualify_checkout(path, commit, required=required)
    manifest = {'schema': 'crucis.q1.combined_source/v1', 'final_report_binding': release['final_manuscript_binding'],
                'final_report': release['final_report'],
                'snapshots': {name: commit for name, _, commit in sources}, 'members': {}}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('xb') as raw_output, zipfile.ZipFile(raw_output, 'w', zipfile.ZIP_DEFLATED) as output:
        for name, path, commit in sources:
            data = subprocess.check_output(['git', '-C', str(path), 'archive', '--format=zip', commit],
                                           env=git_environment())
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for entry in archive.infolist():
                    if entry.is_dir():
                        continue
                    member = name + '/' + safe_member(entry.filename)
                    contents = archive.read(entry)
                    saved = zipfile.ZipInfo(member, date_time=entry.date_time)
                    saved.external_attr = entry.external_attr
                    saved.create_system = entry.create_system
                    saved.compress_type = zipfile.ZIP_DEFLATED
                    output.writestr(saved, contents)
                    manifest['members'][member] = hashlib.sha256(contents).hexdigest()
        output.writestr('README.md', '# Q1 report and code snapshots\n\nUse Python 3.11+. From this extracted directory run:\n\n    python -m pip install ./crucis\n    python -B crucis/tools/verify_q1.py --out q1-verification.json\n\nExpect status passed and four checks: research calculations, report/source binding, companion reproduction and companion tests.\nStart with crucis/docs/TA_REVIEW_GUIDE.md. The final PDF and matching Overleaf source are in cc-research/docs/paper/final/releases/final-2026-12-04/. Author-supplied inputs there are preserved separately.\nEach folder contains exact committed source, without Git objects or private workspace files. Commit/member/report hashes are in MANIFEST.json. The companion covers one historical retained-graph comparison, not the whole report. Raw Native archives and provider recollection have separate access limits. Notices and AI_USE.md remain in each snapshot. Publication does not establish submission.\n')
        output.writestr('MANIFEST.json', json.dumps(manifest, indent=2)+'\n')
    print(json.dumps({'archive': str(args.out), 'members': len(manifest['members']),
                      'sha256': hashlib.sha256(args.out.read_bytes()).hexdigest(),
                      'final_report_binding': release['final_manuscript_binding']}))


if __name__ == '__main__':
    main()
