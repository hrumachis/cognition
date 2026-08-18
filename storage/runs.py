"""One experiment run = one directory.

experiments/<protocol>/runs/<run_id>/
    run.json                 frozen at start
    live/                    mutable runtime (not committed)
    checkpoints/tick-N/      scientific artifacts (committed)
"""

from __future__ import annotations

import json
from pathlib import Path

from cognition.protocol import PROTOCOL_VERSION
from core.limits import Limits
from storage.provenance import canonical_config, collect_provenance


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def run_root(run_id: str, protocol: str = PROTOCOL_VERSION, root: Path | None = None) -> Path:
    base = root if root is not None else repo_root()
    return base / "experiments" / protocol / "runs" / run_id


def live_dir(run_id: str, protocol: str = PROTOCOL_VERSION, root: Path | None = None) -> Path:
    return run_root(run_id, protocol, root) / "live"


def checkpoint_dir(
    run_id: str,
    tick: int,
    protocol: str = PROTOCOL_VERSION,
    root: Path | None = None,
) -> Path:
    return run_root(run_id, protocol, root) / "checkpoints" / f"tick-{tick}"


def run_json_path(run_id: str, protocol: str = PROTOCOL_VERSION, root: Path | None = None) -> Path:
    return run_root(run_id, protocol, root) / "run.json"


def arm_name(*, exact_only: bool) -> str:
    return "E" if exact_only else "P"


def infer_exact_only(run_id: str) -> bool:
    return run_id.endswith("-E") or run_id.endswith("-e") or run_id.lower().endswith("exact")


def write_run_json(
    path: Path,
    *,
    run_id: str,
    arm: str,
    state,
    limits: Limits,
    seed: int,
    protocol: str = PROTOCOL_VERSION,
) -> dict:
    """Create run.json once. Existing start fields are never rewritten."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    config = dict(state.run_config) if state.run_config else canonical_config(limits, seed)
    limits_cfg = config.get("limits") if isinstance(config.get("limits"), dict) else {}
    payload = {
        "protocol": protocol,
        "run_id": run_id,
        "arm": arm,
        "source_commit": state.run_commit,
        "dirty_at_start": state.dirty_at_start,
        "seed": seed,
        "config_hash": state.run_config_hash,
        "config": {
            "allow_schemas": bool(
                limits_cfg.get("allow_schemas", getattr(limits, "allow_schemas", True))
            ),
            "use_v3_prior": bool(
                limits_cfg.get("use_v3_prior", getattr(limits, "use_v3_prior", False))
            ),
            "max_generated_size": int(
                limits_cfg.get("max_generated_size", limits.max_generated_size)
            ),
            "full": config,
        },
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def update_run_end(path: Path, tick: int, complete: bool = False) -> None:
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    data["end_tick"] = int(tick)
    data["complete"] = bool(complete)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def freeze_run_identity(state, limits: Limits, seed: int) -> None:
    """Capture commit/config once at run start. Never overwrite later."""
    if state.run_commit and state.run_config:
        return
    prov = collect_provenance(limits, seed)
    if not state.run_commit:
        state.run_commit = prov.commit
        state.run_config_hash = prov.config_hash
        state.run_config = dict(prov.config)
        state.dirty_at_start = prov.dirty
    elif not state.run_config:
        state.run_config = dict(prov.config)
        if not state.run_config_hash:
            state.run_config_hash = prov.config_hash


def frozen_config_view(state) -> dict:
    if state.run_config:
        return dict(state.run_config)
    return {}
