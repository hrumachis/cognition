from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cognition.evaluate import evaluate_future
from cognition.evolution import cognitive_step
from cognition.state import CognitiveState
from core.limits import Limits
from storage.sqlite_store import SqliteStateStore


class TestEvaluate(unittest.TestCase):
    def test_eval_does_not_mutate_or_write_source(self) -> None:
        limits = Limits(max_generated_size=7, retire_every=10_000, propose_every=10**9)
        state = CognitiveState(seed=0)
        state.search.mode = "g0"
        for _ in range(20):
            cognitive_step(state, limits)
        tick = state.tick
        version = state.version
        archive_n = len(state.archive)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = SqliteStateStore(root)
            try:
                store.save(state)
                mtime = (root / "state.sqlite").stat().st_mtime
                report = evaluate_future(state, budget=8, limits=limits)
                after = (root / "state.sqlite").stat().st_mtime
            finally:
                store.close()
        self.assertEqual(state.tick, tick)
        self.assertEqual(state.version, version)
        self.assertEqual(len(state.archive), archive_n)
        self.assertEqual(after, mtime)
        self.assertGreaterEqual(report.emitted, 0)
        self.assertEqual(report.freeze_tick, tick)
        self.assertEqual(report.label, "training-diagnostic")
        self.assertTrue(hasattr(report, "novel_computed"))
        self.assertTrue(hasattr(report, "dl_y_given_rejected"))
        self.assertLessEqual(report.novel_computed, report.computed)
