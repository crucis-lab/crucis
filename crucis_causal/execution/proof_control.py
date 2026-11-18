"""Explicit proof-set window profile over existing owner/clock/quota guards.

DLV-08/09/10. A stored result is an observation, not a scientific qualification.
Only a separate installed readiness binding can enable slot entry.
"""
from contextlib import closing
import json
from uuid import uuid4

from .qualification_control import WindowControl,QualificationHold,canonical,fingerprint

PROFILE='crucis.proof_set_window/v2'
WORK_NS=110_000_000_000
TOTAL_NS=120_000_000_000
FREE_THREE_TIMING={'name':'crucis.multi_input.free_three_timing','version':'1.0.0'}


def timing_bounds(profile=None):
    """Closed installed execution policy; no scientific profile import."""
    if profile is None:return WORK_NS,TOTAL_NS
    if profile!=FREE_THREE_TIMING:raise QualificationHold('proof.unregistered_timing_profile')
    return 240_000_000_000,270_000_000_000


class ProofSetControl(WindowControl):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        with closing(self._db()) as db:
            if self._meta(db).get('proof_profile')!=PROFILE:raise QualificationHold('proof.control_profile_unestablished')

    @classmethod
    def create(cls,path,manifest,slots,caps,*,selection,scope,clock,live_gate,owner,clock_identity,timing_profile=None):
        timing_bounds(timing_profile)
        if timing_profile is not None:
            if (len(selection)!=3 or caps.get('cold_work_ns')!=240_000_000_000
                    or caps.get('cold_total_ns')!=270_000_000_000
                    or caps.get('provider_actual_attempts')!=0 or caps.get('provider_microUSD')!=0):
                raise QualificationHold('proof.explicit_free_three_timing_required')
        if scope not in ('test_fixture','development_input') or not 1<=len(selection)<=3:
            raise QualificationHold('proof.explicit_selection_required')
        if len({x['input_key'] for x in selection})!=len(selection):raise QualificationHold('proof.duplicate_member')
        if 'cold_proof' in caps or caps.get('cold_phase')!=1 or caps.get('cold_check')!=len(selection) or caps.get('proof_worker')!=1:
            raise QualificationHold('proof.explicit_counter_profile')
        if scope!='test_fixture' and 'window.data.bytes' not in caps:
            raise QualificationHold('proof.production_quota_required')
        control=WindowControl.create(path,manifest,slots,caps,clock=clock,live_gate=live_gate,
            owner=owner,clock_identity=clock_identity,execution_scope='controlled_fixture' if scope=='test_fixture' else 'development_input',
            expected_proof=fingerprint(selection))
        def initialize(db,m,now):
            for key,value in (('proof_profile',PROFILE),('proof_selection',selection),('proof_scope',scope),('proof_store_id',str(uuid4()))):
                self_set(db,key,value)
            if timing_profile is not None:self_set(db,'proof_timing_profile',timing_profile)
            db.execute('CREATE TABLE proof_phases (id TEXT PRIMARY KEY,body TEXT NOT NULL,state TEXT NOT NULL,anchor INTEGER NOT NULL,work_end INTEGER NOT NULL,total_end INTEGER NOT NULL,closing TEXT)')
            db.execute('CREATE TABLE proof_checks (phase TEXT NOT NULL,id TEXT NOT NULL,ordinal INTEGER NOT NULL,input_key TEXT NOT NULL,state TEXT NOT NULL,result TEXT,saved INTEGER,PRIMARY KEY(phase,id))')
            db.execute('CREATE TABLE proof_facts (ordinal INTEGER PRIMARY KEY AUTOINCREMENT,phase TEXT NOT NULL,kind TEXT NOT NULL,body TEXT NOT NULL,stamp INTEGER NOT NULL)')
        control._change(initialize)
        return cls(path,clock=clock,live_gate=live_gate,owner=owner)

    def input_proof_verified(self,*args,**kwargs):
        raise QualificationHold('proof.legacy_single_setter_forbidden')

    def reserve_phase(self,operation,checks,*,fault=None):
        body=canonical(checks).decode()
        def change(db,m,now):
            old=db.execute('SELECT body,state FROM proof_phases WHERE id=?',(operation,)).fetchone()
            if old:
                if old[0]!=body:raise QualificationHold('proof.operation_identity_conflict')
                return 'existing_'+old[1]
            if not checks or len(checks)!=len(m['proof_selection']):raise QualificationHold('proof.check_set_mismatch')
            if [c['input_key'] for c in checks]!=[s['input_key'] for s in m['proof_selection']]:raise QualificationHold('proof.member_order_mismatch')
            if len({c['check_key'] for c in checks})!=len(checks):raise QualificationHold('proof.duplicate_check')
            work_ns,total_ns=timing_bounds(m.get('proof_timing_profile'))
            if now+total_ns>m['start']+m['active_ns']:raise QualificationHold('proof.full_phase_allowance_missing')
            reservations=[('cold_phase',operation,1),('proof_worker',operation+'/worker',1)]
            reservations += [('cold_check',operation+'/'+c['check_key'],1) for c in checks]
            for category,key,quantity in reservations:
                maximum=db.execute('SELECT maximum FROM caps WHERE id=?',(category,)).fetchone()
                used=db.execute('SELECT COALESCE(SUM(quantity),0) FROM reservations WHERE category=?',(category,)).fetchone()[0]
                if maximum is None or used+quantity>maximum[0]:raise QualificationHold('proof.reservation_cap')
                db.execute('INSERT INTO reservations VALUES (?,?,?,?)',(key,category,quantity,body))
            work_end=min(now+work_ns,m['start']+m['active_ns'])
            total_end=min(now+total_ns,m['start']+m['total_ns'])
            db.execute('INSERT INTO proof_phases VALUES (?,?,?,?,?,?,NULL)',(operation,body,'reserved',now,work_end,total_end))
            for i,c in enumerate(checks):
                db.execute('INSERT INTO proof_checks VALUES (?,?,?,?,?,NULL,NULL)',(operation,c['check_key'],i,c['input_key'],'not_started'))
            fact(db,operation,'reserved',checks,now)
            return 'reserved'
        out=self._change(change)
        if fault:fault('after_phase_reservation')
        return out

    def enter_phase(self,operation,*,fault=None):
        def change(db,m,now):
            row=phase(db,operation)
            if row['state']!='reserved':raise QualificationHold('proof.phase_reconcile_only')
            if now>=row['work_end']:raise QualificationHold('proof.work_deadline')
            db.execute('UPDATE proof_phases SET state=? WHERE id=?',('started_unknown',operation))
            fact(db,operation,'entry_unknown',{},now)
        self._change(change)
        if fault:fault('after_phase_entry')

    def enter_check(self,operation,key):
        def change(db,m,now):
            row=phase(db,operation)
            if row['state']!='started_unknown' or now>=row['work_end']:raise QualificationHold('proof.check_entry_closed')
            c=db.execute('SELECT ordinal,state FROM proof_checks WHERE phase=? AND id=?',(operation,key)).fetchone()
            if c is None or c[1]!='not_started':raise QualificationHold('proof.check_reconcile_only')
            if db.execute('SELECT COUNT(*) FROM proof_checks WHERE phase=? AND ordinal<? AND state!=?',(operation,c[0],'result_recorded')).fetchone()[0]:
                raise QualificationHold('proof.prior_check_unresolved')
            db.execute('UPDATE proof_checks SET state=? WHERE phase=? AND id=?',('started_unknown',operation,key))
            fact(db,operation,'check_entry_unknown',{'check_key':key},now)
        self._change(change)

    def save_result(self,operation,key,result,*,work_finished_ns=None,fault=None):
        """Persist a bound result reference, not an unbounded result body or a pass."""
        raw=canonical(result).decode()
        if len(raw.encode())>8192:raise QualificationHold('proof.result_reference_limit')
        def change(db,m,now):
            row=phase(db,operation)
            c=db.execute('SELECT state,result FROM proof_checks WHERE phase=? AND id=?',(operation,key)).fetchone()
            if c is None:raise QualificationHold('proof.check_unknown')
            if c[1] is not None:
                if c[1]!=raw:raise QualificationHold('proof.result_identity_conflict')
                return 'existing_result'
            if row['state']!='started_unknown' or c[0]!='started_unknown':raise QualificationHold('proof.result_without_entry')
            if now>=row['work_end']:raise QualificationHold('proof.result_after_work_deadline')
            finished=now if work_finished_ns is None else work_finished_ns
            if type(finished) is not int or not row['anchor']<=finished<=now:raise QualificationHold('proof.result_finish_clock')
            db.execute('UPDATE proof_checks SET state=?,result=?,saved=? WHERE phase=? AND id=?',('result_recorded',raw,now,operation,key))
            fact(db,operation,'result_recorded',{'check_key':key,'result':result,'work_finished_ns':str(finished)},now)
            return 'result_recorded'
        out=self._change(change)
        if out=='existing_result':return out
        # A transaction's pre-commit tick is not evidence of timely durability.
        observed=self.clock()
        def stamp_saved(db,m,now):
            row=phase(db,operation)
            late=observed>=row['work_end'] or now>=row['work_end']
            db.execute('UPDATE proof_checks SET saved=?,state=? WHERE phase=? AND id=?',
                (observed,'late_result' if late else 'result_recorded',operation,key))
            fact(db,operation,'result_commit_observed',{'check_key':key,'late':late},now)
            return late
        if self._change(stamp_saved):raise QualificationHold('proof.result_after_work_deadline')
        if fault:fault('after_result_commit')
        return out

    def close_phase(self,operation,*,settled,receipt,fault=None):
        """Close observed process facts. Mathematical qualification is still separate."""
        was_closed=[]
        def change(db,m,now):
            row=phase(db,operation)
            if row['state'].startswith('closed_'):
                was_closed.append(True);return row['state']
            complete=db.execute('SELECT COUNT(*) FROM proof_checks WHERE phase=? AND state!=?',(operation,'result_recorded')).fetchone()[0]==0
            state='closed_complete' if settled and complete and now<row['total_end'] else 'closed_unresolved'
            snapshot={'settled':settled,'receipt':receipt,'closed_at':str(now)}
            db.execute('UPDATE proof_phases SET state=?,closing=? WHERE id=?',(state,canonical(snapshot).decode(),operation))
            fact(db,operation,state,snapshot,now)
            return state
        out=self._change(change,active=False)
        if was_closed:return out
        observed=self.clock()
        if observed>=self._phase_deadline(operation):
            def late_close(db,m,now):
                db.execute('UPDATE proof_phases SET state=? WHERE id=?',('closed_unresolved',operation))
                fact(db,operation,'closing_commit_late',{},now)
            self._change(late_close,active=False)
            out='closed_unresolved'
        if fault:fault('after_phase_close')
        return out

    def _phase_deadline(self,operation):
        with closing(self._db()) as db:return phase(db,operation)['total_end']

    def begin_slot(self,slot):
        # Even controlled fixture scope requires the new barrier; no legacy bypass.
        def change(db,m,now):
            if m['proof_state']!='verified':raise QualificationHold('proof.proof_set_unverified')
            binding=m.get('proof_readiness_binding',{})
            if (binding.get('owner'),binding.get('epoch'),binding.get('manifest'))!=(m['owner'],m['epoch'],m['manifest']):
                raise QualificationHold('proof.readiness_owner_or_context_changed')
            row=db.execute('SELECT ordinal,state FROM slots WHERE id=?',(slot,)).fetchone()
            if row is None or row[1]!='undispatched':raise QualificationHold('proof.slot_already_entered')
            if db.execute('SELECT COUNT(*) FROM slots WHERE ordinal<? AND state!=?',(row[0],'complete')).fetchone()[0]:
                raise QualificationHold('proof.predecessor_unclosed')
            if now+600*10**9>m['start']+m['active_ns']:raise QualificationHold('proof.full_slot_allowance_missing')
            db.execute('UPDATE slots SET state=?,started=? WHERE id=?',('active',now,slot))
            return row[0]
        return self._change(change)

    def install_readiness(self,readiness,*,fault=None):
        from .proof_records import is_readiness
        if not is_readiness(readiness) or not readiness.ready:raise QualificationHold('proof.actual_ready_set_required')
        b=readiness.binding
        def change(db,m,now):
            if (b['control']!=str(self.path) or b['owner']!=m['owner'] or b['epoch']!=m['epoch']
                    or b['manifest']!=m['manifest'] or b['scope']!=m['proof_scope']
                    or [x['input_key'] for x in b['selected']]!=[x['input_key'] for x in m['proof_selection']]):
                raise QualificationHold('proof.readiness_context_mismatch')
            if phase(db,b['operation_id'])['state']!='closed_complete':raise QualificationHold('proof.phase_not_closed')
            if m['proof_state']=='verified' and m.get('proof_readiness')!=readiness.payload:
                raise QualificationHold('proof.readiness_identity_conflict')
            self._set(db,'proof_state','verified')
            if 'proof_readiness' in m:self._set(db,'proof_readiness',readiness.payload)
            else:self_set(db,'proof_readiness',readiness.payload)
            if 'proof_readiness_binding' in m:self._set(db,'proof_readiness_binding',b)
            else:self_set(db,'proof_readiness_binding',b)
        out=self._change(change)
        if fault:fault('after_readiness_commit')
        return out


def self_set(db,key,value):db.execute('INSERT INTO meta VALUES (?,?)',(key,json.dumps(value)))


def phase(db,operation):
    row=db.execute('SELECT state,anchor,work_end,total_end,closing FROM proof_phases WHERE id=?',(operation,)).fetchone()
    if row is None:raise QualificationHold('proof.phase_unknown')
    return dict(zip(('state','anchor','work_end','total_end','closing'),row))


def fact(db,operation,kind,body,now):
    db.execute('INSERT INTO proof_facts(phase,kind,body,stamp) VALUES (?,?,?,?)',(operation,kind,canonical(body).decode(),now))
