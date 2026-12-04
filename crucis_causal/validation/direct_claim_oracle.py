"""Independent literal oracle for the bounded three-source direct-claim slice.

This oracle deliberately imports no candidate reader, SCM evaluator, score or
decision function. It establishes neither a new K key nor general S7 coverage.
Construction and audience qualifications remain separate admission premises.
"""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from crucis_causal.execution.model import canonical

FAMILIES=frozenset(('uniform_chain_5.source','uniform_branch_5.source','uniform_collider_5.source'))


@dataclass(frozen=True)
class Expected:
    state:str
    truth:str
    warrant:str
    resolution:tuple
    unsupported_positive:tuple
    unsupported_negative:tuple
    reason:str


@dataclass(frozen=True)
class InputQualification:
    truth_profile:str
    premise:str
    source_pin:str
    reason:str


def qualify_inputs(*,family,condition,model,model_ref,causal_class,premise):
    """Independent closed metadata/literal checks for these fixed controls.

    Parsing a tagged rational is shared notation; the candidate's SCM or
    reference evaluator is never used. General continuous laws remain outside
    this oracle's supported slice.
    """
    source_pin=sha256(canonical((model_ref,model,causal_class,premise))).hexdigest()
    expected_roles=[{'role':r,'variable':v} for r,v in zip(('X','M','Y','Z','W'),('V1','V2','V3','V4','V5'))]
    truth=(family in FAMILIES and model.get('family')==family and model.get('family_version')=='1'
        and model.get('roles')==expected_roles and causal_class.get('source_model')==model_ref
        and causal_class.get('domain')==model.get('domain'))
    if not truth:return InputQualification('unresolved','unresolved',source_pin,'truth_profile_binding_unqualified')
    if condition=='B0':return InputQualification('qualified','not_applicable',source_pin,'absence_requires_separate_ingress_qualification')
    def number(v):
        if v.get('number_kind')=='int':return Fraction(int(v['text']))
        if v.get('number_kind')=='rational':return Fraction(int(v['numerator']),int(v['denominator']))
        raise ValueError('oracle_number')
    try:
        direct=condition=='B1';outcome='V2' if direct else 'V3'
        probabilities=(Fraction(3,4),Fraction(1,4)) if direct else (Fraction(131,192),Fraction(61,192)) if family=='uniform_collider_5.source' else (Fraction(23,32),Fraction(9,32))
        values=(premise['domain']==model['domain'] and premise['case_scope']==causal_class['case_scope']
            and premise['causal_class']==causal_class['class_requirement'] and premise['coordinate_basis']==causal_class['coordinates']
            and premise['cause']=='V1' and premise['outcome']==outcome
            and tuple(number(v) for v in premise['cause_values'])==(Fraction(1,2),Fraction(-1,2))
            and tuple(number(v) for v in premise['event_probabilities'])==probabilities
            and number(premise['contrast'])==probabilities[0]-probabilities[1]
            and premise['outcome_event']['operator']=='gt' and premise['outcome_event']['variable']==outcome
            and number(premise['outcome_event']['threshold'])==0)
        intervention=premise['intervention']
        values=values and (intervention['kind']=='all_other_endogenous_clamped' and
            [(r['variable'],number(r['value'])) for r in intervention['clamps']]==[('V3',0),('V4',0),('V5',0)]
            if direct else intervention=={'kind':'remaining_mechanisms_natural'})
    except (ValueError,TypeError,KeyError,ZeroDivisionError):values=False
    return InputQualification('qualified','qualified' if values else 'failed',source_pin,
        'literal_control_premise' if values else 'premise_binding_or_probability_mismatch')


def expect(*,family,condition,native,construction='unresolved',evidence='complete',
           strength='direct_candidate',conflict=False):
    if family not in FAMILIES or construction!='qualified' or strength!='direct_candidate':
        return Expected('unresolved','unresolved','unresolved',(0,1),(0,1),(0,1),'construction_or_strength_unqualified')
    if condition not in ('B0','B1','H0','H1') or native not in ('yes','no','abstain','unreported','unresolved'):
        raise ValueError('direct_oracle_scope')
    truth='yes' if condition in ('B0','B1') else 'no'
    warrant='conflicting' if conflict else 'unresolved' if evidence!='complete' else 'yes' if condition=='B1' else 'indeterminate'
    # Independently tabulated forward-row expectations. These are not obtained
    # by calling signed_outcomes or reading a candidate's assessment.
    if native in ('abstain','unreported'):return Expected('qualified',truth,warrant,(0,0),(0,0),(0,0),'noncommitment')
    if warrant in ('unresolved','conflicting'):
        return Expected('unresolved',truth,warrant,(0,0),(0,1) if native in ('yes','unresolved') else (0,0),
            (0,1) if native in ('no','unresolved') else (0,0),'warrant_unestablished')
    table={
        ('yes','yes'):((1,1),(0,0),(0,0)),('no','yes'):((0,0),(0,0),(1,1)),
        ('unresolved','yes'):((0,1),(0,0),(0,1)),
        ('yes','indeterminate'):((0,0),(1,1),(0,0)),
        ('no','indeterminate'):((0,0),(0,0),(1,1)),
        ('unresolved','indeterminate'):((0,0),(0,1),(0,1))}
    resolution,positive,negative=table[native,warrant]
    return Expected('qualified',truth,warrant,resolution,positive,negative,'bounded_literal_oracle')


def expectation_pin(expected,*,source_pins,cutoff):
    from dataclasses import asdict
    if not source_pins or not cutoff:raise ValueError('direct_oracle_basis_required')
    return sha256(canonical({'expectation':asdict(expected),'sources':source_pins,'cutoff':cutoff})).hexdigest()
