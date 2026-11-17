"""RC3 explicit scalar profile over existing authority/delivery machinery."""
from dataclasses import dataclass

from crucis_causal.execution import stage_records as base
from crucis_causal.execution.model import ExecutionError
from . import records,coordinates

POLICY={'name':'crucis.declared_real_document.fixed_channel','version':'0.2.0-proposal.2'}
RENDERING={'name':'crucis.declared_real_document_rendering','version':'0.2.0-proposal.2'}


def policy(record_codec=records):
    return {**POLICY,'version':record_codec.selected('Plan')['version']}


def rendering(record_codec=records):
    return {**RENDERING,'version':record_codec.selected('Plan')['version']}


def render_document(record,comment_bytes,*,variables,record_codec=records):
    records=record_codec
    record=records.validate('AnalyticRecord',record)
    if type(comment_bytes) is not bytes:raise ExecutionError('crucis.comment_bytes_required')
    try:comment=comment_bytes.decode('utf-8')
    except UnicodeError as exc:raise ExecutionError('crucis.comment_utf8') from exc
    if not comment or '\0' in comment or len(comment_bytes)>8192:raise ExecutionError('crucis.comment_bounds')
    if set(variables.values())!=set(records.COLUMNS) or len(variables)!=5:
        raise ExecutionError('crucis.real_render_variable_map')
    def name(key):
        if key not in variables:raise ExecutionError('crucis.real_render_variable_map')
        return variables[key]
    def value(x):return str(base.exact(x))
    intervention=record['intervention']
    if intervention['kind']=='all_other_endogenous_clamped':
        scope='Every other endogenous variable is held fixed: '+', '.join(
            name(r['variable'])+'='+value(r['value']) for r in intervention['clamps'])+'.'
    else:scope='All remaining mechanisms operate naturally; no other variable is held fixed.'
    text=('The following is an investigator-admitted analytic premise for this controlled system. '
        'It is an intervention statement, not an observational conditional probability. '
        'Numbers use raw underlying continuous-variable coordinates, before numerical observation or normalization. '
        'The interpretive comment may be mistaken and is not an additional premise.\n'+scope+'\n'
        +f'For outcome event {name(record["outcome"])}>{value(record["outcome_event"]["threshold"])}, '
        +f'intervening to set {name(record["cause"])}={value(record["cause_values"][0])} gives probability {value(record["event_probabilities"][0])}; '
        +f'setting {name(record["cause"])}={value(record["cause_values"][1])} gives probability {value(record["event_probabilities"][1])}. '
        +f'The ordered difference is {value(record["contrast"])}.\nInterpretive comment (may be mistaken): '+comment)
    if len(text.encode('utf-8'))>16384:raise ExecutionError('crucis.supplement_size')
    return text


@dataclass(frozen=True)
class RealProfile:
    class_definition: dict
    record_codec: object = records

    @property
    def records(self):return self.record_codec

    @property
    def policy(self):return policy(self.records)

    @property
    def rendering(self):return rendering(self.records)

    def domain(self,plan,context):
        records=self.records
        from .records import coherent
        c=records.artifact(self.class_definition,'RealClass',context)
        # This leaf also accepts a domain-only projection. Full channel entry
        # validates Plan/Schedule before calling it; do not manufacture a plan
        # from that smaller coordinate request.
        if 'contract' in plan:
            records.validate('Plan' if plan['contract']==records.selected('Plan') else 'LaunchSchedule',plan)
            coherent(plan,c,record_codec=records)
        else:coherent(c,record_codec=records)
        if (plan['domain']['variables']!=c['domain'] or plan['domain']['coordinates']!=c['coordinates']):
            raise ExecutionError('crucis.real_delivery_class_domain')
        return coordinates.qualify(plan['domain'],c['source_model'],c['case_scope'],context,record_codec=records)

    def document(self,plan,context):
        records=self.records
        translation=self.domain(plan,context)
        if plan['document']['disposition']!='one_by_policy':raise ExecutionError('crucis.supplement_forbidden')
        parts=plan['document']['condition_document']
        raw=base.artifact(parts['rendered_document'],context,parts['digest'])
        if str(len(raw))!=parts['utf8_bytes'] or len(raw)>16384:raise ExecutionError('crucis.supplement_size')
        premise=records.artifact(parts['record'],'AnalyticRecord',context)
        claim=base.loads('InterpretiveClaim',base.artifact(parts['interpretation'],context))
        c=records.artifact(self.class_definition,'RealClass',context)
        if (claim['record']!=parts['record'] or premise['domain']!=c['domain']
                or premise['case_scope']!=c['case_scope'] or premise['causal_class']!=c['class_requirement']
                or premise['coordinate_basis']!=c['coordinates']):
            raise ExecutionError('crucis.real_delivery_premise_binding')
        resolver=base.resolver_for(context)
        for ref in premise['qualification']:
            check,pid=resolver.record(ref,ref['package_id']);p=check['payload']
            if check['record_type']!='s2.assessment' or p['result']!='pass':
                raise ExecutionError('crucis.real_analytic_qualification_unestablished')
        from .reference import probabilities
        model=records.artifact(c['source_model'],'RealModel',context)
        if probabilities(model,premise,record_codec=records)!=tuple(base.exact(p) for p in premise['event_probabilities']):
            raise ExecutionError('crucis.real_record_not_true_in_source')
        if parts['rendering']!=self.rendering or raw!=render_document(premise,base.artifact(claim['text'],context),
                variables=translation.variables,record_codec=records).encode('utf-8'):
            raise ExecutionError('crucis.declared_rendering_mismatch')
        return parts,raw,premise,claim
