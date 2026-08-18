"""Immutable held-out evaluation. Never writes the source checkpoint."""

from __future__ import annotations

import copy
from dataclasses import dataclass

from cognition.abstraction import archive_dl
from cognition.ablation import library_random_matched, library_rejected_matched, library_shuffled
from cognition.behavior import PROBE_GROUPS, apply_args, classify_outcome
from cognition.evolution import cognitive_step
from cognition.holdout import select_holdout
from cognition.library import Library
from cognition.predictor import Predictor
from cognition.protocol import HOLDOUT_N, PROTOCOL_VERSION, SIZE11_TICK
from cognition.state import CognitiveState
from core.limits import Limits
from core.reducer import reduce_term
from core.term import expand_references, term_size
from storage.objects import content_hash
from storage.provenance import collect_provenance


@dataclass
class EvalReport:
    protocol: str
    source_commit: str
    dirty: bool
    config_hash: str
    freeze_tick: int
    budget: int
    emitted: int
    promoted: int
    dl_y: int
    dl_y_given_l: int
    dl_y_given_empty: int
    dl_y_given_random: int
    dl_y_given_rejected: int
    dl_y_given_shuffled: int
    computed: int
    nontrivial: int
    novel_computed: int
    novel_nontrivial: int
    frozen_bits: float
    frozen_majority_bits: float
    prequential_bits: float
    prequential_majority_bits: float
    label: str


@dataclass
class ConfirmReport:
    protocol: str
    source_commit: str
    dirty: bool
    config_hash: str
    freeze_tick: int
    holdout_n: int
    promoted: int
    dl_y: int
    dl_y_given_l: int
    dl_y_given_empty: int
    dl_y_given_random: int
    dl_y_given_rejected: int
    computed: int
    nontrivial: int
    frozen_bits: float
    frozen_majority_bits: float
    prequential_bits: float
    prequential_majority_bits: float
    training_complete: bool


def evaluate_future(
    frozen: CognitiveState,
    budget: int,
    limits: Limits | None = None,
    seed: int = 0,
) -> EvalReport:
    """Training-trajectory diagnostic: next G0 block, learning frozen."""
    limits = limits or Limits()
    provenance = collect_provenance(limits, seed)
    state = copy.deepcopy(frozen)
    state.search.mode = "g0"
    state.heldout = True
    frozen_tick = frozen.tick
    freeze_applied = set(frozen.archive.behavior_hashes)
    pred_frozen = copy.deepcopy(frozen.predictor)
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
    computed = [b for b in new_behs if b.computed]
    nontrivial = [b for b in computed if b.nontrivial]
    novel_computed = [b for b in computed if content_hash(b.applied) not in freeze_applied]
    novel_nontrivial = [b for b in novel_computed if b.nontrivial]
    outcomes = [b.outcome for b in new_behs if b.steps > 0]
    dls = _h1_dls(outcomes, frozen, seed)
    _score_frozen(pred_frozen, new_behs, frozen.library)
    return EvalReport(
        protocol=PROTOCOL_VERSION,
        source_commit=provenance.commit,
        dirty=provenance.dirty,
        config_hash=provenance.config_hash,
        freeze_tick=frozen_tick,
        budget=budget,
        emitted=emitted,
        promoted=len(frozen.library.promoted_items()),
        dl_y=dls["y"],
        dl_y_given_l=dls["real"],
        dl_y_given_empty=dls["empty"],
        dl_y_given_random=dls["random"],
        dl_y_given_rejected=dls["rejected"],
        dl_y_given_shuffled=dls["shuffled"],
        computed=len(computed),
        nontrivial=len(nontrivial),
        novel_computed=len(novel_computed),
        novel_nontrivial=len(novel_nontrivial),
        frozen_bits=pred_frozen.log_loss_bits - frozen.predictor.log_loss_bits,
        frozen_majority_bits=pred_frozen.baseline_log_loss_bits
        - frozen.predictor.baseline_log_loss_bits,
        prequential_bits=state.predictor.log_loss_bits - frozen.predictor.log_loss_bits,
        prequential_majority_bits=state.predictor.baseline_log_loss_bits
        - frozen.predictor.baseline_log_loss_bits,
        label="training-diagnostic",
    )


def evaluate_holdout(
    frozen: CognitiveState,
    limits: Limits | None = None,
    seed: int = 0,
) -> ConfirmReport:
    """Primary confirmation: predeclared size-13 sample. Does not mutate frozen."""
    limits = limits or Limits()
    provenance = collect_provenance(limits, seed)
    pred_frozen = copy.deepcopy(frozen.predictor)
    pred_preq = copy.deepcopy(frozen.predictor)
    lookup = frozen.library.lookup
    terms = select_holdout()
    behaviors = []
    for i, program in enumerate(terms):
        behaviors.extend(
            _probe_once(
                program,
                lookup,
                limits,
                tick=frozen.tick + 1 + i,
                pred_frozen=pred_frozen,
                pred_preq=pred_preq,
                library=frozen.library,
            )
        )
    outcomes = [b.outcome for b in behaviors if b.steps > 0]
    dls = _h1_dls(outcomes, frozen, seed)
    computed = [b for b in behaviors if b.computed]
    return ConfirmReport(
        protocol=PROTOCOL_VERSION,
        source_commit=provenance.commit,
        dirty=provenance.dirty,
        config_hash=provenance.config_hash,
        freeze_tick=frozen.tick,
        holdout_n=HOLDOUT_N,
        promoted=len(frozen.library.promoted_items()),
        dl_y=dls["y"],
        dl_y_given_l=dls["real"],
        dl_y_given_empty=dls["empty"],
        dl_y_given_random=dls["random"],
        dl_y_given_rejected=dls["rejected"],
        computed=len(computed),
        nontrivial=sum(1 for b in computed if b.nontrivial),
        frozen_bits=pred_frozen.log_loss_bits - frozen.predictor.log_loss_bits,
        frozen_majority_bits=pred_frozen.baseline_log_loss_bits
        - frozen.predictor.baseline_log_loss_bits,
        prequential_bits=pred_preq.log_loss_bits - frozen.predictor.log_loss_bits,
        prequential_majority_bits=pred_preq.baseline_log_loss_bits
        - frozen.predictor.baseline_log_loss_bits,
        training_complete=frozen.tick >= SIZE11_TICK,
    )


