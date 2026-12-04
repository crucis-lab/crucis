"""One explicitly budgeted cold input proof, shared only at its frozen context.

No seed, native call, entropy, producer or replay occurs at import/construction.
An interrupted started proof is unknown; lookup never retries the verifier.
S3 owners remain responsible for current permission at each actual effect.
"""
import json
from pathlib import Path
import sqlite3
from contextlib import closing
from . import records

from crucis_causal.execution.qualification_control import QualificationHold,canonical,fingerprint,cap_database


def context_identity(*,emission,data_sha256,scope,checker,frontier,audience,dependencies,software,cohort=None):
    if (scope not in ('test_fixture','development_input','released_benchmark') or len(data_sha256)!=64
            or scope!='test_fixture' and cohort is None):
        raise QualificationHold('shared_proof.context_shape')
    value={'emission':emission,'cohort':cohort,'data_sha256':data_sha256,'scope':scope,'checker':checker,
        'frontier':frontier,'audience':audience,'dependencies':dependencies,'software':software}
    # Deep-copy into canonical JSON, never keep caller-owned mutable mappings.
    return json.loads(canonical(value))


class CapturedVerifier:
    """Installed production backend; it calls the unchanged core exactly once."""
    def __init__(self,emission,cohort,read_factory,commit,accepted_checker,scope,*,record_codec=records):
        self.record_codec=record_codec
        self.emission=emission;self.cohort=cohort;self.read_factory=read_factory
        self.commit=commit;self.accepted_checker=accepted_checker;self.scope=scope

    def __call__(self):
        from . import packages,supply
        read=self.read_factory()
        profile_args={} if self.record_codec is records else {'record_codec':self.record_codec}
        result=packages.verify_emission(self.emission,read,commit=self.commit,
            accepted_checker=self.accepted_checker,scope=self.scope,**profile_args)
        def qualified(ref):
            if canonical(ref)!=canonical(self.emission):raise QualificationHold('shared_proof.cohort_emission_mismatch')
            return result
        account=supply.verify_cohort(self.cohort,read,qualify_emission=qualified,scope=self.scope,**profile_args)
        if not account.closed or len(account.released)!=1 or dict(account.counts)!={'released':1}:
            raise QualificationHold('shared_proof.cohort_not_single_closed')
        return result


class SharedAdmission:
    def __init__(self,path,expected,*,current_context,verifier,control,create=False,quota=None):
        self.path=Path(path).resolve();self.expected=json.loads(canonical(expected))
        self.key=fingerprint(self.expected);self.current_context=current_context
        self.verifier=verifier;self.control=control
        self._core_backend_bound()
        if create:
            if expected.get('scope')!='test_fixture' and quota is None:
                raise QualificationHold('shared_proof.retained_quota_required')
            if quota is not None:quota.allocate(self.path.relative_to(quota.root),1048576,items=4)
            with self.path.open('xb'):pass
            with closing(sqlite3.connect(self.path)) as db,db:
                cap_database(db,1048576)
                db.execute('CREATE TABLE proof (id INTEGER PRIMARY KEY CHECK(id=1),context TEXT,state TEXT,result TEXT,reason TEXT)')
                db.execute('INSERT INTO proof VALUES (1,?,?,NULL,NULL)',(self.key,'unstarted'))

    def _core_backend_bound(self):
        expected=self.expected;verifier=self.verifier
        if expected.get('scope')!='test_fixture':
            if (not isinstance(verifier,CapturedVerifier) or canonical(verifier.emission)!=canonical(expected['emission'])
                    or canonical(verifier.cohort)!=canonical(expected.get('cohort')) or verifier.scope!=expected['scope']
                    or canonical(verifier.accepted_checker.reference)!=canonical(expected['checker']['reference'])
                    or canonical(verifier.accepted_checker.content_digest)!=canonical(expected['checker']['content_digest'])):
                raise QualificationHold('shared_proof.installed_core_backend_required')

    def _db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=3)
        try:cap_database(db,1048576);return db
        except BaseException:db.close();raise

    def _bound(self,emission,context):
        self._core_backend_bound()
        if (canonical(emission)!=canonical(self.expected['emission']) or fingerprint(context)!=self.key
                or fingerprint(self.current_context())!=self.key):raise QualificationHold('shared_proof.context_changed')

    def verify_once(self):
        self._bound(self.expected['emission'],self.expected)
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE')
            key,state,result,reason=db.execute('SELECT context,state,result,reason FROM proof WHERE id=1').fetchone()
            if key!=self.key or state!='unstarted':raise QualificationHold('shared_proof.not_fresh_reconcile_only')
            # The reservation is durable before any backend/material read.
            if self.control.reserve('cold_proof',self.key,details=self.expected)!='reserved':
                raise QualificationHold('shared_proof.prior_reservation_unknown')
            db.execute('UPDATE proof SET state=? WHERE id=1',('started_unknown',));db.execute('COMMIT')
        finally:
            if db.in_transaction:db.rollback()
            db.close()
        try:
            started=self.control.clock()
            result=self.verifier()
            if self.control.clock()-started>110*10**9:raise QualificationHold('shared_proof.result_after_work_deadline')
            self.control._change(lambda db,m,now:True)
            self._bound(self.expected['emission'],self.expected)
            if result!=(self.expected['data_sha256'],self.expected['scope']):raise QualificationHold('shared_proof.result_binding')
        except BaseException as exc:
            with closing(self._db()) as db:db.execute('UPDATE proof SET state=?,reason=? WHERE id=1',('held',type(exc).__name__))
            raise
        with closing(self._db()) as db:
            db.execute('UPDATE proof SET state=?,result=? WHERE id=1',('verified',canonical(result).decode()))
        self.control.input_proof_verified(self.key)
        return result

    def qualified(self,emission,*,context):
        self._bound(emission,context)
        with closing(self._db()) as db:row=db.execute('SELECT context,state,result FROM proof WHERE id=1').fetchone()
        if row[0]!=self.key or row[1]!='verified':raise QualificationHold('shared_proof.unresolved')
        result=tuple(json.loads(row[2]))
        if result!=(self.expected['data_sha256'],self.expected['scope']):raise QualificationHold('shared_proof.corrupt_result')
        return result

    def callback(self):
        # The exact read context is installed by the host, never loaded from a record.
        return lambda ref:self.qualified(ref,context=self.expected)

    def reconcile_verified(self):
        result=self.qualified(self.expected['emission'],context=self.expected)
        self.control.input_proof_verified(self.key)
        return result
