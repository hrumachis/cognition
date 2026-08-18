from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from core.reducer import reduce_term
from core.term import pretty


class TestReducer(unittest.TestCase):
    def test_k_xy_is_x(self) -> None:
        term = app(K(), S(), K())
        result = reduce_term(term)
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.term, S())
        self.assertEqual(result.steps, 1)

    def test_i_is_identity(self) -> None:
        term = app(I_term(), S())
        result = reduce_term(term)
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.term, S())

    def test_skk_x_is_x(self) -> None:
        for atom in (S(), K()):
            result = reduce_term(app(S(), K(), K(), atom))
            self.assertEqual(result.term, atom)

    def test_sks_x_is_x(self) -> None:
        result = reduce_term(app(S(), K(), S(), K()))
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.term, K())

    def test_k_does_not_reduce_discarded_arg(self) -> None:
        # ((K S) omega) must return S without diving into omega.
        omega = app(S(), I_term(), I_term())
        looping = app(omega, omega)
        term = app(K(), S(), looping)
        result = reduce_term(term)
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.term, S())

    def test_normal_form_is_stuck_atom(self) -> None:
        result = reduce_term(S())
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.steps, 0)
        self.assertEqual(pretty(result.term), "S")

    def test_deterministic_reduction(self) -> None:
        term = app(S(), K(), K(), app(K(), S(), K()))
        a = reduce_term(term)
        b = reduce_term(term)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
