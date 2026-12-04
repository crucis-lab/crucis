"""Neutral v4 CSV grammar, stdlib only; no source model or scientific evaluator."""
from fractions import Fraction
import re

PROFILE='controlled-continuous-five-variable/v4'
COLUMNS=('V1','V2','V3','V4','V5')
CELL=re.compile(rb'-?[0-9]\.[0-9]{40}5\Z')


class WireError(ValueError):
    def __init__(self,code):self.code=code;super().__init__(code)


def guard(raw):
    if type(raw) is not bytes or len(raw)>262144:raise WireError('crucis.real_csv_bound')
    lines=raw.split(b'\n')
    if len(lines)!=1002 or lines[0]!=b'V1,V2,V3,V4,V5' or lines[-1]!=b'':
        raise WireError('crucis.real_csv_rows_or_header')
    rows=[]
    for line in lines[1:-1]:
        cells=line.split(b',')
        if len(cells)!=5 or any(CELL.fullmatch(c) is None for c in cells):
            raise WireError('crucis.real_csv_decimal_spelling')
        values=tuple(Fraction(c.decode('ascii')) for c in cells)
        if any(v.denominator!=2**41 or abs(v*2**40-Fraction(1,2))>5*2**40 for v in values):
            raise WireError('crucis.real_csv_quantized_value')
        rows.append(values)
    return tuple(rows)
