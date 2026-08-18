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
