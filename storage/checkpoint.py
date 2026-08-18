"""Atomic checkpoint and restore.

A checkpoint is a JSON document plus the archive. Writes go to a
temp file and are replaced into place so a crash cannot leave a
half-written checkpoint as the only copy.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from cognition.library import Library
from cognition.predictor import Predictor
from cognition.search import Search
from cognition.state import Archive, CognitiveState, Stats, VersionRecord
from core.limits import Limits


SCHEMA_VERSION = 1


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
            "predictor": state.predictor.to_obj(),
            "search": state.search.snapshot(),
            "stats": state.stats.to_obj(),
            "history": [h.to_obj() for h in state.history],
            "library_snapshots": {
                str(k): lib.to_obj() for k, lib in state.library_snapshots.items()
            },
            "limits": _limits_obj(limits) if limits is not None else None,
        }
        _atomic_write_json(self.path, payload)
        _atomic_write_json(self.archive_path, state.archive.to_obj())

    def load(self) -> CognitiveState:
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        if int(payload.get("schema_version", 0)) != SCHEMA_VERSION:
            raise ValueError(
                f"unsupported checkpoint schema {payload.get('schema_version')}"
            )
        state = CognitiveState(
            tick=int(payload["tick"]),
            version=int(payload["version"]),
            seed=int(payload.get("seed", 0)),
            schema_version=SCHEMA_VERSION,
            library=Library.from_obj(payload["library"]),
            predictor=Predictor.from_obj(payload["predictor"]),
            search=Search.restore(payload["search"]),
            stats=Stats.from_obj(payload["stats"]),
            history=[VersionRecord.from_obj(h) for h in payload.get("history", [])],
        )
        snaps = {}
        for key, raw in payload.get("library_snapshots", {}).items():
            snaps[int(key)] = Library.from_obj(raw)
        state.library_snapshots = snaps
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
