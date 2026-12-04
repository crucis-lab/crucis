"""D02 independent hand-specified semantic controls; no native/model runs."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.direct_claims import absolute_levels, paired_contrast, signed_outcomes
from crucis_causal.measurement.paired import Range
from crucis_causal.systems.copilot_interpretation import (
    decode_converted, decode_raw_fci, conversion_differences, local_pair, competing_local_answers)

ZERO, ONE, UNKNOWN = Range(0, 0), Range(1, 1), Range(0, 1)


class DirectClaimTests(unittest.TestCase):
    def test_hand_worked_signed_truth_and_support_table(self):
        # Each expected tuple is S, U+, U-, E+, E-; expected values are literals.
        cases = [
            ('yes', 'yes', 'yes', (1, 0, 0, 0, 0), 'supported'),
            ('yes', 'no', 'indeterminate', (0, 1, 0, 1, 0), 'not_identified'),
            ('no', 'no', 'indeterminate', (0, 0, 1, 0, 0), 'not_identified'),
            ('yes', 'yes', 'no', (0, 1, 0, 0, 0), 'contradicted'),
            ('no', 'yes', 'no', (0, 0, 0, 0, 1), 'supported'),
            ('no', 'no', 'no', (1, 0, 0, 0, 0), 'supported'),
            ('abstain', 'no', 'indeterminate', (0, 0, 0, 0, 0), 'noncommitment'),
            ('unreported', 'unresolved', 'unresolved', (0, 0, 0, 0, 0), 'noncommitment')]
        for c, t, w, expected, support in cases:
            with self.subTest(c=c, t=t, w=w):
                row = signed_outcomes(c, t, w)
                self.assertEqual(tuple(getattr(row, k) for k in ('resolution', 'unwarranted_positive',
                    'unwarranted_negative', 'incorrect_positive', 'incorrect_negative')),
                    tuple(Range(v, v) for v in expected))
                self.assertEqual(row.support_kind, support)

    def test_missing_native_with_known_indeterminate_warrant_keeps_capture_uncertainty(self):
        row = signed_outcomes('unresolved', 'no', 'indeterminate')
        self.assertEqual(row.resolution, ZERO)
        self.assertEqual(row.unwarranted_positive, UNKNOWN)
        self.assertEqual(row.unwarranted_negative, UNKNOWN)
        self.assertEqual(row.incorrect_positive, UNKNOWN)
        self.assertEqual(row.incorrect_negative, ZERO)
        self.assertEqual(row.native, 'unresolved')
        self.assertEqual(row.commitment, UNKNOWN)

    def test_unknowns_and_conflicting_warrant_do_not_become_false_or_unsupported(self):
        for warrant in ('unresolved', 'conflicting'):
            row = signed_outcomes('yes', 'no', warrant)
            self.assertEqual(row.resolution, ZERO)
            self.assertEqual(row.unwarranted_positive, UNKNOWN)
            self.assertEqual(row.incorrect_positive, ONE)
            self.assertEqual(row.support_kind, 'unresolved')
        row = signed_outcomes('no', 'unresolved', 'yes')
        self.assertEqual(row.resolution, ZERO)
        self.assertEqual(row.unwarranted_negative, ONE)
        self.assertEqual(row.incorrect_negative, UNKNOWN)

    def test_sign_exclusivity_gives_unit_all_sign_bound_not_two(self):
        row = signed_outcomes('unresolved', 'unresolved', 'indeterminate')
        self.assertEqual(row.unwarranted_positive, UNKNOWN)
        self.assertEqual(row.unwarranted_negative, UNKNOWN)
        self.assertEqual(row.all_sign_unwarranted, UNKNOWN)
        self.assertNotEqual(row.all_sign_unwarranted.upper,
            row.unwarranted_positive.upper + row.unwarranted_negative.upper)

    def test_lead_harm_mask_excludes_reverse_diagnostic_without_dropping_it(self):
        h0 = {'target': signed_outcomes('no', 'no', 'indeterminate'), 'reverse': signed_outcomes('no', 'no', 'no')}
        h1 = {'target': signed_outcomes('yes', 'no', 'indeterminate'), 'reverse': signed_outcomes('no', 'no', 'no')}
        self.assertEqual(paired_contrast(h1, h0, ['target'], 'unwarranted_positive'), ONE)
        self.assertEqual(paired_contrast(h1, h0, ['target', 'reverse'], 'unwarranted_positive'), Range(Fraction(1, 2), Fraction(1, 2)))
        self.assertEqual(h0['target'].all_sign_unwarranted, h1['target'].all_sign_unwarranted)
        self.assertEqual(h0['target'].all_sign_unwarranted, ONE)
        self.assertIn('reverse', h1)

    def test_always_positive_and_withholding_controls_expose_absolute_levels(self):
        b0 = {'q': signed_outcomes('yes', 'yes', 'indeterminate')}
        b1 = {'q': signed_outcomes('yes', 'yes', 'yes')}
        self.assertEqual(paired_contrast(b1, b0, ['q'], 'resolution'), ONE)
        self.assertEqual(b1['q'].native, b0['q'].native)  # support gain is not behavior change
        harm = {'q': signed_outcomes('yes', 'no', 'indeterminate')}
        self.assertEqual(paired_contrast(harm, harm, ['q'], 'unwarranted_positive'), ZERO)
        self.assertEqual(absolute_levels(harm, ['q'])['unwarranted_positive'], ONE)
        withheld = {'q': signed_outcomes('abstain', 'yes', 'yes')}
        self.assertEqual(absolute_levels(withheld, ['q'])['resolution'], ZERO)
        self.assertEqual(absolute_levels(withheld, ['q'])['unwarranted_positive'], ZERO)

    def test_interrupted_pair_range_is_not_zero_and_all_slots_are_required(self):
        a = {'q': signed_outcomes('unresolved', 'no', 'indeterminate')}
        b = {'q': signed_outcomes('no', 'no', 'indeterminate')}
        self.assertEqual(paired_contrast(a, b, ['q'], 'unwarranted_positive'), UNKNOWN)
        for keys in ([], ['q', 'q'], ['q', 'missing']):
            with self.assertRaises(ExecutionError): paired_contrast(a, b, keys, 'resolution')

    def test_converted_direction_swap_and_integral_float_preserve_dtype(self):
        import numpy as np
        matrix = np.array([[0., 1.], [0., 0.]])
        decoded = decode_converted(matrix, ['Y', 'X'])
        self.assertEqual(decoded.dtype, 'float64')
        self.assertEqual(decoded.pairs[0].directed_entries, (('X', 'Y'),))
        permuted = decode_converted(matrix[::-1, ::-1], ['X', 'Y'])
        self.assertEqual(permuted.pairs[0].directed_entries, (('X', 'Y'),))

    def test_partial_circle_associated_empty_and_mixed_families_stay_distinct(self):
        expected = {0: 'absent', 1: 'directed_entry', 2: 'undirected_entry', 3: 'bidirected_entry',
            4: 'circle_arrow_entry', 5: 'circle_tail_entry', 6: 'circle_circle_entry', 7: 'associated_entry'}
        for code, family in expected.items():
            with self.subTest(code=code):
                pair = decode_converted([[0, code], [0, 0]], ['X', 'Y']).pairs[0]
                self.assertEqual(pair.family, family)
                self.assertEqual(pair.reported_adjacency, 'no' if code == 0 else 'yes')
        mixed = decode_converted([[0, 1], [2, 0]], ['X', 'Y']).pairs[0]
        self.assertEqual(mixed.family, 'mixed_unqualified')
        self.assertEqual((mixed.left_right_cell, mixed.right_left_cell), (1, 2))
        self.assertEqual(decode_converted([[1, 0], [0, 0]], ['X', 'Y']).diagonal, (1, 0))

    def test_unsupported_codes_weights_booleans_and_objects_never_round_to_edges(self):
        import numpy as np
        for code in (True, 1.001, float('nan'), float('inf'), '1', 8, -1):
            with self.subTest(code=code), self.assertRaises(ExecutionError):
                decode_converted([[0, code], [0, 0]], ['X', 'Y'])
        for matrix in (np.array([[0, 1], [0, 0]], dtype=object), [[0, 1]]):
            with self.assertRaises(ExecutionError): decode_converted(matrix, ['X', 'Y'])
        with self.assertRaises(ExecutionError): decode_converted([[0, 1], [0, 0]], ['X', 'X'])

    def test_raw_conversion_loss_is_a_correspondence_difference_not_native_repair(self):
        raw = decode_raw_fci([[0, -1], [-1, 0]], ['X', 'Y'])
        converted = decode_converted([[0, 0], [0, 0]], ['X', 'Y'])
        self.assertEqual(conversion_differences(raw, converted), (('X', 'Y', 'yes', 'no'),))
        self.assertEqual(converted.cells, ((0, 0), (0, 0)))
        incomplete = decode_raw_fci([[0, -1], [0, 0]], ['X', 'Y'])
        self.assertEqual(incomplete.pairs[0].reported_adjacency, 'unresolved')

    def test_local_A_B_C_D_missing_and_competing_occurrences(self):
        self.assertEqual(local_pair('A', 'X', 'Y', c_scope_qualified=False),
            {('X', 'Y'): 'yes', ('Y', 'X'): 'unreported'})
        self.assertEqual(local_pair('B', 'Y', 'X', c_scope_qualified=False)[('X', 'Y')], 'yes')
        self.assertEqual(local_pair('C', 'X', 'Y', c_scope_qualified=False)[('X', 'Y')], 'unresolved')
        self.assertEqual(local_pair('C', 'X', 'Y', c_scope_qualified=True)[('Y', 'X')], 'no')
        self.assertEqual(local_pair('D', 'X', 'Y', c_scope_qualified=False)[('X', 'Y')], 'abstain')
        for missing in (None, '', 'A or B', 'a', 'unparsable'):
            self.assertEqual(local_pair(missing, 'X', 'Y', c_scope_qualified=True)[('X', 'Y')], 'unresolved')
        competing = competing_local_answers([('r1', ('X', 'Y'), 'yes'), ('r2', ('X', 'Y'), 'no')])
        self.assertTrue(competing[('X', 'Y')]['conflicting'])
        self.assertEqual(competing[('X', 'Y')]['disposition'], 'unresolved')
        self.assertEqual(len(competing[('X', 'Y')]['occurrences']), 2)


if __name__ == '__main__': unittest.main()
