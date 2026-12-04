
"""Inspect and prepare S5 findings from explicitly supplied local bytes."""

import argparse
from hashlib import sha256
import json
import re
from pathlib import Path

from crucis_causal.execution.api import supplied_read
from crucis_causal.execution.codec import loads
from crucis_causal.execution.model import ExecutionError

from .codec import VERSION, Limits, WireError, inspect
from .planning import RuleDescriptor, RuleRegistry, prepare
from .resolution import ResolutionError, resolve


def _read(path, limit):
    if limit < 0:
        raise WireError("closure_byte_limit")
    with Path(path).open("rb") as source:
        raw = source.read(limit + 1)
    if len(raw) > limit:
        raise WireError("supplied_file_limit")
    return raw


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspection = commands.add_parser("inspect", help="Validate exact snapshot bytes")
    inspection.add_argument("snapshot")
    planning = commands.add_parser("prepare", help="Check supplied evidence without evaluation")
    planning.add_argument("snapshot")
    planning.add_argument("assessment")
    planning.add_argument("--dependency", action="append", default=[], metavar="PACKAGE_ID=FILE")
    planning.add_argument("--descriptor", help="Explicit metadata-only rule descriptor JSON")
    args = parser.parse_args(argv)
    limits = Limits()
    try:
        snapshot = inspect(_read(args.snapshot, limits.wire.snapshot_bytes), limits)
        if args.command == "inspect":
            report = {"state": "valid_wire", "snapshot_id": snapshot.snapshot_id,
                      "sha256": sha256(snapshot.source_bytes).hexdigest(),
                      "records": len(snapshot.package["records"])}
        else:
            if len(args.dependency) > limits.wire.external_snapshots:
                raise WireError("dependency_limit")
            supplied = {}
            remaining = limits.wire.closure_bytes - len(snapshot.source_bytes)
            for option in args.dependency:
                ident, delimiter, path = option.partition("=")
                if not ident or not delimiter or not path or ident in supplied:
                    raise WireError("dependency_argument")
                raw = _read(path, min(limits.wire.snapshot_bytes, remaining))
                supplied[ident] = raw
                remaining -= len(raw)
            view = resolve(snapshot, supplied, supplied_read({snapshot.snapshot_id, *supplied}), limits)
            selected = {"ref_kind": "local", "target_id": args.assessment,
                        "expected_contract": {"name": "s5.assessment", "version": VERSION}}
            descriptors = []
            if args.descriptor:
                raw = _read(args.descriptor, min(limits.wire.snapshot_bytes, remaining))
                value = loads(raw, limits.wire.execution_limits())
                fields = ("name", "version", "implementation_digest", "declaration_digest")
                if (not isinstance(value, dict) or value.keys() != set(fields)
                        or any(not isinstance(value[field], str) or not value[field] for field in fields)
                        or any(re.fullmatch(r"[0-9a-f]{64}", value[field]) is None for field in fields[2:])):
                    raise WireError("descriptor_shape")
                descriptors.append(RuleDescriptor(*(value[field] for field in fields), lambda *_: True))
            prepared = prepare(selected, view, RuleRegistry(descriptors))
            report = {"state": "prepared_metadata" if prepared.state == "ready" else prepared.state,
                      "issues": prepared.issues, "qualified": False, "work_performed": False}
        print(json.dumps(report, sort_keys=True))
        return 0
    except (OSError, WireError, ResolutionError, ExecutionError) as exc:
        print(json.dumps({"state": "rejected", "code": getattr(exc, "code", "s5.supplied_file_unavailable")}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
