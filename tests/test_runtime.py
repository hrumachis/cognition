from __future__ import annotations

import unittest
from dataclasses import replace

from core.limits import DEFAULT_LIMITS
from storage.provenance import canonical_config, config_hash
from storage.runtime import affinity_mask, available_cpu_count, set_cpu_affinity


class TestRuntime(unittest.TestCase):
    def test_cpu_core_validated(self) -> None:
        with self.assertRaises(ValueError):
            set_cpu_affinity(-1)
        with self.assertRaises(ValueError):
            set_cpu_affinity(10_000)
        self.assertEqual(set_cpu_affinity(None), ())

    def test_windows_affinity_mask_core_0_is_1(self) -> None:
        self.assertEqual(affinity_mask(0), 1)

    def test_windows_affinity_mask_core_3_is_8(self) -> None:
        self.assertEqual(affinity_mask(3), 8)

    def test_cpu_affinity_not_part_of_config_hash(self) -> None:
        a = canonical_config(DEFAULT_LIMITS, 0)
        b = canonical_config(replace(DEFAULT_LIMITS), 0)
        self.assertEqual(config_hash(a), config_hash(b))
        self.assertNotIn("cpu", json_blob(a))
        self.assertNotIn("affinity", json_blob(a))
        self.assertGreaterEqual(available_cpu_count(), 1)


def json_blob(config: dict) -> str:
    import json

    return json.dumps(config)
