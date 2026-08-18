"""G0 vs G1(L_T) ablation under an equal future budget.

Training is G0 only. Then L_T is frozen and independent arms explore
the future with no further macro learning.

Arms:
  G0              — continue the primitive enumerator
  G1(real)        — instantiate the learned macros
  G1(random)      — same G1 grammar, same-size random chunks
  G1(shuffled)    — same definitions, names permuted
  G1(empty)       — G1 grammar with no macros

This asks whether the *learned content* helps, not just whether the
G1 grammar finds things. A negative G1(real) vs G0 result means
this handcrafted G1 schedule does not beat continuing G0 — not that
abstractions cannot help search.

Primary transfer quantity is DL(Y_future | L_T), not DL(L)+DL(Y|L).
"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field

from cognition.abstraction import archive_dl
from cognition.evolution import cognitive_step
from cognition.g1 import available_count
from cognition.library import Abstraction, Library
from cognition.probation import ProbationTrial
from cognition.holdout import holdout_pretty_keys, sk_terms_of_size
from cognition.protocol import HOLDOUT_SIZE, PROTOCOL_VERSION, source_commit
from cognition.state import CognitiveState
from core.generator import pretty_key
from core.limits import Limits
from core.term import Apply, Atom, Term, expand_references, term_size
from storage.objects import content_hash

H2_G0_MAX_SIZE = HOLDOUT_SIZE


@dataclass
class ArmResult:
    name: str
    ticks: int
    candidates: int
    exhausted: bool
    novel_applied: int
    novel_normal_forms: int
    novel_pairs: int
    novel_classes: int
    novel_computed: int
    novel_nontrivial: int
    reduction_steps: int
    dl_y: int
    dl_y_given_l_real: int
    dl_y_given_l_arm: int
    g1_reuse: int
    natural_future_reuse: int
    heldout_reuse: int
    proposals_evaluated: int

    @property
    def nontrivial_per_candidate(self) -> float:
        if self.candidates <= 0:
            return 0.0
        return self.novel_nontrivial / self.candidates

    @property
    def nontrivial_per_step(self) -> float:
        if self.reduction_steps <= 0:
            return 0.0
        return self.novel_nontrivial / self.reduction_steps


@dataclass
class ControlSummary:
    n: int
    dl_mean: float
    dl_std: float
    nontrivial_mean: float
    nontrivial_std: float
    reduction_steps_mean: float = 0.0
    reduction_steps_std: float = 0.0
    nontrivial_per_candidate_mean: float = 0.0
    nontrivial_per_candidate_std: float = 0.0
    nontrivial_per_step_mean: float = 0.0
    nontrivial_per_step_std: float = 0.0


@dataclass
class AblationReport:
    freeze_tick: int
    budget: int
    matched_budget: int
    macros_at_freeze: int
    protocol: str = PROTOCOL_VERSION
    source_commit: str = ""
    arms: dict[str, ArmResult] = field(default_factory=dict)
    sanity: dict[str, ArmResult] = field(default_factory=dict)
    random_controls: ControlSummary | None = None
    shuffled_controls: ControlSummary | None = None


def run_warmup(ticks: int, limits: Limits, seed: int = 0) -> CognitiveState:
    state = CognitiveState(seed=seed)
    state.search.mode = "g0"
    state.search.enumerator.max_size = limits.max_generated_size
    for _ in range(ticks):
        cognitive_step(state, limits)
    return state


def _random_sk_term(size: int, rng: random.Random) -> Term:
    if size <= 1:
        return Atom(rng.choice(("S", "K")))
    if size % 2 == 0:
        size -= 1
    if size < 3:
        return Atom(rng.choice(("S", "K")))
    left = rng.randrange(1, size, 2)
    right = size - 1 - left
    if right < 1:
        return Atom(rng.choice(("S", "K")))
    return Apply(_random_sk_term(left, rng), _random_sk_term(right, rng))


def library_random_matched(library: Library, seed: int) -> Library:
    rng = random.Random(seed)
    trial = library.copy()
    for item in trial.active_items():
        item.definition = _random_sk_term(item.definition_size, rng)
        item.parents = ()
    return trial


def library_rejected_matched(
    library: Library,
    trials: list[ProbationTrial],
    seed: int = 0,
) -> Library:
    """Promoted-size-matched library from probation failures.

    Asks whether names that survived the future test compress unseen Y
    better than historically plausible chunks that failed it.
    """
    rejected = [t for t in trials if t.verdict == "reject"]
    promoted = library.promoted_items()
    trial = Library()
    if not promoted or not rejected:
        return trial
    used: set[str] = set()
    rng = random.Random(seed)
    pool = list(rejected)
    rng.shuffle(pool)
    for item in promoted:
        pick = _best_rejected(item, pool, used)
        if pick is None:
            continue
        used.add(pick.id)
        expanded = expand_references(pick.definition, library.lookup)
        name = trial.allocate_id()
        trial.install(
            Abstraction(
                id=name,
                definition=expanded,
                parents=(),
                discovery_tick=pick.proposal_tick,
                discovery_context="rejected-matched",
                dl_gain=pick.historical_dl_gain,
                discovery_occurrences=pick.historical_occurrences,
                behavior_class=pick.behavior_class,
            )
        )
    return trial


def _best_rejected(
    item: Abstraction,
    pool: list[ProbationTrial],
    used: set[str],
) -> ProbationTrial | None:
    candidates = [t for t in pool if t.id not in used]
    if not candidates:
        return None
    return min(
        candidates,
        key=lambda t: (
            abs(term_size(t.definition) - item.definition_size),
            abs(t.historical_occurrences - item.discovery_occurrences),
            t.id,
        ),
    )


def library_shuffled(library: Library, seed: int) -> Library:
    """Shuffle fully expanded primitive definitions.

    Expanding first avoids cycles and broken parent links when macros
    depend on each other.
    """
    rng = random.Random(seed)
    trial = library.copy()
    items = trial.active_items()
    expanded = [expand_references(a.definition, trial.lookup) for a in items]
    rng.shuffle(expanded)
    for item, defn in zip(items, expanded):
        item.definition = defn
        item.parents = ()
    return trial


def run_arm(
    frozen: CognitiveState,
    mode: str,
    budget: int,
    limits: Limits,
    *,
    library_override: Library | None = None,
    label: str | None = None,
) -> ArmResult:
    state = copy.deepcopy(frozen)
    state.search.mode = mode
    state.heldout = True
    if library_override is not None:
        state.library = library_override.copy()
    eval_gen_size = limits.max_generated_size
    if mode == "g0":
        # Training may have capped G0 below the H2 horizon. The clone
        # continues to HOLDOUT_SIZE. The H1 programs stay out of this stream.
        state.search.g0.max_size = H2_G0_MAX_SIZE
        eval_gen_size = H2_G0_MAX_SIZE
        state.archive._seen_keys |= holdout_pretty_keys()

    freeze_applied = set(frozen.archive.behavior_hashes)
    freeze_nf = {content_hash(b.outcome) for b in frozen.archive.behaviors}
    freeze_pairs = {
        (content_hash(b.applied), content_hash(b.outcome)) for b in frozen.archive.behaviors
    }
    freeze_classes = {b.behavior_class for b in frozen.archive.behaviors}
    same_library = library_override is None
    g1_before = sum(a.g1_reuse for a in frozen.library.active_items())
    nat_before = sum(a.natural_future_reuse for a in frozen.library.active_items())
    hold_before = sum(a.heldout_reuse for a in frozen.library.active_items())
    steps_before = state.stats.total_reduction_steps

    frozen_limits = Limits(
        max_reductions=limits.max_reductions,
        max_term_size=limits.max_term_size,
        max_depth=limits.max_depth,
        max_generated_size=eval_gen_size,
        max_output_size=limits.max_output_size,
        propose_every=10**9,
        retire_every=0,
        checkpoint_every=10**9,
        max_proposals_per_tick=limits.max_proposals_per_tick,
    )

    emitted = 0
    attempts = 0
    exhausted = False
    attempt_cap = max(budget * 20, budget)
    while emitted < budget and attempts < attempt_cap:
        attempts += 1
        result = cognitive_step(state, frozen_limits, allow_promote=False)
        if result.display.get("exhausted"):
            if state.search.exhausted(state.library):
                exhausted = True
                break
            continue
        emitted += 1

    new_behs = [b for b in state.archive.behaviors if b.tick > frozen.tick]
    novel_applied = {content_hash(b.applied) for b in new_behs} - freeze_applied
    novel_nf = {content_hash(b.outcome) for b in new_behs} - freeze_nf
    novel_pairs = {
        (content_hash(b.applied), content_hash(b.outcome)) for b in new_behs
    } - freeze_pairs
    novel_classes = {b.behavior_class for b in new_behs} - freeze_classes
    novel_computed = [
        b for b in new_behs if b.computed and content_hash(b.applied) in novel_applied
    ]
    novel_nontrivial = [b for b in novel_computed if b.nontrivial]

    outcomes = [b.outcome for b in new_behs if b.steps > 0]
    dl_y = sum(term_size(t) for t in outcomes)
    # Common evaluator: does the real learned language understand this arm's Y?
    dl_y_real = archive_dl(outcomes, frozen.library) if outcomes else 0
    # Self-evaluator: does this arm's own library explain the Y it produced?
    dl_y_arm = archive_dl(outcomes, state.library) if outcomes else 0

    return ArmResult(
        name=label or mode,
        ticks=state.tick - frozen.tick,
        candidates=emitted,
        exhausted=exhausted,
        novel_applied=len(novel_applied),
        novel_normal_forms=len(novel_nf),
        novel_pairs=len(novel_pairs),
        novel_classes=len(novel_classes),
        novel_computed=len(novel_computed),
        novel_nontrivial=len(novel_nontrivial),
        reduction_steps=state.stats.total_reduction_steps - steps_before,
        dl_y=dl_y,
        dl_y_given_l_real=dl_y_real,
        dl_y_given_l_arm=dl_y_arm,
        g1_reuse=(
            sum(a.g1_reuse for a in state.library.active_items()) - g1_before
            if same_library
            else sum(a.g1_reuse for a in state.library.active_items())
        ),
        natural_future_reuse=(
            sum(a.natural_future_reuse for a in state.library.active_items()) - nat_before
            if same_library
            else 0
        ),
        heldout_reuse=(
            sum(a.heldout_reuse for a in state.library.active_items()) - hold_before
            if same_library
            else 0
        ),
        proposals_evaluated=0,
    )


def g0_eval_available(seen: set[str], max_size: int = H2_G0_MAX_SIZE) -> int:
    """Unseen {S,K} terms G0 can still emit under the H2 holdout-size horizon.

    H1/H3 holdout pretty-keys are reserved and are not H2 candidates.
    """
    blocked = seen | holdout_pretty_keys()
    n = 0
    for size in range(1, max_size + 1, 2):
        for term in sk_terms_of_size(size):
            if pretty_key(term) not in blocked:
                n += 1
    return n


def _arm_job(job: dict) -> tuple[str, ArmResult]:
    """Module-level worker so Windows spawn can pickle it."""
    result = run_arm(
        job["frozen"],
        job["mode"],
        job["budget"],
        job["limits"],
        library_override=job.get("override"),
        label=job["label"],
    )
    return job["key"], result


def run_ablation(
    freeze_tick: int,
    budget: int,
    limits: Limits | None = None,
    seed: int = 0,
    frozen: CognitiveState | None = None,
    parallel: bool | None = None,
    n_controls: int = 1,
) -> AblationReport:
    limits = limits or Limits()
    if frozen is None:
        frozen = run_warmup(freeze_tick, limits, seed=seed)
    else:
        # Callers may have used compete. The clean experiment is G0-trained.
        frozen.search.mode = "g0"

    seen = frozen.archive.seen_keys()
    real_lib = frozen.library
    rand_lib = library_random_matched(frozen.library, seed + 1)
    shuf_lib = library_shuffled(frozen.library, seed + 2)
    rej_lib = library_rejected_matched(frozen.library, frozen.probation_log, seed + 3)
    avail = [
        g0_eval_available(seen),
        available_count(real_lib, seen),
        available_count(rand_lib, seen),
    ]
    if rej_lib.promoted_items():
        avail.append(available_count(rej_lib, seen))
    matched = min([budget, *avail])

    jobs = [
        {"key": "g0", "frozen": frozen, "mode": "g0", "budget": matched, "limits": limits, "override": None, "label": "G0"},
        {"key": "g1", "frozen": frozen, "mode": "g1", "budget": matched, "limits": limits, "override": None, "label": "G1(real)"},
        {
            "key": "g1_random",
            "frozen": frozen,
            "mode": "g1",
            "budget": matched,
            "limits": limits,
            "override": rand_lib,
            "label": "G1(random)",
        },
    ]
    if rej_lib.promoted_items():
        jobs.append(
            {
                "key": "g1_rejected",
                "frozen": frozen,
                "mode": "g1",
                "budget": matched,
                "limits": limits,
                "override": rej_lib,
                "label": "G1(rejected)",
            }
        )
    diagnostic_jobs = [
        {
            "key": "g1_shuffled",
            "frozen": frozen,
            "mode": "g1",
            "budget": matched,
            "limits": limits,
            "override": shuf_lib,
            "label": "G1(shuffled)",
        },
    ]
    sanity_jobs = [
        {
            "key": "g1_empty",
            "frozen": frozen,
            "mode": "g1",
            "budget": budget,
            "limits": limits,
            "override": Library(),
            "label": "G1(empty)",
        },
    ]

    from cognition.parallel import map_ordered, serial_forced, worker_count

    if parallel is None:
        # Spawn cost is amortized only when each arm does real work.
        parallel = budget >= 40 and worker_count(len(jobs)) > 1 and not serial_forced()

    if parallel:
        scored = map_ordered(_arm_job, jobs, workers=len(jobs))
        extra = [_arm_job(job) for job in sanity_jobs + diagnostic_jobs]
    else:
        scored = [_arm_job(job) for job in jobs]
        extra = [_arm_job(job) for job in sanity_jobs + diagnostic_jobs]

    arms = {key: result for key, result in scored}
    extra_map = {key: result for key, result in extra}
    random_summary = shuffled_summary = None
    if n_controls > 1 and matched > 0:
        random_summary, shuffled_summary = _control_replicates(
            frozen, matched, limits, seed, n_controls
        )

    return AblationReport(
        freeze_tick=frozen.tick,
        budget=budget,
        matched_budget=matched,
        macros_at_freeze=len(frozen.library.promoted_items()),
        protocol=PROTOCOL_VERSION,
        source_commit=source_commit(),
        arms=arms,
        sanity=extra_map,
        random_controls=random_summary,
        shuffled_controls=shuffled_summary,
    )


def _control_replicates(
    frozen: CognitiveState,
    matched: int,
    limits: Limits,
    seed: int,
    n: int,
) -> tuple[ControlSummary, ControlSummary]:
    random_arms: list[ArmResult] = []
    shuffled_arms: list[ArmResult] = []
    for i in range(n):
        random_arms.append(
            run_arm(
                frozen,
                "g1",
                matched,
                limits,
                library_override=library_random_matched(frozen.library, seed + 100 + i),
                label=f"G1(random:{i})",
            )
        )
        shuffled_arms.append(
            run_arm(
                frozen,
                "g1",
                matched,
                limits,
                library_override=library_shuffled(frozen.library, seed + 200 + i),
                label=f"G1(shuffled:{i})",
            )
        )
    return _summarize_controls(random_arms), _summarize_controls(shuffled_arms)


def _summarize_controls(arms: list[ArmResult]) -> ControlSummary:
    dls = [a.dl_y_given_l_real for a in arms]
    nts = [a.novel_nontrivial for a in arms]
    steps = [float(a.reduction_steps) for a in arms]
    npc = [a.nontrivial_per_candidate for a in arms]
    nps = [a.nontrivial_per_step for a in arms]
    return ControlSummary(
        n=len(arms),
        dl_mean=_mean(dls),
        dl_std=_std(dls),
        nontrivial_mean=_mean(nts),
        nontrivial_std=_std(nts),
        reduction_steps_mean=_mean(steps),
        reduction_steps_std=_std(steps),
        nontrivial_per_candidate_mean=_mean(npc),
        nontrivial_per_candidate_std=_std(npc),
        nontrivial_per_step_mean=_mean(nps),
        nontrivial_per_step_std=_std(nps),
    )


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _std(xs: list[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5


def format_report(report: AblationReport) -> str:
    order = ["g0", "g1", "g1_random", "g1_rejected"]
    arms = [report.arms[k] for k in order if k in report.arms]
    headers = [a.name for a in arms]
    width = 14
    lines = [
        f"ablation protocol={report.protocol} commit={report.source_commit} "
        f"freeze_tick={report.freeze_tick} asked={report.budget} "
        f"matched={report.matched_budget} macros={report.macros_at_freeze}  "
        f"(training=G0 only, learning frozen, equal candidate budget; "
        f"G0 eval horizon={H2_G0_MAX_SIZE}, H1 holdout excluded)",
        "",
        "This compares a handcrafted G1 grammar under content controls.",
        "A G1(real) < G0 result is evidence about this G1 policy on this benchmark,",
        "not about learned abstractions in general.",
        "",
        f"{'metric':<24}" + "".join(f"{h:>{width}}" for h in headers),
        "-" * (24 + width * len(headers)),
    ]
    rows = [
        ("candidates", "candidates"),
        ("exhausted", "exhausted"),
        ("novel applied", "novel_applied"),
        ("novel normal forms", "novel_normal_forms"),
        ("novel input->output", "novel_pairs"),
        ("novel classes", "novel_classes"),
        ("novel computed", "novel_computed"),
        ("novel nontrivial", "novel_nontrivial"),
        ("nontriv / candidate", "nontrivial_per_candidate"),
        ("nontriv / step", "nontrivial_per_step"),
        ("reduction steps", "reduction_steps"),
        ("DL(Y_future)", "dl_y"),
        ("DL(Y|L_real)", "dl_y_given_l_real"),
        ("DL(Y|L_arm)", "dl_y_given_l_arm"),
        ("g1_reuse", "g1_reuse"),
        ("natural reuse", "natural_future_reuse"),
        ("heldout reuse", "heldout_reuse"),
        ("proposals evaluated", "proposals_evaluated"),
    ]
    for label, attr in rows:
        cells = []
        for a in arms:
            val = getattr(a, attr)
            if isinstance(val, float):
                cells.append(f"{val:>{width}.4f}")
            else:
                cells.append(f"{val:>{width}}")
        lines.append(f"{label:<24}{''.join(cells)}")
    empty = report.sanity.get("g1_empty")
    shuffled = report.sanity.get("g1_shuffled")
    if empty is not None:
        lines.append("")
        lines.append(
            f"sanity G1(empty): candidates={empty.candidates} exhausted={empty.exhausted} "
            "(not in the equal-budget table)"
        )
    if shuffled is not None:
        lines.append(
            f"diagnostic G1(shuffled): candidates={shuffled.candidates} "
            f"nontriv={shuffled.novel_nontrivial}  "
            "(name-order diagnostic only; not an H1 compression null)"
        )
    if report.random_controls is not None:
        rc, sc = report.random_controls, report.shuffled_controls
        lines.append("")
        lines.extend(_format_control_block("random", rc))
        if sc is not None:
            lines.extend(_format_control_block("shuffled", sc))
    return "\n".join(lines)


def _format_control_block(label: str, c: ControlSummary) -> list[str]:
    return [
        f"controls {label} n={c.n}: DL(Y|L_real) {c.dl_mean:.2f}±{c.dl_std:.2f}  "
        f"nontriv {c.nontrivial_mean:.2f}±{c.nontrivial_std:.2f}",
        f"  reduction_steps {c.reduction_steps_mean:.2f}±{c.reduction_steps_std:.2f}  "
        f"nontriv/cand {c.nontrivial_per_candidate_mean:.4f}±{c.nontrivial_per_candidate_std:.4f}  "
        f"nontriv/step {c.nontrivial_per_step_mean:.4f}±{c.nontrivial_per_step_std:.4f}",
    ]
