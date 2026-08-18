from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from core.quote import TAG_APPLY, TAG_K, TAG_S, decode_ast, encode_ast, quote, unquote
from core.reducer import reduce_term
from core.term import Apply, Atom, Quote, pretty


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

    def test_operational_unquote(self) -> None:
        body = app(K(), S(), K())
        result = reduce_term(Apply(Atom("U"), quote(body)))
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.term, S())

    def test_ast_destructors(self) -> None:
        encoded = encode_ast(app(S(), K()))
        head = reduce_term(Apply(Atom("QH"), encoded))
        tail = reduce_term(Apply(Atom("QT"), encoded))
        kind = reduce_term(Apply(Atom("QC"), encoded))
        self.assertEqual(head.term, TAG_S)
        self.assertEqual(tail.term, TAG_K)
        self.assertEqual(kind.term, TAG_APPLY)
        self.assertEqual(reduce_term(Apply(Atom("QC"), TAG_S)).term, TAG_S)
