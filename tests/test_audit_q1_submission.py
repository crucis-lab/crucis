"""DLV-09: source qualification rejects wrong pins and modified tracked code."""
import importlib.util
import hashlib
import json
import os
from unittest.mock import patch
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('q1_verify', ROOT / 'tools/verify_q1.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SubmissionSources(unittest.TestCase):
    def test_calculation_snapshot_includes_report_closure_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);root=parent/'research';root.mkdir()
            prefix='docs/paper/final/'
            rows={prefix+'calculation-files.json':json.dumps({'files':['synthetic.json']}).encode(),
                  prefix+'release-files.json':json.dumps({'files':['tools/verify_final_report.py','docs/Q1_REPORT_RELEASE.json','report.pdf']}).encode(),
                  prefix+'synthetic.json':b'{}', 'tools/check_final_ci.py':b'# synthetic',
                  'tools/verify_final_report.py':b'# synthetic release verifier',
                  'docs/Q1_REPORT_RELEASE.json':b'{}','report.pdf':b'%PDF-synthetic',
                  'unused.py':b'raise RuntimeError("must not execute")'}
            for name,value in rows.items():
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(value)
            (parent/'MANIFEST.json').write_text(json.dumps({'snapshots':{'research':'b'*40},
                'members':{'research/'+n:hashlib.sha256(v).hexdigest() for n,v in rows.items()}}),encoding='utf-8')
            out=parent/'selected';module.materialize_snapshot(root,out,'b'*40,calculation_only=True)
            self.assertEqual((out/'report.pdf').read_bytes(),b'%PDF-synthetic')
            self.assertTrue((out/'tools/verify_final_report.py').is_file())
            self.assertFalse((out/'unused.py').exists())

    def test_archive_source_rejects_modified_or_missing_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / 'synthetic'
            root.mkdir()
            value = b'synthetic source\n'
            (root / 'source.py').write_bytes(value)
            (parent / 'MANIFEST.json').write_text(json.dumps({
                'snapshots': {'synthetic': 'a'*40},
                'members': {'synthetic/source.py': hashlib.sha256(value).hexdigest()}}), encoding='utf-8')
            self.assertEqual(module.qualify_checkout(root, 'a'*40, required=('source.py',)), 'a'*40)
            (root / 'warnings.py').write_text("raise RuntimeError('unlisted module')\n", encoding='utf-8')
            detached = parent / 'detached'
            module.materialize_snapshot(root, detached, 'a'*40)
            self.assertFalse((detached / 'warnings.py').exists())
            self.assertEqual((detached / 'source.py').read_bytes(), value)
            with self.assertRaisesRegex(ValueError, 'members are missing'):
                module.qualify_checkout(root, 'a'*40, required=('absent.py',))
            (root / 'source.py').write_bytes(b'changed\n')
            with self.assertRaisesRegex(ValueError, 'bytes differ'):
                module.qualify_checkout(root, 'a'*40)

    def test_timeout_retains_attempt_and_partial_output(self):
        timeout = subprocess.TimeoutExpired(['synthetic.py'], 180, output=b'partial', stderr=b'diagnostic')
        with patch.object(module.subprocess, 'run', side_effect=timeout):
            row = module.execute_check(Path('synthetic'), ['synthetic.py'])
        self.assertTrue(row['timed_out'])
        self.assertIsNone(row['returncode'])
        self.assertEqual(row['stdout'], 'partial')
        self.assertEqual(row['stderr'], 'diagnostic')
        self.assertEqual(row['command'][-1], 'synthetic.py')

    def test_real_checkout_pin_and_dirty_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.DEVNULL, text=True, env=module.git_environment()).strip()
            git('init', '-q')
            (root / 'synthetic.txt').write_text('synthetic fixture\n', encoding='utf-8')
            git('add', 'synthetic.txt')
            git('-c', 'user.name=Synthetic', '-c', 'user.email=synthetic@example.invalid',
                '-c', 'core.hooksPath=unused-fixture-hooks', 'commit', '-qm', 'synthetic fixture')
            commit = git('rev-parse', 'HEAD')
            with patch.dict(os.environ, {'GIT_DIR': str(root/'foreign-hook.git'), 'GIT_INDEX_FILE': str(root/'foreign-index')}):
                self.assertEqual(module.qualify_checkout(root, commit), commit)
            with self.assertRaises(subprocess.CalledProcessError):
                module.qualify_checkout(root, commit, required=('untracked-manifest.json',))
            with self.assertRaisesRegex(ValueError, 'revision differs'):
                module.qualify_checkout(root, '0' * 40)
            (root / 'synthetic.txt').write_text('changed fixture\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'tracked source differs'):
                module.qualify_checkout(root, commit)


if __name__ == '__main__':
    unittest.main()
