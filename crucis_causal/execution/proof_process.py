"""Owned bounded proof helper with truthful cold-verification receipts.

DLV-08/09/10. Cooperative same-host owned processes only. Wire data never selects
a command, live handle, clock or callback. T00 and native drivers are unchanged.
"""
import base64
from dataclasses import dataclass
import hashlib
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import uuid
import weakref

from .model import ExecutionError,canonical,digest
from .qualification_control import QualificationHold
from .proof_records import PayloadCodec

CONTRACT={'name':'crucis.execution.owned_proof_receipt','version':'0.1.0-design.1'}
INPUT_CAP=262144
STREAM_CAP=8192
RECEIPT_CAP=65536
WORK_NS=110_000_000_000
TOTAL_NS=120_000_000_000
_PROGRAMS=weakref.WeakSet()
_RESULTS=weakref.WeakSet()
_KEY=object()


@lru_cache(maxsize=1)
def receipt_codec():
    c=json.loads(Path(__file__).with_suffix('.catalog.json').read_bytes())
    return PayloadCodec(c['shapes'],{})


class InstalledProgram:
    __slots__=('argv','source_path','source_sha256','scope','__weakref__')
    def __init__(self,key,argv,path,scope):
        if key is not _KEY:raise QualificationHold('proof.installed_program_required')
        if scope not in ('test_fixture','development_input'):raise QualificationHold('proof.program_scope')
        path=Path(path)
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):raise QualificationHold('proof.program_file')
        path=path.resolve()
        if not path.is_file():raise QualificationHold('proof.program_file')
        for k,v in (('argv',tuple(argv)),('source_path',path),('source_sha256',hashlib.sha256(path.read_bytes()).hexdigest()),('scope',scope)):
            object.__setattr__(self,k,v)
        _PROGRAMS.add(self)
    def __setattr__(self,*args):raise AttributeError('immutable installed program')


def install_program(path,*,scope,arguments=()):
    """Trusted host registration, never called with a record-supplied path."""
    return InstalledProgram(_KEY,(sys.executable,'-I','-B',str(Path(path).resolve()),*arguments),path,scope)


@dataclass(frozen=True)
class ProtocolReply:
    data: bytes = b''
    work_complete: bool = False


class ProcessEvidence:
    __slots__=('receipt_bytes','__weakref__')
    def __init__(self,key,receipt):
        if key is not _KEY:raise QualificationHold('proof.actual_process_required')
        object.__setattr__(self,'receipt_bytes',canonical(receipt));_RESULTS.add(self)
    def __setattr__(self,*args):raise AttributeError('immutable process observation')
    @property
    def receipt(self):return json.loads(self.receipt_bytes)


def actual_evidence(value):return isinstance(value,ProcessEvidence) and value in _RESULTS


def _environment():
    allowed=('SystemRoot','WINDIR','PATH','TEMP','TMP','LANG','LC_ALL')
    env={k:os.environ[k] for k in allowed if k in os.environ}
    env.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
    for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS','LOKY_MAX_CPU_COUNT'):
        env[key]='1'
    return env


