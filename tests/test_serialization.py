from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from core.term import Quote, from_obj, parse_pretty, pretty, to_obj
from storage.objects import content_hash, dump_term, load_term


class TestSerialization(unittest.TestCase):
    def test_roundtrip_objects(self) -> None:
        term = app(I_term(), app(K(), S(), K()))
        self.assertEqual(from_obj(to_obj(term)), term)

    def test_roundtrip_json(self) -> None:
        term = app(S(), K(), K(), S())
        self.assertEqual(load_term(dump_term(term)), term)

    def test_content_hash_stable(self) -> None:
        a = app(S(), K())
        b = app(S(), K())
        self.assertEqual(content_hash(a), content_hash(b))
        self.assertNotEqual(content_hash(a), content_hash(app(K(), S())))

    def test_pretty_parse_roundtrip(self) -> None:
        term = app(S(), app(K(), K()), S())
        text = pretty(term)
        self.assertEqual(parse_pretty(text), term)

    def test_pretty_left_associative(self) -> None:
        self.assertEqual(pretty(app(S(), K(), K())), "S K K")
        self.assertEqual(pretty(app(S(), app(K(), K()))), "S (K K)")

    def test_quote_roundtrip(self) -> None:
        term = Quote(app(S(), K(), K()))
        self.assertEqual(from_obj(to_obj(term)), term)
        self.assertEqual(parse_pretty(pretty(term)), term)
        self.assertEqual(pretty(term), "[S K K]")


if __name__ == "__main__":
    unittest.main()
