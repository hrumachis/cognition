from __future__ import annotations

import unittest

from cognition.ablation import run_ablation
from cognition.evolution import cognitive_step
from cognition.state import CognitiveState
from core.limits import Limits


class TestAblation(unittest.TestCase):
    def test_g0_vs_g1_equal_budget(self) -> None:
        limits = Limits(
            max_generated_size=9,
            max_reductions=64,
            max_term_size=64,
            retire_every=0,
            propose_every=5,
            checkpoint_every=10**9,
        )
        frozen = CognitiveState(seed=0)
        frozen.search.enumerator.max_size = 9
        for _ in range(80):
            cognitive_step(frozen, limits)

        frozen.search.mode = "g0"
        report = run_ablation(
            freeze_tick=80,
            budget=25,
            limits=limits,
            frozen=frozen,
        )
        self.assertEqual(report.budget, 25)
        self.assertEqual(report.matched_budget, report.arms["g0"].candidates)
        self.assertEqual(report.arms["g0"].candidates, report.arms["g1"].candidates)
        self.assertEqual(report.arms["g1"].candidates, report.arms["g1_random"].candidates)
        self.assertEqual(report.arms["g1_random"].candidates, report.arms["g1_shuffled"].candidates)
        self.assertEqual(report.arms["g0"].proposals_evaluated, 0)
        self.assertIn("g1_random", report.arms)
        self.assertIn("g1_shuffled", report.arms)
        self.assertNotIn("g1_empty", report.arms)
        self.assertIn("g1_empty", report.sanity)
        self.assertTrue(hasattr(report.arms["g0"], "dl_y_given_l_real"))
        self.assertTrue(hasattr(report.arms["g0"], "nontrivial_per_candidate"))
        if report.matched_budget > 0:
            self.assertFalse(report.arms["g0"].exhausted)

    def test_parallel_arms_match_serial(self) -> None:
        limits = Limits(
            max_generated_size=7,
            max_reductions=32,
            retire_every=0,
            propose_every=10,
            checkpoint_every=10**9,
        )
        frozen = CognitiveState(seed=0)
        frozen.search.mode = "g0"
        for _ in range(30):
            cognitive_step(frozen, limits)
        serial = run_ablation(30, 8, limits=limits, frozen=frozen, parallel=False)
        parallel = run_ablation(30, 8, limits=limits, frozen=frozen, parallel=True)
        for key in serial.arms:
            a, b = serial.arms[key], parallel.arms[key]
            self.assertEqual(a.candidates, b.candidates, key)
            self.assertEqual(a.novel_computed, b.novel_computed, key)
            self.assertEqual(a.reduction_steps, b.reduction_steps, key)
            self.assertEqual(a.dl_y, b.dl_y, key)
