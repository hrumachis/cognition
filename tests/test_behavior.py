from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S

from cognition.behavior import classify_definition, observe_program
from cognition.state import Archive
from core.limits import Limits


class TestBehavior(unittest.TestCase):
    def test_k_in_context_computes(self) -> None:
        behaviors = observe_program(K(), lambda _n: None, Limits(), tick=1, generator="G0")
        self.assertTrue(any(b.steps == 0 and not b.args for b in behaviors))
        computed = [b for b in behaviors if b.computed]
        self.assertTrue(computed, "K in argument context should reduce")
        self.assertTrue(any(b.behavior_class.startswith("existing primitive") or b.behavior_class.startswith("copy_arg") for b in computed))

    def test_s_needs_three_args(self) -> None:
        behaviors = observe_program(S(), lambda _n: None, Limits(), tick=1, generator="G0")
        self.assertTrue(any(b.steps > 0 for b in behaviors))

    def test_duplicate_behaviors_are_dropped(self) -> None:
        archive = Archive()
        behaviors = observe_program(K(), lambda _n: None, Limits(), tick=1, generator="G0")
        first = behaviors[-1]
        self.assertTrue(archive.add_behavior(first, lookup=lambda _n: None))
        self.assertFalse(archive.add_behavior(first, lookup=lambda _n: None))
        self.assertEqual(len(archive.behaviors), 1)

    def test_classify_definition_records_reduction_steps(self) -> None:
        steps: list[int] = []
        klass, _nf = classify_definition(I_term(), lambda _n: None, Limits(), steps_out=steps)
        self.assertEqual(klass, "identity")
        self.assertEqual(len(steps), 1)
        self.assertGreater(steps[0], 0)
