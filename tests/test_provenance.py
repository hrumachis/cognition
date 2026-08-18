from __future__ import annotations

import unittest
from core.limits import DEFAULT_LIMITS, Limits
from storage.provenance import (
    collect_provenance,
    config_hash,
    dirty_from_porcelain,
    is_generated_run_artifact,
    limits_from_config,
    refuse_if_official,
)


class TestProvenance(unittest.TestCase):
    def test_commit_is_full_sha_when_git_present(self) -> None:
        prov = collect_provenance(DEFAULT_LIMITS, seed=0)
        if prov.commit:
            self.assertGreaterEqual(len(prov.commit), 40)
        self.assertEqual(len(prov.config_hash), 64)
        self.assertEqual(prov.protocol, "experiment-v4")
        self.assertEqual(prov.config["holdout_n"], 512)
        self.assertEqual(config_hash(prov.config), prov.config_hash)

    def test_official_refuses_dirty_tree(self) -> None:
        prov = collect_provenance(DEFAULT_LIMITS, seed=0)
        dirty = type(prov)(
            protocol=prov.protocol,
            commit="a" * 40,
            dirty=True,
            seed=0,
            config=prov.config,
            config_hash=prov.config_hash,
        )
        self.assertIsNotNone(refuse_if_official(True, dirty))
        self.assertIsNone(refuse_if_official(False, dirty))

    def test_official_refuses_short_sha(self) -> None:
        prov = collect_provenance(DEFAULT_LIMITS, seed=0)
        short = type(prov)(
            protocol=prov.protocol,
            commit="abc1234",
            dirty=False,
            seed=0,
            config=prov.config,
            config_hash=prov.config_hash,
        )
        self.assertIsNotNone(refuse_if_official(True, short))

    def test_generated_run_artifacts_are_not_source_dirt(self) -> None:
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
        self.assertFalse(is_generated_run_artifact("docs/experiment-v4.md"))
        self.assertFalse(
            is_generated_run_artifact("experiments/experiment-v4/runs/official-P/live/state.sqlite")
        )
        porcelain = (
            "?? experiments/experiment-v4/runs/official-P/run.json\n"
            "?? experiments/experiment-v4/runs/official-P/checkpoints/tick-500/manifest.json\n"
            " M experiments/experiment-v4/runs/official-P/run.json\n"
        )
        self.assertFalse(dirty_from_porcelain(porcelain))
        self.assertTrue(dirty_from_porcelain(porcelain + " M cognition/evaluate.py\n"))
        self.assertTrue(
            dirty_from_porcelain(" M experiments/experiment-v3/proposal_prior.json\n")
        )

    def test_limits_from_config_roundtrip(self) -> None:
        from dataclasses import asdict

        limits = Limits(allow_schemas=False, use_v3_prior=True, max_generated_size=13)
        got = limits_from_config({"limits": asdict(limits)})
        self.assertIsNotNone(got)
        self.assertFalse(got.allow_schemas)
        self.assertTrue(got.use_v3_prior)
        self.assertEqual(got.max_generated_size, 13)
