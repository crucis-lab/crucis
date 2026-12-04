"""Opt-in read-only qualification for the local publication owner (DLV-08/09)."""
from dataclasses import dataclass
import json
import sqlite3
from time import monotonic_ns
from uuid import uuid4

from . import api, codec
from .authority import Authority
from .model import ExecutionError, canonical
from .publication import LocalPublicationStore
from .schema import validate_value


@dataclass(frozen=True, slots=True)
class PointerReading:
    state: str
    destination: str
    instance: str
    name: str
    boundary: int
    revision: str | None = None
    target: tuple | None = None
    reason: str = ""


class LocalPointerReader:
    """Separate owner-issued key capability. It cannot publish or advance pointers."""

    def __init__(self, store):
        if not isinstance(store, LocalPublicationStore):
            raise TypeError("s3.local_pointer_owner_required")
        self._store = store
        self._authority = Authority()
        self._instance = uuid4().hex

    def _binding(self, name, access):
        validate_value(name, "String")
        if not name or not isinstance(access, api.ReadCapability):
            raise ExecutionError("s3.pointer_read_scope")
        return {"destination": self._store.namespace, "instance": self._instance,
                "name": name, "packages": sorted(access.packages)}

    def authorize(self, name, access, owner_context):
        self._store._control(owner_context)
        return self._authority.issue(self._binding(name, access))

    def revoke(self, grant, owner_context):
        self._store._control(owner_context)
        self._authority.revoke(grant)

    def observe(self, destination, name, access, grant):
        store = self._store
        if destination != store.namespace:
            return self._hold(destination, name, "owner_instance_unavailable")
        try:
            self._authority.check(grant, self._binding(name, access))
        except ExecutionError:
            return self._hold(destination, name, "pointer_read_denied")
        try:
            with store._db() as db:
                db.execute("BEGIN")
                instance = db.execute("SELECT value FROM meta WHERE key='namespace'").fetchone()
                if instance is None or instance["value"] != destination:
                    return self._hold(destination, name, "owner_instance_unavailable")
                row = db.execute("SELECT revision, selection FROM pointers WHERE namespace=? AND name=?",
                                 (destination, name)).fetchone()
                if row is None:
                    return PointerReading("empty", destination, self._instance, name, monotonic_ns(), "0")
                selection = json.loads(row["selection"])
                package = selection.get("package_id")
                if not access.permits(package):
                    return self._hold(destination, name, "pointer_read_denied")
                digests = db.execute("SELECT DISTINCT digest FROM publications WHERE package=? LIMIT 2",
                                     (package,)).fetchall()
                if len(digests) != 1:
                    return self._hold(destination, name, "pointer_commit_unconfirmed")
                pin = json.loads(digests[0]["digest"])
                boundary = monotonic_ns()
                raw = store.artifacts.read(pin)
                view = codec.parse_snapshot(raw, store.limits, access=access)
                expected = view.package["roots"][0]
                if (view.package_id != package or view.digest != pin
                        or selection != {**expected, "binding": "external", "package_id": package}):
                    return self._hold(destination, name, "pointer_commit_mismatch")
                target = package, pin["value"], expected["target"]
                return PointerReading("observed", destination, self._instance, name, boundary,
                                      str(row["revision"]), target)
        except (sqlite3.Error, OSError, ExecutionError, KeyError, ValueError, TypeError):
            return self._hold(destination, name, "pointer_read_unavailable")

    def _hold(self, destination, name, reason):
        return PointerReading("unavailable", destination, self._instance, name, monotonic_ns(), reason=reason)
