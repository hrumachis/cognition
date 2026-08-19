"""One experiment run = one directory.

experiments/<protocol>/runs/<run_id>/
    run.json                 frozen at start
    sessions.jsonl           runtime diagnostics
    live/                    mutable runtime (not committed)
    checkpoints/tick-N/      scientific artifacts (committed)
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from cognition.protocol import PROTOCOL_VERSION
from core.limits import Limits
from storage.provenance import canonical_config, collect_provenance, limits_from_config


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


def sessions_path(run_id: str, protocol: str = PROTOCOL_VERSION, root: Path | None = None) -> Path:
    return run_root(run_id, protocol, root) / "sessions.jsonl"


def arm_name(*, exact_only: bool) -> str:
    return "E" if exact_only else "P"


def infer_exact_only(run_id: str) -> bool:
    return run_id.endswith("-E") or run_id.endswith("-e") or run_id.lower().endswith("exact")


def sibling_run_id(run_id: str) -> str | None:
    if run_id.endswith("-P") or run_id.endswith("-p"):
        return run_id[:-1] + ("E" if run_id.endswith("-P") else "e")
    if run_id.endswith("-E") or run_id.endswith("-e"):
        return run_id[:-1] + ("P" if run_id.endswith("-E") else "p")
    return None


def write_run_json(
    path: Path,
    *,
    run_id: str,
    arm: str,
    state,
    limits: Limits,
    seed: int,
    protocol: str = PROTOCOL_VERSION,
    cpu_affinity: tuple[int, ...] = (),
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
        "git_head_at_start": state.run_commit,
        "source_commit": state.run_commit,
        "source_hash": state.run_source_hash,
        "dirty_at_start": state.dirty_at_start,
        "dirty_paths_at_start": list(state.run_dirty_paths),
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
        "runtime": {"cpu_affinity": list(cpu_affinity)},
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
    """Capture source/config once at run start. Never overwrite later."""
    if state.run_source_hash or (state.run_commit and state.run_config):
        return
    prov = collect_provenance(limits, seed)
    state.run_commit = prov.git_head
    state.run_source_hash = prov.source_hash
    state.run_config_hash = prov.config_hash
    state.run_config = dict(prov.config)
    state.dirty_at_start = prov.dirty
    state.run_dirty_paths = list(prov.dirty_paths)


def frozen_config_view(state) -> dict:
    if state.run_config:
        return dict(state.run_config)
    return {}


def append_session_event(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, sort_keys=True) + "\n")


def session_start_record(
    *,
    pid: int,
    cpu_affinity: tuple[int, ...],
    source_hash: str,
    start_tick: int,
) -> dict:
    return {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "pid": int(pid),
        "cpu_affinity": list(cpu_affinity),
        "source_hash": source_hash,
        "start_tick": int(start_tick),
    }


def session_end_record(*, pid: int, end_tick: int, reason: str) -> dict:
    return {
        "pid": int(pid),
        "end_tick": int(end_tick),
        "reason": reason,
        "ended_at": datetime.now(timezone.utc).isoformat(),
    }


@dataclass
class PairValidation:
    compatible: bool
    errors: list[str]
    warnings: list[str]
    protocol: str = ""
    source_hash: str = ""
    seed: int | None = None
    p_schemas: bool | None = None
    e_schemas: bool | None = None


def _run_payload(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _allow_schemas(payload: dict) -> bool | None:
    cfg = payload.get("config")
    if isinstance(cfg, dict) and "allow_schemas" in cfg:
        return bool(cfg["allow_schemas"])
    full = cfg.get("full") if isinstance(cfg, dict) else None
    reconstructed = limits_from_config(full if isinstance(full, dict) else None)
    if reconstructed is None:
        return None
    return bool(reconstructed.allow_schemas)


def validate_pair(
    run_a: str,
    run_b: str,
    *,
    protocol: str = PROTOCOL_VERSION,
    root: Path | None = None,
) -> PairValidation:
    errors: list[str] = []
    warnings: list[str] = []
    path_a = run_json_path(run_a, protocol=protocol, root=root)
    path_b = run_json_path(run_b, protocol=protocol, root=root)
    if not path_a.exists():
        errors.append(f"missing run.json for {run_a}")
    if not path_b.exists():
        errors.append(f"missing run.json for {run_b}")
    if errors:
        return PairValidation(False, errors, warnings)

    a = _run_payload(path_a)
    b = _run_payload(path_b)
    proto_a = str(a.get("protocol", ""))
    proto_b = str(b.get("protocol", ""))
    if proto_a != proto_b:
        errors.append(f"protocol mismatch: {run_a}={proto_a} {run_b}={proto_b}")
    src_a = str(a.get("source_hash") or "")
    src_b = str(b.get("source_hash") or "")
    if not src_a or not src_b:
        head_a = str(a.get("git_head_at_start") or a.get("source_commit") or "")
        head_b = str(b.get("git_head_at_start") or b.get("source_commit") or "")
        if head_a and head_b and head_a != head_b:
            errors.append(f"legacy git head mismatch: {run_a}={head_a} {run_b}={head_b}")
        elif src_a != src_b:
            errors.append(f"source_hash mismatch: {run_a}={src_a} {run_b}={src_b}")
        else:
            warnings.append("one or both runs lack source_hash; compared git head")
    elif src_a != src_b:
        errors.append(f"source_hash mismatch: {run_a}={src_a} {run_b}={src_b}")
    seed_a = int(a.get("seed", 0))
    seed_b = int(b.get("seed", 0))
    if seed_a != seed_b:
        errors.append(f"seed mismatch: {run_a}={seed_a} {run_b}={seed_b}")
    schemas_a = _allow_schemas(a)
    schemas_b = _allow_schemas(b)
    names = {run_a: schemas_a, run_b: schemas_b}
    p_schemas = None
    e_schemas = None
    for name, value in names.items():
        if name.endswith("-P") or name.endswith("-p"):
            p_schemas = value
        elif name.endswith("-E") or name.endswith("-e"):
            e_schemas = value
    if p_schemas is True and e_schemas is False:
        pass
    elif p_schemas is not None and e_schemas is not None and p_schemas == e_schemas:
        warnings.append(
            f"allow_schemas is {p_schemas} on both arms; expected P=true E=false"
        )
    return PairValidation(
        compatible=not errors,
        errors=errors,
        warnings=warnings,
        protocol=proto_a or proto_b,
        source_hash=src_a or src_b,
        seed=seed_a,
        p_schemas=p_schemas,
        e_schemas=e_schemas,
    )


def format_pair_validation(result: PairValidation) -> str:
    status = "PASS" if result.compatible else "FAIL"
    lines = [
        f"pair validation: {status}",
        f"protocol: {result.protocol}",
        f"source_hash: {result.source_hash}",
        f"seed: {result.seed}",
        f"P schemas: {result.p_schemas}",
        f"E schemas: {result.e_schemas}",
    ]
    for err in result.errors:
        lines.append(f"error: {err}")
    for warn in result.warnings:
        lines.append(f"warning: {warn}")
    return "\n".join(lines)
