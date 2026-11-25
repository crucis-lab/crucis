"""Declared addendum support frontiers, not empirical qualification receipts."""
from .contracts import require

SUPPORT = {
    ('E1','copilot'):('request_boundary','Native Judge and parser; downstream continuation separate'),
    ('E1','matmcd'):('conditional','Requires a qualified Native record/constraint consumer'),
    ('E2','copilot'):('request_boundary','Pre-filter diagnostic; shortlist is not a final algorithm'),
    ('E2','matmcd'):('held','Information-only constraint agent is not a CSV adaptation interface'),
    ('E3','copilot'):('conditional','Exact response grammar and inherited-claim basis required'),
    ('E3','matmcd'):('held','Forced binary response cannot be reinterpreted as abstention'),
    ('E4','acdb'):('conditional','Actual world, intervention, observation and common-session proof required'),
}


def inspect(question, product):
    require((question,product) in SUPPORT, 'undeclared_support_profile')
    state,limit = SUPPORT[(question,product)]
    return {'question':question,'product':product,'declared_support':state,'limitation':limit,
            'actual_native_qualification_established':False,'dispatch_authorized':False}


def heldout_roster():
    from .sources import FAMILIES
    return [{'slot':f'QDA-Q2-{family}-{i:02d}','family':family,'assignment':None,
             'exposure':'unexposed_unassigned','candidate_output':None}
            for family in FAMILIES for i in range(1,5)]
