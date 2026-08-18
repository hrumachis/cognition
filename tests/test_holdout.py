from __future__ import annotations

import unittest
from pathlib import Path

from tests.helpers import ROOT

from cognition.holdout import (
    holdout_key,
    holdout_overlap,
    holdout_pretty_keys,
    probe_reachable,
    select_holdout,
    sk_terms_of_size,
)
from cognition.protocol import HOLDOUT_N, HOLDOUT_SIZE
from core.term import term_size


class TestHoldout(unittest.TestCase):
    def test_module_does_not_import_reducer(self) -> None:
        text = (ROOT / "cognition" / "holdout.py").read_text(encoding="utf-8")
        self.assertNotIn("from core.reducer", text)
        self.assertNotIn("import core.reducer", text)
        self.assertNotIn("reduce_term", text)

    def test_size_13_cardinality(self) -> None:
        terms = sk_terms_of_size(13)
        self.assertEqual(len(terms), 16896)
        self.assertTrue(all(term_size(t) == 13 for t in terms[:20]))

    def test_size_15_cardinality(self) -> None:
        terms = sk_terms_of_size(HOLDOUT_SIZE)
        self.assertEqual(HOLDOUT_SIZE, 15)
        self.assertEqual(len(terms), 109824)
        self.assertTrue(all(term_size(t) == 15 for t in terms[:20]))

    def test_selection_is_deterministic_and_unique(self) -> None:
        a = select_holdout()
        b = select_holdout()
        self.assertEqual(len(a), HOLDOUT_N)
        self.assertEqual([holdout_key(t) for t in a], [holdout_key(t) for t in b])
        keys = [holdout_key(t) for t in a]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(keys, sorted(keys))

    def test_holdout_pretty_keys_match_selected_terms(self) -> None:
        from core.generator import pretty_key

        keys = holdout_pretty_keys()
        self.assertEqual(len(keys), HOLDOUT_N)
        self.assertEqual(keys, frozenset(pretty_key(t) for t in select_holdout()))

    def test_v4_holdout_excludes_probe_reachable_size15(self) -> None:
        picked = select_holdout()
        self.assertEqual(len(picked), HOLDOUT_N)
        self.assertTrue(all(term_size(t) == 15 for t in picked[:8]))
        self.assertTrue(all(not probe_reachable(t) for t in picked))

    def test_small_size_selector_picks_lowest_hashes(self) -> None:
        terms = sk_terms_of_size(5)
        picked = select_holdout(n=3, size=5, exclude_probe_reachable=False)
        ranked = sorted(terms, key=holdout_key)
        self.assertEqual([holdout_key(t) for t in picked], [holdout_key(t) for t in ranked[:3]])

    def test_overlap_detects_applied_holdout_program(self) -> None:
        from cognition.behavior import Behavior
        from cognition.state import Archive

        hold = select_holdout(n=4)
        arch = Archive()
        arch.add_behavior(
            Behavior(
                program=hold[0],
                args=(),
                applied=hold[0],
                outcome=hold[0],
                status="NORMAL",
                steps=1,
                tick=1,
                behavior_class="stuck",
            )
        )
        leak = holdout_overlap(arch, hold)
        self.assertEqual(leak["applied_overlap"], 1)
        self.assertEqual(leak["candidate_overlap"], 0)
        self.assertEqual(leak["any_overlap"], 1)
