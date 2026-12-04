"""Exercise certified stops and compare both policies to an explicit oracle."""

from random import Random
from unittest import TestCase

from .solver import METHODS, solve, verify_checkpoint, verify_small


class AnytimeSolverTest(TestCase):
    def test_greedy_incumbent_can_be_improved(self):
        stages = ((1, 6), (6,))
        for method in METHODS:
            cut = solve(stages, method, 0, capture_proof=True)
            self.assertEqual((cut["lower"], cut["upper"], cut["stop_reason"]), (2, 3, "wall_budget"))
            self.assertEqual(verify_checkpoint(stages, cut), (2, 3))
            result = solve(stages, method, None, capture_proof=True)
            self.assertEqual(verify_small(stages, result), 2)
            self.assertEqual(verify_checkpoint(stages, result), (2, 2))

    def test_baseline_removed_from_every_candidate(self):
        stages = ((1, 6), (6,))
        for method in METHODS:
            result = solve(stages, method, None, baseline=2)
            self.assertEqual(verify_small(stages, result, baseline=2), 1)
            self.assertEqual(verify_checkpoint(stages, result, baseline=2), (1, 1))

    def test_unfinished_comparison_keeps_parent_subtree(self):
        stages = ((3, 6), (12, 48), (16, 32))
        for method in METHODS:
            result = solve(stages, method, None, max_comparisons=0, capture_proof=True)
            self.assertEqual(result["stop_reason"], "comparison_budget")
            self.assertEqual(result["prefixes"], result["processed_prefixes"] + 1)
            self.assertEqual(verify_small(stages, result), 4)
            self.assertEqual(verify_checkpoint(stages, result), (result["lower"], result["upper"]))

    def test_tiny_oracles_and_prefix_budgets(self):
        rng = Random(2803)
        for _ in range(48):
            stages = tuple(tuple(rng.randrange(256) for _ in range(3)) for _ in range(4))
            baseline = rng.randrange(256)
            for method in METHODS:
                for cap in (0, 2, 9, None):
                    result = solve(stages, method, None, baseline=baseline, max_prefixes=cap)
                    optimum = verify_small(stages, result, baseline=baseline)
                    self.assertEqual(verify_checkpoint(stages, result, baseline=baseline),
                                     (result["lower"], result["upper"]))
                    if cap is None:
                        self.assertEqual((result["lower"], result["upper"]), (optimum, optimum))

    def test_tampered_interval_and_proof_rejected(self):
        stages = ((1, 6), (6,))
        result = solve(stages, "common_suffix", None, capture_proof=True)
        with self.assertRaisesRegex(ValueError, "does not reproduce"):
            verify_checkpoint(stages, {**result, "lower": result["lower"] + 1})
        with self.assertRaisesRegex(ValueError, "differs from replay"):
            verify_checkpoint(stages, {**result, "proof": []})
