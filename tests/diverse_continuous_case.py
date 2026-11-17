"""R03/R04 public .3 model metadata; never a study assignment."""
from continuous_case import model,premise,documents,number
from test_audit_continuous_diverse_numeric import C,promote
from crucis_causal.continuous import recipes


def model_for(family=recipes.CHAIN,kind='source'):
    value=promote('RealModel',model(kind))
    value['family']=family.rsplit('.',1)[0]+'.'+kind
    return value


def premise_for(family=recipes.CHAIN,direct=False):
    value=promote('AnalyticRecord',premise(direct))
    if family==recipes.COLLIDER and not direct:
        value.update(event_probabilities=[number('131/192'),number('61/192')],contrast=number('35/96'))
    return value


def documents_for(family=recipes.CHAIN):
    values={shape:promote(shape,value) for shape,value in documents().items()}
    values['RealModel']=model_for(family)
    return values
