"""Actual controlled absence receipts at one selected real-profile cutoff."""
from types import SimpleNamespace
import declared_stage_case as old
from continuous_stage_case import build
from continuous_scope_case import capture
from continuous_reference_case import references
from declared_absence_case import AbsenceFixture
from declared_assessment_case import Fixture
from crucis_causal.execution.model import Builder,contract,index,unknown,qualified
from crucis_causal.measurement import declared_assessment as a


def assess_absence(record_codec,family):
    x=build('B1',record_codec=record_codec,family=family)
    b=Builder('R04 independent premeasurement absence audience')
    audience=b.add('audience',{'purpose':contract('s3.private_fixture'),'recipients':index([x.bridge]),
        'disclosure_policy':x.policy,'authority':unknown()})
    root=b.add('projection_view',{'view_role':'audience_projection','audience':audience,
        'projection_contract':contract('crucis.fixture.premeasurement_audience'),
        'members':index([audience]),'claims':index(),'limits':index()})
    view=old.frame3(b,root,(x.initial,));x.all_views[view.package_id]=view
    x.scope_audience=qualified(audience,view.package_id)
    absence=AbsenceFixture(case_value=x)
    native=Fixture(case_value=absence.x,initial_ingress=False,scope_capture=capture,matrix=[[0]*5 for _ in range(5)])
    basis,body,basis_context=absence.qualified_basis()
    native.frontier=basis_context.frontier
    native.qualifications=native.qualify(('direct_positive','closed_negative'))
    native.meanings=a.MeaningRegistry()
    native.meanings.register(a.MeaningProfile(native.profile,native.decoder,native.pin,native.qualifier,tuple(native.qualifications)))
    refs=references(native,'B0',basis=basis)
    supplied=dict(source=basis_context.source,implementations=(native.pin.reference,basis_context.source['implementation']),
        frontier=basis_context.frontier,checks=(*native.context().checks,*basis_context.checks))
    interpreted=native.interpret(**supplied)
    if interpreted.holds:raise AssertionError(interpreted.holds)
    interpretation=native.record_interpretation(interpreted,edit=lambda value:value.update(
        source=basis_context.source,implementations=list(supplied['implementations'])))
    context=native.context(references=refs.registry,reference_policy=refs.context.reference_policy,**supplied)
    result=a.Adjudicator().assess(interpretation,refs.truth,refs.warrant,basis,a.RULE,context)
    return SimpleNamespace(result=result,basis=body,received=a._basis(basis,context).received)
