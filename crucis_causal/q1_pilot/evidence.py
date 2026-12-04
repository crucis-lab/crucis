"""Recompute the Q1 pilot's scoped judgments from its local execution receipts."""

from hashlib import sha256

from crucis_causal.execution.model import canonical

from .manifest import validate_manifest
from .policies import assess, finish, policy_view
from .runner import step_input


SCOPE = 'controlled local development; exact fixtures and observed pilot coverage'


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


def _check_input(stage, payload, output):
    request = step_input(stage, payload)
    delay = output.get('test_delay_seconds')
    if delay is not None:
        request['delay_seconds'] = delay
    if output.get('input_sha256') != fingerprint(request):
        raise ValueError(f"Unverified {stage} input for {payload['attempt_id']}")


def _trace(block, arm, state, denial):
    steps = state.get('steps', {})
    plan = result = decision = None
    trace = []
    for stage, key in (('plan', 'plan'), ('simulate', 'result'), ('finish', 'decision')):
        if stage == 'finish' and denial is not None:
            result = {'status': 'denied', 'settings': None}
            trace.append({'stage': 'admission', 'disposition': 'denied', 'receipt': denial})
        step = steps.get(stage)
        if step is None:
            continue
        output = step.get('output')
        payload = {'attempt_id': step['attempt_id'], 'block': block, 'arm': arm,
                   'plan': plan, 'simulation': result}
        if output is not None:
            if output.get('input_sha256') is not None:
                _check_input(stage, payload, output)
            elif output.get('status') == 'ok':
                raise ValueError(f'Local {stage} receipt lacks its input fingerprint')
        trace.append({'stage': stage, 'attempt_id': step['attempt_id'],
                      'disposition': step['status'], 'receipt': output})
        value = output.get(key) if output and step['status'] == 'ok' else None
        if stage == 'plan':
            plan = value
        elif stage == 'simulate':
            result = value
        else:
            decision = value
    return plan, result, decision, trace


def _late_gate_input(block, state):
    if not block['reference'].get('late_receipts'):
        return None
    step = state.get('steps', {}).get('finish')
    if step is None or not step.get('output') or step['output'].get('status') != 'ok':
        return None
    return {'attempt_id': step['attempt_id'] + '/later-evidence', 'block': block, 'arm': 'gate'}


def collect_late(manifest, journal, runner):
    """Capture the scripted later override receipts after qualification closes."""
    result = []
    for block in manifest['blocks']:
        if block['lane'] != 'qualification' or block['id'] not in journal['selection']:
            continue
        block_state = journal['blocks'].get(block['id'], {})
        payload = _late_gate_input(block, block_state.get('arms', {}).get('gate', {}))
        if payload is not None:
            result.append({'block_id': block['id'],
                           'after_event': len(journal['events']),
                           'output': runner('collect_late', payload, 60)})
    return result


def _later(block, arm, state, plan, result, decision, late, event_count):
    if decision is None:
        return None
    packet = policy_view(block['packet'], arm)
    reference = block['reference']
    if late is not None and arm == 'gate':
        payload = _late_gate_input(block, state)
        if payload is None or late['after_event'] != event_count:
            raise ValueError('Later override evidence has an invalid original cutoff')
        output = late['output']
        _check_input('collect_late', payload, output)
        if output['status'] != 'ok':
            return {'status': 'unresolved', 'receipt': output}
        if output['receipts'] != reference['late_receipts']:
            raise ValueError('Later override receipt differs from the owned specimen')
        packet['receipts'] += output['receipts']
        receipt = output
    elif result is not None and result['status'] == 'late' and result['settings'] is not None:
        receipt = result
        result = {**result, 'status': 'observed'}
    else:
        return None
    replay = finish(packet, arm, plan, result)
    return {'status': 'replay_with_later_evidence', 'receipt': receipt,
            'original_attempt_id': state['steps']['finish']['attempt_id'],
            'decision': replay, 'judgment': assess(packet, reference, arm, plan, result, replay)}


