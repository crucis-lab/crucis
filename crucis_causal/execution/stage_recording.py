"""Owned in-memory recording of the declared-stage sidecar (DLV-08/09/10).

Pure preparation is separate from existing S3 store/journal publication effects.
A sealed draft retains exact bytes for storage retries. A changed assessment
needs a new occurrence and explicit reassessment lineage; it never overwrites an
earlier record. No scientific qualifier, grant or default oracle is installed.
"""
import copy
from dataclasses import dataclass

from . import api, codec, stage_records as records
from .coordinator import typed_document
from .model import ExecutionError, canonical, contract, index, qualified, reference, scope

PROJECTION = {'name':'crucis.declared_stage_document.recorded_evidence','version':records.SCOPE_VERSION}


@dataclass(frozen=True, slots=True)
class FrozenRecords:
    view: api.PinnedView
    dependencies: tuple
    references_bytes: bytes

    @property
    def references(self): return codec.loads(self.references_bytes,api.Limits())


class Recorder:
    """One caller-owned S3 builder; seal once, retain, then use S3 publication.

    The supplied reader grants access only to its original sources. New local
    storage snapshots are constructed here and added as owned metadata; this
    does not mint authority over any external path, store or provider.
    """
    def __init__(self,builder,read,audience):
        resolver=records.resolver_for(read); value,pid=resolver.record(audience,audience['package_id']); resolver.closure(pid)
        if value['record_type']!='s3.audience': raise ExecutionError('crucis.recording_audience_required')
        if builder.package_id in {v.package_id for v in read.views}: raise ExecutionError('crucis.recording_fresh_identity_required')
        if set(builder._records)!={builder.producer['target']}: raise ExecutionError('crucis.recording_empty_builder_required')
        self.builder,self.read,self.audience=builder,read,copy.deepcopy(audience)
        self._bodies={}; self._references={}; self._stores={}; self._diagnostics=[]; self._sealed=None; self._seal_root=None

    def append(self,shape,value):
        if self._seal_root is not None: raise ExecutionError('crucis.recording_already_sealed')
        body=records.validate(shape,value)
        if 'id' not in body: raise ExecutionError('crucis.recording_occurrence_required')
        rid=body['id']; raw=canonical(body); fingerprint=(shape,raw)
        if rid in self._bodies:
            if self._bodies[rid]!=fingerprint: raise ExecutionError('crucis.recording_occurrence_conflict')
            return copy.deepcopy(self._references[rid])
        if rid in self.builder._records: raise ExecutionError('crucis.recording_occurrence_conflict')
        # The stable sidecar occurrence is also the typed carrier's identity.
        # Capture its raw storage once; retrying append reuses that exact carrier.
        ref,store=typed_document(self.builder,records.selected(shape),body)
        generated=self.builder._records.pop(ref['target'])
        generated['id']=rid
        self.builder.ingest([generated]); ref={**ref,'target':rid}
        self._stores[store.package_id]=store
        result=qualified(ref,self.builder.package_id)
        self._bodies[rid]=fingerprint; self._references[rid]=result
        return copy.deepcopy(result)

    def diagnostic(self,code,subjects,evidence=(),details=''):
        if self._seal_root is not None: raise ExecutionError('crucis.recording_already_sealed')
        ref=self.builder.add('diagnostic',{'code':code,'scope':scope(*subjects),'details':details,'evidence':list(evidence)})
        self._diagnostics.append(ref)
        return qualified(ref,self.builder.package_id)

    def seal(self):
        if self._sealed is not None: return self._sealed
        if not self._references and not self._diagnostics: raise ExecutionError('crucis.recording_empty_package')
        dependencies={v.package_id:v for v in (*self.read.views,*self._stores.values())}
        if self._seal_root is None:
            self._seal_root=self.builder.add('projection_view',{'view_role':'audience_projection','audience':self.audience,
                'projection_contract':PROJECTION,'members':index([reference(r['target'],'typed_payload') for r in self._references.values()]),
                'claims':index(),'limits':index(self._diagnostics)})
        view=codec.parse_snapshot(codec.dumps(self.builder.package(self._seal_root,tuple(dependencies.values())),self.read.limits),self.read.limits)
        sources=(*dependencies.values(),view)
        read=api.PinnedReadContext(sources,api.supplied_read(v.package_id for v in sources),self.read.registry,self.read.limits)
        resolver=records.resolver_for(read); resolver.closure(view.package_id)
        # Resolve every typed field and supplied dependency before a draft can
        # be selected for immutable S3 publication. No locator is followed.
        for rid,(shape,_) in self._bodies.items(): records.typed(self._references[rid],shape,read)
        self._sealed=FrozenRecords(view,tuple(dependencies.values()),canonical(self._references))
        return self._sealed
