"""Durable outer ceilings for a cooperative local qualification window.

These controls grant no native authority and implement no launcher. Installed S3
owners/drivers still authorize every effect. Unknown effects consume capacity;
reopening/takeover never renews time, reservations or original effect identities.
"""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from contextlib import closing


class QualificationHold(RuntimeError): pass


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def fingerprint(value):return hashlib.sha256(canonical(value)).hexdigest()


def cap_database(db,capacity):
    if type(capacity) is not int or capacity<131072:raise QualificationHold('window.database_capacity')
    if db.execute('PRAGMA journal_mode=DELETE').fetchone()[0].lower()!='delete':raise QualificationHold('window.database_journal')
    db.execute('PRAGMA synchronous=FULL')
    page=db.execute('PRAGMA page_size').fetchone()[0]
    # Main plus rollback journal, with explicit header/sidecar headroom.
    maximum=(capacity-65536)//(2*page)
    if db.execute('PRAGMA page_count').fetchone()[0]>maximum:raise QualificationHold('window.database_already_oversize')
    if db.execute('PRAGMA max_page_count='+str(maximum)).fetchone()[0]!=maximum:raise QualificationHold('window.database_cap')


class WindowControl:
    def __init__(self,path,*,clock,live_gate,owner):
        self.path=Path(path).resolve();self.clock=clock;self.live_gate=live_gate;self.owner=owner
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True)) as db:
            self.epoch=self._meta(db)['epoch']

    @classmethod
    def create(cls,path,manifest,slots,caps,*,clock,live_gate,owner,clock_identity,
            execution_scope='controlled_fixture',expected_proof=None):
        if (len(manifest)!=64 or not 1<=len(slots)<=8 or len(set(slots))!=len(slots)
                or any(type(v) is not int or v<0 for v in caps.values())):raise QualificationHold('window.explicit_envelope')
        if execution_scope not in ('controlled_fixture','development_input') or (execution_scope=='development_input' and not expected_proof):
            raise QualificationHold('window.input_proof_identity_required')
        if live_gate() is not True:raise QualificationHold('window.permission')
        path=Path(path).resolve();path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb'):pass
        start=clock()
        if type(start) is not int or start<0:raise QualificationHold('window.monotonic_clock')
        with closing(sqlite3.connect(path)) as db,db:
            cap_database(db,4*1048576)
            db.execute('CREATE TABLE meta (key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            values={'manifest':manifest,'owner':owner,'epoch':0,'start':start,'last':start,
                'clock_identity':clock_identity,'active_ns':5100*10**9,'total_ns':6300*10**9,'held':False,'closed':False}
            values.update(execution_scope=execution_scope,expected_proof=expected_proof,proof_state='unverified')
            db.executemany('INSERT INTO meta VALUES (?,?)',[(k,json.dumps(v)) for k,v in values.items()])
            db.execute('CREATE TABLE slots (ordinal INTEGER PRIMARY KEY,id TEXT UNIQUE,state TEXT,started INTEGER)')
            db.executemany('INSERT INTO slots VALUES (?,?,?,NULL)',[(i,s,'undispatched') for i,s in enumerate(slots)])
            db.execute('CREATE TABLE caps (id TEXT PRIMARY KEY,maximum INTEGER)')
            db.executemany('INSERT INTO caps VALUES (?,?)',caps.items())
            db.execute('CREATE TABLE reservations (identity TEXT PRIMARY KEY,category TEXT,quantity INTEGER,details TEXT)')
            db.execute('CREATE TABLE effects (slot TEXT,kind TEXT,identity TEXT UNIQUE,state TEXT,receipt TEXT,PRIMARY KEY(slot,kind))')
            db.execute('CREATE TABLE history (ordinal INTEGER PRIMARY KEY,event TEXT,details TEXT)')
            # Native-profile caps include the control DB and rollback sidecars.
            if 'window.data.bytes' in caps:
                for prefix in ('window','shared','shared.metadata'):
                    for unit,quantity in (('bytes',4*1048576),('items',4)):
                        category=prefix+'.data.'+unit
                        if caps.get(category,0)<quantity:raise QualificationHold('window.control_database_reservation')
                        db.execute('INSERT INTO reservations VALUES (?,?,?,?)',('control-database/'+category,category,quantity,'null'))
        return cls(path,clock=clock,live_gate=live_gate,owner=owner)

    def _db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,timeout=3,isolation_level=None)
        try:cap_database(db,4*1048576)
        except BaseException:db.close();raise
        return db

    @staticmethod
    def _meta(db):return {k:json.loads(v) for k,v in db.execute('SELECT key,value FROM meta')}
    @staticmethod
    def _set(db,key,value):db.execute('UPDATE meta SET value=? WHERE key=?',(json.dumps(value),key))

    def _check(self,db,active,owner=None,epoch=None):
        m=self._meta(db);now=self.clock()
        if (self.live_gate() is not True or m['owner']!=(self.owner if owner is None else owner)
                or m['epoch']!=(self.epoch if epoch is None else epoch)):raise QualificationHold('window.permission_or_epoch')
        if type(now) is not int or now<m['last']:raise QualificationHold('window.monotonic_regression')
        if m['closed'] or now-m['start']>=m['total_ns']:raise QualificationHold('window.original_deadline')
        if active and (m['held'] or now-m['start']>=m['active_ns']):raise QualificationHold('window.active_closed')
        self._set(db,'last',now)
        return m,now

    def _change(self,fn,*,active=True,owner_after=None):
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE');m,now=self._check(db,active)
            result=fn(db,m,now)
            self._check(db,active,owner_after,self.epoch+1 if owner_after is not None else None);db.execute('COMMIT');return result
        finally:
            if db.in_transaction:db.rollback()
            db.close()

    def reserve(self,category,identity,quantity=1,details=None,*,reconciliation=False):
        if type(quantity) is not int or quantity<0 or not identity:raise QualificationHold('window.reservation_shape')
        body=canonical(details).decode()
        def change(db,m,now):
            old=db.execute('SELECT category,quantity,details FROM reservations WHERE identity=?',(identity,)).fetchone()
            if old:
                if old!=(category,quantity,body):raise QualificationHold('window.reservation_identity_conflict')
                return 'existing_reservation_not_new_effect'
            cap=db.execute('SELECT maximum FROM caps WHERE id=?',(category,)).fetchone()
            used=db.execute('SELECT COALESCE(SUM(quantity),0) FROM reservations WHERE category=?',(category,)).fetchone()[0]
            if cap is None or used+quantity>cap[0]:raise QualificationHold('window.reservation_cap')
            db.execute('INSERT INTO reservations VALUES (?,?,?,?)',(identity,category,quantity,body));return 'reserved'
        if reconciliation and '.terminal.' not in category:raise QualificationHold('window.reconciliation_category')
        return self._change(change,active=not reconciliation)

    def begin_slot(self,slot):
        def change(db,m,now):
            if m['execution_scope']=='development_input' and m['proof_state']!='verified':
                raise QualificationHold('window.input_proof_unverified')
            row=db.execute('SELECT ordinal,state FROM slots WHERE id=?',(slot,)).fetchone()
            if row is None or row[1]!='undispatched':raise QualificationHold('window.slot_already_entered')
            if any(s!='complete' for s, in db.execute('SELECT state FROM slots WHERE ordinal<?',(row[0],))):
                raise QualificationHold('window.predecessor_not_closed')
            if now-m['start']+600*10**9>m['active_ns']:raise QualificationHold('window.full_slot_reservation_missing')
            db.execute('UPDATE slots SET state=?,started=? WHERE id=?',('active',now,slot));return row[0]
        return self._change(change)

    def input_proof_verified(self,context_sha256):
        def change(db,m,now):
            if m['expected_proof'] is not None and m['expected_proof']!=context_sha256:
                raise QualificationHold('window.input_proof_context')
            if db.execute('SELECT COUNT(*) FROM reservations WHERE category=?',('cold_proof',)).fetchone()[0]!=1:
                raise QualificationHold('window.input_proof_reservation')
            self._set(db,'proof_state','verified')
        return self._change(change)

    def intend(self,slot,kind,identity):
        if kind not in ('create','start','append','cancel','cleanup'):raise QualificationHold('window.effect_kind')
        def change(db,m,now):
            row=db.execute('SELECT state,started FROM slots WHERE id=?',(slot,)).fetchone()
            allowed=('active','unknown','held') if kind in ('cancel','cleanup') else ('active','unknown')
            if row is None or row[0] not in allowed:raise QualificationHold('window.inactive_slot')
            limit=600 if kind in ('cancel','cleanup') else 480
            if now-row[1]>=limit*10**9:raise QualificationHold('window.slot_effect_deadline')
            old=db.execute('SELECT identity FROM effects WHERE slot=? AND kind=?',(slot,kind)).fetchone()
            if old:
                if old[0]!=identity:raise QualificationHold('window.original_effect_identity')
                return 'reconcile_original'
            if row[0]!='active' and kind not in ('cancel','cleanup'):raise QualificationHold('window.unknown_slot')
            db.execute('INSERT INTO effects VALUES (?,?,?,?,NULL)',(slot,kind,identity,'unknown'));return 'first_intent'
        return self._change(change,active=kind not in ('cancel','cleanup'))

    def observe(self,identity,state,receipt):
        if state not in ('observed','unknown') or not receipt:raise QualificationHold('window.effect_observation')
        def change(db,m,now):
            old=db.execute('SELECT slot,state,receipt FROM effects WHERE identity=?',(identity,)).fetchone()
            if old is None:raise QualificationHold('window.unknown_effect_identity')
            db.execute('INSERT INTO history(event,details) VALUES (?,?)',('effect_observation',canonical([identity,state,receipt]).decode()))
            if old[1]=='observed' and state=='observed' and old[2]!=receipt:
                self._set(db,'held',True);db.execute('UPDATE effects SET state=? WHERE identity=?',('disputed',identity));return 'disputed'
            if old[1]=='disputed':return 'disputed'
            if state=='observed':db.execute('UPDATE effects SET state=?,receipt=? WHERE identity=?',(state,receipt,identity))
            return state
        return self._change(change,active=False)

    def close_slot(self,slot,*,gates,process_reaped,container_removed,collection_closed):
        complete=(set(gates)=={'G2','G3','G4','G5','G6'} and all(v is True for v in gates.values())
            and process_reaped is True and container_removed is True and collection_closed is True)
        def change(db,m,now):
            row=db.execute('SELECT state FROM slots WHERE id=?',(slot,)).fetchone()
            if row is None or row[0] not in ('active','unknown','held'):raise QualificationHold('window.slot_close_identity')
            unresolved=db.execute('SELECT COUNT(*) FROM effects WHERE slot=? AND state!=?',(slot,'observed')).fetchone()[0]
            state='complete' if complete and not unresolved else 'held' if not unresolved else 'unknown'
            db.execute('UPDATE slots SET state=? WHERE id=?',(state,slot))
            if state!='complete':self._set(db,'held',True)
            db.execute('INSERT INTO history(event,details) VALUES (?,?)',('slot_closed',canonical([slot,state,gates,process_reaped,container_removed,collection_closed]).decode()))
            return state
        return self._change(change,active=False)

    def takeover(self,new_owner,*,expected_owner,expected_clock_identity):
        def change(db,m,now):
            if m['owner']!=expected_owner or m['clock_identity']!=expected_clock_identity or not new_owner:
                raise QualificationHold('window.takeover_evidence')
            self._set(db,'owner',new_owner);self._set(db,'epoch',m['epoch']+1)
            return m['epoch']+1
        return self._change(change,active=False,owner_after=new_owner)

    def inspect(self):
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True)) as db:
            return {'meta':self._meta(db),'slots':db.execute('SELECT id,state,started FROM slots ORDER BY ordinal').fetchall(),
                'used':dict(db.execute('SELECT category,SUM(quantity) FROM reservations GROUP BY category')),
                'effects':db.execute('SELECT slot,kind,identity,state,receipt FROM effects').fetchall()}

    def close_collection(self):
        """Stop this observer, including at/after deadline; terminate no native job."""
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE');m=self._meta(db)
            if m['owner']!=self.owner or m['epoch']!=self.epoch:raise QualificationHold('window.permission_or_epoch')
            if not m['closed']:
                db.execute('INSERT INTO history(event,details) VALUES (?,?)',('collection_closed',canonical(
                    {'observed_clock':self.clock(),'original_start':m['start'],'native_termination_inferred':False}).decode()))
                self._set(db,'closed',True)
            db.execute('COMMIT')
        finally:
            if db.in_transaction:db.rollback()
            db.close()
        return self.inspect()


