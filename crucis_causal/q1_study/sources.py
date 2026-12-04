"""Declared binary64 source models; fixture generation is explicitly bounded.

Ideal-model references and finite PRNG observations are different guarantees.
No main seed is discovered, allocated or read by this module.
"""
from dataclasses import dataclass,asdict
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
from crucis_causal.execution.model import ExecutionError,canonical


@dataclass(frozen=True)
class Generation:
    profile: str
    rows: int
    variables: int
    purpose: str
    variant: str = 'control'
    topology: str = 'none'
    def __post_init__(self):
        if self.purpose not in ('controlled_fixture','main_study') or any(type(n)is not int for n in (self.rows,self.variables)):
            raise ExecutionError('study.generation_profile')
        avici=self.profile in ('avici_linear','avici_rff')
        dims={'chain':5,'selection':5,'latent':5,'time':2,'feedback':3}
        if avici:
            if self.variables not in (10,20,50) or self.topology not in ('sf','sft') or self.variant!='control':raise ExecutionError('study.generation_profile')
        elif self.profile not in dims or self.variables!=dims[self.profile] or self.topology!='none':raise ExecutionError('study.generation_profile')
        if self.purpose=='controlled_fixture':
            if not 1<=self.rows<=24:raise ExecutionError('study.fixture_bounds')
        else:
            allowed=(1000,) if avici or self.profile in ('latent','time','feedback') else (10000,) if self.profile=='selection' else (1000,2000)
            if self.rows not in allowed:raise ExecutionError('study.main_source_shape')
        variants={'chain':('control','weak','high_noise','dense','heavy_tail','heteroskedastic'),
                  'selection':('control',),'latent':('control',),'time':('control','dynamic'),'feedback':('control','cyclic')}
        if not avici and self.variant not in variants[self.profile]:raise ExecutionError('study.generation_profile')


@dataclass(frozen=True)
class Realization:
    profile: str
    columns: tuple
    values: np.ndarray
    graph: np.ndarray
    noise: np.ndarray
    parameters: dict
    purpose: str = 'controlled_fixture'

    def __post_init__(self):
        object.__setattr__(self,'columns',tuple(self.columns))
        x=np.asarray(self.values,dtype='<f8').copy();raw_graph=np.asarray(self.graph)
        if not np.isin(raw_graph,[0,1]).all():raise ExecutionError('study.source_graph')
        g=raw_graph.astype(np.uint8).copy()
        z=np.asarray(self.noise,dtype='<f8').copy()
        if (x.ndim!=2 or not 1<=x.shape[0]<=10000 or not 1<=x.shape[1]<=50 or
            x.shape[1]!=len(self.columns) or len(set(self.columns))!=len(self.columns) or
            any(type(k)is not str or not k for k in self.columns) or
            g.shape!=(x.shape[1],x.shape[1]) or z.shape!=x.shape or
            not np.isfinite(x).all() or not np.isfinite(z).all() or
            not np.isin(g,[0,1]).all() or np.diag(g).any()):
            raise ExecutionError('study.source_shape_or_values')
        if self.purpose not in ('controlled_fixture','main_study'):raise ExecutionError('study.source_purpose')
        for name,a in [('values',x),('graph',g),('noise',z)]:
            a.flags.writeable=False;object.__setattr__(self,name,a)
        object.__setattr__(self,'parameters',json.loads(json.dumps(self.parameters,allow_nan=False)))


