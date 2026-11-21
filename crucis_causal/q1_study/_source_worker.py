"""Private-pipe fixture worker; no file/credential discovery or provider code."""
import json
import sys


def simulate(request):
    if (set(request)!={'seed','rows','variables','mechanism','topology','observe','purpose'} or
        type(request['seed'])is not int or not 0<=request['seed']<2**64 or
        type(request['rows'])is not int or type(request['variables'])is not int or
        type(request['observe'])is not bool or request['mechanism'] not in ('linear','rff') or
        request['topology'] not in ('sf','sft') or request['purpose'] not in ('controlled_fixture','main_study')):raise ValueError('closed source request')
    import numpy as np
    from . import _avici as a
    p=request['variables'];n=request['rows']
    if not 2<=p<=50 or not (1<=n<=24 if request['purpose']=='controlled_fixture' else n==1000 and p in (10,20,50)):
        raise ValueError('source profile bounds')
    rng=np.random.Generator(np.random.PCG64(request['seed']))
    graph=(a.ScaleFree if request['topology']=='sf' else a.ScaleFreeTranspose)(edges_per_var=2,power=1.0)(rng,p)
    original=a.sample_recursive_scm;captured={}
    def observer(**kw):
        params=[]
        for f in kw['f']:
            if hasattr(f,'keywords'):
                params.append({k:np.asarray(v).tolist() for k,v in f.keywords.items()})
            else:
                theta,bias=f.__defaults__;params.append({'theta':theta.tolist(),'bias':bias.tolist()})
        captured['nodes']=params;captured['noise_scale']=[float(f.scale) for f in kw['nse']]
        noises={}
        def wrap(f,j):
            def sample(**args):
                z=f(**args);noises[j]=z.copy();return z
            return sample
        kw['nse']=[wrap(f,j) for j,f in enumerate(kw['nse'])]
        result=original(**kw);captured['noise']=np.column_stack([noises[j] for j in range(p)]).tolist()
        return result
    if request['observe']:a.sample_recursive_scm=observer
    # Linear/RFF bodies use the single selected module's sampler binding.
    common=dict(bias=a.Uniform(-3,3),noise=a.Gaussian(),noise_scale=a.Uniform(.2,2))
    mechanism=(a.LinearAdditive(param=a.SignedUniform(1,3),**common) if request['mechanism']=='linear'
        else a.RFFAdditive(length_scale=a.Uniform(7,10),output_scale=a.Uniform(10,20),**common))
    data=mechanism(rng,graph,n,0)
    if data.x_obs.shape!=(n,p,2) or data.x_obs[:,:,1].any():raise ValueError('observation channel')
    parameters={'source_commit':'40fb30de976b4264627b3c32996e4d059130aa4e','numpy':np.__version__,
        'igraph':a.ig.__version__,'topology':request['topology'],'mechanism':request['mechanism'],
        'observer':bool(request['observe']),'purpose':request['purpose'],
        'numerical_policy':'conventional_binary64',
        'nodes':captured.get('nodes',[]),'noise_scale':captured.get('noise_scale',[])}
    if request['purpose']=='controlled_fixture':parameters.update(fixture_seed=request['seed'],rng_after=rng.bit_generator.state)
    return {'columns':['X%02d'%(j+1) for j in range(p)],'values':data.x_obs[:,:,0].tolist(),
            'graph':graph.tolist(),'noise':captured.get('noise',np.zeros((n,p)).tolist()),'parameters':parameters}


if __name__=='__main__':
    raw=sys.stdin.buffer.read(65537)
    if len(raw)>65536:raise ValueError('request bytes')
    value=json.loads(raw)
    print(json.dumps(simulate(value),allow_nan=False,separators=(',',':')))
