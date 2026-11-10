"""Command line for the versioned local Q1 pilot."""

import argparse
import json

from .evidence import verify_report
from .manifest import make_manifest
from .pilot import output_path, read_json, rehearse, run_development, verify_rehearsal, write_json
from .scheduler import read_journal


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('prepare', help='write the public development manifest')
    prepare.add_argument('--out', required=True)
    qualify = commands.add_parser('rehearse', help='run known-answer cases and time local recovery')
    qualify.add_argument('--manifest', required=True)
    qualify.add_argument('--out', required=True)
    check = commands.add_parser('verify-rehearsal', help='recompute the timing and qualification evidence')
    check.add_argument('--manifest', required=True)
    check.add_argument('--rehearsal', required=True)
    run = commands.add_parser('run', help='admit the sampled local development wave')
    run.add_argument('--manifest', required=True)
    run.add_argument('--rehearsal', required=True)
    run.add_argument('--out', required=True)
    report = commands.add_parser('verify', help='recompute a local pilot report')
    report.add_argument('--manifest', required=True)
    report.add_argument('--journal', required=True)
    report.add_argument('--report', required=True)
    report.add_argument('--late-evidence')
    args = parser.parse_args(argv)
    try:
        if args.command == 'prepare':
            write_json(output_path(args.out), make_manifest())
            result = {'manifest': args.out}
        else:
            manifest = read_json(args.manifest)
            if args.command == 'rehearse':
                result = rehearse(manifest, args.out)
            elif args.command == 'verify-rehearsal':
                result = verify_rehearsal(manifest, args.rehearsal)
            elif args.command == 'run':
                path, data = run_development(manifest, args.out, args.rehearsal)
                result = {'report': str(path), 'status': data['status'], 'counts': data['counts']}
            else:
                late = read_json(args.late_evidence) if args.late_evidence else ()
                verify_report(manifest, read_journal(args.journal), read_json(args.report), late)
                result = {'verified': True}
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f'Q1 pilot: {error}\n')
    print(json.dumps(result, allow_nan=False))
    if args.command in ('rehearse', 'verify-rehearsal') and not result['development_admission']:
        return 1
    if args.command == 'run' and result['status'] != 'complete':
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
