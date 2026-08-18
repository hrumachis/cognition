"""Experiment protocol identifiers.

v1/v2 are historical. Official claims use experiment-v3.
"""

from __future__ import annotations

from pathlib import Path

PROTOCOL_VERSION = "experiment-v3"
# Number of raw {S,K} terms through size 11. Not equal to emitted ticks:
# probe-applied programs can already be in seen_keys and are skipped.
SIZE11_RAW_TERM_COUNT = 3238
SIZE11_TICK = SIZE11_RAW_TERM_COUNT  # historical alias
OFFICIAL_G0_MAX_SIZE = 11
# Training-trajectory diagnostics. Completion snapshot is separate.
EVAL_POINTS = (500, 1000, 2000)

# v2 holdout was inspected during development. v3 uses a new salt and
# excludes size-13 terms reachable by probing a size≤11 G0 program.
HOLDOUT_SIZE = 13
HOLDOUT_N = 512
HOLDOUT_SALT_V2 = "experiment-v2-size13-holdout-v1"
HOLDOUT_SALT = "experiment-v3-size13-holdout-v1"
HOLDOUT_CONTROL_REPLICATES = 20


def official_training_complete(state) -> bool:
    """True iff official G0 (max size 11) has walked every remaining term."""
    g0 = state.search.g0
    return int(getattr(g0, "max_size", 0)) == OFFICIAL_G0_MAX_SIZE and bool(g0.exhausted())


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
