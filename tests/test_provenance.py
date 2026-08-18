from __future__ import annotations

import unittest
from core.limits import DEFAULT_LIMITS
from storage.provenance import collect_provenance, config_hash, refuse_if_official


class TestProvenance(unittest.TestCase):
    def test_commit_is_full_sha_when_git_present(self) -> None:
        prov = collect_provenance(DEFAULT_LIMITS, seed=0)
        if prov.commit:
            self.assertGreaterEqual(len(prov.commit), 40)
        self.assertEqual(len(prov.config_hash), 64)
        self.assertEqual(prov.protocol, "experiment-v2")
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
