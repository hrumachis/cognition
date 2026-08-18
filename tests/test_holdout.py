from __future__ import annotations

import unittest
from pathlib import Path

from tests.helpers import ROOT

from cognition.holdout import holdout_key, select_holdout, sk_terms_of_size
from cognition.protocol import HOLDOUT_N, HOLDOUT_SIZE
from core.term import term_size


class TestHoldout(unittest.TestCase):
    def test_module_does_not_import_reducer(self) -> None:
        text = (ROOT / "cognition" / "holdout.py").read_text(encoding="utf-8")
        self.assertNotIn("from core.reducer", text)
        self.assertNotIn("import core.reducer", text)
        self.assertNotIn("reduce_term", text)

    def test_size_13_cardinality(self) -> None:
        terms = sk_terms_of_size(HOLDOUT_SIZE)
        self.assertEqual(len(terms), 16896)
        self.assertTrue(all(term_size(t) == 13 for t in terms[:20]))

    def test_selection_is_deterministic_and_unique(self) -> None:
        a = select_holdout()
        b = select_holdout()
        self.assertEqual(len(a), HOLDOUT_N)
        self.assertEqual([holdout_key(t) for t in a], [holdout_key(t) for t in b])
        keys = [holdout_key(t) for t in a]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(keys, sorted(keys))

    def test_small_size_selector_picks_lowest_hashes(self) -> None:
        terms = sk_terms_of_size(5)
        picked = select_holdout(n=3, size=5)
        ranked = sorted(terms, key=holdout_key)
        self.assertEqual([holdout_key(t) for t in picked], [holdout_key(t) for t in ranked[:3]])
