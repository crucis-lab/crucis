"""RC2 separately constructed cell/serialization checker.

Does not import/call numeric.certify_row, produce or serialize. A stream replay
uses the declared trusted library; it does not independently prove that library.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
import re

from .recipes import LEGACY, CHAIN, recipe, cell_limit, csv_limit
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.calculation import ArithmeticBudget,CalculationHold
from crucis_causal.measurement.codec import Limits

CELL=re.compile(rb'-?[0-9]\.[0-9]{40}5\Z')
COEFFICIENTS=((4,0,0,0,0),(4,2,0,0,0),(4,2,2,0,0),(0,0,0,2,0),(0,0,0,0,2))
CONSTANTS=(-2,-3,-4,-1,-1)


@dataclass(frozen=True)
class NumericCheck:
    cell_agreement: str
    serialization: str
    reason: str
    operations: int


# Independently derived expanded noise forms. Do not read the producer's
# recursive parent program or its registry total-noise matrix to decide a cell.
EXPANDED={
 'uniform_chain_5.source':(COEFFICIENTS,CONSTANTS),
 'uniform_branch_5.source':(((4,0,0,0,0),(4,2,0,0,0),(4,2,2,0,0),(4,2,0,2,0),(0,0,0,0,2)),(-2,-3,-4,-4,-1)),
 'uniform_collider_5.source':(((4,0,0,0,0),(4,2,0,2,0),(4,2,2,2,0),(0,0,0,2,0),(0,0,0,0,2)),(-2,-4,-5,-1,-1)),
}


def _row(tape,r,b,budget,*,family=CHAIN):
    # Direct coefficients, rather than producer's recursive mechanism bounds.
    ks=[int.from_bytes(tape[160*r+32*j:160*r+32*j+b//8],'big') for j in range(5)]
    out=[]
    for coefficients,constant in zip(*EXPANDED[family]):
        lower=F(constant);upper=F(constant)
        for k,c in zip(ks,coefficients):
            if c:
                lower=budget.add(lower,budget.divide(c*k,2**b))
                upper=budget.add(upper,budget.divide(c*(k+1),2**b))
        lo=budget.multiply(lower,2**40);hi=budget.multiply(upper,2**40)
        a=lo.numerator//lo.denominator;z=hi.numerator//hi.denominator
        if a!=z:return None
        out.append(a)
    return out


def check(tape,rows,data,*,limits=Limits(),family=CHAIN,profile=LEGACY):
    selected=recipe(family,profile=profile)
    budget=ArithmeticBudget(limits)
    if type(tape) is not bytes or len(tape)!=160000:return NumericCheck('rejected','unresolved','tape_shape',0)
    if type(rows) not in (list,tuple) or len(rows)!=1000:return NumericCheck('rejected','unresolved','partial_cell_table',0)
    if type(data) is not bytes or len(data)>csv_limit(profile):return NumericCheck('unresolved','rejected','csv_shape',0)
    try:
        for r,entry in enumerate(rows):
            if type(entry) not in (list,tuple) or len(entry)!=6 or any(type(x) is not str for x in entry):
                return NumericCheck('rejected','unresolved','cell_shape',budget.operations)
            if entry[0] not in ('64','128','256') or any(not re.fullmatch(r'0|-?[1-9][0-9]{0,15}',x) or abs(int(x))>cell_limit(profile) for x in entry[1:]):
                return NumericCheck('rejected','unresolved','cell_quantity',budget.operations)
            if any(abs(int(x))>bound*2**40 for x,bound in zip(entry[1:],selected.bounds)):
                return NumericCheck('rejected','unresolved','source_role_bound',budget.operations)
            for b in (64,128,256):
                expected=_row(tape,r,b,budget,family=family)
                if expected is not None:break
            if expected is None or b!=int(entry[0]) or expected!=list(map(int,entry[1:])):
                return NumericCheck('rejected','unresolved','first_cell_mismatch',budget.operations)
    except CalculationHold as exc:return NumericCheck('unresolved','unresolved',exc.issue.code,budget.operations)
    lines=data.split(b'\n')
    if len(lines)!=1002 or lines[0]!=b'V1,V2,V3,V4,V5' or lines[-1]!=b'':
        return NumericCheck('verified','rejected','csv_rows_or_header',budget.operations)
    for r,line in enumerate(lines[1:-1]):
        cells=line.split(b',')
        if len(cells)!=5:return NumericCheck('verified','rejected','csv_columns',budget.operations)
        for j,text in enumerate(cells):
            if not CELL.fullmatch(text):return NumericCheck('verified','rejected','csv_decimal_spelling',budget.operations)
            negative=text.startswith(b'-');clean=text.removeprefix(b'-').replace(b'.',b'')
            n=int(clean)*(-1 if negative else 1)
            expected=F(2*int(rows[r][j+1])+1,2**41)
            if F(n,10**41)!=expected:return NumericCheck('verified','rejected','csv_cell_mismatch',budget.operations)
    return NumericCheck('verified','verified','checked_all_cells',budget.operations)


def replay(tape,seed,pinned):
    if seed is None:return 'unresolved'
    from .bit_source import derive
    return 'verified' if derive(seed,pinned)==tape else 'rejected'


def blob_matches(raw,pin):
    return type(raw) is bytes and pin.get('bytes')==str(len(raw)) and pin.get('sha256')==sha256(raw).hexdigest()
