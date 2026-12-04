"""Fixed screen slots and already-qualified utility collection; no fit launcher."""
from .accounts import key
from .contracts import require
from .measurement import menu_range

METHODS = ('pc_fisherz','pc_kci','ges','notears_linear')
STATES = ('planned','complete','native_failure','limit','held','unknown_effect')


def plan(cases, methods=METHODS):
    require(type(cases) in (list,tuple) and 1 <= len(cases) <= 12 and len(set(cases)) == len(cases), 'screen_cases')
    require(tuple(methods) == METHODS, 'screen_menu_version')
    for c in cases: key(c)
    return {'slots':[(c,m) for c in cases for m in methods], 'fit_cap':48,
            'controlled_fit_cap':16,'fit_seconds':300,'phase_seconds':21600,
            'provider_requests':0,'dispatch_authorized':False}


def collect(cases, results):
    intended = plan(cases)['slots']; require(type(results) is dict and set(results) <= set(intended), 'screen_unassigned_result')
    rows = []; menus = {}
    for c,m in intended:
        item = results.get((c,m), {'state':'planned','utility':None,'receipt':None})
        require(set(item) == {'state','utility','receipt'} and item['state'] in STATES, 'screen_result')
        if item['state'] != 'planned':
            from .contracts import link
            link(item['receipt'])
        if item['state'] != 'complete': require(item['utility'] is None, 'screen_failure_not_zero')
        rows.append({'case':c,'method':m,**item})
    for c in cases:
        values = {r['method']:r['utility'] for r in rows if r['case'] == c}
        menus[c] = menu_range(values,declared_menu=METHODS)
    return {'rows':rows,'intended':len(intended),'menus':menus,'replacements':0,
            'scope':'supplied_qualified_utilities_not_new_scoring','frequency_claim':'withheld'}
