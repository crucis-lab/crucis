"""Exact conservative cover on supplied financial facts; never grants spending.

Actual reservation, concurrency and settlement remain the adopted S3 owner or
provider broker's responsibility. A successful calculation is not a live grant.
"""
from dataclasses import dataclass
from fractions import Fraction
import hashlib,json,sqlite3
from pathlib import Path
from crucis_causal.execution.model import ExecutionError


@dataclass(frozen=True)
class Liability:
    key: str
    known: int
    unresolved: int
    reserved: int
    evidence: str
    def __post_init__(self):
        if not self.key or not self.evidence or any(type(n)is not int or n<0 for n in (self.known,self.unresolved,self.reserved)):
            raise ExecutionError('study.liability_evidence_or_quantity')
    @property
    def cover(self):return self.known+self.unresolved+self.reserved


def coverage(liabilities,envelopes,*,hard,soft):
    rows=tuple(liabilities)
    if (any(not isinstance(r,Liability) for r in rows) or len({r.key for r in rows})!=len(rows) or
        any(type(v)is not int or v<0 for v in (*envelopes.values(),hard,soft)) or not 0<soft<=hard):
        raise ExecutionError('study.financial_frame')
    old=sum(r.cover for r in rows);new=sum(envelopes.values());total=old+new
    return {'historical_cover':old,'new_cover':new,'total_cover':total,'remaining':hard-total,
            'hard_admissible':total<=hard,'soft_checkpoint':total>=soft,
            'invoice_reconciled':False,'dispatch_authority':'not_conferred'}


