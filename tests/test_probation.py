from __future__ import annotations

import unittest

from tests.helpers import I_term, K, S, app

from cognition.abstraction import term_dl
from cognition.evolution import cognitive_step
from cognition.library import STATUS_PROBATION, Abstraction, Library
from cognition.probation import ProbationCandidate, extract_legacy_probation
from cognition.state import CognitiveState
from core.limits import Limits
from core.term import pretty, to_obj
from storage.objects import content_hash


class TestShadowProbation(unittest.TestCase):
    def _cand(self, definition=None, name: str = "A0001", tick: int = 0) -> ProbationCandidate:
        return ProbationCandidate(
            id=name,
            definition=definition or I_term(),
            proposal_tick=tick,
            historical_dl_gain=8.0,
            historical_occurrences=4,
            base_ids=(),
            base_version=0,
        )

    def test_library_does_not_contain_shadow_candidates(self) -> None:
        state = CognitiveState()
        state.probation.append(self._cand(app(S(), K())))
        self.assertIsNone(state.library.lookup("A0001"))
        self.assertEqual(state.library.compress(I_term()), I_term())
        self.assertNotIn("A0001", state.library.alphabet())

    def test_starting_probation_does_not_change_version(self) -> None:
        limits = Limits(max_generated_size=9, retire_every=10_000, propose_every=5)
        state = CognitiveState()
        before = state.version
        for _ in range(200):
            cognitive_step(state, limits)
            if state.probation:
                break
        self.assertTrue(state.probation)
        self.assertEqual(state.version, before)
        self.assertEqual(state.library.promoted_items(), [])

    def test_gain_only_counts_when_outcome_shrinks(self) -> None:
        from cognition.behavior import Behavior

        lib = Library()
        cand = self._cand(I_term())
        helped = Behavior(
            program=I_term(),
            args=(S(),),
            applied=app(I_term(), S()),
            outcome=I_term(),
            status="NORMAL",
            steps=1,
            tick=2,
            behavior_class="identity",
            generator="G0",
        )
        unused = Behavior(
            program=S(),
            args=(S(),),
            applied=app(S(), S()),
            outcome=app(S(), S()),
            status="NORMAL",
            steps=1,
            tick=2,
            behavior_class="stuck",
            generator="G0",
        )
        g_help = cand.observe(helped, lib)
        other = self._cand(app(S(), S(), S()), name="A0002")
        g_miss = other.observe(unused, lib)
        if g_help > 0:
            self.assertGreater(cand.helpful_uses, 0)
            self.assertTrue(cand.helpful_contexts)
        self.assertEqual(other.helpful_uses, 0)
        self.assertEqual(other.helpful_contexts, ())
        self.assertEqual(g_miss, term_dl(unused.outcome) - term_dl(lib.compress(unused.outcome)))

    def test_sibling_candidates_do_not_share_a_library(self) -> None:
        a = self._cand(I_term(), name="A0001")
        b = self._cand(app(S(), K(), S(), K()), name="A0002")
        lib = Library()
        self.assertEqual(a.base_ids, ())
        self.assertNotIn("A0002", a.base_ids)
        plus_a = lib.language_view(a.base_ids, extra=a.ghost())
        self.assertEqual(pretty(plus_a.compress(I_term())), "A0001")
        self.assertIsNone(plus_a.lookup("A0002"))

    def test_legacy_library_probation_is_extracted(self) -> None:
        lib = Library()
        lib.add(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=3,
                discovery_context="legacy",
                dl_gain=4.0,
                status=STATUS_PROBATION,
            )
        )
        found = extract_legacy_probation(lib)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].id, "A0001")
        self.assertNotIn("A0001", lib.items)
        self.assertIsNone(lib.lookup("A0001"))

    def test_missing_status_is_not_grandfathered_active(self) -> None:
        obj = {
            "id": "A0001",
            "definition": to_obj(S()),
            "parents": [],
            "discovery_tick": 1,
            "discovery_context": "legacy",
            "dl_gain": 1.0,
            "active": True,
        }
        item = Abstraction.from_obj(obj)
        self.assertEqual(item.status, STATUS_PROBATION)

    def test_retire_does_not_increment_promotions(self) -> None:
        from cognition.library import STATUS_ACTIVE

        state = CognitiveState()
        state.library.install(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=1.0,
                status=STATUS_ACTIVE,
            )
        )
        state.library.next_serial = 2
        before = state.stats.macros_promoted
        limits = Limits(max_generated_size=5, retire_every=1, propose_every=10**9)
        cognitive_step(state, limits, allow_promote=True)
        self.assertEqual(state.stats.macros_promoted, before)

    def test_install_puts_name_in_language(self) -> None:
        lib = Library()
        lib.install(
            Abstraction(
                id="A0001",
                definition=app(S(), K()),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=2.0,
            )
        )
        self.assertIn("A0001", pretty(lib.compress(I_term())))
        self.assertEqual(lib.lookup("A0001"), app(S(), K()))

    def test_two_probes_of_one_program_count_as_one_source(self) -> None:
        from cognition.behavior import Behavior

        cand = self._cand(I_term(), tick=0)
        lib = Library()
        prog = S()
        for args in ((S(),), (K(),)):
            cand.observe(
                Behavior(
                    program=prog,
                    args=args,
                    applied=app(prog, *args),
                    outcome=I_term(),
                    status="NORMAL",
                    steps=1,
                    tick=2,
                    behavior_class="novel",
                    generator="G0",
                ),
                lib,
            )
        self.assertEqual(len(cand.helpful_programs), 1)
        self.assertEqual(cand.helpful_uses, 2)

    def test_two_programs_same_context_count_as_two_sources(self) -> None:
        from cognition.behavior import Behavior

        cand = self._cand(I_term(), tick=0)
        lib = Library()
        for prog in (S(), K()):
            cand.observe(
                Behavior(
                    program=prog,
                    args=(),
                    applied=prog,
                    outcome=I_term(),
                    status="NORMAL",
                    steps=1,
                    tick=2,
                    behavior_class="novel",
                    generator="G0",
                ),
                lib,
            )
        self.assertEqual(len(cand.helpful_programs), 2)
        self.assertEqual(cand.helpful_contexts, ("(bare)",))

    def test_unique_behavior_window(self) -> None:
        from cognition.behavior import Behavior

        cand = self._cand(I_term(), tick=0)
        lib = Library()
        beh = Behavior(
            program=S(),
            args=(S(),),
            applied=app(S(), S()),
            outcome=app(S(), S()),
            status="NORMAL",
            steps=1,
            tick=2,
            behavior_class="stuck",
            generator="G0",
        )
        cand.observe(beh, lib)
        cand.observe(beh, lib)
        self.assertEqual(cand.behaviors_seen, 1)
        self.assertEqual(len(cand.seen_hashes), 1)
        self.assertEqual(cand.seen_hashes[0], content_hash(beh.applied))


if __name__ == "__main__":
    unittest.main()
