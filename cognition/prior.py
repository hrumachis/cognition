"""Replay historical probation trials into a fresh ProposalModel.

v4 starts from the same frozen M0 for Arm E and Arm P. The prior is
feature records extracted from the v3 overnight probation log — not
hard-coded rules such as ``novel = bad``.
"""

from __future__ import annotations

import json
from pathlib import Path

from cognition.proposal_model import (
    ProposalModel,
    depth_bucket,
    gain_bucket,
    occ_bucket,
    size_bucket,
)
from cognition.probation import ProbationTrial
from core.schema import is_schema_pattern
from core.term import referenced_names, term_size


PRIOR_RELATIVE = Path("experiments") / "experiment-v3" / "proposal_prior.json"


def prior_path() -> Path:
    return Path(__file__).resolve().parents[1] / PRIOR_RELATIVE


def trial_feature_record(trial: ProbationTrial) -> dict:
    parents = referenced_names(trial.definition)
    return {
        "size": term_size(trial.definition),
        "occurrences": trial.historical_occurrences,
        "historical_gain": trial.historical_dl_gain,
        "behavior_class": trial.behavior_class or "unknown",
        "learned": "1" if parents else "0",
        "depth": 2 if parents else 1,
        "kind": "schema" if is_schema_pattern(trial.definition) else "exact",
        "score": trial.score,
    }


def seed_proposal_model(model: ProposalModel, records: list[dict]) -> int:
    """Update ``model`` from compact trial records. Returns how many were used."""
    n = 0
    for rec in records:
        feats = {
            "size": size_bucket(int(rec.get("size", 5))),
            "occ": occ_bucket(int(rec.get("occurrences", 4))),
            "gain": gain_bucket(float(rec.get("historical_gain", 0.0))),
            "class": str(rec.get("behavior_class") or "unknown"),
            "learned": "1" if str(rec.get("learned", "0")) == "1" else "0",
            "depth": depth_bucket(int(rec.get("depth", 1))),
            "kind": "schema" if rec.get("kind") == "schema" else "exact",
        }
        score = float(rec.get("score", 0.0))
        model.observe(feats, score > 0, score)
        n += 1
    return n


def load_v3_prior_records(path: Path | None = None) -> list[dict]:
    dest = path or prior_path()
    if not dest.exists():
        return []
    data = json.loads(dest.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return list(data.get("records", []))
    return list(data)


def apply_v3_prior(model: ProposalModel) -> int:
    if model.n_trials > 0:
        return 0
    return seed_proposal_model(model, load_v3_prior_records())


def extract_prior_from_sqlite(sqlite_path: Path, dest: Path | None = None) -> int:
    """Build the committed prior file from a v3 checkpoint."""
    import sqlite3

    from cognition.probation import ProbationTrial

    conn = sqlite3.connect(sqlite_path)
    try:
        rows = conn.execute("SELECT blob FROM probation_log ORDER BY seq").fetchall()
    finally:
        conn.close()
    records = []
    for (blob,) in rows:
        trial = ProbationTrial.from_obj(json.loads(blob))
        records.append(trial_feature_record(trial))
    out = dest or prior_path()
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": str(sqlite_path),
        "n": len(records),
        "label": "experiment-v3-overnight",
        "records": records,
    }
    out.write_text(json.dumps(payload, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    return len(records)
