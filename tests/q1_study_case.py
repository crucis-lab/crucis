"""Known public metadata fixtures; no main assignment or generated observation."""
from continuous_case import uid, ref, source, known, unknown
from multi_input_case import blob
from crucis_causal.q1_study import records as w


def head(shape, suffix=''):
    return {'id': uid(shape+suffix), 'contract': w.selected(shape), 'source': source(),
            'predecessors': [], 'change_basis': [], 'audience': ref('s3.audience')}


def pin(shape, label=None):
    return {**blob(label or shape), 'payload_format': w.selected(shape)}


def lane():
    return {**head('StudyLaneSpec'), 'purpose': 'controlled_fixture', 'lane': 'frontier',
        'frame': ref('s2.selection_rule'), 'slots': [
            {'key': key, 'subject': ref('s2.case_slot', key), 'unit': 'shared',
             'view': key, 'control': unknown() if i == 0 else known('control'), 'source': blob('source')}
            for i, key in enumerate(('control', 'test'))],
        'products': ['copilot_stock'], 'assignment': ref('s2.randomization_spec'),
        'query': blob('query'), 'replacement': 'none', 'dispatch_authority': 'not_conferred'}


def material():
    return {**head('MaterialSpec'), 'purpose':'controlled_fixture','origin':blob('origin'),
        'member':'fixture.csv','rows':'2','columns':['X01','X02'],'projection':blob('projection'),
        'license':blob('license'),'actual':unknown(),'numerical_policy':'conventional_binary64'}
