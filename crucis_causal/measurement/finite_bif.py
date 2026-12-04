"""Exact, bounded BIF subset for explicitly supplied finite model documents.

DLV-09/10. This decoder has no locator, file, import, provider or sampling port.
It preserves declared parent/state order and requires explicit bijective neutral
maps. A conversion establishes document identity and arithmetic, not source
authenticity, scientific adoption, physical truth or native eligibility.
"""
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import re

from crucis_causal.execution.model import ExecutionError
from .calculation import exact_number
from .codec import Limits
from .finite_scm import FiniteSCM, FORMAT

_TOKEN = re.compile(r'\s*(?:([A-Za-z_][A-Za-z_0-9]*)|([0-9]+(?:\.[0-9]+)?)|([{}\[\](),;|]))')


@dataclass(frozen=True, slots=True)
class SourceConversion:
    source_sha256: str
    source_bytes: int
    native_variables: tuple
    variable_map: tuple
    state_maps: tuple
    model: FiniteSCM


class _Reader:
    def __init__(self, raw):
        if type(raw) is not bytes or not 1 <= len(raw) <= 262144:
            raise ExecutionError('crucis.bif_byte_limit')
        try: text = raw.decode('ascii')
        except UnicodeError as exc: raise ExecutionError('crucis.bif_subset_encoding') from exc
        self.tokens = []; position = 0
        while position < len(text):
            match = _TOKEN.match(text, position)
            if not match:
                if text[position:].isspace(): break
                raise ExecutionError('crucis.bif_unsupported_token')
            self.tokens.append(next(v for v in match.groups() if v is not None))
            if len(self.tokens) > 32768: raise ExecutionError('crucis.bif_token_limit')
            position = match.end()
        self.position = 0

    def peek(self): return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self, expected=None):
        token = self.peek()
        if token is None or (expected is not None and token != expected):
            raise ExecutionError('crucis.bif_subset_grammar')
        self.position += 1
        return token

    def name(self):
        name = self.take()
        if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,127}', name) is None:
            raise ExecutionError('crucis.bif_name_grammar')
        return name

    def sequence(self, end, item):
        result = [item()]
        while self.peek() == ',': self.take(','); result.append(item())
        self.take(end)
        return result

    def probability(self):
        text = self.take()
        if len(text) > 128 or re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', text) is None:
            raise ExecutionError('crucis.bif_decimal_grammar')
        return exact_number(Fraction(text))


def decode(raw, *, expected_sha256, variables, states, limits=Limits()):
    """Decode the declared subset; never infer a missing map or normalize a row."""
    r = _Reader(raw)
    if type(expected_sha256) is not str or re.fullmatch('[0-9a-f]{64}', expected_sha256) is None or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ExecutionError('crucis.bif_source_pin_mismatch')
    r.take('network'); r.name(); r.take('{'); r.take('}')
    domains = {}
    while r.peek() == 'variable':
        r.take(); key = r.name(); r.take('{'); r.take('type'); r.take('discrete'); r.take('[')
        size = r.take(); r.take(']'); r.take('{'); values = r.sequence('}', r.name); r.take(';'); r.take('}')
        if key in domains or len(domains) >= 8 or not size.isdigit() or len(size) > 2 or int(size) != len(values) or not 1 <= len(values) <= 4 or len(set(values)) != len(values):
            raise ExecutionError('crucis.bif_domain_grammar')
        domains[key] = values
    if not domains or not isinstance(variables, dict) or set(variables) != set(domains) or any(type(k) is not str for k in variables.values()) or len(set(variables.values())) != len(domains) or not isinstance(states, dict) or set(states) != set(domains):
        raise ExecutionError('crucis.bif_explicit_variable_map')
    for key, values in domains.items():
        m = states[key]
        if not isinstance(m, dict) or set(m) != set(values) or any(type(v) is not str for v in m.values()) or len(set(m.values())) != len(values):
            raise ExecutionError('crucis.bif_explicit_state_map')
    mechanisms = []
    while r.peek() == 'probability':
        r.take(); r.take('('); key = r.name(); parents = []
        if r.peek() == '|': r.take(); parents = r.sequence(')', r.name)
        else: r.take(')')
        if key not in domains or any(p not in domains for p in parents): raise ExecutionError('crucis.bif_parent_domain')
        r.take('{'); rows = []
        if r.peek() == 'table':
            r.take(); probabilities = r.sequence(';', r.probability)
            if parents: raise ExecutionError('crucis.bif_flat_conditional_not_supported')
            rows.append({'given': [], 'probabilities': probabilities})
        else:
            while r.peek() == '(':
                r.take(); given = r.sequence(')', r.name)
                if len(given) != len(parents) or any(v not in domains[p] for p, v in zip(parents, given)):
                    raise ExecutionError('crucis.bif_row_domain')
                rows.append({'given': [states[p][v] for p, v in zip(parents, given)], 'probabilities': r.sequence(';', r.probability)})
        r.take('}')
        mechanisms.append({'variable': variables[key], 'parents': [variables[p] for p in parents], 'rows': rows})
    if r.peek() is not None: raise ExecutionError('crucis.bif_trailing_or_unsupported_content')
    model = FiniteSCM.decode({'contract': FORMAT,
        'variables': [{'key': variables[k], 'states': [states[k][v] for v in values]} for k, values in domains.items()],
        'mechanisms': mechanisms}, limits=limits)
    return SourceConversion(expected_sha256, len(raw), tuple(domains), tuple(variables.items()),
        tuple((k, tuple(states[k].items())) for k in domains), model)
