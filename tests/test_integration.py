from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT

from cognition.evolution import cognitive_step
from cognition.state import CognitiveState
from core.limits import Limits
from main import run_session
from storage.checkpoint import CheckpointStore


class TestIntegration(unittest.TestCase):
    def test_thousands_of_ticks_discover_and_resume(self) -> None:
        limits = Limits(
            max_generated_size=9,
            max_reductions=128,
            max_term_size=64,
            retire_every=10_000,
            checkpoint_every=10_000,
            max_proposals_per_tick=4,
        )
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp)
            state = CognitiveState(seed=0)
            state.search.enumerator.max_size = limits.max_generated_size
            for _ in range(400):
                cognitive_step(state, limits)

            self.assertGreaterEqual(state.tick, 400)
            self.assertGreaterEqual(state.stats.terms_executed, 400)
            self.assertGreater(len(state.archive), 10)
            self.assertGreaterEqual(
                state.stats.abstractions_accepted,
                1,
                msg="expected at least one compression abstraction in the toy SK space",
            )
            self.assertTrue(state.library.active_items())

            store = CheckpointStore(state_dir)
            store.save(state, limits)
            tick_before = state.tick
            version_before = state.version
            names_before = state.library.active_names()

            resumed = run_session(
                state_dir=state_dir,
                ticks=50,
                verbose=False,
                reset=False,
                seed=0,
                report=False,
            )
            self.assertEqual(resumed.tick, tick_before + 50)
            self.assertGreaterEqual(resumed.version, version_before)
            for name in names_before:
                self.assertIn(name, resumed.library.items)
            self.assertTrue((state_dir / "checkpoint.json").exists())
            self.assertTrue((state_dir / "events.jsonl").exists())
            events = [
                json.loads(line)
                for line in (state_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertGreater(len(events), 0)
            kinds = {e["kind"] for e in events}
            self.assertTrue({"EXECUTE", "CHECKPOINT"} & kinds)

    def test_cli_reset_and_status(self) -> None:
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp)
            proc = subprocess.run(
                [sys.executable, str(ROOT / "main.py"), "--ticks", "30", "--state-dir", str(state_dir)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("tick:", proc.stdout)
            status = subprocess.run(
                [sys.executable, str(ROOT / "main.py"), "--status", "--state-dir", str(state_dir)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("tick:", status.stdout)
            self.assertIn("30", status.stdout)


if __name__ == "__main__":
    unittest.main()
