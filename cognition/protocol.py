"""Experiment protocol identifiers.

v1/v2/v3 are historical. Official claims use experiment-v4.
"""

from __future__ import annotations

from pathlib import Path

PROTOCOL_VERSION = "experiment-v4"
# Number of raw {S,K} terms through size 11. Not equal to emitted ticks:
# probe-applied programs can already be in seen_keys and are skipped.
SIZE11_RAW_TERM_COUNT = 3238
SIZE11_TICK = SIZE11_RAW_TERM_COUNT  # historical alias
# 3238 through size 11 plus 16896 size-13 terms.
SIZE13_RAW_TERM_COUNT = 20134
OFFICIAL_G0_MAX_SIZE = 13
# Training-trajectory diagnostics. Completion snapshot is separate.
EVAL_POINTS = (500, 1000, 2000, 5000, 10000)

# v3 holdout was inspected. v4 trains through size 13 and confirms on
# size-15 terms that are not probe-reachable from a size≤13 program.
HOLDOUT_SIZE = 15
HOLDOUT_N = 512
HOLDOUT_SALT_V2 = "experiment-v2-size13-holdout-v1"
HOLDOUT_SALT_V3 = "experiment-v3-size13-holdout-v1"
HOLDOUT_SALT = "experiment-v4-size15-holdout-v1"
HOLDOUT_CONTROL_REPLICATES = 20


def official_training_complete(state) -> bool:
    """True iff official G0 (max size 13) has walked every remaining term."""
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
