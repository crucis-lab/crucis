"""Finite binary64 Native views with explicit validity and coordinate lineage."""
from dataclasses import dataclass
import csv
import io
import json
import struct
import numpy as np
from crucis_causal.execution.model import ExecutionError


@dataclass(frozen=True)
class View:
    columns: tuple
    values: np.ndarray
    observed: np.ndarray
    row_ids: tuple
    mapping: tuple
    target: str
    def __post_init__(self):
        for name in ('columns','row_ids','mapping'):object.__setattr__(self,name,tuple(getattr(self,name)))
        x=np.asarray(self.values,dtype='<f8').copy();raw_mask=np.asarray(self.observed)
        if not np.isin(raw_mask,[False,True]).all():raise ExecutionError('study.view_mask')
        m=raw_mask.astype(bool).copy()
        if (x.ndim!=2 or m.shape!=x.shape or not 1<=len(x)<=2000 or not 1<=x.shape[1]<=50 or
            len(self.columns)!=x.shape[1] or len(set(self.columns))!=len(self.columns) or
            len(self.row_ids)!=len(x) or len(set(self.row_ids))!=len(self.row_ids) or
            len(self.mapping)!=x.shape[1] or not np.isfinite(x).all() or
            any(type(c)is not str or not c for c in (*self.columns,*self.mapping)) or
            any(type(r)is not int or r<0 for r in self.row_ids) or
            type(self.target)is not str or not self.target):raise ExecutionError('study.view_shape')
        x.flags.writeable=False;m.flags.writeable=False
        object.__setattr__(self,'values',x);object.__setattr__(self,'observed',m)

    def csv(self):
        if len(self.columns)>20:raise ExecutionError('study.model_variable_limit')
        out=io.StringIO(newline='');writer=csv.writer(out,lineterminator='\n');writer.writerow(self.columns)
        for row,mask in zip(self.values,self.observed):writer.writerow([repr(float(x)) if yes else '' for x,yes in zip(row,mask)])
        raw=out.getvalue().encode('utf-8')
        if len(raw)>1048576:raise ExecutionError('study.model_csv_limit')
        parsed=list(csv.reader(io.StringIO(raw.decode())))[1:]
        for i,row in enumerate(parsed):
            for j,text in enumerate(row):
                if self.observed[i,j] and struct.pack('<d',float(text))!=struct.pack('<d',float(self.values[i,j])):
                    raise ExecutionError('study.csv_roundtrip')
                if not self.observed[i,j] and text:raise ExecutionError('study.mask_leak')
        return raw

    def binary(self):
        header=json.dumps({'columns':self.columns,'shape':[str(n) for n in self.values.shape],'dtype':'<f8','target':self.target,
                          'row_ids':[str(r) for r in self.row_ids],'mapping':self.mapping},
                          separators=(',',':')).encode()
        # Masked values are not serialized. The validity channel alone carries absence.
        values=np.where(self.observed,self.values,0).astype('<f8').tobytes()
        raw=struct.pack('<I',len(header))+header+values+self.observed.astype('u1').tobytes()
        if len(raw)>1048576:raise ExecutionError('study.binary_limit')
        return raw


def decode_binary(raw):
    if not isinstance(raw,bytes) or not 4<=len(raw)<=1048576:raise ExecutionError('study.binary_limit')
    size=struct.unpack('<I',raw[:4])[0]
    if not 1<=size<=65536 or size+4>len(raw):raise ExecutionError('study.binary_header')
    from crucis_causal.execution.codec import loads
    from crucis_causal.execution.api import Limits
    h=loads(raw[4:4+size],Limits(max_manifest_bytes='65536'))
    if set(h)!={'columns','shape','dtype','target','row_ids','mapping'} or h['dtype']!='<f8':raise ExecutionError('study.binary_header')
    shape=h['shape']
    def integer(n):
        if type(n)is not str or len(n)>12 or not n.isascii() or not n.isdecimal() or str(int(n))!=n:
            raise ExecutionError('study.binary_integer')
        return int(n)
    if not isinstance(shape,list) or len(shape)!=2:raise ExecutionError('study.binary_shape')
    shape=list(map(integer,shape))
    if not 1<=shape[0]<=2000 or not 1<=shape[1]<=50:
        raise ExecutionError('study.binary_shape')
    cells=shape[0]*shape[1];start=4+size
    if len(raw)!=start+9*cells:raise ExecutionError('study.binary_length')
    x=np.frombuffer(raw,dtype='<f8',count=cells,offset=start).reshape(shape).copy()
    mask=np.frombuffer(raw,dtype='u1',count=cells,offset=start+8*cells)
    if not np.isin(mask,[0,1]).all() or (x.reshape(-1)[mask==0]!=0).any():raise ExecutionError('study.binary_mask')
    return View(tuple(h['columns']),x,mask.reshape(shape).astype(bool),tuple(map(integer,h['row_ids'])),
                tuple(h['mapping']),h['target'])
