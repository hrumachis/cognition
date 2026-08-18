from __future__ import annotations

import unittest
from unittest.mock import patch

from cognition.ablation import (
    H2_G0_MAX_SIZE,
    ArmResult,
    ControlSummary,
    _summarize_controls,
    format_report,
    g0_eval_available,
    run_ablation,
    run_arm,
)
from cognition.evolution import cognitive_step
from cognition.holdout import holdout_pretty_keys, sk_terms_of_size
from cognition.protocol import HOLDOUT_N
from cognition.state import CognitiveState
from core.generator import pretty_key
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
        self.assertEqual(report.arms["g0"].proposals_evaluated, 0)
        self.assertIn("g1_random", report.arms)
        self.assertNotIn("g1_shuffled", report.arms)
        self.assertNotIn("g1_empty", report.arms)
        self.assertIn("g1_empty", report.sanity)
        self.assertIn("g1_shuffled", report.sanity)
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


def _tiny_limits(**kwargs) -> Limits:
    defaults = dict(
        max_reductions=32,
        max_term_size=64,
        retire_every=0,
        propose_every=10**9,
        checkpoint_every=10**9,
    )
    defaults.update(kwargs)
    return Limits(**defaults)


def _exhaust_g0(state: CognitiveState, limits: Limits, cap: int = 64) -> None:
    for _ in range(cap):
        result = cognitive_step(state, limits)
        if result.display.get("exhausted") and state.search.g0.exhausted():
            return
    raise AssertionError("G0 did not exhaust within cap")


class TestH2G0EvalHorizon(unittest.TestCase):
    def test_g0_eval_available_excludes_holdout(self) -> None:
        total = sum(len(sk_terms_of_size(size)) for size in range(1, H2_G0_MAX_SIZE + 1, 2))
        available = g0_eval_available(set())
        self.assertEqual(available, total - HOLDOUT_N)
        self.assertEqual(g0_eval_available(set(holdout_pretty_keys())), total - HOLDOUT_N)

    def test_g0_continues_past_training_max_size(self) -> None:
        limits = _tiny_limits(max_generated_size=3)
        frozen = CognitiveState(seed=0)
        frozen.search.g0.max_size = 3
        _exhaust_g0(frozen, limits)
        self.assertTrue(frozen.search.g0.exhausted())
        self.assertEqual(frozen.search.g0.max_size, 3)

        result = run_arm(frozen, "g0", budget=5, limits=limits)
        self.assertEqual(result.candidates, 5)
        self.assertFalse(result.exhausted)
        self.assertEqual(frozen.search.g0.max_size, 3)

    def test_h2_g0_does_not_emit_holdout_terms(self) -> None:
        limits = _tiny_limits(max_generated_size=13)
        frozen = CognitiveState(seed=0)
        seen = set()
        for size in range(1, H2_G0_MAX_SIZE, 2):
            for term in sk_terms_of_size(size):
                seen.add(pretty_key(term))
        horizon = sk_terms_of_size(H2_G0_MAX_SIZE)
        blocked = pretty_key(horizon[0])
        seen.update(pretty_key(term) for term in horizon[1:])
        frozen.archive._seen_keys = seen
        frozen.search.g0.max_size = 11
        frozen.search.g0.size = 12
        frozen.search.g0.index = 0

        with patch(
            "cognition.ablation.holdout_pretty_keys",
            return_value=frozenset({blocked}),
        ):
            result = run_arm(frozen, "g0", budget=5, limits=limits)
        self.assertEqual(result.candidates, 0)
        self.assertTrue(result.exhausted)

    def test_control_summary_includes_efficiency_metrics(self) -> None:
        arms = [
            ArmResult(
                name="a",
                ticks=2,
                candidates=2,
                exhausted=False,
                novel_applied=2,
                novel_normal_forms=2,
                novel_pairs=2,
                novel_classes=0,
                novel_computed=2,
                novel_nontrivial=1,
                reduction_steps=4,
                dl_y=10,
                dl_y_given_l_real=8,
                dl_y_given_l_arm=8,
                g1_reuse=0,
                natural_future_reuse=0,
                heldout_reuse=0,
                proposals_evaluated=0,
            ),
            ArmResult(
                name="b",
                ticks=2,
                candidates=2,
                exhausted=False,
                novel_applied=2,
                novel_normal_forms=2,
                novel_pairs=2,
                novel_classes=0,
                novel_computed=2,
                novel_nontrivial=1,
                reduction_steps=6,
                dl_y=10,
                dl_y_given_l_real=12,
                dl_y_given_l_arm=12,
                g1_reuse=0,
                natural_future_reuse=0,
                heldout_reuse=0,
                proposals_evaluated=0,
            ),
        ]
        summary = _summarize_controls(arms)
        self.assertEqual(summary.n, 2)
        self.assertEqual(summary.reduction_steps_mean, 5.0)
        self.assertEqual(summary.nontrivial_per_candidate_mean, 0.5)
        self.assertAlmostEqual(summary.nontrivial_per_step_mean, (1 / 4 + 1 / 6) / 2)

        from cognition.ablation import AblationReport

        text = format_report(
            AblationReport(
                freeze_tick=1,
                budget=2,
                matched_budget=2,
                macros_at_freeze=0,
                random_controls=summary,
                shuffled_controls=ControlSummary(
                    n=2,
                    dl_mean=1.0,
                    dl_std=0.0,
                    nontrivial_mean=1.0,
                    nontrivial_std=0.0,
                    reduction_steps_mean=3.0,
                    reduction_steps_std=0.0,
                    nontrivial_per_candidate_mean=0.5,
                    nontrivial_per_candidate_std=0.0,
                    nontrivial_per_step_mean=0.3,
                    nontrivial_per_step_std=0.0,
                ),
            )
        )
        self.assertIn("reduction_steps", text)
        self.assertIn("nontriv/cand", text)
        self.assertIn("nontriv/step", text)
        self.assertIn(f"G0 eval horizon={H2_G0_MAX_SIZE}", text)
        self.assertIn("H1 holdout excluded", text)
