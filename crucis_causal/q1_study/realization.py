"""Numerical observation and computational reproduction, not ideal-law proof."""
import numpy as np
from crucis_causal.execution.model import ExecutionError
from .sources import Realization


def _reconstruct(value):
    """Independent equation implementation, without calling the producer kernel."""
    e=value.noise;n,p=e.shape;v=value.parameters['variant'];x=np.zeros_like(e);g=np.zeros((p,p),dtype='u1')
    if value.profile=='chain':
        columns=tuple('X'+str(i) for i in range(1,6))
        if p!=5 or v not in ('control','weak','high_noise','dense','heavy_tail','heteroskedastic'):raise ExecutionError('study.replay_profile')
        x[:,0]=e[:,0];x[:,1]=x[:,0]+e[:,1]
        x[:,2]=(.1 if v=='weak' else 1)*x[:,1]+(3 if v=='high_noise' else 1)*e[:,2]
        if v=='dense':x[:,2]+=.5*x[:,0];g[0,2]=1
        if v=='heteroskedastic':x[:,2]=x[:,1]+np.sqrt(.5+.25*x[:,1]**2)*e[:,2]
        for j in (3,4):x[:,j]=x[:,j-1]+e[:,j]
        for j in range(4):g[j,j+1]=1
    elif value.profile=='latent':
        if p!=5 or v!='control':raise ExecutionError('study.replay_profile')
        columns=('W','Z','A','B','U');x[:,0]=e[:,1];x[:,1]=e[:,2];x[:,4]=e[:,0]
        x[:,2]=x[:,0]+x[:,4]+e[:,3];x[:,3]=x[:,1]+x[:,4]+e[:,4]
        for a,b in ((0,2),(1,3),(4,2),(4,3)):g[a,b]=1
    elif value.profile=='selection':
        if p!=5 or v!='control':raise ExecutionError('study.replay_profile')
        columns=('A','B','C','D','S');x[:,0]=e[:,0];x[:,1]=e[:,1]
        x[:,2]=x[:,0]+e[:,3];x[:,3]=x[:,1]+e[:,4];x[:,4]=x[:,0]+x[:,1]+e[:,2]
        for a,b in ((0,2),(1,3),(0,4),(1,4)):g[a,b]=1
    elif value.profile=='time':
        if p!=2 or v not in ('control','dynamic'):raise ExecutionError('study.replay_profile')
        columns=('X','Y');lag=.6 if v=='dynamic' else 0.
        if value.parameters['lag']!=lag or value.parameters['initial']!=[0.,0.] or value.parameters['time_start']!=1:
            raise ExecutionError('study.time_metadata_changed')
        previous=np.zeros(2)
        for i in range(n):
            x[i,0]=lag*previous[0]+e[i,0];x[i,1]=x[i,0]+lag*previous[1]+e[i,1];previous=x[i]
        g[0,1]=1
    elif value.profile=='feedback':
        if p!=3 or v not in ('control','cyclic'):raise ExecutionError('study.replay_profile')
        columns=('A','B','C');rho=.4 if v=='cyclic' else 0.
        if value.parameters['rho']!=rho:raise ExecutionError('study.feedback_metadata_changed')
        x[:,0]=(e[:,0]+rho*e[:,1])/(1-.4*rho);x[:,1]=.4*x[:,0]+e[:,1];x[:,2]=x[:,0]+e[:,2]
        g[0,1]=g[0,2]=1;g[1,0]=int(rho!=0)
    else:raise ExecutionError('study.replay_profile')
    if tuple(value.columns)!=columns:raise ExecutionError('study.realization_coordinates_changed')
    return x,g


def replay(value):
    if not isinstance(value,Realization):raise ExecutionError('study.realization_required')
    if value.profile.startswith('avici_'):
        params=value.parameters
        if params.get('observer') is not True or len(params.get('nodes',[]))!=len(value.columns):
            raise ExecutionError('study.noise_or_function_capture_unavailable')
        if params['numpy']!=np.__version__:raise ExecutionError('study.replay_runtime_mismatch')
        p=len(value.columns);x=np.zeros_like(value.values);pending=set(range(p))
        while pending:
            candidates=[j for j in sorted(pending) if not any(value.graph[k,j] for k in pending)]
            if not candidates:raise ExecutionError('study.avici_not_dag')
            for j in candidates:
                node=params['nodes'][j];mask=value.graph[:,j]
                if value.profile=='avici_linear':
                    x[:,j]=(x@(np.asarray(node['theta'])*mask))+node['bias'][0]+value.noise[:,j]
                else:
                    parents=x[:,np.where(mask)[0]]
                    omega=np.asarray(node['omega']).reshape((parents.shape[1],node['n_rff']))
                    phi=np.cos(np.einsum('db,...d->...b',omega,parents)+node['b'])
                    f=np.sqrt(2.0)*node['c']*np.einsum('b,...b->...',np.asarray(node['w']),phi)/np.sqrt(node['n_rff'])
                    x[:,j]=f+node['bias'][0]+value.noise[:,j]
                pending.remove(j)
    else:
        x,g=_reconstruct(value)
        if not np.array_equal(g,value.graph):raise ExecutionError('study.realization_graph_changed')
    if not np.array_equal(x.view(np.uint64),value.values.view(np.uint64)):
        raise ExecutionError('study.replay_values_changed')
    return {'profile':value.profile,'guarantee':'declared_binary64_reproduction',
            'ideal_distribution_proved':False,'interval_certificate':False}