class RetainedStore:
    """Precharged, append-only capture. Not a quota for arbitrary native writes."""
    def __init__(self,root,control,partition):
        self.root=Path(root).resolve();self.control=control;self.partition=partition

    def _path(self,relative):
        relative=Path(relative)
        path=(self.root/relative).resolve()
        if relative.is_absolute() or '..' in relative.parts or not path.is_relative_to(self.root) or path==self.root:
            raise QualificationHold('window.retained_path')
        return path

    def allocate(self,relative,byte_count,*,items=1,terminal=False):
        if type(byte_count) is not int or byte_count<0 or type(items) is not int or items<1:
            raise QualificationHold('window.capture_allocation')
        path=self._path(relative)
        if path.exists():raise QualificationHold('window.capture_exists_reconcile_only')
        ident=self.partition+'/'+Path(relative).as_posix()
        category=self.partition+('.terminal.' if terminal else '.data.')
        if self.control.reserve(category+'items',ident+'/item',items,reconciliation=terminal)!='reserved':
            raise QualificationHold('window.capture_intent_exists_reconcile_only')
        self.control.reserve(category+'bytes',ident+'/bytes',byte_count,reconciliation=terminal)
        for prefix in (self.partition.split('.')[0],'window'):
            group=prefix+('.terminal.' if terminal else '.data.')
            self.control.reserve(group+'items',ident+'/'+prefix+'/items',items,reconciliation=terminal)
            self.control.reserve(group+'bytes',ident+'/'+prefix+'/bytes',byte_count,reconciliation=terminal)
        return path

    def write(self,relative,raw,*,terminal=False):
        if type(raw) is not bytes or len(raw)>16*1048576:raise QualificationHold('window.retained_item')
        path=self.allocate(relative,len(raw),terminal=terminal)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        return {'path':Path(relative).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

    def census(self,*,items,capacity,one_item):
        paths=[]
        for p in self.root.rglob('*'):
            if p.is_symlink():raise QualificationHold('window.retained_symlink')
            if p.is_file():paths.append(p)
        sizes=[p.stat().st_size for p in paths]
        if len(paths)>items or sum(sizes)>capacity or max(sizes,default=0)>one_item:
            raise QualificationHold('window.actual_retention_overshoot')
        return {'items':len(paths),'bytes':sum(sizes),'largest':max(sizes,default=0)}
