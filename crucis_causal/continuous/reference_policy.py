"""RC3 actual S2/S4 reference registry adapter for the fixed real family."""
from dataclasses import replace
from crucis_causal.execution import stage_records as base
from crucis_causal.execution.model import ExecutionError,canonical,digest,qualified
from crucis_causal.measurement.declared_assessment import ReferenceMatch
from . import records,coordinates,reference

def truth_source(record_codec=records):
    return {**TRUTH_SOURCE,'version':getattr(record_codec,'profile',records.LEGACY)}


TRUTH_SOURCE={'name':'crucis.controlled_real_truth','version':'0.1.0-proposal.2'}


def _record(ref,context):
    resolver=base.resolver_for(context)
    record,pid=resolver.record(ref,ref['package_id']);resolver.closure(pid)
    return record,pid


class ControlledRealChecker:
    def __init__(self,class_definition,*,record_codec=records):
        self.class_definition=class_definition;self.records=record_codec

    def check(self,truth,warrant,basis,scope,context):
        records=self.records
        c=records.artifact(self.class_definition,'RealClass',context.read)
        if c['domain']!=scope.domain:raise ExecutionError('crucis.real_class_scope')
        truth_record,tpid=_record(truth,context.read);t=truth_record['payload']
        if (truth_record['record_type']!='s2.reference_definition' or t['reference_kind']!=truth_source(records)
                or t['assertions']['state']!='known' or qualified(t['assertions']['value'],tpid)!=c['source_model']
                or t['domain']['state']!='known' or qualified(t['domain']['value'],tpid)!=scope.domain):
            raise ExecutionError('crucis.real_truth_binding')
        coverage,cpid=_record(qualified(t['coverage'],tpid),context.read);p=coverage['payload']
        if (coverage['record_type']!='s2.coverage_spec' or p['extent']!='complete_for_scope'
                or p['domain']['state']!='known' or qualified(p['domain']['value'],cpid)!=scope.domain):
            raise ExecutionError('crucis.real_truth_coverage')
        for ref in (c['case_scope'],c['class_requirement']):
            if _record(ref,context.read)[0]['record_type']!='s2.requirement':raise ExecutionError('crucis.real_class_requirement')
        co=records.artifact(c['coordinates'],'CoordinateBasis',context.read)
        coordinates.qualify({'variables':c['domain'],'variable_map':co['variable_map'],'coordinates':c['coordinates']},
            c['source_model'],c['case_scope'],context.read,record_codec=records)
        source=records.artifact(c['source_model'],'RealModel',context.read)
        from .records import coherent
        coherent(c,co,source,record_codec=records)
        evidence=base.typed(basis,'EvidenceBasis',context.read);premises=[]
        for ref in evidence['admitted_premises']:
            r=records.artifact(ref,'AnalyticRecord',context.read)
            if (r['case_scope']!=c['case_scope'] or r['causal_class']!=c['class_requirement']
                    or r['domain']!=scope.domain or r['coordinate_basis']!=c['coordinates']):
                raise ExecutionError('crucis.real_reference_premise_binding')
            for q in r['qualification']:
                check,_=_record(q,context.read)
                if check['record_type']!='s2.assessment' or check['payload']['result']!='pass':
                    raise ExecutionError('crucis.real_premise_qualification')
            premises.append(r)
        w=base.typed(warrant,'Warrant',context.read) if warrant is not None else None
        if w is not None and w['model_class']!=self.class_definition:raise ExecutionError('crucis.real_warrant_class')
        rows={} if w is None else {r['key']:r for r in w['rows']}
        keys={q.key for q in scope.questions}
        if not set(rows)<=keys or w is not None and w['coverage']=='complete_for_scope' and set(rows)!=keys:
            raise ExecutionError('crucis.real_warrant_coverage')
        deciding=[self.class_definition,c['source_model'],c['coordinates'],c['observation_policy'],*evidence['admitted_premises']]
        truth_rows=[];warrants=[];operations=0
        for q in scope.questions:
            row=rows.get(q.key);witnesses=[];proof_kinds=[]
            for ref in (() if row is None else row['proof_or_witnesses']):
                proof=records.artifact(ref,'RealProof',context.read)
                if (proof['class_definition']!=self.class_definition or proof['question_key']!=q.key
                        or proof['premises']!=evidence['admitted_premises']):raise ExecutionError('crucis.real_proof_binding')
                proof_kinds.append(proof['proof']['kind']);deciding.append(ref)
                if 'premise' in proof['proof']:
                    pref=proof['proof']['premise']
                    if pref not in evidence['admitted_premises']:raise ExecutionError('crucis.real_proof_premise_not_admitted')
                    chosen=premises[evidence['admitted_premises'].index(pref)]
                    kind=proof['proof']['kind']
                    if (kind=='nonzero_full_clamp' and (chosen['cause']!=q.cause or chosen['outcome']!=q.outcome
                            or reference.premise_kind(source,chosen,record_codec=records)!='R_B')
                            or kind=='acyclic_reverse_response' and (chosen['cause']!=q.outcome or chosen['outcome']!=q.cause)):
                        raise ExecutionError('crucis.real_proof_question_mismatch')
                for mref in proof['proof'].get('models',[]):
                    witnesses.append(records.artifact(mref,'RealModel',context.read));deciding.append(mref)
            remaining=context.scopes.limits.rational_operations-operations
            if remaining<=0:raise ExecutionError('crucis.real_reference_arithmetic_limit')
            result=reference.evaluate_models(source,witnesses,premises,[(q.key,q.cause,q.outcome)],
                limits=replace(context.scopes.limits,rational_operations=remaining),record_codec=records)
            operations+=result.operations
            if operations>context.scopes.limits.rational_operations:raise ExecutionError('crucis.real_reference_arithmetic_limit')
            selected='unresolved' if row is None else row['disposition']
            expected_kind={'yes':'nonzero_full_clamp','no':'acyclic_reverse_response',
                'indeterminate':'compatible_models_disagree'}.get(selected)
            if selected!='unresolved' and (result.warrant!=((q.key,selected),) or expected_kind not in proof_kinds):
                raise ExecutionError('crucis.real_warrant_claim_not_verified')
            truth_rows.extend(result.truth);warrants.append((q.key,selected))
        return ReferenceMatch((truth,warrant,basis,digest(canonical(scope.anchor))),tuple(truth_rows),tuple(warrants),True,
            tuple(dict((canonical(r),r) for r in deciding).values()))
