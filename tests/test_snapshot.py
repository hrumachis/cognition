from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cognition.evolution import cognitive_step
from cognition.protocol import PROTOCOL_VERSION
from cognition.state import CognitiveState
from core.limits import Limits
from storage.snapshot import export_snapshot, snapshot_dir
from storage.sqlite_store import SqliteStateStore


class TestSnapshot(unittest.TestCase):
    def test_export_writes_sql_and_decoded_csvs(self) -> None:
        limits = Limits(max_generated_size=7, retire_every=10_000, propose_every=5)
        state = CognitiveState(seed=0)
        state.search.mode = "g0"
        for _ in range(25):
            cognitive_step(state, limits)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = SqliteStateStore(root / "live")
            try:
                store.save(state, limits)
                dest = snapshot_dir(root, PROTOCOL_VERSION, state.tick)
                export_snapshot(
                    state, limits, store.path, dest, notes="unit test", include_sqlite=True
                )
            finally:
                store.close()
            self.assertTrue((dest / "manifest.json").exists())
            self.assertTrue((dest / "state.sqlite").exists())
            sql = (dest / "state.sql").read_text(encoding="utf-8")
            self.assertIn("CREATE TABLE", sql)
            manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["tick"], state.tick)
            self.assertEqual(manifest["protocol"], PROTOCOL_VERSION)
            self.assertEqual(manifest["notes"], "unit test")
            meta = (dest / "summary" / "meta.csv").read_text(encoding="utf-8")
            self.assertIn("source_commit", meta)
            self.assertTrue((dest / "summary" / "abstractions.csv").exists())
            self.assertTrue((dest / "summary" / "probation_trials.csv").exists())
            self.assertTrue((dest / "summary" / "predictor.csv").exists())
            pred = (dest / "summary" / "predictor.csv").read_text(encoding="utf-8")
            self.assertIn("log_loss_bits", pred)
            stats = (dest / "summary" / "stats.csv").read_text(encoding="utf-8")
            self.assertIn("dl_y", stats)
            self.assertIn("dl_y_given_l", stats)
            self.assertIn("compression_ratio", stats)
            meta = (dest / "summary" / "meta.csv").read_text(encoding="utf-8")
            self.assertIn("dl_y", meta)
            self.assertIn("compression_ratio", meta)
