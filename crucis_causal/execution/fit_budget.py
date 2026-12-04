"""Actual cooperative wrapper-entry accounting across owned local processes.

DLV-08/09/10. Reservations are committed BEFORE the fit begins. Failure after
reservation consumes the slot; the counter never infers completed fits, retries,
independent units or charges. Explicit fresh creation cannot replace history.
No process/network launch, numerical modification or scientific policy here.
"""
import os
from pathlib import Path
import sqlite3

APPLICATION = 1129464646


class FitBudgetError(RuntimeError): pass


def _connect(path):
    path = Path(path).resolve()
    if str(path).startswith('\\\\'): raise FitBudgetError('fit_budget.local_store_required')
    db = sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=2,isolation_level=None)
    try:
        if db.execute('PRAGMA application_id').fetchone()[0] != APPLICATION:
            raise FitBudgetError('fit_budget.unowned_ledger')
        if db.execute('PRAGMA journal_mode=DELETE').fetchone()[0].lower() != 'delete':
            raise FitBudgetError('fit_budget.journal_profile')
        db.execute('PRAGMA synchronous=FULL')
        if db.execute('PRAGMA synchronous').fetchone()[0] != 2: raise FitBudgetError('fit_budget.sync_profile')
        if db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='profile'").fetchone()[0]:
            if db.execute('SELECT name FROM profile').fetchall()!=[('crucis.q1.free_native.eight/v1',)]:
                raise FitBudgetError('fit_budget.profile_identity')
            if db.execute('PRAGMA max_page_count=96').fetchone()[0]!=96:raise FitBudgetError('fit_budget.page_capacity')
        return db
    except BaseException:
        db.close(); raise


def create(path,maximum,workflows,*,profile='legacy-six/v1'):
    if profile not in ('legacy-six/v1','crucis.q1.free_native.eight/v1'):
        raise FitBudgetError('fit_budget.unregistered_profile')
    bound,slots,per_workflow=(144,6,144) if profile=='legacy-six/v1' else (192,8,24)
    if type(maximum) is not int or not 1 <= maximum <= bound or type(workflows) is not dict or not 1 <= len(workflows) <= slots:
        raise FitBudgetError('fit_budget.explicit_ceiling_required')
    if any(type(k) is not str or not k or type(v) is not int or not 1 <= v <= per_workflow for k,v in workflows.items()):
        raise FitBudgetError('fit_budget.workflow_limits')
    if profile!='legacy-six/v1' and any(len(k)>64 for k in workflows):raise FitBudgetError('fit_budget.workflow_identity_size')
    path=Path(path).resolve()
    if str(path).startswith('\\\\'): raise FitBudgetError('fit_budget.local_store_required')
    with path.open('xb'): pass
    db=sqlite3.connect(path,isolation_level=None)
    try:
        db.execute('PRAGMA journal_mode=DELETE'); db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA application_id='+str(APPLICATION)); db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE limits (id TEXT PRIMARY KEY, maximum INTEGER NOT NULL)')
        db.execute('CREATE TABLE entries (id INTEGER PRIMARY KEY, workflow TEXT NOT NULL, producer TEXT NOT NULL, process_id TEXT NOT NULL)')
        if profile!='legacy-six/v1':
            db.execute('CREATE TABLE profile(name TEXT NOT NULL)');db.execute('INSERT INTO profile VALUES (?)',(profile,))
        db.execute('INSERT INTO limits VALUES (?,?)',('',maximum))
        db.executemany('INSERT INTO limits VALUES (?,?)',sorted(workflows.items())); db.execute('COMMIT')
    finally: db.close()


def enter(path,workflow,producer):
    if type(workflow) is not str or not workflow or type(producer) is not str or not producer or len(producer)>512:
        raise FitBudgetError('fit_budget.explicit_entry_identity')
    db=_connect(path)
    try:
        db.execute('BEGIN IMMEDIATE')
        cap=db.execute('SELECT maximum FROM limits WHERE id=?',(workflow,)).fetchone()
        total=db.execute('SELECT maximum FROM limits WHERE id=?',('',)).fetchone()
        if cap is None or total is None: raise FitBudgetError('fit_budget.unknown_workflow')
        if db.execute('SELECT COUNT(*) FROM entries').fetchone()[0] >= total[0] or db.execute('SELECT COUNT(*) FROM entries WHERE workflow=?',(workflow,)).fetchone()[0] >= cap[0]:
            raise FitBudgetError('fit_budget.entry_ceiling')
        cursor=db.execute('INSERT INTO entries (workflow,producer,process_id) VALUES (?,?,?)',(workflow,producer,str(os.getpid())))
        entry=cursor.lastrowid; db.execute('COMMIT'); return entry
    finally:
        if db.in_transaction: db.rollback()
        db.close()


def read(path):
    db=_connect(path)
    try:
        db.execute('BEGIN')
        limits=dict(db.execute('SELECT id,maximum FROM limits ORDER BY id'))
        entries=[{'ordinal':row[0],'workflow':row[1],'producer':row[2],'process_id':row[3]} for row in db.execute('SELECT id,workflow,producer,process_id FROM entries ORDER BY id')]
        return {'maximum':limits.pop(''),'workflows':limits,'entries':entries,
            'meaning':'reserved wrapper-fit entries, not completed fits or independent scientific units'}
    finally: db.close()
