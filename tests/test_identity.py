from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from core.limits import Limits
from cognition.state import CognitiveState
from main import _resume_guard, make_limits
from storage.provenance import canonical_config, config_hash, source_tree_hash
from storage.runs import (
    freeze_run_identity,
    live_dir,
    validate_pair,
    write_run_json,
)


def _mini_source(root: Path) -> None:
    (root / "main.py").write_text("print(0)\n", encoding="utf-8")
    for name in ("cognition", "core", "storage"):
        (root / name).mkdir()
        (root / name / "mod.py").write_text(f"{name} = 1\n", encoding="utf-8")
    prior = root / "experiments" / "experiment-v3"
    prior.mkdir(parents=True)
    (prior / "proposal_prior.json").write_text("{}", encoding="utf-8")


class TestSourceHash(unittest.TestCase):
    def test_source_hash_stable_when_checkpoint_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini_source(root)
            before = source_tree_hash(root)
            dest = root / "experiments" / "experiment-v4" / "runs" / "official-P" / "checkpoints" / "tick-1"
            dest.mkdir(parents=True)
            (dest / "manifest.json").write_text("{}", encoding="utf-8")
            (dest / "summary").mkdir()
            (dest / "summary" / "stats.csv").write_text("ticks\n1\n", encoding="utf-8")
            self.assertEqual(source_tree_hash(root), before)

    def test_source_hash_stable_when_run_json_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini_source(root)
            before = source_tree_hash(root)
            run = root / "experiments" / "experiment-v4" / "runs" / "official-P"
            run.mkdir(parents=True)
            (run / "run.json").write_text('{"run_id":"official-P"}\n', encoding="utf-8")
            self.assertEqual(source_tree_hash(root), before)

    def test_source_hash_stable_when_git_head_only_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini_source(root)
            before = source_tree_hash(root)
            git = root / ".git"
            git.mkdir()
            (git / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (git / "refs" / "heads").mkdir(parents=True)
            (git / "refs" / "heads" / "main").write_text("a" * 40 + "\n", encoding="utf-8")
            self.assertEqual(source_tree_hash(root), before)

    def test_source_hash_changes_when_cognition_source_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini_source(root)
            before = source_tree_hash(root)
            (root / "cognition" / "mod.py").write_text("cognition = 2\n", encoding="utf-8")
            self.assertNotEqual(source_tree_hash(root), before)

    def test_source_hash_changes_when_core_source_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini_source(root)
            before = source_tree_hash(root)
            (root / "core" / "mod.py").write_text("core = 2\n", encoding="utf-8")
            self.assertNotEqual(source_tree_hash(root), before)

    def test_source_hash_changes_when_proposal_prior_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini_source(root)
            before = source_tree_hash(root)
            path = root / "experiments" / "experiment-v3" / "proposal_prior.json"
            path.write_text('{"n":1}\n', encoding="utf-8")
            self.assertNotEqual(source_tree_hash(root), before)


class TestOfficialIdentity(unittest.TestCase):
    def test_official_resume_allows_git_head_change_if_source_hash_same(self) -> None:
        limits = make_limits(official=True)
        current = canonical_config(limits, 0)
        state = CognitiveState()
        state.tick = 10
        state.run_commit = "0" * 40
        state.run_source_hash = source_tree_hash()
        state.run_config = current
        state.run_config_hash = config_hash(current)
        refuse, msg = _resume_guard(state, limits, official=True)
        self.assertFalse(refuse)
        self.assertEqual(msg, "")

    def test_official_resume_refuses_source_hash_change(self) -> None:
        limits = make_limits(official=True)
        current = canonical_config(limits, 0)
        state = CognitiveState()
        state.tick = 10
        state.run_source_hash = "0" * 64
        state.run_config = current
        state.run_config_hash = config_hash(current)
        refuse, msg = _resume_guard(state, limits, official=True)
        self.assertTrue(refuse)
        self.assertIn("official resume refused", msg)
        self.assertIn("stored_source", msg)

    def test_official_resume_refuses_config_change(self) -> None:
        limits = make_limits(official=True)
        state = CognitiveState()
        state.tick = 10
        state.run_source_hash = source_tree_hash()
        state.run_config_hash = "f" * 64
        refuse, msg = _resume_guard(state, limits, official=True)
        self.assertTrue(refuse)
        self.assertIn("official resume refused", msg)


class TestPairValidation(unittest.TestCase):
    def _write_run(self, root: Path, run_id: str, *, source: str, seed: int, schemas: bool) -> None:
        state = CognitiveState(seed=seed)
        state.run_commit = "a" * 40
        state.run_source_hash = source
        limits = Limits(allow_schemas=schemas, use_v3_prior=True)
        freeze_run_identity(state, limits, seed)
        state.run_source_hash = source
        state.run_config = canonical_config(limits, seed)
        state.run_config_hash = config_hash(state.run_config)
        write_run_json(
            root / "experiments" / "experiment-v4" / "runs" / run_id / "run.json",
            run_id=run_id,
            arm="E" if not schemas else "P",
            state=state,
            limits=limits,
            seed=seed,
        )

    def test_pair_same_source_same_seed_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = "c" * 64
            self._write_run(root, "official-P", source=src, seed=0, schemas=True)
            self._write_run(root, "official-E", source=src, seed=0, schemas=False)
            result = validate_pair("official-P", "official-E", root=root)
            self.assertTrue(result.compatible)
            self.assertEqual(result.errors, [])
            self.assertTrue(result.p_schemas)
            self.assertFalse(result.e_schemas)

    def test_pair_different_source_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_run(root, "official-P", source="c" * 64, seed=0, schemas=True)
            self._write_run(root, "official-E", source="d" * 64, seed=0, schemas=False)
            result = validate_pair("official-P", "official-E", root=root)
            self.assertFalse(result.compatible)

    def test_pair_different_seed_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = "c" * 64
            self._write_run(root, "official-P", source=src, seed=0, schemas=True)
            self._write_run(root, "official-E", source=src, seed=1, schemas=False)
            result = validate_pair("official-P", "official-E", root=root)
            self.assertFalse(result.compatible)

    def test_pair_P_E_config_difference_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = "c" * 64
            self._write_run(root, "official-P", source=src, seed=0, schemas=True)
            self._write_run(root, "official-E", source=src, seed=0, schemas=False)
            result = validate_pair("official-P", "official-E", root=root)
            self.assertTrue(result.compatible)
            p_hash = json.loads(
                (root / "experiments/experiment-v4/runs/official-P/run.json").read_text(
                    encoding="utf-8"
                )
            )["config_hash"]
            e_hash = json.loads(
                (root / "experiments/experiment-v4/runs/official-E/run.json").read_text(
                    encoding="utf-8"
                )
            )["config_hash"]
            self.assertNotEqual(p_hash, e_hash)


class TestRunIsolation(unittest.TestCase):
    def test_different_run_ids_have_different_live_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = live_dir("official-P", root=root)
            e = live_dir("official-E", root=root)
            self.assertNotEqual(p, e)
            self.assertTrue(p.as_posix().endswith("official-P/live"))
            self.assertTrue(e.as_posix().endswith("official-E/live"))
