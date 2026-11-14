"""RC2 exact prefix producer. No entropy, case selection or native execution.

Only the source recipe uniform_chain_5.source is realized. The caller supplies
the complete raw tape; NumPy initialization is a separate pinned effect.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256

from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.calculation import ArithmeticBudget,CalculationHold
from crucis_causal.measurement.codec import Limits

ROWS=1000
TAPE_BYTES=160000
STAGES=(64,128,256)
HEADER=b'V1,V2,V3,V4,V5\n'


@dataclass(frozen=True)
class Candidate:
    rows: tuple
    csv: bytes | None
    reason: str
    completed_rows: int
    blocked_row: int | None
    prefix_bits: int | None
    operations: int


def offset(row,noise):
    if type(row) is not int or type(noise) is not int or not 0<=row<ROWS or not 0<=noise<5:
        raise ExecutionError('crucis.real_tape_address')
    return 160*row+32*noise


def prefixes(tape,row,bits):
    if type(tape) is not bytes or len(tape)!=TAPE_BYTES or bits not in STAGES:
        raise ExecutionError('crucis.real_tape_shape')
    n=bits//8
    return tuple(int.from_bytes(tape[offset(row,j):offset(row,j)+n],'big') for j in range(5))


def enclosure(k,bits,j,budget):
    width=4 if j==0 else 2
    lower=budget.subtract(budget.multiply(width,budget.divide(k,2**bits)),width//2)
    upper=budget.subtract(budget.multiply(width,budget.divide(k+1,2**bits)),width//2)
    return lower,upper


def certify_row(tape,row,bits,budget):
    noise=[enclosure(k,bits,j,budget) for j,k in enumerate(prefixes(tape,row,bits))]
    x=noise[0]
    m=tuple(budget.add(x[i],noise[1][i]) for i in (0,1))
    y=tuple(budget.add(m[i],noise[2][i]) for i in (0,1))
    cells=[]
    for lo,hi in (x,m,y,noise[3],noise[4]):
        a=budget.multiply(lo,2**40);b=budget.multiply(hi,2**40)
        p,q=a.numerator//a.denominator,b.numerator//b.denominator
        if p!=q:return None
        cells.append(p)
    return tuple(cells)


def decimal_cell(k):
    if type(k) is not int or abs(k)>2**42:raise ExecutionError('crucis.real_cell_index_bound')
    # Exact terminating decimal of (2*k+1)/2**41; no float/Decimal context.
    n=(2*k+1)*5**41
    sign='-' if n<0 else '';digits=str(abs(n)).zfill(42)
    if len(digits)!=42:raise ExecutionError('crucis.real_decimal_range')
    return sign+digits[0]+'.'+digits[1:]


def serialize(rows):
    if len(rows)!=ROWS:raise ExecutionError('crucis.real_partial_file')
    raw=HEADER+''.join(','.join(decimal_cell(int(k)) for k in row[1:])+'\n' for row in rows).encode('ascii')
    if len(raw)>225015:raise ExecutionError('crucis.real_csv_bound')
    return raw


def produce(tape,*,limits=Limits(),interrupt=None):
    if type(tape) is not bytes or len(tape)!=TAPE_BYTES:raise ExecutionError('crucis.real_tape_shape')
    budget=ArithmeticBudget(limits);rows=[];row=0;bits=64
    try:
        for row in range(ROWS):
            if interrupt is not None and interrupt(row):
                return Candidate(tuple(rows),None,'interrupted',len(rows),row,None,budget.operations)
            for bits in STAGES:
                cells=certify_row(tape,row,bits,budget)
                if cells is not None:
                    rows.append(tuple(map(str,(bits,*cells))));break
            else:return Candidate(tuple(rows),None,'precision_cap',len(rows),row,256,budget.operations)
    except CalculationHold as exc:
        return Candidate(tuple(rows),None,exc.issue.code.removeprefix('s4.'),len(rows),row,bits,budget.operations)
    return Candidate(tuple(rows),serialize(rows),'candidate',ROWS,None,None,budget.operations)


def pin(raw):
    if type(raw) is not bytes:raise TypeError('bytes required')
    return {'sha256':sha256(raw).hexdigest(),'bytes':str(len(raw))}
