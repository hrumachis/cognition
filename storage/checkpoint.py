"""Atomic checkpoint and restore.

Schema 2 adds behaviors, G1 search state, and split reuse fields.
Schema 1 checkpoints still load; missing fields take defaults.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from cognition.library import Library
from cognition.predictor import Predictor
from cognition.probation import ProbationCandidate, ProbationTrial, extract_legacy_probation
from cognition.proposal_model import ProposalModel
from cognition.search import Search
from cognition.state import Archive, CognitiveState, Stats, VersionRecord
from core.limits import Limits


SCHEMA_VERSION = 2


class CheckpointStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "checkpoint.json"
        self.archive_path = self.directory / "archive.json"

    def exists(self) -> bool:
        return self.path.exists()

    def save(self, state: CognitiveState, limits: Limits | None = None) -> None:
        payload = {
            "schema_version": SCHEMA_VERSION,
            "tick": state.tick,
            "version": state.version,
            "seed": state.seed,
            "library": state.library.to_obj(),
            "probation": [c.to_obj() for c in state.probation],
            "probation_log": [t.to_obj() for t in state.probation_log],
            "predictor": state.predictor.to_obj(),
            "proposal_model": state.proposal_model.to_obj(),
            "search": state.search.snapshot(),
            "stats": state.stats.to_obj(),
            "history": [h.to_obj() for h in state.history],
            "prev_library": state.prev_library.to_obj() if state.prev_library else None,
            "library_snapshots": {
                "0": state.library_snapshots[0].to_obj()
            }
            if 0 in state.library_snapshots
            else {},
            "limits": _limits_obj(limits) if limits is not None else None,
            "run_commit": state.run_commit,
            "run_config_hash": state.run_config_hash,
            "run_config": state.run_config,
            "run_id": state.run_id,
            "dirty_at_start": state.dirty_at_start,
            "run_source_hash": state.run_source_hash,
            "run_dirty_paths": list(state.run_dirty_paths),
        }
        _atomic_write_json(self.path, payload)
        _atomic_write_json(self.archive_path, state.archive.to_obj())

    def load(self) -> CognitiveState:
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        schema = int(payload.get("schema_version", 0))
        if schema not in (1, 2):
            raise ValueError(f"unsupported checkpoint schema {schema}")
        library = Library.from_obj(payload["library"])
        state = CognitiveState(
            tick=int(payload["tick"]),
            version=int(payload["version"]),
            seed=int(payload.get("seed", 0)),
            schema_version=SCHEMA_VERSION,
            library=library,
            predictor=Predictor.from_obj(payload.get("predictor", {})),
            proposal_model=ProposalModel.from_obj(payload.get("proposal_model", {})),
            search=Search.restore(payload.get("search", {}), library),
            stats=Stats.from_obj(payload.get("stats", {})),
            history=[VersionRecord.from_obj(h) for h in payload.get("history", [])],
        )
        snaps = {}
        for key, raw in payload.get("library_snapshots", {}).items():
            snaps[int(key)] = Library.from_obj(raw)
        state.library_snapshots = snaps
        if payload.get("prev_library"):
            state.prev_library = Library.from_obj(payload["prev_library"])
        state.run_commit = str(payload.get("run_commit", "") or "")
        state.run_config_hash = str(payload.get("run_config_hash", "") or "")
        state.run_id = str(payload.get("run_id", "") or "")
        state.run_source_hash = str(payload.get("run_source_hash", "") or "")
        raw_paths = payload.get("run_dirty_paths") or []
        if isinstance(raw_paths, list):
            state.run_dirty_paths = [str(p) for p in raw_paths]
        raw_cfg = payload.get("run_config")
        if isinstance(raw_cfg, dict):
            state.run_config = dict(raw_cfg)
        if "dirty_at_start" in payload and payload["dirty_at_start"] is not None:
            state.dirty_at_start = bool(payload["dirty_at_start"])
        state.probation = [
            ProbationCandidate.from_obj(raw) for raw in payload.get("probation", [])
        ]
        if not state.probation:
            state.probation = extract_legacy_probation(state.library)
        state.probation_log = [
            ProbationTrial.from_obj(raw) for raw in payload.get("probation_log", [])
        ]
        if self.archive_path.exists():
            archive_obj = json.loads(self.archive_path.read_text(encoding="utf-8"))
            state.archive = Archive.from_obj(archive_obj)
        if not state.history:
            state.__post_init__()
        return state


def _limits_obj(limits: Limits) -> dict:
    return {
        "max_reductions": limits.max_reductions,
        "max_term_size": limits.max_term_size,
        "max_depth": limits.max_depth,
        "max_generated_size": limits.max_generated_size,
    }


def _atomic_write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    text = json.dumps(payload, indent=2, sort_keys=True)
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
