"""Aggregate conservative retention cover using the existing durable counter.

In this separate storage profile, `requests` counts storage-allocation commands,
not model requests. Partial reservations remain charged; no historical deletion
or automatic release is used to make room.
"""
from crucis_causal.q1_study.runtime import Counter, Envelope
from crucis_causal.execution.store import ArtifactStore
from crucis_causal.execution.model import digest
from .contracts import require


class Retention:
    def __init__(self, counter, envelope, store, elapsed_ns):
        require(isinstance(counter,Counter) and isinstance(envelope,Envelope)
                and isinstance(store,ArtifactStore) and callable(elapsed_ns), 'retention_objects')
        require(envelope.profile.startswith('qda.retention.1.') and 0 < envelope.requests <= 16384
                and envelope.fits == 0 and envelope.bytes <= 2*1024**3, 'retention_envelope')
        self.counter,self.envelope,self.store,self.elapsed_ns=counter,envelope,store,elapsed_ns

    def reserve(self, key, maximum):
        require(type(key) is str and len(key) == 64 and all(c in '0123456789abcdef' for c in key)
                and type(maximum) is int and 0 < maximum <= 16777216,'retention_reservation')
        require(self.elapsed_ns() < self.envelope.collection_ns,'retention_deadline')
        existing={name:(kind,n) for name,kind,n,_ in self.counter.snapshot()}
        for marker,kind,n in [('write.'+key,'requests',1),('bytes.'+key,'bytes',maximum)]:
            if marker in existing:require(existing[marker] == (kind,n),'retention_binding_changed')
            else:self.counter.enter(marker,kind,n,self.elapsed_ns(),envelope=self.envelope)
        return {'key':key,'maximum':maximum}

    def put(self, allocation, raw):
        require(type(allocation) is dict and set(allocation) == {'key','maximum'}
                and type(raw) is bytes and len(raw) <= allocation['maximum'],'retention_write')
        self.reserve(allocation['key'],allocation['maximum'])
        marker='install.'+allocation['key']
        if any(name == marker for name,_,_,_ in self.counter.snapshot()):
            # An earlier install may have crashed. Reconcile existing exact
            # bytes only; never use one allocation for fresh retained bodies.
            pin=digest(raw)
            require(self.store.read(pin) == raw,'retention_install_unresolved')
            return pin
        self.counter.enter(marker,'requests',1,self.elapsed_ns(),envelope=self.envelope)
        return self.store.stage(raw)

    def coverage(self):
        rows=self.counter.snapshot()
        return {'reserved_byte_cover':sum(n for _,kind,n,_ in rows if kind == 'bytes'),
                'storage_allocations':sum(n for _,kind,n,_ in rows if kind == 'requests'),
                'actual_retained_bytes_measured':False,'provider_requests_inferred':False}
