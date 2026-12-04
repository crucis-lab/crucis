"""Bounded exact finite inverse-CDF SCM calculations, independent of native code.

DLV-09/10. This is a mathematical model representation, not evidence that a BN
document describes physical causal mechanisms. Adoption, source identity, S1
domain maps, premise authority and scientific scope must be supplied separately.
No data is sampled, no source table is repaired and no callable/file is loaded.
"""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
import json

from crucis_causal.execution.model import ExecutionError, canonical
from .calculation import ArithmeticBudget, exact_number
from .codec import Limits, WireError, check_outcome
from .procedure_inputs import exact

FORMAT = {'name': 'crucis.analytic.finite_inverse_cdf_scm', 'version': '0.1.0-design.1'}


def _key(value):
    return type(value) is str and bool(value) and '\x00' not in value and len(value.encode('utf-8')) <= 128


def probability(value, limits=Limits()):
    check_outcome({'tag': 'defined', 'value': value}, limits)
    result = exact(value)
    if not 0 <= result <= 1: raise ExecutionError('crucis.scm_probability_outside_unit_interval')
    return result


@dataclass(frozen=True, slots=True)
class FiniteSCM:
    document_bytes: bytes
    variables: tuple
    mechanisms: tuple
    order: tuple

    @property
    def document(self): return json.loads(self.document_bytes)
    @property
    def names(self): return tuple(k for k, _ in self.variables)
    @property
    def domains(self): return dict(self.variables)
    @property
    def tables(self): return {key: (parents, dict(rows)) for key, parents, rows in self.mechanisms}
    @property
    def declared_edges(self): return tuple((p, key) for key, parents, _ in self.mechanisms for p in parents)

    @classmethod
    def decode(cls, value, *, limits=Limits()):
        raw = canonical(value)
        if len(raw) > 262144 or not isinstance(value, dict) or set(value) != {'contract', 'variables', 'mechanisms'} or value['contract'] != FORMAT:
            raise ExecutionError('crucis.scm_document_grammar')
        variables, mechanisms = value['variables'], value['mechanisms']
        if not isinstance(variables, list) or not 1 <= len(variables) <= 8 or not isinstance(mechanisms, list):
            raise ExecutionError('crucis.scm_variable_limit')
        domains = {}; cells = 1
        for variable in variables:
            if not isinstance(variable, dict) or set(variable) != {'key', 'states'} or not _key(variable['key']) or variable['key'] in domains:
                raise ExecutionError('crucis.scm_variable_identity')
            states = variable['states']
            if not isinstance(states, list) or not 1 <= len(states) <= 4 or any(not _key(s) for s in states) or len(states) != len(set(states)):
                raise ExecutionError('crucis.scm_state_domain')
            domains[variable['key']] = tuple(states); cells *= len(states)
        if cells > 1024: raise ExecutionError('crucis.scm_joint_cell_limit')
        tables = {}; budget = ArithmeticBudget(limits)
        for mechanism in mechanisms:
            if not isinstance(mechanism, dict) or set(mechanism) != {'variable', 'parents', 'rows'}:
                raise ExecutionError('crucis.scm_mechanism_grammar')
            key, parents, rows = mechanism['variable'], mechanism['parents'], mechanism['rows']
            if not _key(key) or key not in domains or key in tables or not isinstance(parents, list) or any(not _key(p) for p in parents) or len(parents) != len(set(parents)) or key in parents or not set(parents) <= set(domains):
                raise ExecutionError('crucis.scm_parent_domain')
            if not isinstance(rows, list) or len(rows) > 1024: raise ExecutionError('crucis.scm_table_limit')
            table = {}
            for row in rows:
                if not isinstance(row, dict) or set(row) != {'given', 'probabilities'} or not isinstance(row['given'], list) or any(not _key(v) for v in row['given']):
                    raise ExecutionError('crucis.scm_row_grammar')
                given = tuple(row['given']); values = row['probabilities']
                if given in table or not isinstance(values, list) or len(values) != len(domains[key]):
                    raise ExecutionError('crucis.scm_row_cardinality')
                probabilities = tuple(probability(p, limits) for p in values)
                total = Fraction(0)
                for p in probabilities: total = budget.add(total, p)
                if total != 1: raise ExecutionError('crucis.scm_row_not_normalized')
                table[given] = probabilities
            if set(table) != set(product(*(domains[p] for p in parents))):
                raise ExecutionError('crucis.scm_conditional_coverage')
            tables[key] = (tuple(parents), tuple(table.items()))
        if set(tables) != set(domains): raise ExecutionError('crucis.scm_mechanism_coverage')
        todo, order = set(domains), []
        while todo:
            ready = [key for key in domains if key in todo and not set(tables[key][0]) & todo]
            if not ready: raise ExecutionError('crucis.scm_cycle')
            order.extend(ready); todo.difference_update(ready)
        return cls(raw, tuple(domains.items()), tuple((key, *tables[key]) for key in domains), tuple(order))

    def joint(self, interventions=None, *, budget=None):
        budget = budget or ArithmeticBudget(Limits())
        interventions = {} if interventions is None else interventions
        domains, tables = self.domains, self.tables
        if not isinstance(interventions, dict) or not set(interventions) <= set(domains) or any(v not in domains[k] for k, v in interventions.items()):
            raise ExecutionError('crucis.scm_intervention_domain')
        result = []
        for states in product(*(domains[n] for n in self.names)):
            row = dict(zip(self.names, states)); mass = Fraction(1)
            for key in self.names:
                if key in interventions:
                    if row[key] != interventions[key]: mass = Fraction(0); break
                    continue
                parents, table = tables[key]
                mass = budget.multiply(mass, table[tuple(row[p] for p in parents)][domains[key].index(row[key])])
            result.append((states, mass))
        total = Fraction(0)
        for _, mass in result: total = budget.add(total, mass)
        if total != 1: raise ExecutionError('crucis.scm_joint_not_normalized')
        return tuple(result)

    def contrast(self, cause, outcome, cause_values, event, *, clamps=None, budget=None):
        """None means natural mechanisms; a dict means all others clamped."""
        budget = budget or ArithmeticBudget(Limits()); domains = self.domains
        if cause == outcome or cause not in domains or outcome not in domains or not isinstance(cause_values, (list, tuple)) or len(cause_values) != 2 or cause_values[0] == cause_values[1] or any(v not in domains[cause] for v in cause_values) or event not in domains[outcome]:
            raise ExecutionError('crucis.scm_contrast_scope')
        if clamps is not None and (not isinstance(clamps, dict) or set(clamps) != set(domains) - {cause, outcome}):
            raise ExecutionError('crucis.scm_partial_clamp_not_direct')
        values = []
        for value in cause_values:
            total = Fraction(0)
            for state, mass in self.joint({**(clamps or {}), cause: value}, budget=budget):
                if state[self.names.index(outcome)] == event: total = budget.add(total, mass)
            values.append(total)
        return tuple(values), budget.subtract(*values)

    def active_edges(self):
        """Functional parents of the explicitly chosen inverse-CDF mechanisms."""
        result = []
        for key, parents, rows in self.mechanisms:
            table = dict(rows)
            for i, parent in enumerate(parents):
                groups = {}
                for given, probabilities in rows:
                    others = given[:i] + given[i+1:]
                    if others in groups and groups[others] != probabilities:
                        result.append((parent, key)); break
                    groups[others] = probabilities
        return tuple(result)

    def refactor(self, order, *, zero_prefix=None, budget=None):
        """Construct an existence witness, never overwrite source mechanisms.

        An off-support conditional requires an explicit witness-only policy.
        It is not a repair, observed mechanism, exhaustive class or native fit.
        """
        if not isinstance(order, (list, tuple)) or len(order) != len(self.names) or len(set(order)) != len(order) or set(order) != set(self.names):
            raise ExecutionError('crucis.scm_factorization_order')
        if zero_prefix not in (None, 'uniform_witness_only'): raise ExecutionError('crucis.scm_zero_prefix_policy')
        budget = budget or ArithmeticBudget(Limits()); joint = self.joint(budget=budget)
        domains = self.domains; positions = {k: i for i, k in enumerate(self.names)}; mechanisms = []; missing = 0
        for i, key in enumerate(order):
            parents = tuple(order[:i]); denominator, numerator = defaultdict(Fraction), defaultdict(Fraction)
            for state, mass in joint:
                prefix = tuple(state[positions[p]] for p in parents)
                denominator[prefix] = budget.add(denominator[prefix], mass)
                numerator[(prefix, state[positions[key]])] = budget.add(numerator[(prefix, state[positions[key]])], mass)
            rows = []
            for prefix in product(*(domains[p] for p in parents)):
                if denominator[prefix]: values = [budget.divide(numerator[(prefix, s)], denominator[prefix]) for s in domains[key]]
                else:
                    if zero_prefix is None: raise ExecutionError('crucis.scm_off_support_witness_unqualified')
                    values = [budget.divide(1, len(domains[key])) for _ in domains[key]]; missing += 1
                rows.append({'given': list(prefix), 'probabilities': [exact_number(v) for v in values]})
            mechanisms.append({'variable': key, 'parents': list(parents), 'rows': rows})
        value = {'contract': FORMAT, 'variables': self.document['variables'], 'mechanisms': mechanisms}
        witness = FiniteSCM.decode(value)
        if witness.joint(budget=budget) != joint: raise ExecutionError('crucis.scm_witness_not_observationally_equivalent')
        return witness, missing
