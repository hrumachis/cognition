"""Experimental provenance. Storage-side so cognition stays process-free.

Git HEAD is archival metadata. Scientific identity is
(source_hash, config_hash, seed). Working-tree dirtiness is diagnostic only.
"""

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

SOURCE_ROOT_FILES = ("main.py",)
SOURCE_DIRS = ("cognition", "core", "storage")
V3_PRIOR_PATH = Path("experiments") / "experiment-v3" / "proposal_prior.json"


@dataclass(frozen=True)
class Provenance:
    protocol: str
    git_head: str
    source_hash: str
    dirty: bool
    dirty_paths: tuple[str, ...]
    seed: int
    config: dict
    config_hash: str

    @property
    def commit(self) -> str:
        return self.git_head

    def to_obj(self) -> dict:
        return {
            "protocol": self.protocol,
            "git_head": self.git_head,
            "commit": self.git_head,
            "source_hash": self.source_hash,
            "dirty": self.dirty,
            "dirty_paths": list(self.dirty_paths),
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
    parts = path.replace("\\", "/").split("/")
    if len(parts) < 5 or parts[0] != "experiments" or parts[2] != "runs":
        return False
    if len(parts) == 5 and parts[4] == "run.json":
        return True
    return len(parts) >= 5 and parts[4] == "checkpoints"


def git_dirty_paths(root: Path | None = None) -> tuple[str, ...]:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root or repo_root(),
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if out.returncode != 0:
            return ("<git-status-failed>",)
        paths: list[str] = []
        seen: set[str] = set()
        for line in out.stdout.splitlines():
            for path in porcelain_paths(line):
                if path and path not in seen:
                    seen.add(path)
                    paths.append(path)
        return tuple(paths)
    except (OSError, subprocess.SubprocessError):
        return ("<git-unavailable>",)


def is_dirty() -> bool:
    return bool(git_dirty_paths())


def source_files(root: Path | None = None) -> list[Path]:
    root = root if root is not None else repo_root()
    files: list[Path] = [root / name for name in SOURCE_ROOT_FILES]
    for dirname in SOURCE_DIRS:
        base = root / dirname
        if not base.is_dir():
            continue
        for path in base.rglob("*.py"):
            if "__pycache__" in path.parts:
                continue
            files.append(path)
    prior = root / V3_PRIOR_PATH
    if prior.is_file():
        files.append(prior)
    return sorted(
        (p for p in files if p.is_file()),
        key=lambda p: p.relative_to(root).as_posix(),
    )


def source_tree_hash(root: Path | None = None) -> str:
    root = root if root is not None else repo_root()
    digest = hashlib.sha256()
    for path in source_files(root):
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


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
    dirty_paths = git_dirty_paths()
    return Provenance(
        protocol=PROTOCOL_VERSION,
        git_head=full_sha(),
        source_hash=source_tree_hash(),
        dirty=bool(dirty_paths),
        dirty_paths=dirty_paths,
        seed=int(seed),
        config=cfg,
        config_hash=config_hash(cfg),
    )


def refuse_if_official(official: bool, provenance: Provenance) -> str | None:
    """Official no longer refuses a dirty tree. Kept for call-site compatibility."""
    del official, provenance
    return None
