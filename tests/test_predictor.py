from __future__ import annotations

import unittest

from tests.helpers import K, S, app

from cognition.library import Library
from cognition.predictor import Predictor
from core.term import pretty


class TestStructuralPredictor(unittest.TestCase):
    def test_generalizes_k_rule_from_examples(self) -> None:
        pred = Predictor()
        lib = Library()
        examples = [
            (app(K(), S(), K()), S()),
            (app(K(), K(), S()), K()),
            (app(K(), S(), S()), S()),
        ]
        for applied, outcome in examples:
            pred.observe(applied, outcome, "NORMAL", 1, lib)

        unseen = app(K(), app(S(), S()), app(K(), K()))
        predicted, klass = pred.predict(unseen, lib)
        self.assertIsNotNone(predicted)
        self.assertEqual(pretty(predicted), "S S")
        self.assertEqual(klass, "copy_arg_0")

    def test_unknown_spine_is_not_a_hit(self) -> None:
        pred = Predictor()
        predicted, klass = pred.predict(app(S(), S(), S(), S()), Library())
        self.assertIsNone(predicted)
        self.assertIsNone(klass)
        self.assertEqual(pred.attempts, 0)

    def test_prequential_log_loss_beats_or_matches_baseline_on_k(self) -> None:
        pred = Predictor()
        lib = Library()
        examples = [
            (app(K(), S(), K()), S()),
            (app(S(), S()), app(S(), S())),
            (app(K(), K(), S()), K()),
            (app(S(), K()), app(S(), K())),
            (app(K(), S(), app(S(), S())), S()),
        ]
        for applied, outcome in examples:
            pred.observe(applied, outcome, "NORMAL", 1, lib)
        self.assertGreater(pred.nll_count, 0)
        self.assertGreater(pred.baseline_log_loss_bits, 0)
        self.assertLessEqual(pred.log_loss_bits, pred.baseline_log_loss_bits + 1e-9)

    def test_frozen_observe_does_not_update_tables(self) -> None:
        pred = Predictor()
        lib = Library()
        pred.observe(app(K(), S(), K()), S(), "NORMAL", 1, lib, update=True)
        before = {k: dict(v) for k, v in pred.table.items()}
        bits = pred.log_loss_bits
        pred.observe(app(K(), K(), S()), K(), "NORMAL", 1, lib, update=False)
        self.assertEqual({k: dict(v) for k, v in pred.table.items()}, before)
        self.assertGreater(pred.log_loss_bits, bits)

    def test_first_observation_is_scored(self) -> None:
        pred = Predictor()
        pred.observe(app(K(), S(), K()), S(), "NORMAL", 1, Library())
        self.assertEqual(pred.nll_count, 1)
        self.assertGreater(
            pred.log_loss_bits,
            0.0,
            msg="fixed codebook must charge a prior cost on the first observation",
        )

    def test_expert_bits_are_not_the_mixture(self) -> None:
        pred = Predictor()
        lib = Library()
        for applied, outcome in (
            (app(K(), S(), K()), S()),
            (app(K(), K(), S()), K()),
            (app(S(), S()), app(S(), S())),
        ):
            pred.observe(applied, outcome, "NORMAL", 1, lib)
        from cognition.behavior import Behavior

        behs = [
            Behavior(
                program=app(K(), S(), S()),
                args=(),
                applied=app(K(), S(), S()),
                outcome=S(),
                status="NORMAL",
                steps=1,
                tick=1,
                behavior_class="copy_arg_0",
            )
        ]
        mix = pred.expert_bits(behs, lib, "mix")
        raw = pred.expert_bits(behs, None, "raw")
        full_bits = pred.expert_bits(behs, lib, "full")
        self.assertGreater(mix, 0.0)
        self.assertGreater(raw, 0.0)
        self.assertGreater(full_bits, 0.0)
        self.assertAlmostEqual(full_bits, pred.expert_bits(behs, lib, "full-compressed"))

    def test_mixture_matches_single_expert_without_library(self) -> None:
        pred = Predictor()
        lib = Library()
        pred.observe(app(K(), S(), K()), S(), "NORMAL", 1, lib)
        self.assertAlmostEqual(pred.mix_raw, pred.mix_abs, places=6)
        self.assertAlmostEqual(pred.mix_abs, pred.mix_schema, places=6)

    def test_coverage_and_layered_baselines(self) -> None:
        pred = Predictor()
        lib = Library()
        t0, c0 = pred.predict(app(K(), S(), K()), lib)
        pred.observe(app(K(), S(), K()), S(), "NORMAL", 1, lib, predicted=t0, predicted_class=c0)
        t1, c1 = pred.predict(app(K(), K(), S()), lib)
        pred.observe(app(K(), K(), S()), K(), "NORMAL", 1, lib, predicted=t1, predicted_class=c1)
        self.assertEqual(pred.nll_count, 2)
        self.assertGreater(pred.coverage(), 0.0)
        self.assertGreaterEqual(pred.head_log_loss_bits, 0.0)
        self.assertGreaterEqual(pred.arity_log_loss_bits, 0.0)
        self.assertGreaterEqual(pred.baseline_log_loss_bits, 0.0)
