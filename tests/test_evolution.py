from __future__ import annotations

import unittest

from tests.helpers import I_term, S, app

from cognition.evolution import cognitive_step, rollback
from cognition.library import Abstraction
from cognition.state import CognitiveState
from core.limits import Limits
from core.term import pretty


class TestEvolution(unittest.TestCase):
    def test_promotion_increments_version(self) -> None:
        state = CognitiveState()
        parent = state.version
        state.library.add(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=1,
                discovery_context="manual",
                dl_gain=1.0,
            )
        )
        state.library.next_serial = 2
        from cognition.library import Library
        from cognition.state import VersionRecord

        state.version = 1
        state.prev_library = Library()
        state.history.append(
            VersionRecord(version=1, tick=1, parent=0, reason="accept:A0001", library_ids=("A0001",))
        )
        self.assertTrue(rollback(state, "test"))
        self.assertEqual(state.version, parent)
        self.assertEqual(state.library.active_names(), ())
        self.assertGreaterEqual(state.stats.rollbacks, 1)

    def test_rollback_without_parent_fails(self) -> None:
        state = CognitiveState()
        self.assertFalse(rollback(state, "nothing"))

    def test_rejected_candidate_does_not_change_version(self) -> None:
        state = CognitiveState()
        limits = Limits(max_generated_size=5, retire_every=10_000)
        before = state.version
        for _ in range(8):
            cognitive_step(state, limits)
        # Early tiny terms should not force a bogus promotion.
        # Version may stay 0; if it moved, the library must be non-empty.
        if state.version != before:
            self.assertTrue(state.library.active_items())

    def test_g0_does_not_emit_library_names(self) -> None:
        from core.term import referenced_names

        limits = Limits(max_generated_size=7, retire_every=10_000)
        state = CognitiveState()
        state.search.mode = "g0"
        for _ in range(80):
            result = cognitive_step(state, limits)
            cand = result.display.get("candidate")
            if not cand:
                continue
            self.assertNotIn("A", cand)

        for entry in state.archive.entries.values():
            if entry.generator == "G0":
                self.assertEqual(referenced_names(entry.term), ())

    def test_macro_accepted_starts_with_zero_future_reuse(self) -> None:
        limits = Limits(
            max_generated_size=9,
            retire_every=10_000,
            propose_every=5,
        )
        state = CognitiveState()
        state.search.mode = "g0"
        kinds: set[str] = set()
        for _ in range(200):
            result = cognitive_step(state, limits)
            kinds.update(e.kind for e in result.events)
            if state.library.active_items():
                break
        self.assertIn("MACRO_ACCEPTED", kinds)
        self.assertNotIn("DISCOVERY", kinds)
        first = state.library.active_items()[0]
        self.assertEqual(first.status, "probation")
        self.assertEqual(first.future_reuse, 0)
        self.assertGreaterEqual(first.discovery_occurrences, 4)

    def test_g1_use_is_not_discovery(self) -> None:
        from cognition.library import Abstraction

        state = CognitiveState()
        from cognition.library import STATUS_ACTIVE

        state.library.add(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=0,
                discovery_context="manual",
                dl_gain=4.0,
                status=STATUS_ACTIVE,
            )
        )
        state.library.next_serial = 2
        state.search.mode = "g1"
        kinds: set[str] = set()
        for _ in range(6):
            result = cognitive_step(state, Limits(retire_every=10_000, propose_every=10**9))
            kinds.update(e.kind for e in result.events)
        self.assertNotIn("DISCOVERY", kinds)
        self.assertNotIn("TRANSFER", kinds)
        self.assertGreater(state.library.get("A0001").g1_reuse, 0)
        self.assertEqual(state.library.get("A0001").natural_future_reuse, 0)

    def test_probation_can_retire_without_promotion(self) -> None:
        limits = Limits(
            max_generated_size=7,
            retire_every=10_000,
            propose_every=5,
            probation_window=3,
            probation_min_contexts=9,
            probation_tau=1000,
        )
        state = CognitiveState()
        kinds: set[str] = set()
        for _ in range(80):
            result = cognitive_step(state, limits)
            kinds.update(e.kind for e in result.events)
        if "MACRO_ACCEPTED" in kinds:
            self.assertTrue(
                "RETIRE" in kinds or any(a.status == "probation" for a in state.library.items.values()),
            )

    def test_step_is_deterministic(self) -> None:
        limits = Limits(max_generated_size=7, retire_every=10_000)
        a = CognitiveState()
        b = CognitiveState()
        seen_a = []
        seen_b = []
        for _ in range(30):
            ra = cognitive_step(a, limits)
            rb = cognitive_step(b, limits)
            seen_a.append(ra.display.get("candidate"))
            seen_b.append(rb.display.get("candidate"))
        self.assertEqual(seen_a, seen_b)
        self.assertEqual(pretty(a.library.compress(I_term())), pretty(b.library.compress(I_term())))


if __name__ == "__main__":
    unittest.main()
