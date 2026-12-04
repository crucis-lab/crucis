"""Public controlled metadata fixture, not a scientific case or sampled input."""
import copy
from fractions import Fraction as F
from hashlib import sha256
from uuid import UUID

from crucis_causal.continuous import records
from crucis_causal.measurement.calculation import exact_number


def uid(label):return str(UUID(hex=sha256(('crucis-controlled-continuous-fixture/'+label).encode()).hexdigest()[:32],version=4))
def ref(kind,label=None):return {'binding':'external','package_id':uid('package-'+(label or kind)),
    'target':uid(label or kind),'target_type':kind}
def art(label):return ref('s1.artifact_snapshot',label)
def number(value):return exact_number(F(value))
def known(value):return {'state':'known','value':value,'basis':[ref('s2.assessment')]}
def unknown():return {'state':'unknown','reason':'fixture_unknown','basis':[]}
def source():return {'producer':ref('s1.component'),'implementation':art('implementation'),
    'basis':[ref('s2.assessment')],'basis_kind':'derived'}
def head(shape):return {'id':uid(shape),'contract':records.selected(shape),'source':source()}


def model(family='source'):
    return {**head('RealModel'),'id':uid('RealModel-'+family),'domain':ref('s1.domain'),'observation_policy':art('observation'),
        'family':'uniform_chain_5.'+family,'family_version':'1',
        'roles':[{'role':r,'variable':v} for r,v in zip(records.ROLES,records.COLUMNS)]}


def premise(direct=False):
    return {**head('AnalyticRecord'),'case_scope':ref('s2.requirement','case'),
        'causal_class':ref('s2.requirement','class'),'domain':ref('s1.domain'),
        'coordinate_basis':art('coordinates'),'cause':'V1','outcome':'V2' if direct else 'V3',
        'cause_values':[number('1/2'),number('-1/2')],
        'outcome_event':{'operator':'gt','variable':'V2' if direct else 'V3','threshold':number(0)},
        'intervention':{'kind':'all_other_endogenous_clamped','clamps':[
            {'variable':v,'value':number(0)} for v in ('V3','V4','V5')]} if direct else {'kind':'remaining_mechanisms_natural'},
        'event_probabilities':[number('3/4'),number('1/4')] if direct else [number('23/32'),number('9/32')],
        'contrast':number('1/2' if direct else '7/16'),
        'qualification':[ref('s2.assessment')],'truth_role':'admitted_analytic_premise'}


