from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.helpers import I_term, S, app

from cognition.evaluate import leave_one_out_attribution
from cognition.protocol import official_training_complete
from cognition.library import Abstraction, Library
from cognition.state import CognitiveState
from core.limits import OFFICIAL_TRAINING_LIMITS
from core.term import pretty
from main import _resume_guard, make_limits, run_session


class TestOfficialProtocol(unittest.TestCase):
    def test_enumerator_counts_skipped_seen(self) -> None:
        from core.generator import SizeEnumerator, pretty_key

        enum = SizeEnumerator(max_size=3)
        first = enum.next_term(set())
        self.assertIsNotNone(first)
        enum2 = SizeEnumerator(max_size=3)
        again = enum2.next_term({pretty_key(first)})
        self.assertIsNotNone(again)
        self.assertGreaterEqual(enum2.scanned, 2)
        self.assertGreaterEqual(enum2.skipped_seen, 1)

    def test_official_limits_cap_g0_at_size_13(self) -> None:
        self.assertEqual(make_limits(official=True).max_generated_size, 13)
        self.assertEqual(OFFICIAL_TRAINING_LIMITS.max_generated_size, 13)
        self.assertEqual(make_limits(official=False).max_generated_size, 13)
        self.assertFalse(make_limits(exact_only=True).allow_schemas)
        self.assertTrue(make_limits().allow_schemas)

    def test_completion_is_exhaustion_not_tick_count(self) -> None:
        state = CognitiveState()
        state.search.g0.max_size = 13
        state.search.g0.size = 14
        self.assertTrue(official_training_complete(state))
        state.search.g0.size = 13
        self.assertFalse(official_training_complete(state))
        state.search.g0.max_size = 11
        state.search.g0.size = 12
        self.assertFalse(official_training_complete(state))

    def test_official_resume_refuses_commit_mismatch(self) -> None:
        state = CognitiveState()
        state.tick = 10
        state.run_commit = "0" * 40
        state.run_config_hash = "f" * 64
        refuse, msg = _resume_guard(state, make_limits(official=True), official=True)
        self.assertTrue(refuse)
        self.assertIn("official resume refused", msg)

    def test_development_resume_warns_on_mismatch(self) -> None:
        state = CognitiveState()
        state.tick = 10
        state.run_commit = "0" * 40
        refuse, msg = _resume_guard(state, make_limits(), official=False)
        self.assertFalse(refuse)
        self.assertIn("WARNING", msg)

    def test_official_session_uses_size_13_enumerator(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = run_session(
                state_dir=Path(tmp) / "state",
                ticks=6,
                reset=True,
                seed=0,
                report=False,
                official=True,
                snapshot_root=Path(tmp),
            )
        self.assertEqual(state.tick, 6)
        self.assertEqual(state.search.enumerator.max_size, 13)

    def test_leave_one_out_credits_the_useful_macro(self) -> None:
        lib = Library()
        lib.install(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=8.0,
            )
        )
        outcomes = [I_term(), app(I_term(), S()), app(S(), I_term())]
        rows = leave_one_out_attribution(outcomes, lib)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "A0001")
        self.assertGreater(rows[0]["delta"], 0)
        self.assertEqual(pretty(lib.promoted_items()[0].definition), pretty(I_term()))
