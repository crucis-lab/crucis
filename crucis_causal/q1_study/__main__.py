"""Offline bounded inspection. No generator, network, credential or dispatch port."""
import argparse,json
from pathlib import Path
from . import records
from crucis_causal.execution.model import ExecutionError


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('inspect','plan'))
    parser.add_argument('kind',choices=tuple(records.BODIES))
    parser.add_argument('file',type=Path)
    args=parser.parse_args(argv)
    try:
        with args.file.open('rb') as f:raw=f.read(16777217)
        if len(raw)>16777216:raise ExecutionError('study.manifest_bytes')
        value=records.loads(args.kind,raw)
        result={'kind':args.kind,'contract':value['contract'],'id':value['id'],
                'scope':'wire structure only; dependencies and scientific/native evidence require separate qualification',
                'dispatch_authority':'not_conferred','main_launch_authorized':False}
        if args.action=='plan':result['next']='resolve exact supplied dependencies and qualifications before effect admission'
        print(json.dumps(result));return 0
    except (OSError,ValueError,ExecutionError) as e:
        print(json.dumps({'state':'held','reason':getattr(e,'code',str(e))}));return 1


if __name__=='__main__':raise SystemExit(main())
