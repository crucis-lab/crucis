"""ST04 exact witnesses and query/class boundaries."""
from fractions import Fraction as F
import unittest
from crucis_causal.execution.model import ExecutionError
from crucis_causal.q1_study import references as r,oracles as o


class ReferenceTests(unittest.TestCase):
    def test_functional_relevance_detects_cancellation_and_ignored_parent(self):
        graph=[[0,1],[0,0]]
        root={'n_rff':1,'omega':[],'b':[0.],'w':[1.],'c':1.}
        node={'n_rff':2,'omega':[[1.,-1.]],'b':[.5,-.5],'w':[1.,-1.],'c':1.}
        self.assertEqual(o.functional_parent_support(graph,[root,node],'rff')['inactive_declared_edges'],((0,1),))
        node['b'][1]=-.25
        self.assertEqual(o.functional_parent_support(graph,[root,node],'rff')['active_edges'],((0,1),))
        self.assertEqual(o.functional_parent_support(graph,[{'theta':[0.,0.]},{'theta':[0.,0.]}],'linear')['inactive_declared_edges'],((0,1),))

    def test_latent_countermodels_not_generating_mag_as_pag(self):
        w=o.latent_witnesses();self.assertEqual(w['cancellation_A_B_effects'],(0,F(1,2)))
        self.assertEqual(w['faithful_W_A_effects'],(1,0))
        self.assertEqual(w['conditional_WZ_given_AB'],F(1,8))
        c=r.latent_class();self.assertEqual(len(c['endpoints'][('W','A')]),2)
        self.assertEqual(c['model_class'],'markov_faithful_latent_no_selection')
        with self.assertRaises(ExecutionError):r.GraphReference(('W','A'),frozenset(),'observed_ancestral','class',True,()).direct('W','A')

    def test_proxy_countermodel_and_covariance_rescue(self):
        w=o.measurement_witnesses();self.assertEqual(w['original_conditional'],0)
        self.assertEqual(w['proxy_conditional'],F(1,2))
        self.assertEqual(w['proxy_direct_effects'],(0,F(1,2)))
        self.assertEqual(w['known_error_covariance_rescue'],w['chain'])
        self.assertEqual(r.knowledge_scope(law_known=True)['missingness_recovery'],'conditional_known_positive_law')
        self.assertEqual(r.knowledge_scope(law_known=False)['missingness_recovery'],'query_and_class_required')

    def test_unknown_completion_and_known_law_are_separate(self):
        a,pa=o.completion([F(1,4),F(1,4)],F(1,2),[1,0])
        b,pb=o.completion([F(1,4),F(1,4)],F(1,2),[0,1])
        self.assertNotEqual(a,b)
        self.assertEqual(tuple(x*y for x,y in zip(a,pa)),tuple(x*y for x,y in zip(b,pb)))
        self.assertEqual(o.known_law_recovery(a,pa,[0,1]),(F(1,4),F(1,4)))
        with self.assertRaises(ExecutionError):o.covariance([[1,2]],[1])
        with self.assertRaises(ExecutionError):o.conditional(((1,0),(0,1)),0,3)
        with self.assertRaises(ExecutionError):r.source_reference('latent','dense')
        self.assertEqual(r.source_reference('feedback','cyclic').direct('B','A'),'yes')
        self.assertEqual(r.selection_scope()['gaussian_confidence'],'withheld; selected law is not Gaussian')
        self.assertFalse(r.time_scope('dynamic')['iid_rows'])
