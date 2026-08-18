from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cognition.evaluate import evaluate_future, limits_for_frozen, report_provenance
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

    def test_confirm_provenance_uses_frozen_run_identity(self) -> None:
        from storage.provenance import canonical_config, config_hash

        state = CognitiveState(seed=0)
        limits = Limits(allow_schemas=False, use_v3_prior=True)
        state.run_commit = "a" * 40
        state.run_config = canonical_config(limits, 0)
        state.run_config_hash = config_hash(state.run_config)
        state.dirty_at_start = False
        commit, dirty, cfg_hash = report_provenance(state, Limits(), seed=0)
        self.assertEqual(commit, "a" * 40)
        self.assertFalse(dirty)
        self.assertEqual(cfg_hash, state.run_config_hash)
        reconstructed = limits_for_frozen(state, Limits())
        self.assertFalse(reconstructed.allow_schemas)
        self.assertTrue(reconstructed.use_v3_prior)
