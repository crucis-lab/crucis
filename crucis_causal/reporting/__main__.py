"""Offline S6 inspection and verification of explicitly supplied bytes."""
import argparse
import json
from pathlib import Path

from crucis_causal.execution.api import supplied_read
from crucis_causal.execution.codec import loads as strict_loads
from crucis_causal.execution.model import ExecutionError

from .codec import Limits, WireError, inspect, local
from .resolution import ResolutionError, resolve
from .verification import verify_supplied


def _read(path, maximum):
    with Path(path).open("rb") as stream:
        raw = stream.read(maximum + 1)
    if len(raw) > maximum:
        raise WireError("supplied_file_limit")
    return raw


def _named(rows, per_file, total, maximum, *, artifact=False):
    if len(rows) > maximum:
        raise WireError("supplied_file_count_limit")
    result = {}
    used = 0
    for row in rows:
        key, separator, filename = row.partition("=")
        if not separator or not key or not filename:
            raise WireError("named_input_required")
        if artifact:
            key = tuple(key.split(":", 1))
            if len(key) != 2 or not all(key):
                raise WireError("artifact_coordinate_required")
        if key in result:
            raise WireError("duplicate_supplied_key")
        raw = _read(filename, min(per_file, total - used))
        used += len(raw)
        result[key] = raw
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    syntax = commands.add_parser("inspect", help="inspect exact local package syntax")
    syntax.add_argument("snapshot")
    verify = commands.add_parser("verify", help="check one certificate role using supplied local bytes")
    verify.add_argument("snapshot")
    verify.add_argument("certificate")
    verify.add_argument("check")
    verify.add_argument("--context", required=True, help="local JSON with verifier, access_scope and boundary")
    verify.add_argument("--dependency", action="append", default=[], metavar="PACKAGE=PATH")
    verify.add_argument("--artifact", action="append", default=[], metavar="PACKAGE:RECORD=PATH")
    args = parser.parse_args(argv)
    limits = Limits()
    try:
        snap = inspect(_read(args.snapshot, limits.wire.snapshot_bytes), limits)
        if args.command == "inspect":
            print(json.dumps({"snapshot_id": snap.snapshot_id, "account_id": snap.account_id,
                              "sha256": snap.digest, "scope": "wire_syntax"}))
            return 0
        dependencies = _named(args.dependency, limits.wire.snapshot_bytes, limits.wire.closure_bytes,
                              limits.wire.external_snapshots)
        artifacts = _named(args.artifact, limits.artifact_bytes, limits.all_artifact_bytes,
                           limits.wire.records, artifact=True)
        context = strict_loads(_read(args.context, limits.wire.snapshot_bytes), limits.wire.execution_limits())
        if (not isinstance(context, dict) or context.keys() != {"verifier", "access_scope", "boundary"}
                or not isinstance(context["boundary"], dict)):
            raise WireError("verification_context_shape")
        account = resolve(snap, dependencies, supplied_read({snap.snapshot_id, *dependencies}),
                          limits, artifacts=artifacts)
        report = verify_supplied(account, local(args.certificate, "s6.certificate"), args.check, **context)
        print(json.dumps({"check": report.check_key, "state": report.state, "issue": report.issue,
                          "snapshot_id": snap.snapshot_id}))
        return 0 if report.state == "passed" else 1
    except (OSError, ValueError, ExecutionError, ResolutionError) as exc:
        print(json.dumps({"state": "held", "issue": getattr(exc, "code", "explicit_input_unavailable")}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