def documents():
    def pin(label,size):return {'artifact':art(label),'sha256':'a'*64,'bytes':str(size)}
    values={
      'ObservationPolicy':{**head('ObservationPolicy'),'domain':ref('s1.domain'),'case_scope':ref('s2.requirement','case'),
        'scientific_target':'underlying_continuous_variables','observation_stage':'final_endogenous_values',
        'quantizer':{'kind':'midpoint_floor','quantum':number(records.QUANTUM)},
        'native_parser_check':{'kind':'captured_binary64_cell_bound','max_abs_error':number(records.PARSE_BOUND)}},
      'CoordinateBasis':{**head('CoordinateBasis'),'variables':ref('s1.domain'),'variable_map':ref('s1.mapping'),
        'case_scope':ref('s2.requirement','case'),'observation_policy':art('observation'),
        'rows':[{'variable':v,'units':'dimensionless','convention':'identity_raw_units'} for v in records.COLUMNS],
        'qualification':[ref('s2.assessment')]},
      'RealModel':model(),
      'RealClass':{**head('RealClass'),'domain':ref('s1.domain'),'case_scope':ref('s2.requirement','case'),
        'class_requirement':ref('s2.requirement','class'),'coordinates':art('coordinates'),
        'observation_policy':art('observation'),'source_model':art('model'),
        'assumptions':list(records.catalog()['aliases']['FixedAssumptions']),
        'truth_semantics':'ideal_active_parents','warrant_semantics':'all_compatible_acyclic_modular_real_models'},
      'RealProof':{**head('RealProof'),'class_definition':art('class'),'question_key':'forward','premises':[],
        'proof':{'kind':'compatible_models_disagree','models':[art('source'),art('witness')]}},
      'GenerationSpec':{**head('GenerationSpec'),'case_scope':ref('s2.requirement','case'),'source_model':art('model'),
        'reference_class':art('class'),'coordinates':art('coordinates'),'observation_policy':art('observation'),
        'bit_source':{'algorithm':'numpy.random.PCG64','implementation':art('PCG64'),
          'environment':art('environment'),'initialization':'PCG64_uint256_seed','raw_call':'random_raw_20000_output_true',
          'word_bits':'64','word_encoding':'uint64_big_endian','raw_word_count':'20000','tape_bytes':'160000',
          'allocation':{'name':'crucis.continuous.fixed_word_allocation','version':'1.0.0'},
          'stages':['64','128','256'],'randomness_claim':'pseudorandom_prefixes_ideal_independence_assumed'},
        'input_shape':{'rows':'1000','columns':list(records.COLUMNS),'role_order':list(records.ROLES),
          'serialization':'ascii_fixed41_decimal_csv_lf','max_bytes':'262144'},
        'arithmetic_limits':{'rational_operations':'250000','intermediate_decimal_digits':'4096'},
        'evaluation_rule':'serial_rows_first_certifying_stage','release_rule':'all_required_cells_or_hold'},
      'SeedBinding':{**head('SeedBinding'),'assignment_rule':ref('s2.randomization_spec'),
        'material':pin('public-test-seed',32),'interpretation':'uint256_big_endian','audience':ref('s3.audience'),
        'assignment_basis':[ref('s2.assessment')]},
      'RealizationIntent':{**head('RealizationIntent'),'intended_frame':ref('s2.selection_rule'),
        'case_slot':ref('s2.case_slot'),'generation_spec':art('spec'),'seed_binding':art('seed'),
        'predecessors':[],'change_basis':[]},
      'CellTable':{**head('CellTable'),'intent':art('intent'),'producer_run':uid('producer'),
        'role_order':list(records.ROLES),'rows':[['64','0','0','0','0','0'] for _ in range(1000)]},
      'ProducerCertificate':{**head('ProducerCertificate'),'intent':art('intent'),'producer_run':uid('producer'),
        'generation_spec':art('spec'),'data':pin('data',225015),'tape':pin('tape',160000),
        'cell_table':pin('cells',100000),'claim':'joint_prefix_recording_agreement','evidence':[ref('s3.assessment')]},
      'ValidationReceipt':{**head('ValidationReceipt'),'certificate':art('certificate'),'checker':ref('s1.component'),
        'checker_implementation':art('checker'),'checker_qualification':[ref('s3.assessment')],
        'frontier':ref('s3.frontier'),'audience':ref('s3.audience'),
        **{name:{'verdict':'unresolved','reason':'fixture_not_checked','basis':[]} for name in
           ('binding','tape_derivation','cell_agreement','serialization','profile_conformance')},'predecessors':[]},
      'GenerationObservation':{**head('GenerationObservation'),'intent':art('intent'),'producer_run':uid('producer'),
        'predecessors':[],'frontier':ref('s3.frontier'),'partial_artifacts':[],
        'result':{'kind':'held','reason':'precision_cap','completed_rows':'417',
          'blocked_row':known('417'),'prefix_bits':known('256')},'basis':[ref('s3.assessment')]},
      'InputEmission':{**head('InputEmission'),'intent':art('intent'),'case_revision':ref('s2.case_revision'),
        'certificate':art('certificate'),'validation':art('validation'),'data':pin('data',225015),
        'material_package':{'package_id':uid('material'),'format':{'name':'s3.execution_package','version':'0.1.0-proposal.1'},
          'sha256':'a'*64,'bytes':'1234'},'publication_receipt':ref('s3.publication_receipt'),
        'publication_checks':[ref('s3.assessment')],'frontier':ref('s3.frontier'),'audience':ref('s3.audience')},
      'InputSupplyAccount':{**head('InputSupplyAccount'),'intended_frame':ref('s2.selection_rule'),
        'frontier':ref('s3.frontier'),'audience':ref('s3.audience'),'predecessors':[],
        'rows':[{'case_slot':ref('s2.case_slot'),'intent':known(art('intent')),
          'observation_heads':[art('observation-head')],'resolution':{'kind':'held','reason':'precision_cap','basis':[ref('s3.assessment')]}}],
        'ledger_closure':unknown(),'cohort_binding':unknown()},
      'CohortBinding':{**head('CohortBinding'),'intended_frame':ref('s2.selection_rule'),'selection_basis':art('account'),
        'collection':ref('s2.collection_release'),'release_selection':ref('s2.selection_rule','released'),
        'target_requirement':ref('s2.requirement'),'analysis_population':ref('s2.parameter_set'),
        'claim_scope':'development_input','frontier':ref('s3.frontier'),'freeze_checks':[ref('s3.assessment')]}}
    return copy.deepcopy(values)
