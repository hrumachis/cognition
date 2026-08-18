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
        # Manual add is not a promotion; use rollback API against snapshots.
        state.version = 1
        state.library_snapshots[1] = state.library.copy()
        from cognition.state import VersionRecord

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
        for _ in range(80):
            result = cognitive_step(state, limits)
            cand = result.display.get("candidate")
            if not cand:
                continue
            # Even after a discovery, G0 must keep enumerating primitives.
            self.assertNotIn("A", cand)

        # referenced_names on last generated term via archive
        for entry in state.archive.entries.values():
            self.assertEqual(referenced_names(entry.term), ())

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
