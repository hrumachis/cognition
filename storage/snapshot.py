"""Scientific checkpoint export.

Run checkpoints write manifest + decoded CSVs. SQLite copies are
optional forensics, not the default committed artifact.
"""

from __future__ import annotations

import csv
import json
import shutil
import sqlite3
from pathlib import Path

from cognition.protocol import PROTOCOL_VERSION
from cognition.proposal_model import ProposalModel
from cognition.state import CognitiveState
from core.limits import Limits
from core.schema import is_schema_pattern, n_schema_vars
from cognition.abstraction import archive_dl
from core.term import pretty, term_size
from storage.provenance import collect_provenance


def snapshot_dir(root: Path, protocol: str, tick: int) -> Path:
    return root / "experiments" / protocol / f"tick-{tick}"


def export_snapshot(
    state: CognitiveState,
    limits: Limits | None,
    sqlite_path: Path | None,
    dest: Path,
    notes: str = "",
    *,
    include_sqlite: bool = False,
    proposal_compute: str | None = None,
    protocol: str = PROTOCOL_VERSION,
) -> Path:
    """Write dest/{manifest.json,summary/*.csv}. SQLite is optional."""
    dest = Path(dest)
    summary = dest / "summary"
    summary.mkdir(parents=True, exist_ok=True)
    config = dict(state.run_config) if state.run_config else (
        collect_provenance(limits, state.seed).config if limits is not None else {}
    )
    commit = state.run_commit
    config_hash = state.run_config_hash
    source_hash = state.run_source_hash
    if (not commit or not config_hash) and limits is not None:
        prov = collect_provenance(limits, state.seed)
        commit = commit or prov.git_head
        config_hash = config_hash or prov.config_hash
        source_hash = source_hash or prov.source_hash
        if not config:
            config = dict(prov.config)

    if include_sqlite and sqlite_path is not None and sqlite_path.exists():
        shutil.copy2(sqlite_path, dest / "state.sqlite")
        _dump_sql(sqlite_path, dest / "state.sql")
        _export_raw_tables(sqlite_path, summary)

    manifest = {
        "protocol": protocol,
        "tick": state.tick,
        "version": state.version,
        "run_id": state.run_id,
        "source_commit": commit,
        "run_commit": commit,
        "git_head": commit,
        "source_hash": source_hash,
        "run_config_hash": config_hash,
        "dirty_at_start": state.dirty_at_start,
        "seed": state.seed,
        "config_hash": config_hash,
        "config": config,
        "promoted": len(state.library.promoted_items()),
        "probation": len(state.probation),
        "probation_trials": len(state.probation_log),
        "archive": len(state.archive),
        "behaviors": len(state.archive.behaviors),
        "notes": notes,
        "proposal_compute": proposal_compute,
    }
    (dest / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    _write_csv(
        summary / "meta.csv",
        [_meta_row(state, commit, config_hash, notes, protocol=protocol, source_hash=source_hash)],
    )
    _write_csv(summary / "abstractions.csv", _abstraction_rows(state))
    _write_csv(summary / "probation.csv", _live_probation_rows(state))
    _write_csv(summary / "probation_trials.csv", _trial_rows(state))
    _write_csv(summary / "predictor.csv", [_predictor_row(state)])
    _write_csv(summary / "predictor_counts.csv", _predictor_count_rows(state))
    _write_csv(summary / "proposal_model.csv", _proposal_model_rows(state.proposal_model))
    _write_csv(summary / "search.csv", [_search_row(state)])
    _write_csv(summary / "stats.csv", [_stats_row(state, proposal_compute=proposal_compute)])
    return dest


def _dump_sql(sqlite_path: Path, dest: Path) -> None:
    conn = sqlite3.connect(sqlite_path)
    try:
        dest.write_text("\n".join(conn.iterdump()) + "\n", encoding="utf-8")
    finally:
        conn.close()


def _export_raw_tables(sqlite_path: Path, summary: Path) -> None:
    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        wanted = (
            "meta",
            "abstractions",
            "abstraction_parents",
            "predictor_meta",
            "predictor_counts",
            "predictor_global",
            "library_meta",
            "search_state",
            "stats",
        )
        for name in wanted:
            if name not in tables:
                continue
            rows = conn.execute(f"SELECT * FROM {name}").fetchall()
            path = summary / f"raw_{name}.csv"
            if not rows:
                path.write_text("", encoding="utf-8")
                continue
            _write_csv(path, [dict(r) for r in rows])
    finally:
        conn.close()


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _meta_row(
    state: CognitiveState,
    commit: str,
    config_hash: str,
    notes: str,
    *,
    protocol: str = PROTOCOL_VERSION,
    source_hash: str = "",
) -> dict:
    return {
        "protocol": protocol,
        "tick": state.tick,
        "cognitive_version": state.version,
        "source_commit": commit,
        "git_head": commit,
        "source_hash": source_hash or state.run_source_hash,
        "dirty_at_start": state.dirty_at_start,
        "seed": state.seed,
        "config_hash": config_hash,
        "promoted": len(state.library.promoted_items()),
        "probation_live": len(state.probation),
        "probation_trials": len(state.probation_log),
        "archive": len(state.archive),
        "behaviors": len(state.archive.behaviors),
        "g0_size": state.search.g0.size,
        "g0_index": state.search.g0.index,
        "g0_emitted": state.search.g0_emitted,
        "g0_scanned": state.search.g0.scanned,
        "g0_skipped_seen": state.search.g0.skipped_seen,
        "g1_emitted": state.search.g1_emitted,
        "notes": notes,
        **_training_dl_fields(state),
    }


def _abstraction_rows(state: CognitiveState) -> list[dict]:
    rows = []
    for item in state.library.items.values():
        rows.append(
            {
                "id": item.id,
                "status": item.status,
                "kind": "schema" if is_schema_pattern(item.definition) else "exact",
                "n_schema_vars": n_schema_vars(item.definition),
                "definition": pretty(item.definition),
                "definition_size": item.definition_size,
                "parents": " ".join(item.parents),
                "depth": state.library.depth_of(item.id),
                "discovery_tick": item.discovery_tick,
                "discovery_context": item.discovery_context,
                "historical_dl_gain": item.dl_gain,
                "historical_occurrences": item.discovery_occurrences,
                "future_reuse": item.future_reuse,
                "g1_reuse": item.g1_reuse,
                "natural_future_reuse": item.natural_future_reuse,
                "heldout_reuse": item.heldout_reuse,
                "future_dl_gain": item.future_dl_gain,
                "behavior_class": item.behavior_class,
                "normal_form": item.normal_form_pretty,
            }
        )
    return rows


def _live_probation_rows(state: CognitiveState) -> list[dict]:
    rows = []
    for cand in state.probation:
        rows.append(
            {
                "id": cand.id,
                "kind": cand.kind,
                "n_schema_vars": n_schema_vars(cand.definition),
                "definition": pretty(cand.definition),
                "definition_size": cand.definition_size,
                "proposal_tick": cand.proposal_tick,
                "historical_dl_gain": cand.historical_dl_gain,
                "historical_occurrences": cand.historical_occurrences,
                "behaviors_seen": cand.behaviors_seen,
                "future_dl_saving": cand.future_dl_saving,
                "future_gains": " ".join(str(g) for g in cand.future_gains),
                "score": cand.score,
                "cost": cand.definition_cost,
                "helpful_uses": cand.helpful_uses,
                "helpful_programs": len(cand.helpful_programs),
                "helpful_contexts": " | ".join(cand.helpful_contexts),
                "base_version": cand.base_version,
                "behavior_class": cand.behavior_class,
                "model_p_useful_at_proposal": cand.model_p_useful,
                "model_expected_value": cand.model_expected_value,
                "historical_rank": cand.historical_rank,
                "model_rank": cand.model_rank,
                "selection": cand.selection,
            }
        )
    return rows


def _trial_rows(state: CognitiveState) -> list[dict]:
    rows = []
    for trial in state.probation_log:
        gains = trial.future_gains
        rows.append(
            {
                "id": trial.id,
                "kind": trial.kind,
                "n_schema_vars": n_schema_vars(trial.definition),
                "model_p_useful_at_proposal": trial.model_p_useful,
                "model_expected_value": trial.model_expected_value,
                "historical_rank": trial.historical_rank,
                "model_rank": trial.model_rank,
                "selection": trial.selection,
                "verdict": trial.verdict,
                "proposal_tick": trial.proposal_tick,
                "decided_tick": trial.decided_tick,
                "definition": pretty(trial.definition),
                "historical_dl_gain": trial.historical_dl_gain,
                "historical_occurrences": trial.historical_occurrences,
                "future_gains": " ".join(str(g) for g in gains),
                "future_dl_saving": sum(gains),
                "n_future_obs": len(gains),
                "cost": trial.cost,
                "score": trial.score,
                "helpful_programs": len(trial.helpful_programs),
                "helpful_uses": trial.helpful_uses,
                "helpful_contexts": " | ".join(trial.helpful_contexts),
                "base_version": trial.base_version,
                "base_ids": " ".join(trial.base_ids),
                "behavior_class": trial.behavior_class,
            }
        )
    return rows


def _predictor_row(state: CognitiveState) -> dict:
    pred = state.predictor
    return {
        "attempts": pred.attempts,
        "exact_correct": pred.exact_correct,
        "class_correct": pred.class_correct,
        "unknown": pred.unknown,
        "nll_count": pred.nll_count,
        "coverage": pred.coverage(),
        "mix_bits": pred.log_loss_bits,
        "raw_bits": pred.raw_log_loss_bits,
        "full_bits": pred.abs_log_loss_bits,
        "abs_bits": pred.abs_log_loss_bits,
        "schema_bits": pred.schema_log_loss_bits,
        "mix_raw": pred.mix_weights()[0],
        "mix_full": pred.mix_weights()[1],
        "mix_abs": pred.mix_weights()[1],
        "mix_schema": pred.mix_weights()[2],
        "log_loss_bits": pred.log_loss_bits,
        "majority_bits": pred.baseline_log_loss_bits,
        "head_bits": pred.head_log_loss_bits,
        "arity_bits": pred.arity_log_loss_bits,
        "bits_per_obs": pred.bits_per_obs(),
        "majority_bits_per_obs": pred.baseline_bits_per_obs(),
        "bits_ratio": pred.bits_ratio(),
    }


def _predictor_count_rows(state: CognitiveState) -> list[dict]:
    rows = []
    for spine, counter in sorted(state.predictor.table.items()):
        for klass, count in sorted(counter.items()):
            rows.append({"table": "spine", "key": spine, "class": klass, "count": count})
    for head, counter in sorted(state.predictor.head_table.items()):
        for klass, count in sorted(counter.items()):
            rows.append({"table": "head", "key": head, "class": klass, "count": count})
    for arity, counter in sorted(state.predictor.arity_table.items()):
        for klass, count in sorted(counter.items()):
            rows.append({"table": "arity", "key": arity, "class": klass, "count": count})
    for klass, count in sorted(state.predictor.global_counts.items()):
        rows.append({"table": "majority", "key": "", "class": klass, "count": count})
    return rows


def _search_row(state: CognitiveState) -> dict:
    g0 = state.search.g0
    return {
        "mode": state.search.mode,
        "active": state.search.active,
        "g0_size": g0.size,
        "g0_index": g0.index,
        "g0_max_size": g0.max_size,
        "g0_emitted": state.search.g0_emitted,
        "g0_scanned": g0.scanned,
        "g0_skipped_seen": g0.skipped_seen,
        "g1_emitted": state.search.g1_emitted,
        "g1_index": state.search.g1.index,
    }


def _training_dl_fields(state: CognitiveState) -> dict:
    outcomes = state.archive.outcome_terms()
    dl_y = sum(term_size(t) for t in outcomes) or 1
    dl_y_given_l = archive_dl(outcomes, state.library) if outcomes else 1
    return {
        "dl_y": dl_y,
        "dl_y_given_l": dl_y_given_l,
        "compression_ratio": round(dl_y / max(dl_y_given_l, 1), 4),
    }


def _stats_row(state: CognitiveState, proposal_compute: str | None = None) -> dict:
    s = state.stats
    row = {
        "ticks": s.ticks,
        "terms_executed": s.terms_executed,
        "computed_behaviors": s.computed_behaviors,
        "proposals_evaluated": s.proposals_evaluated,
        "probations_started": s.probations_started,
        "probations_failed": s.probations_failed,
        "macros_promoted": s.macros_promoted,
        "macros_retired": s.macros_retired,
        "abstractions_rejected": s.abstractions_rejected,
        "total_reduction_steps": s.total_reduction_steps,
        "rollbacks": s.rollbacks,
        "last_macro": s.last_macro,
        "last_macro_tick": s.last_macro_tick,
        "last_discovery": s.last_discovery,
        "last_discovery_tick": s.last_discovery_tick,
        "schema_candidates_considered": s.schema_candidates_considered,
        "schema_candidates_tested": s.schema_candidates_tested,
        "schema_probations": s.schema_probations,
        "schema_positive": s.schema_positive,
        "schema_promoted": s.schema_promoted,
        "exact_candidates_considered": s.exact_candidates_considered,
        "exact_candidates_tested": s.exact_candidates_tested,
        "exact_probations": s.exact_probations,
        "exact_positive": s.exact_positive,
        "exact_promoted": s.exact_promoted,
        "proposal_classify_calls": s.proposal_classify_calls,
        "proposal_classify_reduction_steps": s.proposal_classify_reduction_steps,
        "proposal_exact_score_calls": s.proposal_exact_score_calls,
        "proposal_exact_score_compressions": s.proposal_exact_score_compressions,
        "proposal_compute": s.proposal_compute,
        **_training_dl_fields(state),
    }
    if proposal_compute == "unavailable":
        for key in (
            "proposal_classify_calls",
            "proposal_classify_reduction_steps",
            "proposal_exact_score_calls",
            "proposal_exact_score_compressions",
            "proposal_compute",
        ):
            row[key] = "unavailable"
    return row


def _proposal_model_rows(model: ProposalModel) -> list[dict]:
    rows = [
        {
            "feature": "",
            "value": "",
            "n_trials": model.n_trials,
            "n_useful": model.n_useful,
            "p_useful": "",
            "n": "",
        }
    ]
    for feat, values in sorted(model.tables.items()):
        for val, counts in sorted(values.items()):
            useful = counts.get("useful", 0)
            total = useful + counts.get("useless", 0)
            p = (useful + 1.0) / (total + 2.0)
            rows.append(
                {
                    "feature": feat,
                    "value": val,
                    "n_trials": model.n_trials,
                    "n_useful": model.n_useful,
                    "p_useful": round(p, 6),
                    "n": total,
                }
            )
    return rows
