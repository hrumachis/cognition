from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from cognition.library import Abstraction, Library
from cognition.state import CognitiveState
from core.term import Reference, pretty


class TestAbstraction(unittest.TestCase):
    def test_define_and_lookup(self) -> None:
        lib = Library()
        name = lib.allocate_id()
        lib.add(
            Abstraction(
                id=name,
                definition=I_term(),
                parents=(),
                discovery_tick=1,
                discovery_context="test",
                dl_gain=4.0,
            )
        )
        self.assertEqual(lib.lookup(name), I_term())
        self.assertEqual(lib.alphabet()[-1], name)

    def test_compress_replaces_definition(self) -> None:
        lib = Library()
        name = lib.allocate_id()
        lib.add(
            Abstraction(
                id=name,
                definition=app(S(), K()),
                parents=(),
                discovery_tick=1,
                discovery_context="test",
                dl_gain=2.0,
            )
        )
        compressed = lib.compress(I_term())
        self.assertEqual(compressed, app(Reference(name), K()))
        self.assertEqual(pretty(compressed), f"{name} K")

    def test_reuse_count_increments(self) -> None:
        lib = Library()
        name = lib.allocate_id()
        lib.add(
            Abstraction(
                id=name,
                definition=app(S(), K()),
                parents=(),
                discovery_tick=1,
                discovery_context="test",
                dl_gain=2.0,
            )
        )
        compressed = lib.compress(I_term())
        hits = lib.reuse_hits(compressed)
        self.assertEqual(hits, [name])
        self.assertEqual(lib.get(name).reuse_count, 1)

    def test_genealogy_depth(self) -> None:
        lib = Library()
        a1 = lib.allocate_id()
        lib.add(
            Abstraction(
                id=a1,
                definition=app(S(), K()),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=1.0,
            )
        )
        a2 = lib.allocate_id()
        lib.add(
            Abstraction(
                id=a2,
                definition=app(Reference(a1), K()),
                parents=(a1,),
                discovery_tick=2,
                discovery_context="t",
                dl_gain=1.0,
            )
        )
        self.assertEqual(lib.depth_of(a1), 1)
        self.assertEqual(lib.depth_of(a2), 2)
        self.assertEqual(lib.max_depth(), 2)

    def test_retire_hides_but_keeps_history(self) -> None:
        lib = Library()
        name = lib.allocate_id()
        lib.add(
            Abstraction(
                id=name,
                definition=app(S(), K()),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=1.0,
            )
        )
        self.assertTrue(lib.retire(name))
        self.assertIsNone(lib.lookup(name))
        self.assertIsNotNone(lib.get(name))
        self.assertFalse(lib.get(name).active)


if __name__ == "__main__":
    unittest.main()
