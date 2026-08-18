from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cognition.evolution import cognitive_step
from cognition.fingerprint import fingerprint_json
from cognition.state import CognitiveState
from core.limits import Limits
from storage.checkpoint import CheckpointStore
from storage.sqlite_store import SqliteStateStore, migrate_json_to_sqlite


class TestSqliteStore(unittest.TestCase):
    def _run(self, n: int, seed: int = 0) -> CognitiveState:
        state = CognitiveState(seed=seed)
        state.search.mode = "g0"
        limits = Limits(max_generated_size=7, retire_every=10_000, checkpoint_every=10**9)
        for _ in range(n):
            cognitive_step(state, limits)
        return state

    def test_roundtrip_fingerprint(self) -> None:
        state = self._run(25)
        expected = fingerprint_json(state)
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStateStore(Path(tmp))
            try:
                store.save(state)
                loaded = store.load()
            finally:
                store.close()
        self.assertEqual(fingerprint_json(loaded), expected)

    def test_migrate_json_matches_sqlite(self) -> None:
        state = self._run(20)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            CheckpointStore(root).save(state)
            migrate_json_to_sqlite(root)
            sql = SqliteStateStore(root)
            try:
                loaded = sql.load()
            finally:
                sql.close()
        self.assertEqual(fingerprint_json(loaded), fingerprint_json(state))

    def test_continue_after_reload_matches_memory(self) -> None:
        limits = Limits(max_generated_size=7, retire_every=10_000, checkpoint_every=10**9)
        origin = CognitiveState(seed=1)
        origin.search.mode = "g0"
        for _ in range(15):
            cognitive_step(origin, limits)
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStateStore(Path(tmp))
            try:
                store.save(origin)
                resumed = store.load()
            finally:
                store.close()
            for _ in range(15):
                cognitive_step(origin, limits)
                cognitive_step(resumed, limits)
        self.assertEqual(fingerprint_json(resumed), fingerprint_json(origin))

    def test_intern_reuses_identical_terms(self) -> None:
        from core.term import Atom, Apply

        state = self._run(12)
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStateStore(Path(tmp))
            try:
                store.save(state)
                count = store._conn.execute("SELECT COUNT(*) FROM terms").fetchone()[0]
                from core.term import Reference

                first = store.intern(Reference("ZZZTEST"))
                again = store.intern(Reference("ZZZTEST"))
                self.assertEqual(first, again)
                after = store._conn.execute("SELECT COUNT(*) FROM terms").fetchone()[0]
            finally:
                store.close()
        self.assertEqual(count + 1, after)
