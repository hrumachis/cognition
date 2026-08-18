from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from core.quote import decode_ast, encode_ast, quote, unquote
from core.reducer import reduce_term
from core.term import Quote, pretty


class TestQuote(unittest.TestCase):
    def test_quote_unquote(self) -> None:
        body = I_term()
        q = quote(body)
        self.assertIsInstance(q, Quote)
        self.assertEqual(unquote(q), body)

    def test_reducer_does_not_enter_quote(self) -> None:
        # K S K reduces to S, but quoted it must stay intact.
        raw = app(K(), S(), K())
        q = quote(raw)
        result = reduce_term(q)
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.steps, 0)
        self.assertEqual(result.term, q)
        self.assertEqual(pretty(result.term), "[K S K]")

    def test_encode_decode_roundtrip(self) -> None:
        term = app(S(), app(K(), S()), K())
        encoded = encode_ast(term)
        self.assertEqual(decode_ast(encoded), term)
        reduced = reduce_term(encoded)
        self.assertEqual(reduced.steps, 0)
        self.assertEqual(decode_ast(reduced.term), term)

    def test_encode_is_not_python(self) -> None:
        encoded = encode_ast(I_term())
        self.assertFalse(callable(encoded))
