from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import app, S, K

from cognition.abstraction import Proposal
from cognition.evolution import _start_probation
from cognition.state import CognitiveState
from core.limits import Limits
from main import import_legacy_run, make_limits
from storage.provenance import canonical_config, config_hash
from storage.runs import arm_name, checkpoint_dir, freeze_run_identity, live_dir, write_run_json
from storage.sqlite_store import SqliteStateStore


class TestRunLayout(unittest.TestCase):
    def test_p_and_e_config_hashes_differ(self) -> None:
        p = make_limits(v3_prior=True, exact_only=False)
        e = make_limits(v3_prior=True, exact_only=True)
        hp = config_hash(canonical_config(p, 0))
        he = config_hash(canonical_config(e, 0))
        self.assertNotEqual(hp, he)
        self.assertTrue(p.allow_schemas)
        self.assertFalse(e.allow_schemas)

    def test_run_json_is_written_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "run.json"
            state = CognitiveState(seed=0)
            limits = make_limits(v3_prior=True)
            freeze_run_identity(state, limits, 0)
            first = write_run_json(
                path, run_id="pilot-P", arm="P", state=state, limits=limits, seed=0
            )
            state.run_commit = "changed"
            second = write_run_json(
                path, run_id="pilot-P", arm="P", state=state, limits=limits, seed=0
            )
            self.assertEqual(first["source_commit"], second["source_commit"])
            self.assertEqual(first["arm"], "P")

    def test_manifest_uses_frozen_run_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            live = Path(tmp) / "live"
            state = CognitiveState(seed=0)
            limits = make_limits(exact_only=True, v3_prior=True)
            freeze_run_identity(state, limits, 0)
            store = SqliteStateStore(live)
            try:
                store.save(state, limits)
            finally:
                store.close()
            man = json.loads((live / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(man["config_hash"], state.run_config_hash)
            self.assertEqual(man["source_commit"], state.run_commit)
            self.assertNotIn("dirty", man)
            self.assertIn("dirty_at_start", man)

    def test_start_probation_reuses_classified_proposal(self) -> None:
        state = CognitiveState(seed=0)
        before = state.stats.proposal_classify_calls
        prop = Proposal(
            term=app(S(), K(), K()),
            term_hash="t",
            occurrences=4,
            estimated_gain=8.0,
            exact_gain=8.0,
            kind="exact",
            behavior_class="identity",
            normal_form_pretty="S K K",
        )
        events: list = []
        _start_probation(state, prop, 8.0, events)
        self.assertEqual(state.stats.proposal_classify_calls, before)

    def test_import_run_writes_checkpoint_without_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "legacy"
            src.mkdir()
            state = CognitiveState(seed=0)
            state.tick = 12
            state.run_commit = "b" * 40
            state.dirty_at_start = True
            limits = Limits(max_generated_size=7)
            store = SqliteStateStore(src)
            try:
                store.save(state, limits)
            finally:
                store.close()
            (src / "manifest.json").write_text(
                json.dumps({"source_commit": "b" * 40, "dirty": True}),
                encoding="utf-8",
            )
            dest = import_legacy_run(src, "pilot-E", exact_only=True, seed=0, root=Path(tmp))
            self.assertTrue((dest / "manifest.json").exists())
            self.assertFalse((dest / "state.sqlite").exists())
            man = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(man["source_commit"], "b" * 40)
            self.assertEqual(man["proposal_compute"], "unavailable")
            self.assertTrue((dest / "summary" / "abstractions.csv").exists())
            stats = (dest / "summary" / "stats.csv").read_text(encoding="utf-8")
            self.assertIn("unavailable", stats)
            run = json.loads((dest.parents[1] / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(run["arm"], "E")
            self.assertEqual(run["source_commit"], "b" * 40)

    def test_import_historical_preserves_source_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "legacy"
            src.mkdir()
            state = CognitiveState(seed=0)
            state.tick = 4
            limits = Limits(max_generated_size=7)
            store = SqliteStateStore(src)
            try:
                store.save(state, limits)
            finally:
                store.close()
            (src / "manifest.json").write_text(
                json.dumps(
                    {
                        "source_commit": "c" * 40,
                        "config_hash": "d" * 64,
                        "dirty": True,
                        "protocol": "experiment-v3",
                    }
                ),
                encoding="utf-8",
            )
            dest = import_legacy_run(
                src,
                "overnight",
                exact_only=False,
                seed=0,
                root=Path(tmp),
                protocol="experiment-v3",
            )
            man = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(man["source_commit"], "c" * 40)
            self.assertEqual(man["config_hash"], "d" * 64)
            self.assertEqual(man["protocol"], "experiment-v3")
            self.assertNotEqual(man["config"].get("protocol"), "experiment-v4")
            meta = (dest / "summary" / "meta.csv").read_text(encoding="utf-8")
            self.assertIn("experiment-v3", meta)
            self.assertNotIn("experiment-v4", meta)
