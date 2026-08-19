from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from storage.run_lock import RunLock, RunLockError


class TestRunLock(unittest.TestCase):
    def test_two_different_run_locks_can_coexist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = RunLock(root / "official-P" / "live" / "run.lock")
            b = RunLock(root / "official-E" / "live" / "run.lock")
            with a, b:
                self.assertTrue((root / "official-P" / "live" / "run.lock").exists())
                self.assertTrue((root / "official-E" / "live" / "run.lock").exists())

    def test_same_run_lock_refuses_second_process(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "official-P" / "live" / "run.lock"
            first = RunLock(path)
            with first:
                second = RunLock(path)
                with self.assertRaises(RunLockError) as ctx:
                    second.__enter__()
                self.assertIn("already active", str(ctx.exception))
