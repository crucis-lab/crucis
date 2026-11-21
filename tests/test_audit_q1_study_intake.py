"""ST01 malicious/corrupt archive controls, not benchmark data."""
from dataclasses import replace
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
import zipfile
from crucis_causal.execution.model import ExecutionError
from crucis_causal.q1_study.intake import Archive,IntakeLimits
from crucis_causal.q1_study.provenance import SourcePin


class IntakeTests(unittest.TestCase):
    def archive(self, entries):
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:
            for name,raw in entries:
                info=zipfile.ZipInfo('initial');info.filename=name
                z.writestr(info,raw)
        return f.getvalue()

    def open_archive(self, raw, root, **kw):
        p=Path(root)/'fixture.zip';p.write_bytes(raw)
        return Archive(p,hashlib.md5(raw).hexdigest(),**kw)

    def test_safe_member_read_and_independent_source_pin(self):
        raw=self.archive([('sub/a.csv',b'X,Y\n1,2\n3,4\n')])
        with tempfile.TemporaryDirectory() as t,self.open_archive(raw,t) as a:
            self.assertEqual(list(a.rows('a.csv')),[('X','Y'),('1','2'),('3','4')])
            self.assertEqual(a.receipt.sha256,hashlib.sha256(raw).hexdigest())
        b=b'pinned source\n';sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        p=SourcePin('example/source','source.py','a'*40,sha,hashlib.sha256(b).hexdigest())
        self.assertIs(p.verify(b),p)
        with self.assertRaises(ExecutionError):p.verify(b+b'changed')

    def test_unsafe_members_and_ambiguous_basename_fail(self):
        for name in ('../a.csv','/a.csv','a\\b.csv','C:a.csv','nested.zip'):
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaises(ExecutionError):self.open_archive(self.archive([(name,b'x\n')]),t)
        with tempfile.TemporaryDirectory() as t,self.open_archive(self.archive([('a/x.csv',b'x\n'),('b/x.csv',b'x\n')]),t) as a:
            with self.assertRaisesRegex(ExecutionError,'ambiguous'):a.member('x.csv')

    def test_changed_archive_and_caps_fail_before_rows(self):
        raw=self.archive([('a.csv',b'X\n1\n')])
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.zip';p.write_bytes(raw)
            with self.assertRaisesRegex(ExecutionError,'changed'):Archive(p,'0'*32)
            for cap in (replace(IntakeLimits(),compressed=2),replace(IntakeLimits(),entry=1)):
                with self.assertRaises(ExecutionError):self.open_archive(raw,t,limits=cap)

    def test_malformed_csv_is_not_empty_and_read_budget_is_shared(self):
        for content in (b'X,X\n1,2\n',b'X,Y\n1\n',b'X\n\xff\n'):
            with tempfile.TemporaryDirectory() as t,self.open_archive(self.archive([('a.csv',content)]),t) as a:
                with self.assertRaises(ExecutionError):list(a.rows('a.csv'))
        raw=self.archive([('a.csv',b'X\n1\n')])
        with tempfile.TemporaryDirectory() as t,self.open_archive(raw,t,limits=replace(IntakeLimits(),expanded=5)) as a:
            list(a.rows('a.csv'))
            with self.assertRaisesRegex(ExecutionError,'read_budget'):list(a.rows('a.csv'))
