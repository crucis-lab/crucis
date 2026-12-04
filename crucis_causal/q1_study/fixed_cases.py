"""The ten curated evidence packages, never a frequency population."""
from dataclasses import dataclass
from crucis_causal.execution.model import ExecutionError,canonical
from . import records

ROSTER={'CIQ-01':('causaliq','retrospective'),'CIQ-02':('causaliq','controlled_fixture'),
        'PYW-01':('pywhy','retrospective'),'PYW-02':('pywhy','controlled_fixture'),
        'VAS-01':('vashishtha','retrospective'),'VAS-02':('vashishtha','controlled_fixture'),
        'MAT-01':('matmcd_azure','retrospective'),'ACD-01':('acdb','mixed_evidence'),
        'ACD-02':('acdb','retrospective'),'OVR-01':('archive','retrospective_replay')}
REQUIRED=('subject','identity','interpretation','reference','measurement','finding','report','healthy','adverse')


@dataclass(frozen=True)
class Package:
    key: str
    product: str
    origin: str
    roles: tuple
    limitations: tuple
    cutoff: dict
    audience: dict
    def __post_init__(self):
        if ROSTER.get(self.key)!=(self.product,self.origin) or len(self.roles)!=len(dict(self.roles)):
            raise ExecutionError('study.fixed_case_identity')
        if set(dict(self.roles))!=set(REQUIRED) or not self.limitations:
            raise ExecutionError('study.fixed_case_roles_or_scope')


def inspect(package,read):
    """Availability/integrity of bound evidence, not an issued scientific finding."""
    if not isinstance(package,Package):raise ExecutionError('study.fixed_package_required')
    r=records.resolver(read);r.record(package.cutoff,'s3.frontier');r.record(package.audience,'s3.audience')
    states=[]
    for role,pin in package.roles:
        if not isinstance(pin,dict) or pin.get('state') not in ('known','unknown','restricted','not_applicable'):
            raise ExecutionError('study.fixed_evidence_missingness')
        if pin['state']=='known':
            raw=r.blob(pin['value']);states.append((role,'available',str(len(raw))))
        else:states.append((role,pin['state'],'0'))
    held=tuple(role for role,state,_ in states if state!='available')
    return {'key':package.key,'product':package.product,'origin':package.origin,'roles':states,
            'state':'held' if held else 'evidence_available','held':held,
            'population_frequency':'withheld','scientific_qualification':'separate_required',
            'limitations':package.limitations}


def inventory(packages,read):
    if len(packages)!=10 or {p.key for p in packages}!=set(ROSTER):raise ExecutionError('study.fixed_roster_incomplete')
    return tuple(inspect(p,read) for p in packages)
