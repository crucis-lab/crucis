"""Bounded file-only canned replies. No provider, key loader or network client.

DLV-08/09/10. This mechanical development fixture is not a scientific oracle.
It returns predeclared model text without rewriting actual native requests.
No recovery automatically retries a partially written response.
"""
import copy
import hashlib
import json
import os
from pathlib import Path


class CannedSpoolError(RuntimeError): pass


def _wire(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()+b'\n'


def _sha(raw): return hashlib.sha256(raw).hexdigest()


def _read(path,maximum):
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>maximum:
        raise CannedSpoolError('canned.member_unavailable_or_oversize')
    with path.open('rb') as stream: raw=stream.read(maximum+1)
    if len(raw)>maximum: raise CannedSpoolError('canned.member_oversize')
    return raw


def _json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result: raise CannedSpoolError('canned.duplicate_key')
            result[key]=value
        return result
    def constant(_): raise CannedSpoolError('canned.nonfinite')
    try: return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
    except (ValueError,RecursionError) as exc: raise CannedSpoolError('canned.invalid_json') from exc


def _write(path,raw):
    with path.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())


class CannedSpool:
    def __init__(self,requests,responses,plan,plan_sha256,scope_sha256,deadline,guard,clock):
        self.requests,self.responses=Path(requests).resolve(),Path(responses).resolve()
        if self.requests==self.responses or not self.requests.is_dir() or not self.responses.is_dir() or any(self.responses.iterdir()):
            raise CannedSpoolError('canned.explicit_fresh_spool_required')
        self.plan=copy.deepcopy(plan); self.plan_sha,self.scope_sha=plan_sha256,scope_sha256
        self.deadline,self.guard,self.clock=deadline,guard,clock
        if plan.get('schema')!='crucis.declared_canned_native/v1' or plan['limits']['actual_sends']>20:
            raise CannedSpoolError('canned.free_profile_required')
        self.completed=[]; self.claimed=set(); self.counts={}

    def _live(self):
        if self.clock()>=self.deadline or self.guard() is not True: raise CannedSpoolError('canned.original_clock_or_owner_denied')

    def available(self):
        if self.clock()>=self.deadline: raise CannedSpoolError('canned.original_clock_or_owner_denied')
        index=len(self.completed)+1
        if index>self.plan['limits']['actual_sends']:
            if (self.requests/('request-%04d.ready'%index)).exists(): raise CannedSpoolError('canned.request_cap')
            return False
        stem='request-%04d'%index; marker=self.requests/(stem+'.ready')
        if not marker.exists(): return False
        self._live()
        if index in self.claimed: raise CannedSpoolError('canned.prior_partial_response_no_retry')
        raw=_read(self.requests/(stem+'.body'),self.plan['limits']['body_bytes'])
        meta_raw=_read(self.requests/(stem+'.json'),65536); meta=_json(meta_raw)
        ready=_json(_read(marker,4096))
        if ready!={'metadata_sha256':_sha(meta_raw),'body_sha256':_sha(raw)} or meta.get('schema')!='crucis-native-broker-request/v1' or meta.get('index')!=index or meta.get('scope_sha256')!=self.scope_sha or meta.get('plan_sha256')!=self.plan_sha or meta.get('body_sha256')!=_sha(raw) or meta.get('body_bytes')!=len(raw):
            raise CannedSpoolError('canned.actual_request_binding')
        body=_json(raw)
        if not isinstance(body,dict) or body.get('model')!=self.plan['model'] or not isinstance(body.get('messages'),list):
            raise CannedSpoolError('canned.native_body_unqualified')
        role,key=meta.get('role'),meta.get('role_key')
        count=self.counts.get(role,0)+1
        if role not in self.plan['role_limits'] or count>self.plan['role_limits'][role]: raise CannedSpoolError('canned.role_cap')
        replies=self.plan['fixture']['responses']
        try:
            value=replies['Judge_catalog'][key] if role=='Judge_group' else replies['cycle_catalog'][key] if role=='cycle_removal' else replies[role]
        except (KeyError,TypeError) as exc: raise CannedSpoolError('canned.undeclared_reply') from exc
        content=value if isinstance(value,str) else json.dumps(value,allow_nan=False)
        response=_wire({'id':'CANNED-%04d'%index,'object':'chat.completion','created':0,'model':self.plan['model'],
            'service_tier':'default','_fixture_provider_response':True,'usage':self.plan['fixture']['usage'],
            'choices':[{'index':0,'message':{'role':'assistant','content':content},'finish_reason':'stop'}]})
        if len(response)>131072: raise CannedSpoolError('canned.reply_cap')
        self._live(); self.claimed.add(index)
        name='response-%04d'%index
        # Raw body and metadata are durable before the commit marker. A crash
        # before marker publication leaves an explicit partial response.
        metadata={'index':index,'scope_sha256':self.scope_sha,'native_sha256':_sha(raw),
            'accounting_state':'settled','state':'settled','accounting_reason':'canned_no_provider_request',
            'raw_available':True,'capture_complete':True,'http_status':200,'raw_bytes':len(response),'raw_sha256':_sha(response),
            'safe_headers':{},'delivery_disposition':'complete_safe_http_body_once'}
        _write(self.responses/(name+'.raw'),response); result=_wire(metadata)
        _write(self.responses/(name+'.json'),result)
        self._live(); _write(self.responses/(name+'.ready'),_wire({'metadata_sha256':_sha(result)}))
        self.counts[role]=count
        self.completed.append({'index':index,'request_sha256':_sha(raw),'response_sha256':_sha(response),'role':role,
            'provider_requests':0,'interpretation':'predeclared canned development reply'})
        return True
