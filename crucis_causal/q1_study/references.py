"""Scientific scopes and class-qualified reference meanings (ST04)."""
from dataclasses import dataclass
from crucis_causal.execution.model import ExecutionError
from . import oracles


@dataclass(frozen=True)
class GraphReference:
    variables: tuple
    edges: frozenset
    level: str
    model_class: str
    complete_negative: bool
    assumptions: tuple

    def __post_init__(self):
        object.__setattr__(self,'variables',tuple(self.variables));object.__setattr__(self,'edges',frozenset(self.edges))
        object.__setattr__(self,'assumptions',tuple(self.assumptions))
        if len(set(self.variables))!=len(self.variables) or any(a not in self.variables or b not in self.variables or a==b for a,b in self.edges):
            raise ExecutionError('study.reference_domain')

    def direct(self,a,b):
        if self.level not in ('full_direct','named_network'):raise ExecutionError('study.reference_not_direct')
        if a==b or a not in self.variables or b not in self.variables:raise ExecutionError('study.reference_domain')
        return 'yes' if (a,b) in self.edges else 'no' if self.complete_negative else 'unresolved'


def latent_class():
    oracles.latent_witnesses()
    return {'level':'observed_ancestral','model_class':'markov_faithful_latent_no_selection',
        'assumptions':('markov','observed_faithfulness','acyclic_underlying','no_selection'),
        'endpoints':{('W','A'):frozenset((('tail','arrow'),('arrow','arrow'))),
                     ('A','B'):frozenset((('arrow','arrow'),)),
                     ('B','Z'):frozenset((('arrow','tail'),('arrow','arrow')))},
        'zero_pairs':frozenset((frozenset(('W','B')),frozenset(('W','Z')),frozenset(('A','Z'))))}


def source_reference(profile,variant='control'):
    variants={'chain':('control','dense','weak','high_noise','heavy_tail','heteroskedastic'),
              'latent':('control',),'selection':('control',),'feedback':('control','cyclic')}
    if profile not in variants or variant not in variants[profile]:raise ExecutionError('study.reference_variant')
    if profile=='chain':
        v=('X1','X2','X3','X4','X5');edges=set(zip(v,v[1:]))
        if variant=='dense':edges.add(('X1','X3'))
    elif profile=='latent':v=('W','Z','A','B','U');edges={('W','A'),('Z','B'),('U','A'),('U','B')}
    elif profile=='selection':v=('A','B','C','D','S');edges={('A','C'),('B','D'),('A','S'),('B','S')}
    elif profile=='feedback':
        v=('A','B','C');edges={('A','B'),('A','C')}
        if variant=='cyclic':edges.add(('B','A'))
    else:raise ExecutionError('study.reference_profile')
    if variant not in ('control','dense','weak','high_noise','heavy_tail','heteroskedastic','cyclic'):
        raise ExecutionError('study.reference_variant')
    return GraphReference(v,frozenset(edges),'full_direct','stipulated_'+profile,True,('ideal_source_model','explicit_numerical_observation'))


def knowledge_scope(*,law_known,noise_known=False,faithfulness=False):
    """Qualification dependencies, never a pass from a task-family label."""
    return {'missingness_recovery':'conditional_known_positive_law' if law_known else 'query_and_class_required',
        'measurement_recovery':'conditional_covariance_only' if noise_known else 'measurement_model_required',
        'latent_endpoints':'conditional_faithful_class' if faithfulness else 'broader_countermodels_apply',
        'finite_sample_warrant':'separate_qualification_required'}


def selection_scope():
    return {'level':'selected_law','preselection_A_B_effect':0,
        'selection':'S=A+B+eS>0; independent unit Gaussian A,B,eS',
        'selected_AB_density':'2*phi(a)*phi(b)*Phi(a+b)',
        'selected_covariance':'-2/(3*pi)',
        'alternative':'inverse marginal CDF for A; inverse conditional CDF B|A; independent uniforms',
        'equality_basis':'same full selected density by conditional factorization, not just moments',
        'unknown_selection_law':'preselection causal identification withheld',
        'gaussian_confidence':'withheld; selected law is not Gaussian'}


def time_scope(variant):
    if variant not in ('control','dynamic'):raise ExecutionError('study.reference_variant')
    return {'level':'temporal','contemporaneous':(('X','Y'),),
        'lagged':() if variant=='control' else (('X','X'),('Y','Y')),
        'initial_state':(0,0),'first_time':1,'coefficient':0 if variant=='control' else '.6',
        'iid_rows':variant=='control','collapsed_static_DAG_accuracy':'withheld'}
