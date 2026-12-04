"""Private subprocess entry point for the owned local Q1 pilot."""

import json
import sys
import time

from .policies import finish, plan, simulate


def main():
    request = json.load(sys.stdin)
    if 'delay_seconds' in request:
        time.sleep(request['delay_seconds'])

    stage = request['stage']
    if stage == 'collect_late':
        print(json.dumps({'status': 'ok', 'receipts': request['receipts']}, allow_nan=False))
        return
    packet, arm = request['packet'], request['arm']
    if stage == 'plan':
        output = {'plan': plan(packet, arm)}
    elif stage == 'simulate':
        output = {'result': simulate(packet, request['reference'], request['plan']['request'])}
    elif stage == 'finish':
        output = {'decision': finish(packet, arm, request['plan'], request['result'])}
    else:
        raise ValueError(f'Unknown local pilot step {stage!r}')
    print(json.dumps({'status': 'ok', **output}, allow_nan=False))


if __name__ == '__main__':
    main()
