from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from cognition.abstraction import archive_dl, exact_gain, library_dl, propose, total_dl
from cognition.library import STATUS_ACTIVE, Abstraction, Library
from core.term import term_size



class TestDescriptionLength(unittest.TestCase):
    def test_library_dl_empty(self) -> None:
        self.assertEqual(library_dl(Library()), 0)

    def test_archive_dl_is_node_count(self) -> None:
        terms = [app(S(), K()), app(K(), S())]
        self.assertEqual(archive_dl(terms, Library()), sum(term_size(t) for t in terms))

    def test_abstraction_reduces_dl_when_repeated(self) -> None:
        chunk = I_term()
        terms = [app(chunk, S()), app(chunk, K()), app(K(), chunk), app(S(), chunk)]
        lib = Library()
        before = total_dl(terms, lib)
        gain = exact_gain(chunk, lib, terms)
        self.assertGreaterEqual(gain, 2)
        name = lib.allocate_id()
        lib.add(
            Abstraction(
                id=name,
                definition=chunk,
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=float(gain),
                status=STATUS_ACTIVE,
            )
        )
        after = total_dl(terms, lib)
        self.assertEqual(before - after, gain)
        self.assertLess(after, before)

    def test_rare_chunk_is_rejected(self) -> None:
        rare = app(S(), app(K(), S()))
        terms = [rare, app(K(), K())]
        proposals = propose(Library(), terms, max_proposals=4)
        for p in proposals:
            if p.term == rare:
                self.fail("singleton term should not be proposed")

    def test_propose_finds_repeated_skk(self) -> None:
        chunk = I_term()
        terms = [app(chunk, x) for x in (S(), K(), S(), K())]
        proposals = propose(Library(), terms, max_proposals=4)
        self.assertTrue(proposals)
        self.assertGreaterEqual(proposals[0].exact_gain or 0, 2)

    def test_size_three_wrappers_are_not_proposed(self) -> None:
        # The first live run named S S, then S A0001, then a tower.
        wrappers = [app(S(), S()), app(S(), K()), app(K(), S()), app(K(), K())]
        terms = wrappers * 3
        proposals = propose(Library(), terms, max_proposals=8)
        for p in proposals:
            self.assertGreaterEqual(term_size(p.term), 5, msg=pretty_term(p.term))


def pretty_term(term) -> str:
    from core.term import pretty

    return pretty(term)


if __name__ == "__main__":
    unittest.main()
