"""Immutable held-out evaluation. Never writes the source checkpoint."""

from __future__ import annotations

import copy
from dataclasses import dataclass

from cognition.abstraction import archive_dl
from cognition.ablation import library_random_matched, library_rejected_matched, library_shuffled
from cognition.behavior import PROBE_GROUPS, apply_args, classify_outcome
from cognition.evolution import cognitive_step
from cognition.holdout import holdout_overlap, select_holdout
from cognition.library import Library
from cognition.predictor import Predictor
from cognition.protocol import (
    HOLDOUT_CONTROL_REPLICATES,
    HOLDOUT_N,
    PROTOCOL_VERSION,
    official_training_complete,
)
from cognition.state import CognitiveState
from core.limits import Limits
from core.reducer import reduce_term
from core.term import expand_references, pretty as pretty_term, term_size
from storage.objects import content_hash
from storage.provenance import collect_provenance, limits_from_config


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
    frozen_raw_bits: float
    frozen_raw_majority_bits: float
    prequential_bits: float
    prequential_majority_bits: float
    training_complete: bool
    frozen_abs_bits: float = 0.0
    frozen_schema_bits: float = 0.0
    mix_raw: float = 0.0
    mix_abs: float = 0.0
    mix_schema: float = 0.0
    leave_one_out: list[dict] | None = None
    candidate_overlap: int = 0
    applied_overlap: int = 0
    random_mean: float = 0.0
    random_std: float = 0.0
    rejected_mean: float = 0.0
    rejected_std: float = 0.0
    n_controls: int = 1
    confirm_detail: list[dict] | None = None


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
        source_commit=provenance.git_head,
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


def report_provenance(frozen: CognitiveState, limits: Limits, seed: int) -> tuple[str, bool, str]:
    """Prefer the frozen run identity over the current working tree."""
    if frozen.run_commit and frozen.run_config_hash:
        dirty = False if frozen.dirty_at_start is None else bool(frozen.dirty_at_start)
        return frozen.run_commit, dirty, frozen.run_config_hash
    provenance = collect_provenance(limits, seed)
    return provenance.git_head, provenance.dirty, provenance.config_hash


def limits_for_frozen(frozen: CognitiveState, fallback: Limits | None = None) -> Limits:
    reconstructed = limits_from_config(frozen.run_config)
    if reconstructed is not None:
        return reconstructed
    return fallback if fallback is not None else Limits()


def evaluate_holdout(
    frozen: CognitiveState,
    limits: Limits | None = None,
    seed: int = 0,
    n_controls: int = HOLDOUT_CONTROL_REPLICATES,
) -> ConfirmReport:
    """Primary confirmation: predeclared size-15 sample. Does not mutate frozen."""
    limits = limits_for_frozen(frozen, limits)
    commit, dirty, cfg_hash = report_provenance(frozen, limits, seed)
    pred_frozen = copy.deepcopy(frozen.predictor)
    pred_preq = copy.deepcopy(frozen.predictor)
    lookup = frozen.library.lookup
    terms = select_holdout()
    overlap = holdout_overlap(frozen.archive, terms)
    behaviors = []
    detail: list[dict] = []
    for i, program in enumerate(terms):
        probed = _probe_once(
            program,
            lookup,
            limits,
            tick=frozen.tick + 1 + i,
            pred_frozen=pred_frozen,
            pred_preq=pred_preq,
            library=frozen.library,
        )
        behaviors.extend(probed)
        detail.append(_program_detail(program, probed, frozen, seed))
    outcomes = [b.outcome for b in behaviors if b.steps > 0]
    dls = _h1_dls(outcomes, frozen, seed)
    rnd, rej = _control_distribution(outcomes, frozen, seed, max(1, n_controls))
    computed = [b for b in behaviors if b.computed]
    return ConfirmReport(
        protocol=PROTOCOL_VERSION,
        source_commit=commit,
        dirty=dirty,
        config_hash=cfg_hash,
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
        frozen_bits=frozen.predictor.expert_bits(behaviors, frozen.library, "mix"),
        frozen_majority_bits=frozen.predictor.expert_bits(behaviors, frozen.library, "majority"),
        frozen_raw_bits=frozen.predictor.expert_bits(behaviors, None, "raw"),
        frozen_raw_majority_bits=frozen.predictor.expert_bits(behaviors, None, "majority"),
        frozen_abs_bits=frozen.predictor.expert_bits(behaviors, frozen.library, "full"),
        frozen_schema_bits=frozen.predictor.expert_bits(behaviors, frozen.library, "schema"),
        mix_raw=frozen.predictor.mix_weights()[0],
        mix_abs=frozen.predictor.mix_weights()[1],
        mix_schema=frozen.predictor.mix_weights()[2],
        prequential_bits=pred_preq.log_loss_bits - frozen.predictor.log_loss_bits,
        prequential_majority_bits=pred_preq.baseline_log_loss_bits
        - frozen.predictor.baseline_log_loss_bits,
        training_complete=official_training_complete(frozen),
        leave_one_out=leave_one_out_attribution(outcomes, frozen.library),
        candidate_overlap=overlap["candidate_overlap"],
        applied_overlap=overlap["applied_overlap"],
        random_mean=rnd[0],
        random_std=rnd[1],
        rejected_mean=rej[0],
        rejected_std=rej[1],
        n_controls=max(1, n_controls),
        confirm_detail=detail,
    )