def _evaluate(profile, noise, variant='control'):
    """Installed equation kernel; called only with an explicitly owned stream."""
    e=np.asarray(noise,dtype=float);n=len(e);params={'variant':variant,'numerical_policy':'conventional_binary64'}
    if profile=='chain':
        if e.shape[1]!=5 or variant not in ('control','weak','high_noise','dense','heavy_tail','heteroskedastic'):
            raise ExecutionError('study.chain_profile')
        x=np.empty_like(e);x[:,0]=e[:,0];x[:,1]=x[:,0]+e[:,1]
        x[:,2]=(.1 if variant=='weak' else 1)*x[:,1]+(3 if variant=='high_noise' else 1)*e[:,2]
        if variant=='dense':x[:,2]+=.5*x[:,0]
        if variant=='heteroskedastic':x[:,2]=x[:,1]+np.sqrt(.5+.25*x[:,1]**2)*e[:,2]
        x[:,3]=x[:,2]+e[:,3];x[:,4]=x[:,3]+e[:,4]
        columns=tuple('X'+str(i) for i in range(1,6));g=np.eye(5,k=1,dtype=int)
        if variant=='dense':g[0,2]=1
    elif profile=='latent':
        if e.shape[1]!=5 or variant!='control':raise ExecutionError('study.latent_profile')
        u,w,z,a,b=e.T;x=np.column_stack((w,z,w+u+a,z+u+b,u));columns=('W','Z','A','B','U')
        g=np.zeros((5,5),int);g[0,2]=g[1,3]=g[4,2]=g[4,3]=1
    elif profile=='selection':
        if e.shape[1]!=5 or variant!='control':raise ExecutionError('study.selection_profile')
        a,b,s,c,d=e.T;x=np.column_stack((a,b,a+c,b+d,a+b+s));columns=('A','B','C','D','S')
        g=np.zeros((5,5),int);g[0,2]=g[1,3]=g[0,4]=g[1,4]=1
    elif profile=='time':
        if e.shape[1]!=2 or variant not in ('control','dynamic'):raise ExecutionError('study.time_profile')
        lag=.6 if variant=='dynamic' else 0.;x=np.zeros_like(e);previous=np.zeros(2)
        for i in range(n):
            x[i,0]=lag*previous[0]+e[i,0];x[i,1]=x[i,0]+lag*previous[1]+e[i,1];previous=x[i]
        columns=('X','Y');g=np.array([[0,1],[0,0]]);params.update(lag=lag,initial=[0.,0.],time_start=1)
    elif profile=='feedback':
        if e.shape[1]!=3 or variant not in ('control','cyclic'):raise ExecutionError('study.feedback_profile')
        rho=.4 if variant=='cyclic' else 0.;a=(e[:,0]+rho*e[:,1])/(1-.4*rho)
        b=.4*a+e[:,1];x=np.column_stack((a,b,a+e[:,2]));columns=('A','B','C')
        g=np.array([[0,1,1],[int(rho!=0),0,0],[0,0,0]]);params['rho']=rho
    else:raise ExecutionError('study.source_profile')
    return columns,x,g,params


def fixture(profile, *, seed=12345, rows=24, variant='control'):
    """Known public stream ONLY; never a prospective assignment API."""
    if type(rows) is not int or not 1<=rows<=24 or type(seed) is not int or not 0<=seed<2**64:
        raise ExecutionError('study.fixture_bounds')
    dims={'chain':5,'latent':5,'selection':5,'time':2,'feedback':3}
    if profile not in dims:raise ExecutionError('study.source_profile')
    rng=np.random.Generator(np.random.PCG64(seed));noise=rng.normal(size=(rows,dims[profile]))
    if variant=='heavy_tail':
        if profile!='chain':raise ExecutionError('study.source_profile')
        noise[:,2]=rng.standard_t(3,size=rows)/np.sqrt(3)
    columns,x,g,p=_evaluate(profile,noise,variant)
    p.update(fixture_seed=seed,numpy=np.__version__,stream='PCG64')
    return Realization(profile,columns,x,g,noise,p)


