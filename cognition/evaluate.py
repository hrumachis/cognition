"""Immutable held-out evaluation. Never writes the source checkpoint."""

from __future__ import annotations

import copy
from dataclasses import dataclass

from cognition.abstraction import archive_dl
from cognition.ablation import library_random_matched, library_shuffled
from cognition.evolution import cognitive_step
from cognition.library import Library
from cognition.protocol import PROTOCOL_VERSION, source_commit
from cognition.state import CognitiveState
from core.limits import Limits
from core.term import term_size


@dataclass
class EvalReport:
    protocol: str
    source_commit: str
    freeze_tick: int
    budget: int
    emitted: int
    promoted: int
    dl_y: int
    dl_y_given_l: int
    dl_y_given_empty: int
    dl_y_given_random: int
    dl_y_given_shuffled: int
    novel_computed: int
    novel_nontrivial: int


def evaluate_future(
    frozen: CognitiveState,
    budget: int,
    limits: Limits | None = None,
    seed: int = 0,
) -> EvalReport:
    """Run a G0 held-out block on a clone. The input state is not mutated."""
    limits = limits or Limits()
    state = copy.deepcopy(frozen)
    state.search.mode = "g0"
    state.heldout = True
    frozen_tick = frozen.tick
    eval_limits = Limits(
        max_reductions=limits.max_reductions,
        max_term_size=limits.max_term_size,
        max_depth=limits.max_depth,
        max_generated_size=limits.max_generated_size,
        max_output_size=limits.max_output_size,
        propose_every=10**9,
        retire_every=0,
        checkpoint_every=10**9,
    )
    emitted = 0
    attempts = 0
    cap = max(budget * 20, budget)
    while emitted < budget and attempts < cap:
        attempts += 1
        result = cognitive_step(state, eval_limits, allow_promote=False)
        if result.display.get("exhausted"):
            if state.search.exhausted(state.library):
                break
            continue
        emitted += 1

    new_behs = [b for b in state.archive.behaviors if b.tick > frozen_tick]
    outcomes = [b.outcome for b in new_behs if b.steps > 0]
    dl_y = sum(term_size(t) for t in outcomes)
    empty = Library()
    random_lib = library_random_matched(frozen.library, seed + 11)
    shuffled_lib = library_shuffled(frozen.library, seed + 12)
    novel_computed = [b for b in new_behs if b.computed]
    novel_nontrivial = [b for b in novel_computed if b.nontrivial]
    return EvalReport(
        protocol=PROTOCOL_VERSION,
        source_commit=source_commit(),
        freeze_tick=frozen_tick,
        budget=budget,
        emitted=emitted,
        promoted=len(frozen.library.promoted_items()),
        dl_y=dl_y,
        dl_y_given_l=archive_dl(outcomes, frozen.library) if outcomes else 0,
        dl_y_given_empty=archive_dl(outcomes, empty) if outcomes else 0,
        dl_y_given_random=archive_dl(outcomes, random_lib) if outcomes else 0,
        dl_y_given_shuffled=archive_dl(outcomes, shuffled_lib) if outcomes else 0,
        novel_computed=len(novel_computed),
        novel_nontrivial=len(novel_nontrivial),
    )


def format_eval(report: EvalReport) -> str:
    lines = [
        f"eval protocol={report.protocol} commit={report.source_commit} "
        f"freeze={report.freeze_tick} budget={report.budget} emitted={report.emitted} "
        f"promoted={report.promoted}  (source checkpoint not modified)",
        f"DL(Y_future)          {report.dl_y}",
        f"DL(Y|L_T)             {report.dl_y_given_l}",
        f"DL(Y|empty)           {report.dl_y_given_empty}",
        f"DL(Y|random)          {report.dl_y_given_random}",
        f"DL(Y|shuffled)        {report.dl_y_given_shuffled}",
        f"novel computed        {report.novel_computed}",
        f"novel nontrivial      {report.novel_nontrivial}",
    ]
    return "\n".join(lines)
