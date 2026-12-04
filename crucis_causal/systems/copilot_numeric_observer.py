"""Pinned, observational scalar-data capture. Stdlib only, no discovery calls.

sys.settrace supplies Python return/unwind events. A non-None argument alone is
not normal-return evidence: the executed opcode and exact producer are checked.
The injected reader copies observed native objects; this module never fits or
transforms data. Its output is availability/binding, not transform equivalence.
"""
import dis
import hashlib
import math
from pathlib import Path

PROFILE='crucis.copilot.numeric_observation/v1'
ROLES=('parser','query','imputation','statistics')


class NumericObservationError(RuntimeError): pass


def matrix(values,columns,index):
    """Lossless finite binary64 capture; preserve row/column identities."""
    if list(columns)!=['V1','V2','V3','V4','V5'] or list(index)!=list(range(1000)):
        raise NumericObservationError('numeric_observer.row_or_column_identity')
    if len(values)!=1000:raise NumericObservationError('numeric_observer.row_count')
    rows=[]
    for row in values:
        if len(row)!=5 or any(type(v) is not float or not math.isfinite(v) for v in row):
            raise NumericObservationError('numeric_observer.finite_binary64_required')
        rows.append([v.hex() for v in row])
    return {'rows':1000,'columns':list(columns),'index':list(index),'binary64_hex':rows}


def decoded(value):
    if set(value)!={'rows','columns','index','binary64_hex'} or value['rows']!=1000:
        raise NumericObservationError('numeric_observer.encoding')
    try:rows=[[float.fromhex(v) for v in row] for row in value['binary64_hex']]
    except (TypeError,ValueError,OverflowError) as exc:raise NumericObservationError('numeric_observer.encoding') from exc
    if matrix(rows,value['columns'],value['index'])!=value:
        raise NumericObservationError('numeric_observer.noncanonical')
    return rows


def _namespace(value):
    try:return object.__getattribute__(value,'__dict__')
    except (AttributeError,TypeError):return {}


class NativeReaders:
    """Installed DataFrame type and serializer; never call a statistical method."""
    def __init__(self,dataframe_type,encode):self.dataframe_type=dataframe_type;self.encode=encode

    def read(self,role,local,result,after):
        if role=='parser' and local.get('file_path')!='/input/input.csv':
            raise NumericObservationError('numeric_observer.parser_path')
        if role=='statistics':
            state=result if after else local.get('global_state')
            data=_namespace(_namespace(state).get('user_data')).get('processed_data')
        else:data=result if after else local.get('data' if role=='query' else 'df')
        if not isinstance(data,self.dataframe_type):return None
        return matrix(data.to_numpy(copy=True).tolist(),list(data.columns),list(data.index))

    def parameters(self,role,local):
        if role!='imputation':return None
        scaler=_namespace(local.get('scaler'));fields=('mean_','scale_','var_','n_features_in_','n_samples_seen_')
        if any(k not in scaler for k in fields):raise NumericObservationError('numeric_observer.scaler_parameters_missing')
        return {'continuous_features':self.encode(local.get('continuous_features')),
            'categorical_features':self.encode(local.get('categorical_features')),'time_series':self.encode(local.get('ts')),
            'scaler':{k:self.encode(scaler[k]) for k in fields},
            'imputer_cont':{k:self.encode(v) for k,v in _namespace(local.get('imputer_cont')).items()
                if k in ('random_state','max_iter','tol','n_iter_','initial_strategy','imputation_order')},
            'scope':'Observed attributes only; no extra fit, transform or inverse call'}


class NumericObserver:
    def __init__(self,root,targets,input_sha256,read_matrix,read_parameters,save):
        if len(input_sha256)!=64 or any(c not in '0123456789abcdef' for c in input_sha256):
            raise NumericObservationError('numeric_observer.input_identity')
        if set(targets)!=set(ROLES):raise NumericObservationError('numeric_observer.roles')
        self.root=Path(root).resolve();self.targets={};self.active={};self.completed={};self.seen=set()
        self.input_sha256=input_sha256;self.read_matrix=read_matrix;self.read_parameters=read_parameters;self.save=save
        for role,row in targets.items():
            if set(row)!={'path','name','first_line','sha256'}:raise NumericObservationError('numeric_observer.target')
            path=(self.root/row['path']).resolve()
            if not path.is_relative_to(self.root) or path.is_symlink() or type(row['first_line']) is not int:
                raise NumericObservationError('numeric_observer.target_path')
            key=(str(path),row['name'],row['first_line'])
            if key in self.targets:raise NumericObservationError('numeric_observer.target_alias')
            self.targets[key]=(role,dict(row))

    def trace(self,frame,event,arg):
        key=(frame.f_code.co_filename,frame.f_code.co_name,frame.f_code.co_firstlineno)
        if event=='call':
            if key not in self.targets:return None
            role,producer=self.targets[key]
            if role in self.seen or frame.f_code.co_flags & (0x20|0x80|0x200):
                raise NumericObservationError('numeric_observer.reentry_or_generator')
            if hashlib.sha256(Path(key[0]).read_bytes()).hexdigest()!=producer['sha256']:
                raise NumericObservationError('numeric_observer.producer_changed')
            self.seen.add(role)
            before=None if role=='parser' else self.read_matrix(role,frame.f_locals,None,False)
            self.active[id(frame)]={'role':role,'producer':producer,'before':before,'exception_seen':False}
            return self.trace
        entry=self.active.get(id(frame))
        if entry is None:return None
        if event=='exception':entry['exception_seen']=True
        if event=='return':
            self.active.pop(id(frame))
            offset=frame.f_lasti
            opcode=dis.opname[frame.f_code.co_code[offset]] if 0<=offset<len(frame.f_code.co_code) else 'unavailable'
            normal=opcode in ('RETURN_VALUE','RETURN_CONST')
            after=self.read_matrix(entry['role'],frame.f_locals,arg,True) if normal and arg is not None else None
            parameters=self.read_parameters(entry['role'],frame.f_locals) if normal and arg is not None else None
            receipt={'profile':PROFILE,'role':entry['role'],'producer':entry['producer'],'input_sha256':self.input_sha256,
                'normal_return':normal,'return_opcode':opcode,'exception_seen':entry['exception_seen'],
                'before':entry['before'],'after':after,'parameters':parameters,
                'complete':normal and after is not None and (entry['role']=='parser' or entry['before'] is not None)}
            self.save('numeric-'+entry['role'],receipt);self.completed[entry['role']]=receipt
        return self.trace

    def summary(self):
        complete=not self.active and set(self.completed)==set(ROLES) and all(v['complete'] for v in self.completed.values())
        return {'profile':PROFILE,'input_sha256':self.input_sha256,'roles':{k:{a:v[a] for a in
            ('normal_return','complete','return_opcode','exception_seen')} for k,v in self.completed.items()},
            'complete':complete,'normalization_claim':'captured_not_transform_qualified' if complete else 'unresolved'}
