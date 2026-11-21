"""Explicit source views; transformations carry targets and never select on scores."""
import numpy as np
from crucis_causal.execution.model import ExecutionError
from .material import View

LIGHT=('red','green','blue','pol_1','pol_2','l_11','l_12','l_21','l_22','l_31','l_32',
       'current','angle_1','angle_2','ir_1','vis_1','ir_2','vis_2','ir_3','vis_3')
WIND_TIME=('load_in','load_out','pot_1','pot_2','v_2','current_in','current_out','rpm_in','rpm_out',
    'pressure_upwind','pressure_downwind','pressure_ambient','pressure_intake','mic','signal_1','signal_2')
WIND_FEEDBACK=tuple(x for x in WIND_TIME if x not in ('pot_1','pot_2','v_2'))
SACHS=('Raf','Mek','Plcg','PIP2','PIP3','Erk','Akt','PKA','PKC','P38','Jnk')
PID=('input','error','delta_error','sum_error','gain_p','gain_i','gain_d','output')


def source_view(value,kind='complete',*,count=None,auxiliary=None):
    x=value.values.copy();cols=list(value.columns);ids=np.arange(len(x));mapping=list(cols)
    mask=np.ones(x.shape,bool);target='underlying_continuous'
    if kind=='hide_U':
        if value.profile!='latent':raise ExecutionError('study.projection_source')
        keep=[j for j,c in enumerate(cols) if c!='U'];x=x[:,keep];mask=mask[:,keep];cols=[cols[j] for j in keep];mapping=cols[:]
        target='observed_ancestral'
    elif kind in ('population','selected'):
        if value.profile!='selection':raise ExecutionError('study.projection_source')
        k=1000 if count is None else count
        selected=np.arange(len(x)) if kind=='population' else np.flatnonzero(x[:,cols.index('S')]>0)
        if not 1<=k<=2000 or len(selected)<k:raise ExecutionError('study.selection_supply_held')
        ids=ids[selected[:k]];keep=[j for j,c in enumerate(cols) if c!='S'];x=x[selected[:k]][:,keep]
        cols=[cols[j] for j in keep];mapping=cols[:];mask=np.ones_like(x,bool);target='preselection_source_with_observation_selection'
    elif kind in ('mcar','mar','mnar'):
        if value.profile!='chain':raise ExecutionError('study.projection_source')
        u=np.asarray(auxiliary,dtype=float)
        if u.shape!=(len(x),) or not np.isfinite(u).all() or ((u<0)|(u>=1)).any():raise ExecutionError('study.mask_stream_required')
        rate=np.full(len(x),.2) if kind=='mcar' else .1+.2*(x[:,0 if kind=='mar' else 2]>0)
        mask[:,2]=u>=rate
    elif kind in ('affine','coarsened','noisy'):
        if value.profile!='chain':raise ExecutionError('study.projection_source')
        if kind=='affine':x[:,2]=10*x[:,2]+7;mapping[2]='X3:inverse_affine_10_7'
        else:
            if kind=='coarsened':x[:,2]=(x[:,2]>0).astype(float)
            else:
                e=np.asarray(auxiliary,dtype=float)
                if e.shape!=(len(x),) or not np.isfinite(e).all():raise ExecutionError('study.measurement_stream_required')
                x[:,2]+=e
            cols[2]='Z3';mapping[2]='X3:coarsened' if kind=='coarsened' else 'X3:noisy_proxy';target='observed_measurements'
    elif kind=='permuted':
        order=list(reversed(range(len(cols))));x=x[:,order];mask=mask[:,order]
        cols=[cols[j] for j in order];mapping=cols[:]
    elif kind=='renamed':
        if len(cols)!=5:raise ExecutionError('study.rename_domain')
        cols=['K7','K2','K9','K4','K6']
    elif kind!='complete':raise ExecutionError('study.projection_profile')
    if count is not None and kind not in ('population','selected'):
        if type(count)is not int or not 1<=count<=len(x):raise ExecutionError('study.row_supply')
        x=x[:count];mask=mask[:count];ids=ids[:count]
    return View(tuple(cols),x,mask,tuple(map(int,ids)),tuple(mapping),target)


def measured_rows(header,rows,columns,*,row_ids,fixed):
    if len(set(header))!=len(header) or not set(columns)<=set(header) or not set(fixed)<=set(header):
        raise ExecutionError('study.measured_schema')
    if set(columns)&set(fixed):raise ExecutionError('study.fixed_feature_overlap')
    idx={c:header.index(c) for c in (*columns,*fixed)};values=[]
    for row in rows:
        if len(row)!=len(header):raise ExecutionError('study.measured_width')
        try:
            changed=any(float(row[idx[c]])!=float(v) for c,v in fixed.items())
            values.append([float(row[idx[c]]) for c in columns])
        except (ValueError,TypeError) as e:raise ExecutionError('study.measured_number') from e
        if changed:raise ExecutionError('study.fixed_setting_changed')
        if len(values)>2000:raise ExecutionError('study.measured_row_limit')
    a=np.asarray(values,dtype=float)
    return View(tuple(columns),a,np.ones(a.shape,bool),tuple(row_ids),tuple(columns),'measured_variables')


def first_transition(header,rows,*,before=500,after=500,voltage_pair=(5.,2.56),expected_zero_rows=None):
    from collections import deque
    if any(type(v)is not int or not 1<=v<=1000 for v in (before,after)):raise ExecutionError('study.regime_bounds')
    if len(voltage_pair)!=2 or not np.isfinite(voltage_pair).all():raise ExecutionError('study.regime_voltage_encoding')
    if not {'flag','counter','timestamp','v_2'}<=set(header):raise ExecutionError('study.regime_metadata')
    flag,ct,ts,v2=[header.index(k) for k in ('flag','counter','timestamp','v_2')]
    buffer=deque(maxlen=before);tail=[];last_counter=None;last_time=None;zero_count=0
    for row_id,row in enumerate(rows):
        if len(row)!=len(header):raise ExecutionError('study.measured_width')
        try:f,c,t,v=map(float,(row[flag],row[ct],row[ts],row[v2]))
        except ValueError as e:raise ExecutionError('study.regime_number') from e
        if not np.isfinite([f,c,t,v]).all() or (last_counter is not None and c!=last_counter+1) or (last_time is not None and t<last_time):
            raise ExecutionError('study.counter_or_time_gap')
        last_counter,last_time=c,t
        if f==0 and not tail:
            if v!=voltage_pair[0]:raise ExecutionError('study.regime_target')
            zero_count+=1;buffer.append((row_id,row))
        elif f==1:
            if len(buffer)!=before or v!=voltage_pair[1] or (expected_zero_rows is not None and zero_count!=expected_zero_rows):raise ExecutionError('study.regime_target')
            tail.append((row_id,row))
            if len(tail)==after:return tuple(buffer)+tuple(tail),zero_count
        else:raise ExecutionError('study.regime_transition')
    raise ExecutionError('study.regime_supply_held')