class OwnedProofProcess:
    def __init__(self):self._owned={};self._attempts=set()

    def run(self,program,descriptor,*,operation_id,anchor_ns,work_end_ns,total_end_ns,
            live_gate,on_line=None,clock=time.perf_counter_ns,timing_profile=None):
        if program not in _PROGRAMS or type(descriptor) is not bytes:
            raise QualificationHold('proof.installed_program_required')
        if program.scope!='test_fixture' and clock is not time.perf_counter_ns:
            raise QualificationHold('proof.injected_clock_fixture_only')
        from .proof_control import timing_bounds
        work_ns,total_ns=timing_bounds(timing_profile)
        if type(anchor_ns) is not int or not anchor_ns<work_end_ns<=anchor_ns+work_ns or not work_end_ns<total_end_ns<=anchor_ns+total_ns:
            raise QualificationHold('proof.original_process_deadlines')
        if len(descriptor)+(1 if on_line else 0)>INPUT_CAP:raise QualificationHold('proof.descriptor_limit')
        if hashlib.sha256(program.source_path.read_bytes()).hexdigest()!=program.source_sha256:
            raise QualificationHold('proof.installed_program_changed')
        if live_gate() is not True:raise QualificationHold('proof.permission_unestablished')
        if operation_id in self._attempts:raise QualificationHold('proof.original_process_reconcile_only')
        self._attempts.add(operation_id)
        execution=str(uuid.uuid4());events=[];last=anchor_ns;reason='completed';clock_state='known'
        info=time.get_clock_info('perf_counter')
        work_finished=None;process=None;entered=False;settled=False;attempted=False
        incoming=queue.Queue();outgoing=queue.Queue();failed=threading.Event()
        streams={'stdout':bytearray(),'stderr':bytearray()};seen={'stdout':0,'stderr':0};eof={'stdout':False,'stderr':False}
        input_state={'bytes':0,'complete':False,'writing':False,'uncertain':False};lock=threading.Lock();threads=[]

        def stamp():
            nonlocal last
            now=clock()
            if type(now) is not int or now<last:raise QualificationHold('proof.clock_regression')
            last=now;return now

        def remaining():
            try:
                now=clock()
                if type(now) is not int or now<last:return 0
                return max(0,(total_end_ns-now)/1e9)
            except Exception:return 0

        def event(kind,detail=''):
            nonlocal clock_state
            if len(events)>=252 and kind not in ('exit_observed','reaped','streams_closed','finished'):
                failed.set();return
            try:elapsed=str(max(0,stamp()-anchor_ns))
            except Exception:clock_state='unavailable';elapsed='unknown';failed.set()
            if len(events)<256:events.append({'ordinal':str(len(events)),'kind':kind,'elapsed_ns':elapsed,'detail':str(detail)[:128]})

        def reader(name,stream):
            pending=b''
            try:
                while True:
                    raw=os.read(stream.fileno(),4096)
                    if not raw:eof[name]=True;break
                    with lock:
                        seen[name]+=len(raw);remaining=STREAM_CAP-len(streams[name]);streams[name].extend(raw[:remaining])
                    if seen[name]>STREAM_CAP:failed.set();incoming.put(('guard','output_limit'));break
                    if name=='stdout' and on_line is not None:
                        pending+=raw
                        while b'\n' in pending:
                            line,pending=pending.split(b'\n',1);incoming.put(('line',line))
                if name=='stdout' and pending:incoming.put(('guard','incomplete_protocol_line'))
            except (OSError,ValueError):incoming.put(('guard','stream_unavailable'))

        def writer():
            try:
                while True:
                    data=outgoing.get()
                    if data is None:break
                    if input_state['bytes']+len(data)>INPUT_CAP:raise ValueError('input_limit')
                    input_state['writing']=True
                    written=process.stdin.write(data);process.stdin.flush()
                    if written!=len(data):raise ValueError('partial_input_write')
                    input_state['bytes']+=len(data);input_state['writing']=False
                process.stdin.close();input_state['complete']=True
            except (OSError,ValueError,BrokenPipeError):
                if input_state['writing']:input_state['uncertain']=True
                if process.poll() is None:incoming.put(('guard','input_write_failed'))

        event('creation_started')
        try:
            if failed.is_set():raise QualificationHold('proof.clock_unavailable_before_creation')
            if stamp()>=work_end_ns:raise QualificationHold('proof.work_deadline_before_creation')
            if live_gate() is not True:raise QualificationHold('proof.permission_lost_before_creation')
            if stamp()>=work_end_ns:raise QualificationHold('proof.work_deadline_before_creation')
            flags=getattr(subprocess,'CREATE_NO_WINDOW',0) if os.name=='nt' else 0
            attempted=True
            process=subprocess.Popen(program.argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                env=_environment(),creationflags=flags,start_new_session=(os.name!='nt'),
                **({'pipesize':4096} if sys.platform=='linux' else {}))
            entered=True;self._owned[operation_id]=process;event('creation_finished',process.pid)
            for name in streams:
                t=threading.Thread(target=reader,args=(name,getattr(process,name)),daemon=True);threads.append(t);t.start()
            t=threading.Thread(target=writer,daemon=True);threads.append(t);t.start()
            outgoing.put(descriptor+(b'\n' if on_line is not None else b''))
            if on_line is None:outgoing.put(None)
            event('input_started')
            while True:
                now=stamp()
                if live_gate() is not True:reason='permission_lost';break
                if now>=total_end_ns:reason='collection_deadline';break
                if work_finished is None and now>=work_end_ns:reason='work_deadline';break
                try:kind,body=incoming.get(timeout=min(.02,max(0,(total_end_ns-now)/1e9)))
                except queue.Empty:kind=body=None
                if kind=='guard':reason=str(body);break
                if kind=='line':
                    if work_finished is not None:reason='protocol_after_completion';break
                    response=on_line(body)
                    if not isinstance(response,ProtocolReply):raise QualificationHold('proof.installed_protocol_reply_required')
                    if stamp()>=work_end_ns:reason='work_deadline';break
                    if response.data:outgoing.put(response.data+b'\n')
                    if response.work_complete:
                        work_finished=stamp();event('work_finished');outgoing.put(None)
                if failed.is_set():reason='capture_limit';break
                if process.poll() is not None and all(eof.values()) and incoming.empty():
                    if on_line is None:work_finished=stamp()
                    break
            if reason!='completed' and process.poll() is None:
                event('cancel_requested',reason);process.kill()
            left=max(0,(total_end_ns-stamp())/1e9)
            try:process.wait(timeout=left)
            except subprocess.TimeoutExpired:reason='cleanup_unconfirmed'
            if process.poll() is not None:
                event('exit_observed',process.returncode);event('reaped');settled=True
            outgoing.put(None)
            for t in threads:t.join(timeout=max(0,min(.1,(total_end_ns-stamp())/1e9)))
            if any(t.is_alive() for t in threads):settled=False
            for stream in (process.stdin,process.stdout,process.stderr):
                try:stream.close()
                except (OSError,ValueError):pass
            event('streams_closed')
            if reason=='completed' and (process.returncode!=0 or work_finished is None or work_finished>=work_end_ns):reason='child_failed'
        except Exception as exc:
            reason='process_observation_unavailable'
            if str(exc) in ('proof.clock_unavailable_before_creation','proof.work_deadline_before_creation','proof.permission_lost_before_creation'):
                reason=str(exc).removeprefix('proof.')
            if attempted and entered is False:entered='unknown'
            event('guard',type(exc).__name__)
            if process is not None:
                try:
                    if process.poll() is None:process.kill()
                    process.wait(timeout=remaining());settled=True
                except (OSError,subprocess.TimeoutExpired):settled=False
            elif not attempted:settled=True
        finally:
            outgoing.put(None)
            if process is not None:
                for t in threads:t.join(timeout=min(.05,remaining()))
                if any(t.is_alive() for t in threads):settled=False
                for stream in (process.stdin,process.stdout,process.stderr):
                    try:stream.close()
                    except (OSError,ValueError):pass
            if process is not None and settled:self._owned.pop(operation_id,None)
        try:
            if hashlib.sha256(program.source_path.read_bytes()).hexdigest()!=program.source_sha256:
                event('guard','program_source_changed')
                if reason=='completed':reason='program_source_changed'
        except OSError:
            event('guard','program_source_unavailable')
            if reason=='completed':reason='program_source_unavailable'
        event('finished',reason)
        def capture(name):
            raw=bytes(streams[name]);complete=eof[name] and seen[name]<=STREAM_CAP
            return {'state':'full' if complete else 'prefix','data_base64':base64.b64encode(raw).decode(),
                'digest':digest(raw),'seen_bytes':str(seen[name]),'eof':eof[name]}
        receipt={'contract':CONTRACT,'execution_id':execution,'operation_id':operation_id,'stage':'cold_verification',
            'scope':program.scope,'program_sha256':program.source_sha256,'argv_digest':digest(canonical(list(program.argv))),
            'descriptor_digest':digest(descriptor),'runtime_digest':digest(canonical([sys.version,sys.executable])),
            'clock':{'source':'perf_counter_ns','monotonic':info.monotonic,'adjustable':info.adjustable,
                'resolution_ns':str(math.ceil(info.resolution*1e9)),'state':clock_state,
                'injected':clock is not time.perf_counter_ns},
            'anchor_ns':str(anchor_ns),'work_end_ns':str(work_end_ns),'total_end_ns':str(total_end_ns),
            'limits':{'input_bytes':str(INPUT_CAP),'stream_bytes':str(STREAM_CAP),'receipt_bytes':str(RECEIPT_CAP),'events':'256'},
            'events':events,'entered':entered,'input_sent_bytes':'unknown' if input_state['uncertain'] or input_state['writing'] else str(input_state['bytes']),
            'work_finished_ns':str(work_finished) if work_finished is not None else 'unknown',
            'stdout':capture('stdout'),'stderr':capture('stderr'),'reason':reason,
            'settlement':'settled' if settled else 'unknown','finished_ns':str(last) if clock_state=='known' else 'unknown'}
        receipt_codec().validate('OwnedProofReceipt',receipt)
        if len(canonical(receipt))>RECEIPT_CAP:raise QualificationHold('proof.receipt_limit')
        return ProcessEvidence(_KEY,receipt)

    def inspect_owned(self,operation_id):
        process=self._owned.get(operation_id)
        return 'unavailable' if process is None else 'running' if process.poll() is None else 'exited'