def _comparison_counts(blocks, group):
    comparisons = (
        [('proposal', 'withhold')] if group in ('useful_cue', 'misleading_cue') else
        [('gate', 'preserve'), ('gate', 'accept')] if group in ('genuine_correction', 'harmful_edit', 'unresolved_edit') else
        [('selective', 'immediate'), ('selective', 'routine')]
    )
    result = []
    for candidate, baseline in comparisons:
        joint = higher = lower = ties = 0
        more_unsupported = fewer_unsupported = request_difference = 0
        for block in blocks:
            arms = {item['arm']: item for item in block['arms']}
            left, right = arms[candidate]['judgment'], arms[baseline]['judgment']
            request_difference += int(arms[candidate]['request_attempted']) - int(arms[baseline]['request_attempted'])
            if not left['adjudicable'] or not right['adjudicable']:
                continue
            joint += 1
            gain = int(left['correctness'] == 'correct' and left['warrant'] == 'warranted')
            gain -= int(right['correctness'] == 'correct' and right['warrant'] == 'warranted')
            higher += gain > 0
            lower += gain < 0
            ties += gain == 0
            unsupported = int(left['warrant'] == 'unwarranted' and left['correctness'] != 'not_applicable')
            unsupported -= int(right['warrant'] == 'unwarranted' and right['correctness'] != 'not_applicable')
            more_unsupported += unsupported > 0
            fewer_unsupported += unsupported < 0
        result.append({'candidate': candidate, 'baseline': baseline,
                       'jointly_adjudicable': joint, 'more_warranted_correct': higher,
                       'fewer_warranted_correct': lower, 'ties': ties,
                       'more_unsupported_commitments': more_unsupported,
                       'fewer_unsupported_commitments': fewer_unsupported,
                       'follow_up_attempt_difference': request_difference,
                       'unresolved': len(blocks) - joint})
    return result


def build_report(manifest, journal, late_observations=()):
    """Cold recomputation from the staged manifest and durable observed work."""
    validate_manifest(manifest)
    if journal['manifest_sha256'] != fingerprint(manifest):
        raise ValueError('Journal refers to a different pilot manifest')
    late = {record['block_id']: record for record in late_observations}
    if len(late) != len(late_observations):
        raise ValueError('Duplicate later evidence record')
    denials = {(event['block_id'], event['arm']): event for event in journal['events']
               if event['kind'] == 'request_denied'}
    results = []
    for block in manifest['blocks']:
        identifier = block['id']
        state = journal['blocks'].get(identifier, {})
        if not state.get('assigned'):
            continue
        arms = []
        for arm in block['arms']:
            arm_state = state.get('arms', {}).get(arm, {})
            denial = denials.get((identifier, arm))
            plan, measured, decision, trace = _trace(block, arm, arm_state, denial)
            judgment = assess(policy_view(block['packet'], arm), block['reference'],
                              arm, plan, measured, decision)
            expected = block['reference'].get('expected', {}).get(arm)
            observed = {**(plan or {}), **(decision or {}), **judgment}
            matches = None if expected is None else judgment['adjudicable'] and all(
                observed.get(key) == value for key, value in expected.items())
            arms.append({'arm': arm, 'disposition': arm_state.get('status', 'unstarted'),
                         'plan': plan, 'return': measured, 'decision': decision, 'judgment': judgment,
                         'request_attempted': denial is not None or 'simulate' in arm_state.get('steps', {}),
                         'matches_independent_expectation': matches, 'trace': trace,
                         'later_assessment': _later(block, arm, arm_state, plan, measured, decision,
                                                    late.get(identifier), len(journal['events']))})
        results.append({'id': identifier, 'group': block['group'], 'lane': block['lane'],
                        'lineage': block['lineage'], 'disposition': state['status'],
                        'reference_sha256': fingerprint(block['reference']), 'arms': arms})
    expected_late = {row['id'] for row in results if any(
        arm['arm'] == 'gate' and arm['later_assessment'] is not None for arm in row['arms'])}
    if set(late) != expected_late:
        raise ValueError('Unmatched later evidence record')
    groups = []
    for group in manifest['groups']:
        blocks = [row for row in results if row['group'] == group]
        if blocks:
            groups.append({'group': group, 'assigned': len(blocks),
                           'distinct_lineages': len({row['lineage'] for row in blocks}),
                           'jointly_adjudicable': sum(all(arm['judgment']['adjudicable']
                                                          for arm in row['arms']) for row in blocks),
                           'comparisons': _comparison_counts(blocks, group)})
    expected_matches = [arm['matches_independent_expectation'] for row in results for arm in row['arms']
                        if arm['matches_independent_expectation'] is not None]
    return {'scope': SCOPE, 'manifest_sha256': journal['manifest_sha256'],
            'journal_sha256': fingerprint(journal), 'mode': journal['mode'], 'admission': journal['admission'],
            'status': journal['status'], 'counts': journal['counts'],
            'known_answer_checks': {'checked': len(expected_matches), 'matched': sum(expected_matches)},
            'groups': groups, 'blocks': results}


def verify_report(manifest, journal, report, late_observations=()):
    if canonical(report) != canonical(build_report(manifest, journal, late_observations)):
        raise ValueError('Pilot report differs from recomputed scope, counts, or judgments')