def avici_fixture(*, seed=12345, rows=24, variables=10, mechanism='rff', topology='sf',
                  python=sys.executable, dependency_root=None, observe=True):
    """Isolated selected upstream bodies: no caller/global RNG contamination."""
    if (type(rows) is not int or not 1<=rows<=24 or type(variables) is not int or
        not 2<=variables<=50 or mechanism not in ('linear','rff') or topology not in ('sf','sft') or
        type(seed) is not int or not 0<=seed<2**64):raise ExecutionError('study.fixture_bounds')
    request=dict(seed=seed,rows=rows,variables=variables,mechanism=mechanism,topology=topology,observe=bool(observe),purpose='controlled_fixture')
    return _avici_run(request,python=python,dependency_root=dependency_root)


def _avici_run(request,*,python=sys.executable,dependency_root=None):
    env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP')}
    if dependency_root is not None:env['PYTHONPATH']=str(Path(dependency_root).resolve())
    env.update(PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    root=Path(__file__).resolve().parents[2]
    result=subprocess.run([str(python),'-B','-m','crucis_causal.q1_study._source_worker'],
        input=json.dumps(request),capture_output=True,text=True,timeout=110,cwd=root,env=env,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    if result.returncode:raise ExecutionError('study.simulator_dependency_or_execution',evidence=(result.stderr[-4096:],))
    if len(result.stdout.encode())>16*1048576:raise ExecutionError('study.simulator_output_limit')
    v=json.loads(result.stdout)
    return Realization('avici_'+request['mechanism'],tuple(v['columns']),np.array(v['values']),np.array(v['graph']),
                       np.array(v['noise']),v['parameters'],request['purpose'])


def make_realizer(generation,*,procedure,operation,implementation,seed_access,product_writer,
                  python=sys.executable,dependency_root=None):
    """Install into S3 InputDriver; construction does not touch seed material.

    The actual seed owner and product capture are injected opaque callables.
    S3 InputDriver checks the exact specification/randomness and effect boundary
    before invoking this kernel. Their authority/qualification cannot be inferred
    from these supplied callbacks. No seed/path/import strings enter a wire plan.
    """
    from crucis_causal.execution.inputs import Realizer,RealizationInput,RealizationProduct
    from crucis_causal.execution.registry import callable_value,supplied_callable,_verify_implementation
    if not isinstance(generation,Generation):raise ExecutionError('study.generation_profile')
    _verify_implementation(implementation)
    owner=callable_value(seed_access);writer=callable_value(product_writer)
    def validate(inputs):
        if not isinstance(inputs,RealizationInput) or not inputs.randomness:
            raise ExecutionError('study.assigned_source_randomness_required')
        if (inputs.specification.get('payload',{}).get('operation')!=operation or
            not any(s.bytes==canonical(asdict(generation)) for s in inputs.sources)):
            raise ExecutionError('study.generation_specification_mismatch')
        return True
    def realize(inputs):
        validate(inputs)
        seed=owner(inputs)
        if type(seed)is not int or not 0<=seed<2**64:raise ExecutionError('study.owner_seed_grammar')
        g=generation
        if g.profile.startswith('avici_'):
            value=_avici_run(dict(seed=seed,rows=g.rows,variables=g.variables,mechanism=g.profile.removeprefix('avici_'),
                topology=g.topology,observe=True,purpose=g.purpose),python=python,dependency_root=dependency_root)
        else:
            rng=np.random.Generator(np.random.PCG64(seed));z=rng.normal(size=(g.rows,g.variables))
            if g.variant=='heavy_tail':z[:,2]=rng.standard_t(3,size=g.rows)/np.sqrt(3)
            columns,x,graph,params=_evaluate(g.profile,z,g.variant)
            params.update(numpy=np.__version__,stream='PCG64',randomness=[e.reference for e in inputs.randomness])
            if g.purpose=='controlled_fixture':params['fixture_seed']=seed
            value=Realization(g.profile,columns,x,graph,z,params,g.purpose)
        result=writer(value)
        if not isinstance(result,RealizationProduct):raise ExecutionError('study.captured_realization_product_required')
        return result
    return Realizer(procedure,operation,implementation,supplied_callable(realize),supplied_callable(validate))
