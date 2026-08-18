from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.helpers import K, S, app

from cognition.state import CognitiveState
from core.limits import Limits
from storage.checkpoint import CheckpointStore
from storage.objects import content_hash


class TestCheckpoint(unittest.TestCase):
    def test_roundtrip_empty_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = CheckpointStore(Path(tmp))
            state = CognitiveState(seed=7)
            store.save(state)
            loaded = store.load()
            self.assertEqual(loaded.tick, 0)
            self.assertEqual(loaded.seed, 7)
            self.assertEqual(loaded.version, 0)

    def test_roundtrip_with_archive_and_library(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = CheckpointStore(Path(tmp))
            state = CognitiveState(seed=0)
            state.tick = 12
            state.stats.ticks = 12
            term = app(S(), K(), K())
            state.archive.add(term, S(), "NORMAL", 2, 12, max_new_subterms=16)
            store.save(state, Limits())
            loaded = store.load()
            self.assertEqual(loaded.tick, 12)
            self.assertEqual(len(loaded.archive), 1)
            entry = next(iter(loaded.archive.entries.values()))
            self.assertEqual(content_hash(entry.term), content_hash(term))

    def test_resume_continues_tick(self) -> None:
        from cognition.evolution import cognitive_step
        from core.limits import Limits

        limits = Limits(max_generated_size=7, checkpoint_every=1000, retire_every=10000)
        with tempfile.TemporaryDirectory() as tmp:
            store = CheckpointStore(Path(tmp))
            state = CognitiveState()
            for _ in range(20):
                cognitive_step(state, limits)
            tick = state.tick
            store.save(state)
            loaded = store.load()
            self.assertEqual(loaded.tick, tick)
            cognitive_step(loaded, limits)
            self.assertEqual(loaded.tick, tick + 1)


if __name__ == "__main__":
    unittest.main()
