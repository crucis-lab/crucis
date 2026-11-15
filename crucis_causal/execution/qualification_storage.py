"""Precharged adapters for the existing immutable store and S3 SQLite ports.

Every connection reapplies the page ceiling. The main DB and DELETE rollback
journal share their reservation; no WAL mode or silent partition increase.
"""
from contextlib import contextmanager
from pathlib import Path
from .qualification_control import QualificationHold,cap_database,RetainedStore
from .store import ArtifactStore
from .journal import Journal
from .owners import LocalOwner
from .publication import LocalPublicationStore
from .model import digest


class RetainedArtifacts:
    def __init__(self,root,quota):
        self.root=Path(root).resolve();self.quota=quota
        self.inner=ArtifactStore(self.root,max_bytes=str(16*1048576))

    def stage(self,raw):
        if type(raw) is not bytes or len(raw)>16*1048576:raise QualificationHold('window.artifact_item')
        dest=self.inner._path(digest(raw)['value'])
        if dest.exists():
            if self.inner.read(digest(raw))!=raw:raise QualificationHold('window.artifact_integrity')
            return digest(raw)
        relative=dest.relative_to(self.quota.root)
        self.quota.allocate(relative,2*len(raw),items=2)
        return self.inner.stage(raw)

    def read(self,expected):return self.inner.read(expected)
    def orphans(self,*args,**kwargs):return self.inner.orphans(*args,**kwargs)


class DatabaseQuota:
    def _reserve(self,root,name,quota,capacity):
        if type(capacity) is not int or not 131072<=capacity<=64*1048576:
            raise QualificationHold('window.database_partition')
        self.database_capacity=capacity
        path=Path(root).resolve()/name
        quota.allocate(path.relative_to(quota.root),capacity,items=4)

    @contextmanager
    def _db(self):
        with super()._db() as db:
            cap_database(db,self.database_capacity)
            yield db


class BoundedJournal(DatabaseQuota,Journal):
    def __init__(self,root,*,quota,database_capacity=64*1048576,**kwargs):
        self._reserve(root,'history.sqlite3',quota,database_capacity)
        if 'artifacts' not in kwargs:
            metadata=RetainedStore(quota.root,quota.control,quota.partition.split('.')[0]+'.metadata')
            kwargs['artifacts']=RetainedArtifacts(Path(root)/'artifacts',metadata)
        super().__init__(root,**kwargs)


class BoundedOwner(DatabaseQuota,LocalOwner):
    def __init__(self,root,*args,quota,database_capacity=64*1048576,**kwargs):
        self._reserve(root,'owner.sqlite3',quota,database_capacity)
        super().__init__(root,*args,**kwargs)


class BoundedPublicationStore(DatabaseQuota,LocalPublicationStore):
    def __init__(self,root,*args,quota,database_capacity=32*1048576,effect_gate=None,**kwargs):
        self.effect_gate=effect_gate
        self._reserve(root,'publication.sqlite3',quota,database_capacity)
        super().__init__(root,*args,**kwargs)
        metadata=RetainedStore(quota.root,quota.control,quota.partition.split('.')[0]+'.metadata')
        self.artifacts=RetainedArtifacts(Path(root)/'artifacts',metadata)

    def _effect(self,name,method,*args,**kwargs):
        if self.effect_gate is None or self.effect_gate(name) is not True:
            raise QualificationHold('window.material_effect_not_authorized')
        return method(*args,**kwargs)

    def publish(self,*a,**k):return self._effect('publish',super().publish,*a,**k)
    def lookup_commit(self,*a,**k):return self._effect('lookup_commit',super().lookup_commit,*a,**k)
    def cas_pointer(self,*a,**k):return self._effect('cas_pointer',super().cas_pointer,*a,**k)
    def install_copy(self,*a,**k):return self._effect('install_copy',super().install_copy,*a,**k)
    def locate(self,*a,**k):return self._effect('locate',super().locate,*a,**k)
    def revoke(self,*a,**k):return self._effect('revoke',super().revoke,*a,**k)
    def delete(self,*a,**k):return self._effect('delete',super().delete,*a,**k)
