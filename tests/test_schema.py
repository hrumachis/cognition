from __future__ import annotations

import unittest

from tests.helpers import K, S, app

from cognition.abstraction import exact_gain, propose
from cognition.library import Abstraction, Library
from core.reducer import reduce_term
from core.schema import (
    anti_unify,
    instantiate,
    is_valid_schema,
    match_schema,
    schema_var_names,
)
from core.term import Reference, pretty, term_size
from storage.objects import content_hash


class TestSchema(unittest.TestCase):
    def test_anti_unify_s_k_x(self) -> None:
        left = app(S(), app(K(), S()))
        right = app(S(), app(K(), K()))
        pattern = anti_unify(left, right)
        self.assertEqual(pretty(pattern), "S (K X0)")
        self.assertEqual(schema_var_names(pattern), ("X0",))
        self.assertTrue(is_valid_schema(pattern))

        subst = match_schema(pattern, left)
        self.assertIsNotNone(subst)
        self.assertEqual(subst["X0"], S())
        self.assertEqual(instantiate(pattern, subst), left)

    def test_rejects_a_lone_variable(self) -> None:
        pattern = anti_unify(S(), K())
        self.assertEqual(pretty(pattern), "X0")
        self.assertFalse(is_valid_schema(pattern))

    def test_schema_redex_instantiates_on_apply(self) -> None:
        pattern = app(S(), app(K(), Reference("X0")))
        lookup = lambda name: pattern if name == "A0001" else None
        result = reduce_term(app(Reference("A0001"), S()), lookup=lookup)
        self.assertTrue(result.ok)
        self.assertEqual(pretty(result.term), "S (K S)")

    def test_compress_replaces_schema_instances(self) -> None:
        lib = Library()
        pattern = app(S(), app(K(), Reference("X0")))
        lib.install(
            Abstraction(
                id="A0001",
                definition=pattern,
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=4.0,
            )
        )
        ground = app(S(), app(K(), S()))
        compressed = lib.compress(ground)
        self.assertEqual(pretty(compressed), "A0001 S")
        self.assertLess(term_size(compressed), term_size(ground))

    def test_schema_has_positive_exact_gain(self) -> None:
        pattern = app(S(), app(K(), Reference("X0")))
        terms = [
            app(S(), app(K(), S())),
            app(S(), app(K(), K())),
            app(S(), app(K(), app(S(), K()))),
            app(S(), app(K(), app(K(), S()))),
        ]
        gain = exact_gain(pattern, Library(), terms)
        self.assertGreater(gain, 0)

    def test_exact_only_skips_schema_proposals(self) -> None:
        terms = []
        for arg in (S(), K(), app(S(), S()), app(K(), K()), app(S(), K())):
            terms.extend([app(S(), app(K(), arg))] * 4)
        with_schemas = propose(Library(), terms, max_proposals=4, allow_schemas=True)
        without = propose(Library(), terms, max_proposals=4, allow_schemas=False)
        self.assertTrue(any(p.kind == "schema" for p in with_schemas))
        self.assertTrue(all(p.kind == "exact" for p in without))
        hashes = {content_hash(p.term) for p in without}
        self.assertNotIn(content_hash(app(S(), app(K(), Reference("X0")))), hashes)