def leave_one_out_attribution(outcomes: list, library: Library) -> list[dict]:
    """Δ_i = DL(Y|L\\{A_i}) − DL(Y|L). Offline; does not change L."""
    if not outcomes:
        return []
    full = archive_dl(outcomes, library)
    rows: list[dict] = []
    promoted = library.promoted_items()
    for item in promoted:
        names = tuple(a.id for a in promoted if a.id != item.id)
        trial = library.language_view(names)
        without = archive_dl(outcomes, trial)
        rows.append(
            {
                "id": item.id,
                "definition": pretty_term(item.definition),
                "definition_size": item.definition_size,
                "dl_without": without,
                "dl_with": full,
                "delta": without - full,
                "historical_dl_gain": item.dl_gain,
                "natural_future_reuse": item.natural_future_reuse,
            }
        )
    rows.sort(key=lambda r: (-int(r["delta"]), r["id"]))
    return rows


def _program_detail(program, probed: list, frozen: CognitiveState, seed: int) -> dict:
    outcomes = [b.outcome for b in probed if b.steps > 0]
    dls = _h1_dls(outcomes, frozen, seed)
    return {
        "program": pretty_term(program),
        "n_outcomes": len(outcomes),
        "dl_y": dls["y"],
        "dl_real": dls["real"],
        "dl_empty": dls["empty"],
        "dl_random": dls["random"],
        "dl_rejected": dls["rejected"],
        "delta_real": dls["y"] - dls["real"],
        "delta_rejected": dls["rejected"] - dls["real"],
    }


def _control_distribution(
    outcomes: list,
    frozen: CognitiveState,
    seed: int,
    n: int,
) -> tuple[tuple[float, float], tuple[float, float]]:
    randoms: list[int] = []
    rejecteds: list[int] = []
    for i in range(n):
        randoms.append(
            archive_dl(outcomes, library_random_matched(frozen.library, seed + 100 + i))
            if outcomes
            else 0
        )
        rejecteds.append(
            archive_dl(
                outcomes,
                library_rejected_matched(frozen.library, frozen.probation_log, seed + 200 + i),
            )
            if outcomes
            else 0
        )
    return (_mean_std(randoms), _mean_std(rejecteds))


def _mean_std(xs: list[int]) -> tuple[float, float]:
    if not xs:
        return 0.0, 0.0
    mean = sum(xs) / len(xs)
    if len(xs) == 1:
        return mean, 0.0
    var = sum((x - mean) ** 2 for x in xs) / len(xs)
    return mean, var ** 0.5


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
            f"DL(Y|random)         {report.dl_y_given_random}  (secondary; not schema-matched)",
            f"DL(Y|rejected)       {report.dl_y_given_rejected}  (secondary; not schema-matched)",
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
    ready = "ready" if report.training_complete else "incomplete (official G0 size-13 not exhausted)"
    lines = [
        f"confirm protocol={report.protocol} commit={report.source_commit} "
        f"dirty={report.dirty} config={report.config_hash[:12]} "
        f"freeze={report.freeze_tick} holdout={report.holdout_n} "
        f"promoted={report.promoted} training={ready}",
        f"holdout overlap: candidates={report.candidate_overlap} applied={report.applied_overlap}",
        "H1 compression (size-15 holdout). Primary v4 test is DL(Y_15|L_P) vs DL(Y_15|L_E).",
        f"  DL(Y_15)           {report.dl_y}",
        f"  DL(Y|L_real)       {report.dl_y_given_l}",
        f"  DL(Y|empty)        {report.dl_y_given_empty}",
        "  secondary diagnostics (ground-macro random/rejected; not schema-matched)",
        f"  DL(Y|random)       {report.dl_y_given_random}",
        f"  DL(Y|rejected)     {report.dl_y_given_rejected}",
        f"  random n={report.n_controls} mean={report.random_mean:.2f}±{report.random_std:.2f}",
        f"  rejected n={report.n_controls} mean={report.rejected_mean:.2f}±{report.rejected_std:.2f}",
        "H3 prediction (frozen expert tables; mix uses frozen weights)",
        f"  CL mix               {report.frozen_bits:.2f}",
        f"  CL raw               {report.frozen_raw_bits:.2f}",
        f"  CL full-compressed   {report.frozen_abs_bits:.2f}",
        f"  CL schema            {report.frozen_schema_bits:.2f}",
        f"  CL majority          {report.frozen_majority_bits:.2f}",
        f"  w_raw={report.mix_raw:.3f} w_full={report.mix_abs:.3f} w_schema={report.mix_schema:.3f}",
        f"  CL prequential       {report.prequential_bits:.2f}  (majority {report.prequential_majority_bits:.2f})",
        f"computed={report.computed} nontrivial={report.nontrivial}",
    ]
    loo = report.leave_one_out or []
    if loo:
        lines.append("H1 leave-one-out (Δ = DL(Y|L\\A) − DL(Y|L); larger means A carried more Y)")
        for row in loo[:12]:
            lines.append(
                f"  {row['id']} Δ={row['delta']} hist={row['historical_dl_gain']} "
                f"natural={row['natural_future_reuse']} {row['definition']}"
            )
    return "\n".join(lines)
