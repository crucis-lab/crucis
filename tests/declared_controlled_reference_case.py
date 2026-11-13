"""Exact mathematical model behind a synthetic protocol fixture; not native data."""
import copy
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace

import declared_assessment_case as base
import declared_stage_case as case
from test_audit_execution_wire import implementation
from crucis_causal.connections.model import Builder, contract as c1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import codec, stage_records as records
from crucis_causal.execution.model import canonical, identity, known, qualified, scope
from crucis_causal.experiments.model import contract as c2, source as source2
from crucis_causal.measurement import controlled_reference as control
from crucis_causal.measurement.calculation import exact_number
from crucis_causal.measurement.finite_scm import FiniteSCM, FORMAT


def model():
    def mechanism(key, parents, values):
        return {'variable': key, 'parents': parents, 'rows': [{'given': given,
            'probabilities': [exact_number(F(1)-F(p)), exact_number(F(p))]} for given, p in values]}
    return FiniteSCM.decode({'contract': FORMAT,
        'variables': [{'key': f'V{i}', 'states': ['false', 'true']} for i in range(1, 6)],
        'mechanisms': [mechanism('V1', [], [([], '1/2')]),
            mechanism('V2', ['V1'], [(['false'], '3/16'), (['true'], '13/16')]),
            mechanism('V3', [], [([], '1/2')]), mechanism('V4', [], [([], '1/2')]),
            mechanism('V5', ['V2'], [(['false'], '1/10'), (['true'], '9/10')])]})


class Fixture(base.Fixture):
    def capture(self, value, format, title='Explicit mathematical evidence'):
        b = Builder(title)
        ref = capture_bytes(b, canonical(value), format_contract=format)
        view = self.add(case.frame1(b, [ref], tuple(self.x.all_views.values())))
        return qualified(ref, view.package_id)

    def controlled(self, *, class_edit=None, proof_edit=None, truth_edit=None, warrant_edit=None, basis=None, witnesses=True):
        basis = basis or self.basis
        source = model(); alternative, _ = source.refactor(['V1', 'V5', 'V2', 'V3', 'V4'])
        source_ref = self.capture(source.document, FORMAT)
        witness_ref = self.capture(alternative.document, FORMAT)
        record = records.loads('AnalyticRecord', records.artifact(self.x.document['condition_document']['record'], self.x.read()))
        resolver = records.resolver_for(self.x.read())
        mapping, pid = resolver.record(self.x.domain['value_maps'][0], self.x.domain['value_maps'][0]['package_id'])
        levels = qualified(mapping['payload']['to'], pid)
        class_value = {'contract': copy.deepcopy(control.CLASS), 'domain': self.x.domain['variables'], 'source_model': source_ref,
            'case_scope': record['case_scope'], 'class_requirement': record['causal_class'],
            'variable_levels': [{'key': f'V{i}', 'domain': levels} for i in range(1, 6)],
            'assumptions': list(control.ASSUMPTIONS), 'truth_semantics': 'inverse_cdf_active_parents',
            'warrant_semantics': 'all_compatible_acyclic_modular_models'}
        if class_edit: class_edit(class_value)
        class_ref = self.capture(class_value, control.CLASS)
        # S2 accepts S1/S2 dependencies, not unrelated S3 execution carriers.
        source_view = self.x.all_views[source_ref['package_id']]
        writer, d = case.s2writer((self.x.initial, source_view))
        with d.records.begin(d.author, d.clock) as tx:
            coverage = tx.add('coverage_spec', {'domain': known(self.x.domain['variables']), 'predicate': c2('crucis.direct_cause'),
                'parameters': [], 'extent': 'complete_for_scope', 'omission': c2('s2.asserted_absence'),
                'scope': scope(self.x.domain['variables']), 'source': source2(d.author)})
            payload = {'reference_kind': control.TRUTH_SOURCE, 'assertions': known(source_ref),
                'domain': known(self.x.domain['variables']), 'applicability': [], 'coverage': coverage,
                'tier': known('T1'), 'parameters': [], 'source': source2(d.author)}
            if truth_edit: truth_edit(payload)
            truth = tx.add('reference_definition', payload); tx.commit()
        frozen = writer.frozen([truth])
        for dependency in writer.base._views.values(): self.add(codec.parse_snapshot(dependency.source_bytes, case.L))
        tv = self.add(codec.parse_snapshot(frozen.source_bytes, case.L)); truth = qualified(truth, tv.package_id)
        checker_pin = implementation(Path(control.__file__).read_bytes()); self.add(checker_pin.source_view)
        rows = []
        for key, disposition in [('forward', 'indeterminate'), ('reverse', 'no')]:
            proof = {'contract': copy.deepcopy(control.PROOF), 'class_definition': class_ref, 'question_key': key,
                'models': [witness_ref] if witnesses else [], 'premises': records.typed(basis, 'EvidenceBasis', self.x.read())['admitted_premises']}
            if proof_edit: proof_edit(proof)
            proof_ref = self.capture(proof, control.PROOF)
            rows.append({'key': key, 'disposition': disposition, 'proof_or_witnesses': [proof_ref],
                'reason': {'state': 'known', 'value': 'checked_exact_mathematical_evidence', 'basis': [proof_ref]}})
        value = {'id': identity(), 'contract': records.selected('Warrant'), 'source': self.x.source,
            'question_scope': self.captured.anchor, 'model_class': class_ref, 'basis': basis,
            'reference_policy': control.POLICY, 'checker': checker_pin.reference,
            'rows': rows, 'coverage': 'complete_for_scope', 'checks': [self.x.handoff]}
        if warrant_edit: warrant_edit(value)
        warrant = self.typed('Warrant', value)
        registry = base.assessment.ReferenceRegistry(); registry.register(control.POLICY, checker_pin, control.ControlledFiniteChecker(class_ref))
        return SimpleNamespace(truth=truth, warrant=warrant, basis=basis, policy=control.POLICY, registry=registry,
            source=source_ref, witness=witness_ref, model_class=class_ref, warrant_value=value)

    def assess_controlled(self, refs):
        interpreted = self.record_interpretation(self.interpret())
        context = self.context(references=refs.registry, reference_policy=refs.policy)
        return base.assessment.Adjudicator().assess(interpreted, refs.truth, refs.warrant, refs.basis,
            base.assessment.RULE, context)
