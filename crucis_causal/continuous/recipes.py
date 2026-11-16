"""R01 trusted, closed real-source recipes (DLV-08/09/10).

Records select names, never executable equations. The three source recipes
share tape/noise roles; fork/triangle witnesses are reference-only constructions.
"""
from dataclasses import dataclass
from crucis_causal.execution.model import ExecutionError

LEGACY = '0.1.0-proposal.2'
DIVERSE = '0.1.0-proposal.3'
CHAIN = 'uniform_chain_5.source'
BRANCH = 'uniform_branch_5.source'
COLLIDER = 'uniform_collider_5.source'
VERSIONS = (LEGACY, DIVERSE)


@dataclass(frozen=True)
class Recipe:
    name: str
    # (endogenous role index, parent indices); its own noise has the same index.
    mechanisms: tuple
    bounds: tuple
    total_noise: tuple
    source_edges: tuple
    theorem: str


_RECIPES = (
    Recipe(CHAIN, ((0,()),(1,(0,)),(2,(1,)),(3,()),(4,())), (2,3,4,1,1),
        ((1,0,0,0,0),(1,1,0,0,0),(1,1,1,0,0),(0,0,0,1,0),(0,0,0,0,1)),
        ((0,1),(1,2)), 'crucis.uniform_chain_5.disintegration'),
    Recipe(BRANCH, ((0,()),(1,(0,)),(2,(1,)),(3,(1,)),(4,())), (2,3,4,4,1),
        ((1,0,0,0,0),(1,1,0,0,0),(1,1,1,0,0),(1,1,0,1,0),(0,0,0,0,1)),
        ((0,1),(1,2),(1,3)), 'crucis.uniform_branch_5.disintegration'),
    Recipe(COLLIDER, ((0,()),(3,()),(1,(0,3)),(2,(1,)),(4,())), (2,4,5,1,1),
        ((1,0,0,0,0),(1,1,0,1,0),(1,1,1,1,0),(0,0,0,1,0),(0,0,0,0,1)),
        ((0,1),(3,1),(1,2)), 'crucis.uniform_collider_5.disintegration'),
)


def version(value):
    if type(value) is not str or value not in VERSIONS:
        raise ExecutionError('crucis.real_profile_unavailable')
    return value


def recipe(name=CHAIN, *, profile=LEGACY):
    version(profile)
    if type(name) is not str:
        raise ExecutionError('crucis.real_recipe_unavailable')
    for item in _RECIPES:
        if name == item.name and (profile == DIVERSE or name == CHAIN):
            return item
    raise ExecutionError('crucis.real_recipe_unavailable')


def family(name, *, profile=LEGACY):
    if type(name) is not str or '.' not in name:
        raise ExecutionError('crucis.real_recipe_unavailable')
    root, kind = name.rsplit('.', 1)
    item = recipe(root+'.source', profile=profile)
    if kind not in ('source','fork','triangle'):
        raise ExecutionError('crucis.real_recipe_unavailable')
    return item, kind


def cell_limit(profile):
    return (4 if version(profile) == LEGACY else 5)*2**40


def csv_limit(profile):
    return 225015 if version(profile) == LEGACY else 262144