def request_quote(*,input_tokens,completion_tokens,input_price,completion_price):
    if any(type(n)is not int or n<0 for n in (input_tokens,completion_tokens)):
        raise ExecutionError('study.quote_tokens')
    # Prices are exact microcurrency per token, not binary floating point.
    if any(isinstance(n,bool) or not isinstance(n,(int,Fraction)) or n<0 for n in (input_price,completion_price)):
        raise ExecutionError('study.quote_price')
    value=input_tokens*Fraction(input_price)+completion_tokens*Fraction(completion_price)
    return -(-value.numerator//value.denominator)


def reallocate(envelopes,*,source,destination,amount,uncommitted):
    if (source not in envelopes or destination not in envelopes or source==destination or
        type(amount)is not int or amount<=0 or amount>uncommitted or amount>envelopes[source]):
        raise ExecutionError('study.uncommitted_cover_required')
    changed=dict(envelopes);changed[source]-=amount;changed[destination]+=amount
    return changed


class Ledger:
    """Local atomic aggregate guard with the explicit predecessor ledger.

    Both DELETE-journal databases are locked in the same SQLite transaction.
    The predecessor is read and never updated. This is cooperative single-host
    accounting, not provider invoice authentication or financial authority.
    """
    def __init__(self,path,prior):
        self.path=Path(path).resolve();self.prior=Path(prior).resolve()
        if self.path==self.prior or any(str(p).startswith('\\\\') for p in (self.path,self.prior)):
            raise ExecutionError('study.local_distinct_financial_stores')
    @classmethod
    def create(cls,path,prior,*,hard,soft):
        if any(type(x)is not int for x in (hard,soft)) or not 0<soft<=hard:raise ExecutionError('study.financial_limits')
        value=cls(path,prior)
        with value.path.open('xb'):pass
        db=sqlite3.connect(value.path,isolation_level=None)
        try:
            db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA synchronous=FULL')
            db.execute('CREATE TABLE policy(hard INTEGER NOT NULL,soft INTEGER NOT NULL,prior TEXT NOT NULL)')
            db.execute('INSERT INTO policy VALUES(?,?,?)',(hard,soft,str(value.prior)))
            db.execute('CREATE TABLE runs(id TEXT PRIMARY KEY,binding TEXT NOT NULL,cap INTEGER NOT NULL,known INTEGER,unknown INTEGER,state TEXT NOT NULL,evidence TEXT)')
        finally:db.close()
        value.inspect();return value
    def _db(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
        try:
            db.execute('PRAGMA synchronous=FULL')
            if db.execute('PRAGMA journal_mode').fetchone()[0]!='delete':raise ExecutionError('study.financial_journal_profile')
            prior=db.execute('SELECT prior FROM policy').fetchall()
            if prior!=[(str(self.prior),)]:raise ExecutionError('study.financial_predecessor')
            db.execute('ATTACH DATABASE ? AS prior',(self.prior.as_uri()+'?mode=rw',))
            if db.execute('PRAGMA prior.journal_mode').fetchone()[0]!='delete':raise ExecutionError('study.financial_journal_profile')
            return db
        except BaseException:db.close();raise
    @staticmethod
    def _rows(db,table):
        # table is an internal constant, never SQL from a study file.
        rows=db.execute('SELECT id,binding,cap,known,unknown,state,evidence FROM '+table+' ORDER BY id').fetchall()
        total=0
        for key,binding,cap,known,unknown,state,evidence in rows:
            if type(cap)is not int or cap<0 or state not in ('reserved','closed'):raise ExecutionError('study.financial_predecessor_state')
            if state=='reserved':total+=cap
            else:
                if any(type(n)is not int or n<0 for n in (known,unknown)) or known+unknown>cap or not evidence:
                    raise ExecutionError('study.financial_settlement')
                total+=known+unknown
        return rows,total
    def _snapshot(self,db):
        prior,past=self._rows(db,'prior.runs');runs,current=self._rows(db,'main.runs')
        hard,soft,_=db.execute('SELECT hard,soft,prior FROM policy').fetchone()
        return {'prior_cover':past,'new_cover':current,'total_cover':past+current,'hard':hard,'soft':soft,
                'soft_checkpoint':past+current>=soft,'remaining':hard-past-current,
                'prior_binding':hashlib.sha256(json.dumps(prior,separators=(',',':')).encode()).hexdigest(),
                'runs':runs,'dispatch_authority':'not_conferred'}
    def inspect(self):
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE');return self._snapshot(db)
        finally:
            if db.in_transaction:db.rollback()
            db.close()
    def reserve(self,key,binding,cap,*,expected_prior):
        if not key or not isinstance(binding,str) or len(binding)!=64 or any(c not in '0123456789abcdef' for c in binding) or type(cap)is not int or cap<=0:
            raise ExecutionError('study.financial_reservation')
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE');s=self._snapshot(db)
            if s['prior_binding']!=expected_prior:raise ExecutionError('study.financial_predecessor_changed')
            old=db.execute('SELECT binding,cap FROM main.runs WHERE id=?',(key,)).fetchone()
            if old:raise ExecutionError('study.financial_reconciliation_required' if old==(binding,cap) else 'study.financial_binding_changed')
            if cap>s['remaining']:raise ExecutionError('study.financial_hard_ceiling')
            db.execute('INSERT INTO main.runs VALUES(?,?,?,NULL,NULL,?,NULL)',(key,binding,cap,'reserved'));db.execute('COMMIT')
            return {'key':key,'binding':binding,'cap':cap,'state':'reserved'}
        finally:
            if db.in_transaction:db.rollback()
            db.close()
    def settle(self,key,binding,known,unresolved,evidence):
        if any(type(n)is not int or n<0 for n in (known,unresolved)) or not evidence:raise ExecutionError('study.financial_settlement')
        db=self._db()
        try:
            db.execute('BEGIN IMMEDIATE')
            old=db.execute('SELECT binding,cap,known,unknown,state,evidence FROM main.runs WHERE id=?',(key,)).fetchone()
            if old is None or old[0]!=binding or known+unresolved>old[1]:raise ExecutionError('study.financial_settlement')
            if old[4]=='closed':
                if old[2:4]!=(known,unresolved) or old[5]!=evidence:raise ExecutionError('study.financial_conflicting_bill')
            else:db.execute("UPDATE main.runs SET known=?,unknown=?,state='closed',evidence=? WHERE id=?",(known,unresolved,evidence,key))
            db.execute('COMMIT')
        finally:
            if db.in_transaction:db.rollback()
            db.close()
