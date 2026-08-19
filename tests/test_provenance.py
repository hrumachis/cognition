from __future__ import annotations

import unittest
from core.limits import DEFAULT_LIMITS, Limits
from storage.provenance import (
    collect_provenance,
    config_hash,
    is_generated_run_artifact,
    limits_from_config,
    refuse_if_official,
    source_tree_hash,
)


class TestProvenance(unittest.TestCase):
    def test_commit_is_full_sha_when_git_present(self) -> None:
        prov = collect_provenance(DEFAULT_LIMITS, seed=0)
        if prov.git_head:
            self.assertGreaterEqual(len(prov.git_head), 40)
        self.assertEqual(prov.commit, prov.git_head)
        self.assertEqual(len(prov.config_hash), 64)
        self.assertEqual(len(prov.source_hash), 64)
        self.assertEqual(prov.protocol, "experiment-v4")
        self.assertEqual(prov.config["holdout_n"], 512)
        self.assertEqual(config_hash(prov.config), prov.config_hash)

    def test_official_start_allows_dirty_tree(self) -> None:
        prov = collect_provenance(DEFAULT_LIMITS, seed=0)
        dirty = type(prov)(
            protocol=prov.protocol,
            git_head="a" * 40,
            source_hash="b" * 64,
            dirty=True,
            dirty_paths=("cognition/evolution.py",),
            seed=0,
            config=prov.config,
            config_hash=prov.config_hash,
        )
        self.assertIsNone(refuse_if_official(True, dirty))
        self.assertIsNone(refuse_if_official(False, dirty))

    def test_generated_run_artifact_paths(self) -> None:
        self.assertTrue(
            is_generated_run_artifact("experiments/experiment-v4/runs/official-P/run.json")
        )
        self.assertTrue(
            is_generated_run_artifact(
                "experiments/experiment-v4/runs/official-P/checkpoints/tick-500/summary/stats.csv"
            )
        )
        self.assertFalse(is_generated_run_artifact("cognition/evaluate.py"))
        self.assertFalse(
            is_generated_run_artifact("experiments/experiment-v3/proposal_prior.json")
        )

    def test_limits_from_config_roundtrip(self) -> None:
        from dataclasses import asdict

        limits = Limits(allow_schemas=False, use_v3_prior=True, max_generated_size=13)
        got = limits_from_config({"limits": asdict(limits)})
        self.assertIsNotNone(got)
        self.assertFalse(got.allow_schemas)
        self.assertTrue(got.use_v3_prior)
        self.assertEqual(got.max_generated_size, 13)

    def test_source_hash_is_stable_for_same_tree(self) -> None:
        first = source_tree_hash()
        second = source_tree_hash()
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)
