"""Scientific state fingerprint.

Used to prove implementation optimizations do not change the experiment.
Ignores storage metadata, flush timing, and wall-clock.
"""

from __future__ import annotations

import json

from cognition.state import CognitiveState
from core.term import pretty


def fingerprint(state: CognitiveState) -> dict:
    macros = []
    for item in sorted(state.library.items.values(), key=lambda a: a.id):
        macros.append(
            {
                "id": item.id,
                "definition": pretty(item.definition),
                "status": item.status,
                "dl_gain": item.dl_gain,
                "discovery_tick": item.discovery_tick,
                "discovery_occurrences": item.discovery_occurrences,
                "natural_future_reuse": item.natural_future_reuse,
                "heldout_reuse": item.heldout_reuse,
                "g1_reuse": item.g1_reuse,
                "behavior_class": item.behavior_class,
            }
        )
    entries = []
    for entry in sorted(state.archive.entries.values(), key=lambda e: (e.tick, e.term_hash)):
        entries.append(
            {
                "tick": entry.tick,
                "term": pretty(entry.term),
                "result": pretty(entry.result) if entry.result is not None else None,
                "status": entry.status,
                "steps": entry.steps,
                "generator": entry.generator,
            }
        )
    behaviors = []
    for beh in state.archive.behaviors:
        behaviors.append(
            {
                "tick": beh.tick,
                "applied": pretty(beh.applied),
                "outcome": pretty(beh.outcome),
                "steps": beh.steps,
                "status": beh.status,
                "class": beh.behavior_class,
                "generator": beh.generator,
            }
        )
    pred = state.predictor
    table = {k: dict(v) for k, v in sorted(pred.table.items())}
    probation = []
    for cand in sorted(state.probation, key=lambda c: c.id):
        probation.append(
            {
                "id": cand.id,
                "definition": pretty(cand.definition),
                "proposal_tick": cand.proposal_tick,
                "behaviors_seen": cand.behaviors_seen,
                "future_dl_saving": cand.future_dl_saving,
                "helpful_uses": cand.helpful_uses,
                "helpful_programs": list(cand.helpful_programs),
                "contexts": list(cand.helpful_contexts),
            }
        )
    return {
        "tick": state.tick,
        "version": state.version,
        "macros": macros,
        "probation": probation,
        "entries": entries,
        "behaviors": behaviors,
        "predictor": {
            "attempts": pred.attempts,
            "exact_correct": pred.exact_correct,
            "class_correct": pred.class_correct,
            "unknown": pred.unknown,
            "log_loss_bits": round(pred.log_loss_bits, 8),
            "baseline_log_loss_bits": round(pred.baseline_log_loss_bits, 8),
            "head_log_loss_bits": round(pred.head_log_loss_bits, 8),
            "arity_log_loss_bits": round(pred.arity_log_loss_bits, 8),
            "nll_count": pred.nll_count,
            "coverage": round(pred.coverage(), 8),
            "table": table,
        },
        "search": {
            "mode": state.search.mode,
            "g0_size": state.search.g0.size,
            "g0_index": state.search.g0.index,
            "g0_emitted": state.search.g0_emitted,
            "g1_emitted": state.search.g1_emitted,
        },
        "stats": {
            "terms_executed": state.stats.terms_executed,
            "total_reduction_steps": state.stats.total_reduction_steps,
            "probations_started": state.stats.probations_started,
            "probations_failed": state.stats.probations_failed,
            "abstractions_rejected": state.stats.abstractions_rejected,
            "macros_promoted": state.stats.macros_promoted,
            "macros_retired": state.stats.macros_retired,
            "macro_ticks": list(state.stats.macro_ticks),
            "discovery_ticks": list(state.stats.discovery_ticks),
        },
    }


def fingerprint_json(state: CognitiveState) -> str:
    return json.dumps(fingerprint(state), sort_keys=True, separators=(",", ":"))
