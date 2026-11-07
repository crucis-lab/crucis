
"""Build exact references for a new finding snapshot from authorized source bytes."""

from hashlib import sha256
import json

from .codec import VERSION
from .resolution import ResolutionError


def contract(name):
    return {"name": name, "version": VERSION}


def local(ident, kind):
    return {"ref_kind": "local", "target_id": ident, "expected_contract": contract("s5." + kind)}


def record(ident, kind, **payload):
    name = "s5." + kind
    return {"id": ident, "kind": name, "contract": contract(name), "payload": payload}


class Dependencies:
    def __init__(self, view):
        self.supplied = {key: raw for key, raw in view.supplied.items() if view.access.permits(key)}
        self.descriptors = {}
        self.add(view.snapshot.snapshot_id, view.snapshot.source_bytes)

    def add(self, package, raw):
        if package in self.supplied and self.supplied[package] != raw:
            raise ResolutionError("recording_dependency_conflict")
        self.supplied[package] = raw

    def reference(self, package, record_id, expected, selector=None):
        if package not in self.descriptors:
            raw = self.supplied.get(package)
            if raw is None:
                raise ResolutionError("recording_dependency_unavailable")
            self.descriptors[package] = {
                "key": "p." + sha256(package.encode("utf-8")).hexdigest(), "package_id": package,
                "format": json.loads(raw)["format"],
                "pin": {"algorithm": "sha256", "digest": sha256(raw).hexdigest(), "length": str(len(raw)),
                        "extent": {"extent_kind": "whole"}},
            }
        ref = {"ref_kind": "external", "dependency_key": self.descriptors[package]["key"],
               "target_id": record_id, "expected_contract": expected}
        if selector is not None:
            ref["selector"] = selector
        return ref

    def selected(self, item, selector=None):
        return self.reference(item.package_id, item.record_id, item.contract, selector)
