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
    return {
        "tick": state.tick,
        "version": state.version,
        "macros": macros,
        "entries": entries,
        "behaviors": behaviors,
        "predictor": {
            "attempts": pred.attempts,
            "exact_correct": pred.exact_correct,
            "class_correct": pred.class_correct,
            "unknown": pred.unknown,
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
            "abstractions_accepted": state.stats.abstractions_accepted,
            "abstractions_rejected": state.stats.abstractions_rejected,
            "abstractions_retired": state.stats.abstractions_retired,
            "promotions": state.stats.promotions,
            "macro_ticks": list(state.stats.macro_ticks),
            "discovery_ticks": list(state.stats.discovery_ticks),
        },
    }


def fingerprint_json(state: CognitiveState) -> str:
    return json.dumps(fingerprint(state), sort_keys=True, separators=(",", ":"))
