"""Bounded inspection of explicitly supplied S7 package bytes."""
import argparse
import json

from . import codec


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="check exact wire syntax and local references")
    inspect.add_argument("snapshot")
    args = parser.parse_args(argv)
    maximum = codec.Limits().wire.snapshot_bytes
    try:
        with open(args.snapshot, "rb") as source:
            snapshot = codec.inspect(source.read(maximum + 1))
    except (OSError, codec.WireError) as exc:
        print(json.dumps({"state": "invalid", "issue": getattr(exc, "code", "read_unavailable")}))
        return 2
    print(json.dumps({"state": "inspected", "scope": "wire_and_local_references",
                      "snapshot_id": snapshot.snapshot_id, "sha256": snapshot.digest}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
