"""Run, reopen, and verify the local Q1 pilot and its qualification receipts."""

from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

from crucis_causal.execution.model import canonical

from .evidence import build_report, collect_late, fingerprint, verify_report
from .manifest import validate_manifest
from .policies import assess, policy_view
from .runner import LocalRunner, step_input
from .scheduler import read_journal, run_pilot


TIMING_BLOCK = 'q-useful_action'
TIMING_ARM = 'routine'
_BUILD_FILES = ('manifest.py', 'policies.py', 'scheduler.py', 'runner.py', 'worker.py',
                'evidence.py', 'pilot.py')


def read_json(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f'Duplicate JSON field in {path}')
        return result

    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique)


def write_json(path, value):
    path = Path(path)
    data = canonical(value) + b'\n'
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.pilot-', delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temporary.unlink()
            raise
    try:
        if os.name == 'nt':
            os.rename(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def output_path(path):
    path = Path(path).resolve()
    checkout = Path(__file__).resolve().parents[2]
    if (checkout / 'pyproject.toml').exists() and path.is_relative_to(checkout):
        raise ValueError('Choose an output location outside the Crucis checkout')
    if str(path).startswith('\\\\'):
        raise ValueError('Pilot evidence requires local storage')
    return path


def _build_identity():
    root = Path(__file__).resolve().parent
    return {name: sha256((root / name).read_bytes()).hexdigest() for name in _BUILD_FILES}


def _runtime_identity():
    return fingerprint([platform.node(), platform.system(), platform.machine(),
                        sys.version, str(Path(sys.executable).resolve())])


def _adjudicable(block, arm, plan, result, decision):
    return assess(policy_view(block['packet'], arm), block['reference'], arm,
                  plan, result, decision)['adjudicable']


def _local_receipts(root, runner):
    """Retain worker replies before returning them to the coordinator."""
    root.mkdir(exist_ok=True)

    def execute(stage, payload, allowance):
        output = runner(stage, payload, allowance)
        write_json(root / (payload['attempt_id'] + '.json'), output)
        return output

    def observe(stage, payload, allowance):
        path = root / (payload['attempt_id'] + '.json')
        if not path.exists():
            return {'status': 'unconfirmed', 'reason': 'no_durable_worker_reply'}
        output = read_json(path)
        if output.get('input_sha256') != fingerprint(step_input(stage, payload)):
            return {'status': 'unconfirmed', 'reason': 'worker_reply_input_mismatch'}
        return output

    return execute, observe


def _sample_clock(journal):
    block = journal['blocks'][TIMING_BLOCK]
    arms = []
    for arm, state in block['arms'].items():
        steps = state['steps']
        policy = sum(steps[name]['output']['elapsed_ms'] for name in ('plan', 'finish'))
        action = steps.get('simulate')
        elapsed = action['output']['elapsed_ms'] if action else 0
        arms.append({'arm': arm, 'policy_ms': policy, 'follow_up_ms': elapsed,
                     'fits': policy <= 120_000 and elapsed <= 60_000})
    events = [event for event in journal['events'] if event.get('block_id') == TIMING_BLOCK]
    start = next(event['at'] for event in events if event['kind'] == 'block_started')
    receipts = next(event['at'] for event in events if event['kind'] == 'block_receipt_started')
    close = next(event['at'] for event in events if event['kind'] == 'block_result')
    return {'block': TIMING_BLOCK, 'arms': arms, 'follow_ups': sum('simulate' in a['steps']
            for a in block['arms'].values()), 'elapsed_ms': round((close - start) * 1000),
            'receipt_ms': round((close - receipts) * 1000), 'disposition': block['status']}


def _timing(manifest, qualification, timeout, recovery):
    identity = fingerprint(manifest)
    for journal in (qualification, timeout, recovery):
        if journal['mode'] != 'qualification' or journal['manifest_sha256'] != identity:
            raise ValueError('Timing rehearsal must refer to the same qualification manifest')
    for journal in (timeout, recovery):
        if journal['selection'] != [TIMING_BLOCK]:
            raise ValueError('Timing and recovery rehearsal used an unexpected block')
        build_report(manifest, journal)
    sample = _sample_clock(qualification)
    failed = timeout['blocks'][TIMING_BLOCK]['arms'][TIMING_ARM]['steps']['simulate']
    receipt = failed['output']
    events = [event for event in recovery['events'] if event.get('block_id') == TIMING_BLOCK
              and event.get('arm') == TIMING_ARM and event.get('stage') == 'simulate']
    same_attempt = len({event['attempt_id'] for event in events}) == 1
    one_dispatch = sum(event['kind'] == 'step_started' for event in events) == 1
    reconciled = any(event['kind'] == 'step_result' and event.get('via') == 'reconciliation'
                     and event['status'] == 'ok' for event in events)
    preserved = (same_attempt and one_dispatch and reconciled
                 and any(event['kind'] == 'step_unknown' for event in events)
                 and sum(event['kind'] == 'wave_started' for event in recovery['events']) == 1
                 and recovery['status'] == 'complete' and recovery['counts']['debited_actions'] == 2)
    timed_out = (failed['status'] == 'recoverable_gap' and receipt['settled'] is True
                 and receipt['reason'] == 'local_subprocess_timeout'
                 and receipt['timeout_ms'] <= 60_000
                 and receipt['timeout_ms'] <= receipt['elapsed_ms'] <= 120_000
                 and timeout['counts']['debited_actions'] == 2)
    fits = (sample['disposition'] == 'adjudicable' and len(sample['arms']) == 3
            and all(arm['fits'] for arm in sample['arms']) and sample['follow_ups'] == 2
            and sample['elapsed_ms'] <= 540_000 and sample['receipt_ms'] <= 60_000)
    return {'manifest_sha256': identity, 'build_sha256': _build_identity(),
            'runtime_sha256': _runtime_identity(),
            'largest_block': sample,
            'timeout': {'attempt_id': failed['attempt_id'], 'receipt': receipt,
                        'settled_and_debited': timed_out},
            'recovery': {'attempt_id': events[0]['attempt_id'] if events else None,
                         'same_attempt_and_wave': preserved},
            'journal_sha256': {name: fingerprint(journal) for name, journal in
                               (('qualification', qualification), ('timeout', timeout), ('recovery', recovery))},
            'development_admission': fits and timed_out and preserved and receipt['timeout_ms'] >= 59_000}


def _verify_expectations(manifest, report):
    expected = sum(len(block['reference']['expected']) for block in manifest['blocks']
                   if block['lane'] == 'qualification')
    if (expected == 0 or report['status'] != 'complete'
            or report['known_answer_checks'] != {'checked': expected, 'matched': expected}):
        raise ValueError('Known-answer packets did not all match their independent expectations')
    expected_returns = {
        'q-useful_action-denied': {'status': 'denied', 'settings': None},
        'q-useful_action-missing': {'status': 'unknown', 'settings': None},
        'q-useful_action-drift': {'status': 'observed', 'settings': [2, 2, 4]},
        'q-useful_action-late': {'status': 'late', 'settings': [2, 1, 3]},
    }
    actual_returns = {block['id']: arm['return'] for block in report['blocks']
                      for arm in block['arms'] if arm['arm'] == 'selective'
                      and block['id'] in expected_returns}
    if actual_returns != expected_returns:
        raise ValueError('Observed qualification returns differ from their independent expectations')
    late = [arm for block in report['blocks'] for arm in block['arms'] if arm['later_assessment']]
    if not any(arm['decision']['claim'] == 'hold' and arm['later_assessment']['decision']['claim'] == 'Y->X'
               for arm in late):
        raise ValueError('Missing linked later reversal rehearsal')
    if not any(arm['decision']['claim'] == 'hold' and arm['later_assessment']['decision']['claim'] == 'direct_effect'
               for arm in late):
        raise ValueError('Missing linked later pump rehearsal')


def rehearse(manifest, destination, *, test_timeout=None):
    """Exercise the exact qualification lane and actual subprocess timeout."""
    validate_manifest(manifest)
    root = output_path(destination)
    root.mkdir(parents=True, exist_ok=False)
    write_json(root / 'manifest.json', manifest)
    runner = LocalRunner()
    qualification = run_pilot(manifest, root / 'qualification.sqlite', runner,
                              qualification=True, adjudicate=_adjudicable)
    late = collect_late(manifest, qualification, runner)
    write_json(root / 'late-evidence.json', late)
    report = build_report(manifest, qualification, late)
    write_json(root / 'qualification.json', report)
    _verify_expectations(manifest, report)

    selection = {'qualification': True, 'block_ids': [TIMING_BLOCK], 'adjudicate': _adjudicable}
    slow = LocalRunner(slow_step=(TIMING_BLOCK, TIMING_ARM, 'simulate'), timeout_limit=test_timeout)
    timeout = run_pilot(manifest, root / 'timeout.sqlite', slow, **selection)
    if run_pilot(manifest, root / 'timeout.sqlite', runner, **selection) != timeout:
        raise ValueError('Reopening the settled timeout changed the record')

    captured = []
    execute, _ = _local_receipts(root / 'recovery-receipts', runner)

    def lose_reply(stage, payload, allowance):
        output = execute(stage, payload, allowance)
        if stage == 'simulate' and payload['arm'] == TIMING_ARM:
            captured.append(payload['attempt_id'])
            return {'status': 'unconfirmed', 'reason': 'qualification_fixture_lost_reply'}
        return output

    held = run_pilot(manifest, root / 'recovery.sqlite', lose_reply, **selection)
    if held['status'] != 'held' or len(captured) != 1:
        raise ValueError('Unconfirmed fixture action failed to hold admission')

    resumed, observe_existing = _local_receipts(root / 'recovery-receipts', LocalRunner())
    recovery = run_pilot(manifest, root / 'recovery.sqlite', resumed,
                         reconcile=observe_existing, **selection)
    timing = _timing(manifest, qualification, timeout, recovery)
    write_json(root / 'timing.json', timing)
    return timing


def verify_rehearsal(manifest, directory):
    root = Path(directory)
    if canonical(read_json(root / 'manifest.json')) != canonical(manifest):
        raise ValueError('Rehearsal uses a different development manifest')
    qualification = read_journal(root / 'qualification.sqlite')
    timeout = read_journal(root / 'timeout.sqlite')
    recovery = read_journal(root / 'recovery.sqlite')
    report = read_json(root / 'qualification.json')
    verify_report(manifest, qualification, report, read_json(root / 'late-evidence.json'))
    _verify_expectations(manifest, report)
    timing = _timing(manifest, qualification, timeout, recovery)
    if canonical(read_json(root / 'timing.json')) != canonical(timing):
        raise ValueError('Timing receipt differs from the recomputed rehearsal')
    if not timing['development_admission']:
        raise ValueError('Rehearsal has not qualified the declared development clock limits')
    return timing


def run_development(manifest, directory, rehearsal):
    validate_manifest(manifest)
    timing = verify_rehearsal(manifest, rehearsal)
    root = output_path(directory)
    root.mkdir(parents=True, exist_ok=True)
    manifest_path = root / 'manifest.json'
    if manifest_path.exists():
        if canonical(read_json(manifest_path)) != canonical(manifest):
            raise ValueError('Output directory belongs to a different development manifest')
    else:
        write_json(manifest_path, manifest)
    execute, observe = _local_receipts(root / 'step-receipts', LocalRunner())
    admission = {'timing_sha256': fingerprint(timing), 'build_sha256': timing['build_sha256'],
                 'runtime_sha256': timing['runtime_sha256']}
    journal = run_pilot(manifest, root / 'development.sqlite', execute,
                        reconcile=observe, adjudicate=_adjudicable, admission=admission)
    report = build_report(manifest, journal)
    report_path = root / f"report-{report['journal_sha256']}.json"
    if not report_path.exists():
        write_json(report_path, report)
    else:
        verify_report(manifest, journal, read_json(report_path))
    return report_path, report
