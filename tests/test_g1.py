from __future__ import annotations

import unittest

from tests.helpers import I_term, S

from cognition.g1 import MacroInstantiator, build_schedule
from cognition.library import STATUS_ACTIVE, STATUS_PROBATION, Abstraction, Library
from cognition.search import Search
from core.term import Quote, Reference, pretty, referenced_names


class TestG1(unittest.TestCase):
    def _library(self) -> Library:
        lib = Library()
        name = lib.allocate_id()
        lib.add(
            Abstraction(
                id=name,
                definition=I_term(),
                parents=(),
                discovery_tick=10,
                discovery_context="t",
                dl_gain=4.0,
                status=STATUS_ACTIVE,
            )
        )
        return lib

    def test_schedule_instantiates_macro_in_contexts(self) -> None:
        lib = self._library()
        name = lib.active_names()[0]
        schedule = build_schedule(lib)
        texts = [pretty(t) for t in schedule]
        self.assertIn(name, texts)
        self.assertIn(f"{name} S", texts)
        self.assertIn(f"{name} S K", texts)
        self.assertTrue(any(isinstance(t, Quote) for t in schedule))

    def test_g1_emits_references_g0_does_not(self) -> None:
        lib = self._library()
        search = Search(mode="g1")
        term, src = search.next_candidate(set(), lib)
        self.assertEqual(src, "G1")
        self.assertIsNotNone(term)
        self.assertTrue(referenced_names(term) or isinstance(term, (Reference, Quote)))

        g0 = Search(mode="g0")
        term0, src0 = g0.next_candidate(set(), lib)
        self.assertEqual(src0, "G0")
        self.assertEqual(referenced_names(term0), ())

    def test_g1_is_not_a_free_alphabet_mix(self) -> None:
        lib = self._library()
        a2 = lib.allocate_id()
        lib.add(
            Abstraction(
                id=a2,
                definition=S(),
                parents=(),
                discovery_tick=11,
                discovery_context="t",
                dl_gain=1.0,
                status=STATUS_ACTIVE,
            )
        )
        schedule = build_schedule(lib)
        # No wrapper tower: S A0002 A0001 A0002 ... chains of new names under S.
        long_s_towers = [
            t
            for t in schedule
            if pretty(t).startswith("S A") and pretty(t).count("A") > 1
        ]
        self.assertEqual(long_s_towers, [])

    def test_schedule_includes_quote_operators(self) -> None:
        lib = self._library()
        schedule = build_schedule(lib)
        texts = [pretty(t) for t in schedule]
        self.assertTrue(any(t.startswith("U ") for t in texts))
        self.assertTrue(any(t.startswith("QH ") for t in texts))
        self.assertTrue(any(t.startswith("QT ") for t in texts))
        self.assertTrue(any(t.startswith("QC ") for t in texts))

    def test_sync_rebuilds_when_probation_is_promoted(self) -> None:
        lib = Library()
        lib.add(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=4.0,
                status=STATUS_PROBATION,
            )
        )
        inst = MacroInstantiator()
        inst.sync(lib)
        self.assertEqual(inst._schedule, [])
        lib.promote("A0001")
        inst.sync(lib)
        self.assertTrue(inst._schedule)
        self.assertIn("A0001", [pretty(t) for t in inst._schedule])
