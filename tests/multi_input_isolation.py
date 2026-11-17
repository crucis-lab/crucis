"""Keep MI fixture accounting separate from the earlier CF process budget.

The standard full runner still reports every original test identity. One fresh
ordinary test process executes the complete discovered MI batch, with unchanged
64-derivation/128-check guards. Focused MI invocations already have that scope
and run directly. No production dispatcher or scientific limit changes.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
CHILD='CRUCIS_MI_TEST_PROCESS'


def leaves(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):yield from leaves(item)
        else:yield item


def sources():
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for directory in ('crucis_causal','tests') for p in sorted((ROOT/directory).rglob('*'))
        if p.is_file() and p.suffix in ('.py','.json') and '__pycache__' not in p.parts}


class ChildError(Exception):pass


class Batch:
    def __init__(self):self.expected=set();self.reply=None;self.error=None;self.receipt_root=None
    def execute(self):
        if self.reply is not None:return self.reply
        if self.error is not None:raise ChildError(self.error)
        self.error='Original MI test-process attempt consumed; no replacement attempt'
        from continuous_numeric_case import counts
        parent_before=dict(counts)
        target=Path(tempfile.mkdtemp(prefix='mi-test-receipt-'))
        self.receipt_root=str(target)
        request=target/'request.json';reply=target/'reply.json'
        request.write_text(json.dumps(sorted(self.expected))+'\n',encoding='utf8')
        env=os.environ.copy();env[CHILD]='1';env['PYTHONDONTWRITEBYTECODE']='1'
        env.pop('PYTHONPATH',None)
        with (target/'process.log').open('wb') as log:
            process=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--child',str(request),str(reply)],
                cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        if parent_before!=counts:raise ChildError('MI isolation changed the parent fixture account')
        if process.returncode or not reply.is_file() or reply.stat().st_size>16*1048576:
            raise ChildError('MI fixture child failed; inspect '+str(target))
        value=json.loads(reply.read_bytes())
        (target/'host.json').write_text(json.dumps({'parent_fixture_counts_before':parent_before,
            'parent_fixture_counts_after':dict(counts),'child_fixture_counts':value['fixture_counts'],
            'child_receipt_sha256':hashlib.sha256(reply.read_bytes()).hexdigest(),
            'one_attempt':True,'caps_unchanged':{'derivations':64,'full_checks':128}},indent=2)+'\n',encoding='utf8')
        if (not value['scope_valid'] or not value['source_stable']
                or set(value['results'])!=self.expected or len(value['started'])!=len(self.expected)
                or set(value['started'])!=self.expected):
            raise ChildError('MI fixture scope/source mismatch; inspect '+str(target))
        self.reply=value
        return value


_CURRENT=Batch()


class IsolatedCase(unittest.TestCase):
    def __init__(self,original,batch):
        super().__init__('runTest');self.original=original;self.batch=batch
    def id(self):return self.original.id()
    def __str__(self):return str(self.original)
    def shortDescription(self):return self.original.shortDescription()
    def runTest(self):
        row=self.batch.execute()['results'][self.id()]
        if row['state']=='skipped':self.skipTest(row['detail'])
        if row['state']=='failed':raise self.failureException(row['detail'])
        if row['state']=='error':raise ChildError(row['detail'])
        self.assertEqual(row['state'],'passed',row)


def load_tests(loader,standard,pattern):
    global _CURRENT
    if os.environ.get(CHILD)=='1' or pattern not in ('test_audit_*.py','test*.py','test_*.py'):return standard
    cases=list(leaves(standard));ids={case.id() for case in cases}
    # A new full discovery receives a fresh account; no second run reuses a pass.
    if ids&_CURRENT.expected:_CURRENT=Batch()
    _CURRENT.expected.update(ids)
    return unittest.TestSuite(IsolatedCase(case,_CURRENT) for case in cases)


class ObservedResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.started=[];self.rows={}
    def startTest(self,test):
        super().startTest(test);self.started.append(test.id());self.rows[test.id()]={'state':'running','detail':''}
    def addSuccess(self,test):
        super().addSuccess(test);self.rows[test.id()]={'state':'passed','detail':''}
    def addSkip(self,test,reason):
        super().addSkip(test,reason);self.rows[test.id()]={'state':'skipped','detail':reason}
    def addFailure(self,test,error):
        super().addFailure(test,error);self.rows[test.id()]={'state':'failed','detail':self._exc_info_to_string(error,test)}
    def addError(self,test,error):
        super().addError(test,error);self.rows[test.id()]={'state':'error','detail':self._exc_info_to_string(error,test)}
    def addSubTest(self,test,subtest,error):
        super().addSubTest(test,subtest,error)
        if error is not None:
            row=self.rows[test.id()];row['state']='failed' if issubclass(error[0],test.failureException) else 'error'
            row['detail']+=str(subtest)+'\n'+self._exc_info_to_string(error,test)


def child(request,reply):
    if os.environ.get(CHILD)!='1':raise RuntimeError('Explicit child invocation required')
    sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
    if os.environ.get('CRUCIS_TEST_TEMP'):tempfile.tempdir=os.environ['CRUCIS_TEST_TEMP']
    before=sources();expected=json.loads(Path(request).read_bytes())
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_audit_multi_input_*.py')
    discovered=[case.id() for case in leaves(suite)]
    if len(discovered)!=len(set(discovered)) or set(discovered)!=set(expected):raise RuntimeError('Closed MI test scope mismatch before execution')
    with Path(reply).with_suffix('.log').open('w',encoding='utf8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2,resultclass=ObservedResult).run(suite)
    from continuous_numeric_case import counts
    value={'scope':'ordinary multi-input controlled fixture process','expected':expected,'started':result.started,
        'results':result.rows,'fixture_counts':dict(counts),'fixture_caps':{'derivations':64,'full_checks':128},
        'source_manifest':before,'source_stable':before==sources(),
        'scope_valid':len(result.started)==len(set(result.started))==len(expected) and set(result.started)==set(expected)
            and counts['derivations']<=64 and counts['full_checks']<=128,
        'ok':result.wasSuccessful(),'native_application':False,'provider_request':False}
    Path(reply).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    if len(sys.argv)!=4 or sys.argv[1]!='--child':raise SystemExit('Fixed --child request reply invocation required')
    child(sys.argv[2],sys.argv[3])
