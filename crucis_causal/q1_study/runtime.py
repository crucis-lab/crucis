"""Durable before-entry ceilings for installed cooperative physical wrappers.

Not hostile-code isolation or a replacement for S3/live owner/clock admission.
An entry records possible work even if the wrapper crashes before its call.
"""
from dataclasses import dataclass,asdict
import json
from pathlib import Path
import sqlite3
from crucis_causal.execution.model import ExecutionError,canonical


@dataclass(frozen=True)
class Envelope:
    profile: str
    purpose: str
    requests: int
    fits: int
    completion_tokens: int
    new_send_ns: int
    collection_ns: int
    total_ns: int
    cleanup_ns: int
    bytes: int
    def __post_init__(self):
        if (not self.profile or self.purpose not in ('controlled_fixture','main_study') or
            any(type(v)is not int or v<0 for k,v in asdict(self).items() if k not in ('profile','purpose')) or
            not 0<self.new_send_ns<=self.collection_ns<=self.total_ns or self.cleanup_ns>self.total_ns or
            not self.completion_tokens or not self.bytes):raise ExecutionError('study.runtime_envelope')


APPLICATION=1129464659
class Counter:
    def __init__(self,path):
        self.path=Path(path).resolve()
        if str(self.path).startswith('\\\\'):raise ExecutionError('study.local_counter_required')
    def _db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,timeout=2,isolation_level=None)
        db.execute('PRAGMA synchronous=FULL')
        if db.execute('PRAGMA application_id').fetchone()[0]!=APPLICATION:
            db.close();raise ExecutionError('study.counter_identity')
        return db
    @classmethod
    def create(cls,path,envelope):
        if not isinstance(envelope,Envelope):raise ExecutionError('study.runtime_envelope')
        value=cls(path)
        with value.path.open('xb'):pass
        db=sqlite3.connect(value.path,isolation_level=None)
        try:
            db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA journal_mode=DELETE')
            db.execute('PRAGMA application_id='+str(APPLICATION));db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE profile(value BLOB NOT NULL)');db.execute('INSERT INTO profile VALUES(?)',(canonical(asdict(envelope)),))
            db.execute('CREATE TABLE entries(key TEXT PRIMARY KEY,kind TEXT NOT NULL,quantity INTEGER NOT NULL,elapsed INTEGER NOT NULL)')
            db.execute('COMMIT')
        finally:db.close()
        return value
    def enter(self,key,kind,quantity,elapsed_ns,*,envelope):
        if (not isinstance(key,str) or not 1<=len(key)<=128 or kind not in ('requests','fits','bytes') or
            type(quantity)is not int or quantity<1 or type(elapsed_ns)is not int or elapsed_ns<0):
            raise ExecutionError('study.counter_request')
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE')
            if bytes(db.execute('SELECT value FROM profile').fetchone()[0])!=canonical(asdict(envelope)):
                raise ExecutionError('study.counter_profile_changed')
            if db.execute('SELECT 1 FROM entries WHERE key=?',(key,)).fetchone():raise ExecutionError('study.entry_requires_reconciliation')
            deadline=envelope.new_send_ns if kind in ('requests','fits') else envelope.collection_ns
            if elapsed_ns>=deadline:raise ExecutionError('study.physical_deadline')
            used=db.execute('SELECT COALESCE(SUM(quantity),0) FROM entries WHERE kind=?',(kind,)).fetchone()[0]
            if used+quantity>getattr(envelope,kind):raise ExecutionError('study.physical_ceiling')
            db.execute('INSERT INTO entries VALUES(?,?,?,?)',(key,kind,quantity,elapsed_ns));db.execute('COMMIT')
            return {'key':key,'kind':kind,'quantity':quantity,'meaning':'possible entry, not proven completion'}
        finally:
            if db.in_transaction:db.rollback()
            db.close()
    def snapshot(self):
        db=self._db()
        try:return tuple(db.execute('SELECT key,kind,quantity,elapsed FROM entries ORDER BY rowid'))
        finally:db.close()
