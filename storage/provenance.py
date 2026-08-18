"""Experimental provenance. Storage-side so cognition stays process-free."""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from cognition.protocol import (
    HOLDOUT_N,
    HOLDOUT_SALT,
    HOLDOUT_SIZE,
    OFFICIAL_G0_MAX_SIZE,
    PROTOCOL_VERSION,
    SIZE11_RAW_TERM_COUNT,
    SIZE13_RAW_TERM_COUNT,
)
from core.limits import (
    BIND_COST,
    MIN_ABSTRACTION_SIZE,
    MIN_DL_GAIN,
    MIN_OCCURRENCES,
    Limits,
)


@dataclass(frozen=True)
class Provenance:
    protocol: str
    commit: str
    dirty: bool
    seed: int
    config: dict
    config_hash: str

    def to_obj(self) -> dict:
        return {
            "protocol": self.protocol,
            "commit": self.commit,
            "dirty": self.dirty,
            "seed": self.seed,
            "config": self.config,
            "config_hash": self.config_hash,
        }


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def full_sha() -> str:
    try:
        git = repo_root() / ".git"
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
        if head.startswith("ref:"):
            ref = head.split(" ", 1)[1].strip()
            sha = (git / ref).read_text(encoding="utf-8").strip()
        else:
            sha = head
        return sha if len(sha) >= 40 else sha
    except OSError:
        return ""


def _unquote_porcelain_path(path: str) -> str:
    path = path.strip()
    if len(path) >= 2 and path[0] == '"' and path[-1] == '"':
        path = path[1:-1].encode("utf-8").decode("unicode_escape")
    return path.replace("\\", "/")


def porcelain_paths(line: str) -> list[str]:
    """Extract path(s) from one `git status --porcelain` line."""
    if not line or len(line) < 4:
        return []
    rest = line[3:]
    if " -> " in rest:
        src, dst = rest.split(" -> ", 1)
        return [_unquote_porcelain_path(src), _unquote_porcelain_path(dst)]
    return [_unquote_porcelain_path(rest)]


def is_generated_run_artifact(path: str) -> bool:
    """Tracked experiment outputs that official runs are allowed to create.

    experiments/*/runs/*/run.json
    experiments/*/runs/*/checkpoints/**
    """
    parts = path.replace("\\", "/").split("/")
    if len(parts) < 5 or parts[0] != "experiments" or parts[2] != "runs":
        return False
    if len(parts) == 5 and parts[4] == "run.json":
        return True
    return len(parts) >= 5 and parts[4] == "checkpoints"


def dirty_from_porcelain(text: str) -> bool:
    for line in text.splitlines():
        if not line.strip():
            continue
        for path in porcelain_paths(line):
            if path and not is_generated_run_artifact(path):
                return True
    return False


def is_dirty() -> bool:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_root(),
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if out.returncode != 0:
            return True
        return dirty_from_porcelain(out.stdout)
    except (OSError, subprocess.SubprocessError):
        return True


def limits_from_config(config: dict | None) -> Limits | None:
    if not isinstance(config, dict):
        return None
    raw = config.get("limits")
    if not isinstance(raw, dict):
        return None
    allowed = {f.name for f in fields(Limits)}
    kwargs = {k: v for k, v in raw.items() if k in allowed}
    try:
        return Limits(**kwargs)
    except TypeError:
        return None


def canonical_config(limits: Limits, seed: int) -> dict:
    return {
        "protocol": PROTOCOL_VERSION,
        "seed": int(seed),
        "size11_raw_term_count": SIZE11_RAW_TERM_COUNT,
        "size13_raw_term_count": SIZE13_RAW_TERM_COUNT,
        "official_training_max_size": OFFICIAL_G0_MAX_SIZE,
        "holdout_size": HOLDOUT_SIZE,
        "holdout_n": HOLDOUT_N,
        "holdout_salt": HOLDOUT_SALT,
        "bind_cost": BIND_COST,
        "min_abstraction_size": MIN_ABSTRACTION_SIZE,
        "min_occurrences": MIN_OCCURRENCES,
        "min_dl_gain": MIN_DL_GAIN,
        "limits": asdict(limits),
    }


def config_hash(config: dict) -> str:
    blob = json.dumps(config, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def collect_provenance(limits: Limits, seed: int = 0) -> Provenance:
    cfg = canonical_config(limits, seed)
    return Provenance(
        protocol=PROTOCOL_VERSION,
        commit=full_sha(),
        dirty=is_dirty(),
        seed=int(seed),
        config=cfg,
        config_hash=config_hash(cfg),
    )


def refuse_if_official(official: bool, provenance: Provenance) -> str | None:
    if official and provenance.dirty:
        return (
            "official run refused: working tree is dirty. "
            "commit or stash changes, or omit --official"
        )
    if official and len(provenance.commit) < 40:
        return "official run refused: could not read a full 40-character commit SHA"
    return None
