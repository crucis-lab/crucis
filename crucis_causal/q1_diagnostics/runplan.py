"""QDA-04/05 finite planning and tier gates. No plan confers dispatch authority."""
from .accounts import key
from .contracts import require
from crucis_causal.q1_study.budget import coverage

GATES = ('source_reference','native_boundary','physical_sender','measurement',
         'cleanup_recovery','financial_authority','live_environment','audience')
TIERS = {'pilot':(8,25_000_000),'tier75':(24,75_000_000),'tier150':(48,150_000_000)}


def plan(opportunities, *, tier='pilot', mode='component'):
    require(tier in TIERS and mode in ('component','qualified_continuation'), 'run_profile')
    require(type(opportunities) in (tuple,list) and len(opportunities)*4 == TIERS[tier][0], 'opportunity_roster')
    require(len(set(opportunities)) == len(opportunities), 'duplicate_opportunity')
    rows = []
    for op in opportunities:
        key(op)
        for repetition in (1,2):
            for arm in ('control','test'):
                rows.append({'slot':f'{op}-{repetition}-{arm}','opportunity':op,'response_repetition':repetition,'arm':arm})
                key(rows[-1]['slot'])
    return {'format':{'name':'crucis.qda.runplan','version':'1.0.0'}, 'tier':tier,'mode':mode,'slots':rows,
            'requests_per_branch':1 if mode == 'component' else 20,
            'proposed_cap_microUSD':TIERS[tier][1], 'global_ceiling_microUSD':250_000_000,
            'new_send_seconds':480,'collect_seconds':570,'total_seconds':600,'cleanup_seconds':30,
            'scientific_units_inferred':False,'dispatch_authorized':False}


def readiness(gates):
    require(type(gates) is dict and set(gates) == set(GATES), 'readiness_roster')
    from .contracts import link
    for name,row in gates.items():
        require(set(row) == {'state','receipt'} and row['state'] in ('qualified','held','unperformed'), 'readiness_state')
        if row['state'] == 'qualified': link(row['receipt'])
        else: require(row['receipt'] is None or type(row['receipt']) is dict, 'readiness_receipt')
    return {'state':'ready_for_authority_review' if all(v['state'] == 'qualified' for v in gates.values()) else 'held',
            'held':[k for k,v in gates.items() if v['state'] != 'qualified'],
            'scope':'supplied_qualification_receipts','dispatch_authorized':False}


def financial(liabilities, *, tier, actual_max_request_microUSD, mode='component'):
    require(tier in TIERS and type(actual_max_request_microUSD) is int and actual_max_request_microUSD >= 0,
            'request_quote')
    require(mode in ('component','qualified_continuation'), 'run_profile')
    requests = TIERS[tier][0] * (1 if mode == 'component' else 20)
    cap = TIERS[tier][1]; maximum = requests * actual_max_request_microUSD
    require(maximum <= cap, 'tier_request_cover')
    result = coverage(liabilities, {'addendum_tier':cap}, hard=250_000_000,soft=25_000_000)
    return {**result,'actual_request_cover':maximum,'tier_cap':cap,'physical_request_cap':requests,
            'spending_authority_conferred':False}


def expansion(pairs):
    require(type(pairs) is dict and set(pairs) == {'E1','E2'}, 'pilot_question_roster')
    for row in pairs.values():
        require(set(row) == {'interpretable_pair','information_difference','costs_closed','local_effects_closed','receipt'}, 'pilot_gate_fields')
        require(all(type(row[k]) is bool for k in row if k != 'receipt'), 'pilot_gate_state')
        from .contracts import link
        if row['receipt'] is not None: link(row['receipt'])
    good = all(row['receipt'] is not None and all(v is True for k,v in row.items() if k != 'receipt') for row in pairs.values())
    return {'scientific_checkpoint':'met_at_supplied_scope' if good else 'held',
            'positive_effect_required':False,'next_tier_authorized':False}
