"""One owned cold phase; original identities and deadlines survive recovery."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import weakref
from dataclasses import dataclass
from uuid import UUID
from .model import canonical,digest
from .proof_control import ProofSetControl
from .proof_history import lookup
from .proof_process import OwnedProofProcess,ProtocolReply,qualify,qualify_receipt,InstalledProgram
from .qualification_control import QualificationHold
from . import proof_records
from functools import lru_cache

_KEY=object();_ISSUED=weakref.WeakSet()


@lru_cache(maxsize=1)
def _checks_codec():
    names=('MaterialSpec','MaterialAssessment','WindowManifest','ProofSetSpec','VerificationIntent')
    return proof_records.PayloadCodec(proof_records.catalog()['shapes'],{name:proof_records.selected(name) for name in names})


def runtime_manifest():
    """Exact installed runtime source identity; no research or environment files."""
    package=Path(__file__).resolve().parents[1]
    files={p.relative_to(package).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(package.rglob('*')) if p.is_file() and p.suffix in ('.py','.json')
        and 'docs' not in p.relative_to(package).parts and '__pycache__' not in p.parts}
    return canonical({'profile':'crucis.runtime_source_inventory/v1','files':files})


class PhaseWitness:
    __slots__=('body_bytes','__weakref__')
    def __init__(self,key,body):
        if key is not _KEY:raise QualificationHold('proof.actual_phase_required')
        object.__setattr__(self,'body_bytes',canonical(body));_ISSUED.add(self)
    def __setattr__(self,*args):raise AttributeError('immutable phase evidence')
    @property
    def body(self):return json.loads(self.body_bytes)


def is_phase(value):return isinstance(value,PhaseWitness) and value in _ISSUED


class PhaseHold(QualificationHold):
    """An unqualified effect retains its actual bounded process observation."""
    def __init__(self,reason,process,operation,root):
        super().__init__(reason)
        self.receipt=process.receipt;self.operation_id=operation;self.retained_root=str(root)


@dataclass(frozen=True)
class CapturedResult:
    pin:dict
    package_bytes:bytes


class PhaseStorage:
    """Explicit precharged local retention, including incomplete/unknown effects."""
    def __init__(self,root,control,operation,count):
        path=Path(root)
        if not path.is_absolute() or any(p.is_symlink() for p in (path,*path.parents)):
            raise QualificationHold('proof.owned_storage_path')
        self.root=path;self.control=control;self.operation=operation
        with closing(control._db()) as db:self.categories={row[0] for row in db.execute('SELECT id FROM caps')}
        self.capacity=16*1048576
        for ordinal in range(count):
            self.charge('result-'+str(ordinal)+'.json',1048576)
            self.charge('result-'+str(ordinal)+'.package.json',2*1048576)
        self.charge('process-receipt.json',65536)
        path.mkdir(parents=True,exist_ok=False)

    def charge(self,name,capacity):
        for prefix in ('proof','shared','window'):
            for unit,n in (('items',1),('bytes',capacity)):
                category=prefix+'.data.'+unit
                if category in self.categories:self.control.reserve(category,self.operation+'/'+name+'/'+category,n)

    def write(self,name,raw,maximum):
        if len(raw)>maximum:raise QualificationHold('proof.retained_file_limit')
        if name not in ('process-receipt.json',) and not name.startswith('result-'):self.charge(name,len(raw))
        with (self.root/name).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


class PhaseCoordinator:
    def __init__(self,control,process=None):
        if not isinstance(control,ProofSetControl):raise QualificationHold('proof.new_profile_required')
        self.control=control;self.process=process or OwnedProofProcess()

    def run(self,operation,checks,*,program,root,prepare_sources,capture_result,validate_result):
        """Callbacks are installed host ports, never supplied by a record.

        prepare_sources runs after reservation/entry, inside original clocks.
        capture_result seals exact worker bytes in the S1 carrier; it must use
        the host's admitted metadata quota. No verifier is invoked by lookup.
        """
        c=self.control
        try:
            if not 1<=len(checks)<=3:raise ValueError('count')
            for check in checks:_checks_codec().validate('ColdCheck',check)
        except (ValueError,TypeError,KeyError):raise QualificationHold('proof.closed_check_set_required')
        try:
            ids=[operation,*[v for check in checks for v in (check['input_key'],check['check_key'])]]
            if any(str(UUID(v))!=v or UUID(v).version!=4 for v in ids):raise ValueError('identity')
        except (ValueError,TypeError,KeyError,AttributeError):raise QualificationHold('proof.wire_identity_required')
        if not isinstance(program,InstalledProgram):raise QualificationHold('proof.installed_program_required')
        with closing(c._db()) as db:initial=c._meta(db)
        if program.scope!=initial['proof_scope']:raise QualificationHold('proof.program_scope_mismatch')
        state=c.reserve_phase(operation,checks)
        if state!='reserved':raise QualificationHold('proof.original_phase_reconcile_only')
        snapshot=lookup(c.path,operation);anchor=snapshot['anchor']
        c.enter_phase(operation)
        with closing(c._db()) as db:m=c._meta(db)
        storage=PhaseStorage(root,c,operation,len(checks))
        raw=prepare_sources()
        if len(raw)>64*1048576:raise QualificationHold('proof.source_aggregate_limit')
        parts=[]
        for j,start in enumerate(range(0,len(raw),16*1048576)):
            data=raw[start:start+16*1048576];name='source-'+str(j)+'.bin'
            storage.write(name,data,16*1048576)
            parts.append({'name':name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':str(len(data))})
        manifest=canonical({'contract':'crucis.proof_source_bundle/v1','sha256':hashlib.sha256(raw).hexdigest(),
            'bytes':str(len(raw)),'parts':parts})
        storage.write('source.json',manifest,1048576)
        descriptor=canonical({'root':str(storage.root),'bundle':'source.json',
            'bundle_sha256':hashlib.sha256(manifest).hexdigest(),'checks':checks,'scope':m['proof_scope']})
        storage.write('descriptor.json',descriptor,262143)
        saved=[];waiting=None
        def gate():
            # Check the actual current owner/epoch, not captured metadata.
            c._change(lambda db,m,now:None)
            return True
        def on_line(raw):
            nonlocal waiting
            v=json.loads(raw)
            if v=={'kind':'done'}:
                if waiting is not None or len(saved)!=len(checks):raise QualificationHold('proof.incomplete_worker')
                return ProtocolReply(work_complete=True)
            ordinal=len(saved)
            if ordinal>=len(checks):raise QualificationHold('proof.worker_extra_result')
            check=checks[ordinal]
            if v=={'kind':'request','ordinal':ordinal,'check_key':check['check_key']}:
                if waiting is not None:raise QualificationHold('proof.worker_duplicate_entry')
                c.enter_check(operation,check['check_key']);waiting=check['check_key']
                return ProtocolReply(canonical({'permit':waiting}))
            expected={'kind','ordinal','check_key','name','sha256','bytes'}
            if (set(v)!=expected or v['kind']!='result' or v['ordinal']!=ordinal
                    or v['check_key']!=waiting or v['name']!='result-'+str(ordinal)+'.json'):
                raise QualificationHold('proof.worker_result_binding')
            path=storage.root/v['name']
            if path.is_symlink() or path.stat().st_size>1048576:raise QualificationHold('proof.result_limit')
            data=path.read_bytes()
            if len(data)!=v['bytes'] or hashlib.sha256(data).hexdigest()!=v['sha256']:
                raise QualificationHold('proof.result_integrity')
            body=validate_result(data,check)
            work_finished=c.clock()
            captured=capture_result(body)
            if (not isinstance(captured,CapturedResult) or captured.pin['content_digest']!=digest(data)
                    or captured.pin['package_digest']!=digest(captured.package_bytes)):
                raise QualificationHold('proof.durable_capture_binding')
            from .codec import parse_snapshot
            view=parse_snapshot(captured.package_bytes,__import__('crucis_causal.execution.api',fromlist=['Limits']).Limits())
            if view.package_id!=captured.pin['artifact']['package_id']:raise QualificationHold('proof.capture_package_mismatch')
            storage.write('result-'+str(ordinal)+'.package.json',captured.package_bytes,2*1048576)
            pin=captured.pin
            c.save_result(operation,waiting,pin,work_finished_ns=work_finished)
            durable=lookup(c.path,operation)['checks'][ordinal]['saved']
            saved.append({'input_key':check['input_key'],'result':pin,'facets':body['facets'],
                'work_finished':str(work_finished),'durable_result':str(durable)})
            waiting=None
            return ProtocolReply(canonical({'saved':check['check_key']}))
        timing={'timing_profile':m['proof_timing_profile']} if m.get('proof_timing_profile') is not None else {}
        result=self.process.run(program,descriptor,operation_id=operation,anchor_ns=anchor,
            work_end_ns=snapshot['work_end'],total_end_ns=snapshot['total_end'],live_gate=gate,
            on_line=on_line,clock=c.clock,**timing)
        storage.write('process-receipt.json',result.receipt_bytes,65536)
        receipt=result.receipt
        closed=c.close_phase(operation,settled=receipt['settlement']=='settled',receipt=digest(result.receipt_bytes))
        try:qualify(result,program=program,descriptor=descriptor,operation_id=operation)
        except QualificationHold as exc:raise PhaseHold(str(exc),result,operation,storage.root) from exc
        if (closed!='closed_complete' or receipt['anchor_ns']!=str(anchor)
                or receipt['work_end_ns']!=str(snapshot['work_end']) or receipt['total_end_ns']!=str(snapshot['total_end'])):
            raise QualificationHold('proof.phase_not_timely_complete')
        return PhaseWitness(_KEY,{'operation_id':operation,'control':str(c.path),'owner':m['owner'],'epoch':m['epoch'],
            'manifest':m['manifest'],'selection':m['proof_selection'],'scope':m['proof_scope'],
            'store_id':m['proof_store_id'],
            'source_digest':digest(raw),'receipt_digest':digest(result.receipt_bytes),'receipt':receipt,'results':saved})

    def lookup(self,operation):return lookup(self.control.path,operation)

    def restore(self,operation,*,root,program,qualify_capture,read_result):
        """Reconcile original durable evidence; no launch or numerical entry.

        qualify_capture is an installed evidence/authority port, not a boolean
        from the wire. It must return the exact restoration binding digest.
        read_result resolves a captured package and returns its validated R.
        """
        c=self.control;c._change(lambda db,m,now:None)
        snap=lookup(c.path,operation)
        if snap['state']!='closed_complete':raise QualificationHold('proof.original_phase_incomplete')
        root=Path(root)
        if not root.is_absolute() or any(p.is_symlink() for p in (root,*root.parents)):raise QualificationHold('proof.owned_storage_path')
        def read(name,maximum):
            path=root/name
            if path.is_symlink() or path.stat().st_size>maximum:raise QualificationHold('proof.recovery_file_bound')
            return path.read_bytes()
        descriptor=read('descriptor.json',262144)
        desc=json.loads(descriptor)
        from .proof_phase_worker import load_source_bundle
        source=load_source_bundle(root,desc)
        if desc['root']!=str(root) or desc['checks']!=snap['body']:
            raise QualificationHold('proof.recovery_source_mismatch')
        raw=read('process-receipt.json',65536)
        from .codec import loads
        from .api import Limits
        receipt=qualify_receipt(loads(raw,Limits(max_manifest_bytes='65536')),program=program,descriptor=descriptor,operation_id=operation)
        if (snap['closing']['receipt']!=digest(raw) or not snap['closing']['settled']
                or receipt['anchor_ns']!=str(snap['anchor']) or receipt['work_end_ns']!=str(snap['work_end'])
                or receipt['total_end_ns']!=str(snap['total_end'])):raise QualificationHold('proof.recovery_clock_or_closure_mismatch')
        results=[]
        for j,(check,recorded) in enumerate(zip(desc['checks'],snap['checks'])):
            result_raw=read('result-'+str(j)+'.json',1048576)
            package_raw=read('result-'+str(j)+'.package.json',2*1048576)
            pin=recorded['result']
            if recorded['state']!='result_recorded' or digest(result_raw)!=pin['content_digest'] or digest(package_raw)!=pin['package_digest']:
                raise QualificationHold('proof.recovery_result_mismatch')
            body=read_result(pin,package_raw)
            if canonical(body)!=result_raw or body['material_spec']!=check['material_spec'] or body['check_key']!=check['check_key']:
                raise QualificationHold('proof.recovery_semantic_mismatch')
            if recorded['saved'] is None or not snap['anchor']<=recorded['saved']<snap['work_end']:raise QualificationHold('proof.recovery_late_result')
            finish=[fact['body']['work_finished_ns'] for fact in snap['facts']
                if fact['kind']=='result_recorded' and fact['body']['check_key']==check['check_key'] and 'work_finished_ns' in fact['body']]
            if len(finish)!=1 or not snap['anchor']<=int(finish[0])<=recorded['saved']:
                raise QualificationHold('proof.original_work_finish_unestablished')
            results.append({'input_key':check['input_key'],'result':pin,'facets':body['facets'],
                'work_finished':finish[0],'durable_result':str(recorded['saved'])})
        binding={'operation_id':operation,'descriptor_digest':digest(descriptor),'source_digest':digest(source),
            'receipt_digest':digest(raw),'results':[x['result'] for x in results],'control':str(c.path)}
        if not callable(qualify_capture) or qualify_capture(binding)!=digest(canonical(binding)):
            raise QualificationHold('proof.recorded_capture_unqualified')
        with closing(c._db()) as db:m=c._meta(db)
        return PhaseWitness(_KEY,{'operation_id':operation,'control':str(c.path),'owner':m['owner'],'epoch':m['epoch'],
            'manifest':m['manifest'],'selection':m['proof_selection'],'scope':m['proof_scope'],'store_id':m['proof_store_id'],
            'source_digest':digest(source),'receipt_digest':digest(raw),'receipt':receipt,'results':results})