def qualify(value,*,program,descriptor,operation_id):
    if not actual_evidence(value) or program not in _PROGRAMS:raise QualificationHold('proof.actual_process_required')
    return qualify_receipt(value.receipt,program=program,descriptor=descriptor,operation_id=operation_id)


def qualify_receipt(r,*,program,descriptor,operation_id):
    """Pure recorded-receipt semantics, not proof of capture or a live handle.

    Recovery callers additionally need the original journal/retention joins and
    an installed provenance qualifier. Only run() creates ProcessEvidence.
    """
    if program not in _PROGRAMS:raise QualificationHold('proof.installed_program_required')
    receipt_codec().validate('OwnedProofReceipt',r)
    if (r['contract']!=CONTRACT or r['stage']!='cold_verification' or r['scope']!=program.scope or r['operation_id']!=operation_id
            or r['program_sha256']!=program.source_sha256 or r['descriptor_digest']!=digest(descriptor)
            or r['argv_digest']!=digest(canonical(list(program.argv)))):
        raise QualificationHold('proof.process_binding_mismatch')
    if r['reason']!='completed' or r['settlement']!='settled' or r['entered'] is not True:
        raise QualificationHold('proof.process_unqualified:'+r['reason']+'/'+r['settlement'])
    c=r['clock']
    if c['state']!='known' or not c['monotonic'] or c['adjustable'] or not 0<int(c['resolution_ns'])<=1000:
        raise QualificationHold('proof.process_clock_unqualified')
    if c['injected'] and program.scope!='test_fixture':raise QualificationHold('proof.process_injected_clock')
    if r['work_finished_ns']=='unknown' or int(r['work_finished_ns'])>=int(r['work_end_ns']) or int(r['finished_ns'])>=int(r['total_end_ns']):
        raise QualificationHold('proof.process_late')
    prior=-1
    for i,event in enumerate(r['events']):
        n=int(event['elapsed_ns'])
        if int(event['ordinal'])!=i or n<prior:raise QualificationHold('proof.process_event_order')
        prior=n
    kinds=[e['kind'] for e in r['events']]
    required=('creation_started','creation_finished','input_started','exit_observed','reaped','streams_closed','finished')
    if any(kinds.count(k)!=1 for k in required) or [k for k in kinds if k in required]!=list(required):
        raise QualificationHold('proof.process_lifecycle_incomplete')
    if r['input_sent_bytes']=='unknown' or not len(descriptor)<=int(r['input_sent_bytes'])<=INPUT_CAP:raise QualificationHold('proof.process_input_incomplete')
    for name in ('stdout','stderr'):
        c=r[name];raw=base64.b64decode(c['data_base64'],validate=True)
        if c['state']!='full' or not c['eof'] or digest(raw)!=c['digest'] or len(raw)>STREAM_CAP:
            raise QualificationHold('proof.process_capture_unqualified')
    return r