def _h1_dls(outcomes, frozen: CognitiveState, seed: int) -> dict[str, int]:
    empty = Library()
    random_lib = library_random_matched(frozen.library, seed + 11)
    rejected_lib = library_rejected_matched(frozen.library, frozen.probation_log, seed + 13)
    shuffled_lib = library_shuffled(frozen.library, seed + 12)
    y = sum(term_size(t) for t in outcomes)
    return {
        "y": y,
        "real": archive_dl(outcomes, frozen.library) if outcomes else 0,
        "empty": archive_dl(outcomes, empty) if outcomes else 0,
        "random": archive_dl(outcomes, random_lib) if outcomes else 0,
        "rejected": archive_dl(outcomes, rejected_lib) if outcomes else 0,
        "shuffled": archive_dl(outcomes, shuffled_lib) if outcomes else 0,
    }


def _score_frozen(predictor: Predictor, behaviors, library) -> None:
    for beh in behaviors:
        predictor.observe(
            beh.applied,
            beh.outcome,
            beh.status,
            beh.steps,
            library,
            update=False,
        )


def _probe_once(
    program,
    lookup,
    limits: Limits,
    tick: int,
    pred_frozen: Predictor,
    pred_preq: Predictor,
    library,
) -> list:
    from cognition.behavior import Behavior

    expanded = expand_references(program, lookup)
    observed = []
    for group in PROBE_GROUPS:
        group_computed = False
        for args in group:
            applied = apply_args(expanded, args) if args else expanded
            ft, fc = pred_frozen.predict(applied, library)
            pt, pc = pred_preq.predict(applied, library)
            result = reduce_term(applied, lookup=lookup, limits=limits)
            pred_frozen.observe(
                applied, result.term, result.status, result.steps, library,
                predicted=ft, predicted_class=fc, update=False,
            )
            pred_preq.observe(
                applied, result.term, result.status, result.steps, library,
                predicted=pt, predicted_class=pc, update=True,
            )
            bclass = classify_outcome(applied, result.term, result.status, result.steps)
            beh = Behavior(
                program=program,
                args=args,
                applied=applied,
                outcome=result.term,
                status=result.status,
                steps=result.steps,
                tick=tick,
                behavior_class=bclass,
                generator="holdout",
            )
            observed.append(beh)
            group_computed = group_computed or beh.computed
        if group == ((),) and (observed[0].steps > 0 or observed[0].status != "NORMAL"):
            break
        if group != ((),) and group_computed:
            break
    return observed


def format_eval(report: EvalReport) -> str:
    return "\n".join(
        [
            f"eval {report.label} protocol={report.protocol} commit={report.source_commit} "
            f"dirty={report.dirty} config={report.config_hash[:12]} "
            f"freeze={report.freeze_tick} budget={report.budget} emitted={report.emitted} "
            f"promoted={report.promoted}  (source checkpoint not modified)",
            f"DL(Y)                {report.dl_y}",
            f"DL(Y|L_real)         {report.dl_y_given_l}",
            f"DL(Y|empty)          {report.dl_y_given_empty}",
            f"DL(Y|random)         {report.dl_y_given_random}",
            f"DL(Y|rejected)       {report.dl_y_given_rejected}",
            f"DL(Y|shuffled)       {report.dl_y_given_shuffled}  (diagnostic only)",
            f"computed             {report.computed}",
            f"nontrivial           {report.nontrivial}",
            f"novel computed       {report.novel_computed}",
            f"novel nontrivial     {report.novel_nontrivial}",
            f"CL frozen            {report.frozen_bits:.2f}  (majority {report.frozen_majority_bits:.2f})",
            f"CL prequential       {report.prequential_bits:.2f}  (majority {report.prequential_majority_bits:.2f})",
        ]
    )


def format_confirm(report: ConfirmReport) -> str:
    ready = "ready" if report.training_complete else f"incomplete (tick {report.freeze_tick} < {SIZE11_TICK})"
    return "\n".join(
        [
            f"confirm protocol={report.protocol} commit={report.source_commit} "
            f"dirty={report.dirty} config={report.config_hash[:12]} "
            f"freeze={report.freeze_tick} holdout={report.holdout_n} "
            f"promoted={report.promoted} training={ready}",
            "H1 compression (size-13 holdout; shuffled is not a primary null)",
            f"  DL(Y_13)           {report.dl_y}",
            f"  DL(Y|L_real)       {report.dl_y_given_l}",
            f"  DL(Y|empty)        {report.dl_y_given_empty}",
            f"  DL(Y|random)       {report.dl_y_given_random}",
            f"  DL(Y|rejected)     {report.dl_y_given_rejected}",
            "H3 prediction",
            f"  CL frozen          {report.frozen_bits:.2f}  (majority {report.frozen_majority_bits:.2f})",
            f"  CL prequential     {report.prequential_bits:.2f}  (majority {report.prequential_majority_bits:.2f})",
            f"computed={report.computed} nontrivial={report.nontrivial}",
        ]
    )
