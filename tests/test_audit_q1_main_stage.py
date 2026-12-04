"""Main-stage syntax/namespace controls; no main realization or Native calls."""
from copy import deepcopy
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from jsonschema import Draft202012Validator
from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError,digest,identity,reference,canonical
from crucis_causal.execution.registry import PayloadRegistry
from crucis_causal.continuous import recipes,records as scalar
from crucis_causal.q1_study import stage,records as study


def pin(payload=False):
    value={'artifact':reference(identity(),'s1.artifact_snapshot',identity()),
           'package_digest':digest(b'synthetic metadata package, not a main input'),
           'content_digest':digest(b'synthetic unresolved case metadata')}
    if payload:value['payload_format']=study.selected('QualifiedCase')
    return value


class MainStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from continuous_stage_case import build
        cls.x=build('B1',record_codec=stage.SCALAR,family=recipes.CHAIN)
    def plan(self):
        value=deepcopy(self.x.plan)
        value.update(contract=stage.selected('Plan'),qualified_case=pin(True),freeze=pin())
        value['scientific']['phase']='main_study'
        return value
    def test_closed_additive_schemas_and_legacy_phase_preserved(self):
        for shape in stage.MAIN:Draft202012Validator.check_schema(stage.validator(shape).schema)
        value=self.plan();self.assertEqual(stage.validate('Plan',value),value)
        with self.assertRaises(ExecutionError):stage.SCALAR.validate('Plan',value)
        self.assertEqual(stage.SCALAR.validate('Plan',self.x.plan),self.x.plan)
        changed=deepcopy(self.x.plan);changed['scientific']['phase']='main_study'
        with self.assertRaisesRegex(ExecutionError,'scientific/phase'):stage.SCALAR.validate('Plan',changed)
    def test_required_exact_case_freeze_formats_and_versions(self):
        for key in ('qualified_case','freeze'):
            value=self.plan();del value[key]
            with self.assertRaises(ExecutionError):stage.validate('Plan',value)
        value=self.plan();value['qualified_case']['payload_format']['version']='2.0.0'
        with self.assertRaises(ExecutionError):stage.validate('Plan',value)
        value=self.plan();value['freeze']['content_digest']['scope']={'kind':'partial'}
        with self.assertRaises(ExecutionError):stage.validate('Plan',value)
        value=self.plan();value['qualified_case']['artifact']['target_type']='s1.output'
        with self.assertRaises(ExecutionError):stage.validate('Plan',value)
    def test_unknown_fields_and_wrong_phase_never_inherit(self):
        for change in ('extra','phase','version'):
            value=self.plan()
            if change=='extra':value['permission']=True
            if change=='phase':value['scientific']['phase']='unscored_development'
            if change=='version':value['contract']['version']='9.0.0'
            with self.assertRaises(ExecutionError):stage.validate('Plan',value)
    def test_four_companions_keep_separate_exact_namespaces(self):
        self.assertEqual(len({canonical(stage.selected(s)) for s in stage.MAIN}),4)
        for shape in stage.MAIN:self.assertNotEqual(stage.selected(shape),stage.SCALAR.selected(shape))
        for shape in ('RealClass','AnalyticRecord','LaunchSchedule','CoordinateBasis'):
            self.assertEqual(stage.selected(shape),stage.SCALAR.selected(shape))
        value=deepcopy(self.x.stage);value['contract']=stage.selected('StageBinding')
        stage.validate('StageBinding',value)
        value['contract']=stage.SCALAR.selected('StageBinding')
        with self.assertRaises(ExecutionError):stage.validate('StageBinding',value)
    def test_installation_is_opt_in_and_keeps_old_decoders(self):
        registry=PayloadRegistry();stage.RECORDS.install(registry)
        self.assertTrue(registry.supports(stage.selected('Plan')))
        self.assertTrue(registry.supports(stage.SCALAR.selected('Plan')))
        value=self.plan();self.assertEqual(registry.decode(stage.selected('Plan'),value),value)
        with self.assertRaises(ExecutionError):registry.decode(stage.SCALAR.selected('Plan'),value)
        with self.assertRaisesRegex(ExecutionError,'duplicate_install'):stage.RECORDS.install(registry)
    def test_syntax_does_not_mint_prepared_case_or_material(self):
        value=self.plan()
        with self.assertRaisesRegex(ExecutionError,'prepared_case_required'):
            stage.join(value,{'ready':True},self.x.read(),binding_checks=(),adopted_assessor={},material={'ready':True})
        # Honest controlled-stage metadata remains a different carrier/phase.
        with self.assertRaises(ExecutionError):stage.validate('Plan',self.x.plan)
    def test_declared_byte_and_read_boundaries_remain(self):
        value=self.plan();value['source']['basis_kind']='observed'
        stage.loads('Plan',canonical(value))
        value['source']['extra']='x'
        with self.assertRaises(ExecutionError):stage.loads('Plan',canonical(value))
        with self.assertRaises(ExecutionError):stage.loads('Plan',b'{"contract":null}')
    def test_equal_freeze_bytes_do_not_replace_the_original_artifact_identity(self):
        from crucis_causal.q1_study.coordinator import PreparedCase,_KEY
        value=self.plan();original=deepcopy(value['freeze'])
        prepared=PreparedCase(_KEY,b'{"purpose":"controlled_fixture"}',canonical(value['qualified_case']),b'same freeze bytes',None,freeze_pin_bytes=canonical(original))
        value['freeze']['artifact']=reference(identity(),'s1.artifact_snapshot',identity())
        with self.assertRaisesRegex(ExecutionError,'freeze_identity_mismatch'):
            stage.join(value,prepared,self.x.read(),binding_checks=(),adopted_assessor={},material=None)
    @staticmethod
    def mechanical_case():
        """Main-shaped wire under a separate fixture-only scientific policy.

        The fixture intentionally has no issued main case/material. It tests
        connected carrier/receiver mechanics, never main scientific admission.
        """
        import declared_stage_case as old
        from continuous_stage_case import Profile
        from crucis_causal.continuous import delivery
        fixture_policy={'name':'crucis.fixture.main_carrier_mechanics','version':'1.0.0'}
        class OnlyMechanics:
            records=stage.RECORDS
            policy=fixture_policy
            def __init__(self,definition):self.class_definition=definition
            @property
            def rendering(self):return delivery.rendering(stage.RECORDS)
            def domain(self,plan,context):
                return delivery.RealProfile(self.class_definition,stage.SCALAR).domain({'domain':plan['domain']},context)
            def document(self,plan,context):return delivery.RealProfile.document(self,plan,context)
        class Fixture(Profile):
            def __init__(self):
                super().__init__('B1',record_codec=stage.RECORDS)
                self.policy=fixture_policy
            def prepare(self,*args):
                value=super().prepare(*args);self.profile=OnlyMechanics(self.class_definition);return value
        x=old.build('B1',profile=Fixture())
        # Resolver closure needs actual artifacts, even for an explicitly
        # synthetic mechanics policy. These bytes are never a QualifiedCase
        # admission or a main freeze; the policy does not decode them as such.
        from crucis_causal.connections.model import Builder as B1,contract as c1
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.execution.model import qualified
        pins=B1('Synthetic main-carrier mechanics pins; no scientific admission')
        case_raw=b'Synthetic unresolved case; not a main-study case'
        freeze_raw=b'Synthetic unresolved freeze; not a main-study freeze'
        case_ref=capture_bytes(pins,case_raw,format_contract=study.selected('QualifiedCase'))
        freeze_ref=capture_bytes(pins,freeze_raw,format_contract=c1('text'))
        view=old.frame1(pins,[case_ref,freeze_ref]);x.all_views[view.package_id]=view
        def backed(ref,raw,payload=False):
            value={'artifact':qualified(ref,view.package_id),'package_digest':view.digest,'content_digest':digest(raw)}
            if payload:value['payload_format']=study.selected('QualifiedCase')
            return value
        def edit(value):
            value.update(qualified_case=backed(case_ref,case_raw,True),freeze=backed(freeze_ref,freeze_raw));value['scientific']['phase']='main_study'
        with patch.object(old,'records',stage.RECORDS):return old.bind_stage(x,edit_plan=edit,comparison_condition='B1')
    def test_new_carriers_reach_the_existing_scientific_registry_only_under_fixture_policy(self):
        from crucis_causal.execution.scientific_channels import ScientificChannelRegistry,DeclaredStageDocumentRule
        x=self.mechanical_case();reg=ScientificChannelRegistry(record_codecs=(stage.RECORDS,))
        reg.register(x.scalar_profile.policy,x.pin,DeclaredStageDocumentRule(x.pin,profile=x.scalar_profile.profile))
        outcome=reg.delivery(x.binding,x.view,x.read())
        self.assertEqual(outcome.policy,x.scalar_profile.policy)
        self.assertNotEqual(outcome.policy,stage.POLICY)
        real=stage.CoreProfile(x.scalar_profile.class_definition,prepared_case=None,material=None,binding_checks=(),adopted_assessor=None)
        with self.assertRaisesRegex(ExecutionError,'material_required'):real.domain(x.plan,x.read())
    def test_new_companions_reuse_owner_receiver_one_append_recovery(self):
        from declared_broker_case import Environment
        from test_audit_declared_stage_broker import LostReply
        with tempfile.TemporaryDirectory() as tmp:
            env=Environment(Path(tmp),case_value=self.mechanical_case(),transport_factory=LostReply)
            planned=env.plan();self.assertEqual(planned.state,'completed',planned.issues)
            admitted=env.admit(planned.value);self.assertEqual(admitted.state,'completed',admitted.issues)
            transmission=identity();first=env.issue(admitted.value,transmission)
            self.assertNotEqual(first.state,'completed');self.assertEqual((env.memory.appends,env.transport.sends),(1,1))
            replay=env.issue(admitted.value,transmission)
            self.assertNotEqual(replay.state,'completed');self.assertEqual((env.memory.appends,env.transport.sends),(1,1))


if __name__=='__main__':unittest.main()
