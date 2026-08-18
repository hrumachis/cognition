from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from cognition.library import STATUS_ACTIVE, Abstraction, Library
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
                status=STATUS_ACTIVE,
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
                status=STATUS_ACTIVE,
            )
        )
        compressed = lib.compress(I_term())
        self.assertEqual(compressed, app(Reference(name), K()))
        self.assertEqual(pretty(compressed), f"{name} K")

    def test_future_reuse_ignores_historical_tick(self) -> None:
        lib = Library()
        name = lib.allocate_id()
        lib.add(
            Abstraction(
                id=name,
                definition=app(S(), K()),
                parents=(),
                discovery_tick=10,
                discovery_context="test",
                dl_gain=2.0,
                discovery_occurrences=5,
                future_reuse=0,
                status=STATUS_ACTIVE,
            )
        )
        compressed = lib.compress(I_term())
        hits, first = lib.transfer_hits(
            compressed, tick=10, generator="G0", heldout=False, already=set()
        )
        self.assertEqual(hits, [])
        self.assertEqual(lib.get(name).natural_future_reuse, 0)
        self.assertEqual(lib.get(name).discovery_occurrences, 5)
        hits, first = lib.transfer_hits(
            compressed, tick=11, generator="G0", heldout=False, already=set()
        )
        self.assertEqual(hits, [name])
        self.assertEqual(first, [name])
        self.assertEqual(lib.get(name).natural_future_reuse, 1)

    def test_g1_reuse_does_not_qualify_as_discovery(self) -> None:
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
                status=STATUS_ACTIVE,
            )
        )
        compressed = lib.compress(I_term())
        hits, first = lib.transfer_hits(
            compressed, tick=5, generator="G1", heldout=False, already=set()
        )
        self.assertEqual(hits, [name])
        self.assertEqual(first, [])
        self.assertEqual(lib.get(name).g1_reuse, 1)
        self.assertEqual(lib.get(name).natural_future_reuse, 0)
        self.assertFalse(lib.get(name).qualifies_for_transfer)

    def test_cannot_retire_parent_of_active_child(self) -> None:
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
        self.assertFalse(lib.can_retire(a1))
        self.assertFalse(lib.retire(a1))
        self.assertTrue(lib.get(a1).active)
        self.assertTrue(lib.can_retire(a2))
        self.assertTrue(lib.retire(a2))
        self.assertTrue(lib.can_retire(a1))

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
