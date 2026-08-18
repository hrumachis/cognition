"""Experiment protocol identifiers.

v1 is historical. Official claims use experiment-v2.
"""

from __future__ import annotations

from pathlib import Path

PROTOCOL_VERSION = "experiment-v2"
# Tick that finishes the size-ordered {S,K} enumerator through size 11.
SIZE11_TICK = 3238
# Training-trajectory diagnostics only — not confirmatory evidence.
EVAL_POINTS = (500, 1000, 2000, SIZE11_TICK)

# Predeclared unseen confirmation: 512 of the 16,896 size-13 SK terms.
HOLDOUT_SIZE = 13
HOLDOUT_N = 512
HOLDOUT_SALT = "experiment-v2-size13-holdout-v1"


def source_commit() -> str:
    """Full SHA if available, else short. Prefer storage.provenance.full_sha()."""
    try:
        here = Path(__file__).resolve()
        root = here.parents[1]
        head = (root / ".git" / "HEAD").read_text(encoding="utf-8").strip()
        if head.startswith("ref:"):
            ref = head.split(" ", 1)[1].strip()
            sha = (root / ".git" / ref).read_text(encoding="utf-8").strip()
        else:
            sha = head
        return sha
    except OSError:
        return ""
