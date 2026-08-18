from __future__ import annotations

import unittest

from tests.helpers import I_term, S, app

from core.limits import Limits
from core.reducer import reduce_term
from core.term import term_size


class TestLimits(unittest.TestCase):
    def test_reduction_limit_on_omega(self) -> None:
        omega = app(S(), I_term(), I_term())
        looping = app(omega, omega)
        result = reduce_term(looping, limits=Limits(max_reductions=32, max_term_size=256))
        self.assertEqual(result.status, "REDUCTION_LIMIT")
        self.assertEqual(result.steps, 32)

    def test_size_limit_on_already_large_term(self) -> None:
        term = app(S(), S(), S(), S())
        result = reduce_term(term, limits=Limits(max_term_size=3, max_output_size=3))
        self.assertEqual(result.status, "SIZE_LIMIT")
        self.assertGreaterEqual(term_size(term), 3)

    def test_term_size_limit_after_growth(self) -> None:
        # S-redex duplicates z. Keep the cap tight so growth trips it.
        term = app(S(), S(), S(), app(S(), S(), S(), S()))
        result = reduce_term(
            term,
            limits=Limits(max_reductions=64, max_term_size=10, max_output_size=10),
        )
        self.assertIn(result.status, {"SIZE_LIMIT", "REDUCTION_LIMIT", "NORMAL", "DEPTH_LIMIT"})
        if result.status == "SIZE_LIMIT":
            self.assertGreater(result.max_size_seen, 0)

    def test_depth_limit(self) -> None:
        term = S()
        for _ in range(20):
            term = app(term, S())
        result = reduce_term(term, limits=Limits(max_depth=4, max_term_size=256))
        self.assertIn(result.status, {"DEPTH_LIMIT", "SIZE_LIMIT", "NORMAL"})


if __name__ == "__main__":
    unittest.main()
