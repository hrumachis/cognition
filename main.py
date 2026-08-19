"""Host entry point.

    python main.py
    python main.py --verbose
    python main.py --reset
    python main.py --status
    python main.py --ticks 1000
    python main.py --ablate --freeze-tick 150 --budget 80
    python main.py --eval --eval-budget 80
    python main.py --confirm
    python main.py --official --ticks 3238
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from cognition.ablation import format_report, run_ablation
from cognition.evaluate import (
    evaluate_future,
    evaluate_holdout,
    format_confirm,
    format_eval,
    limits_for_frozen,
)
from cognition.evolution import StepEvent, cognitive_step, library_status_payload
from cognition.holdout import holdout_overlap, select_holdout
from cognition.protocol import (
    EVAL_POINTS,
    HOLDOUT_CONTROL_REPLICATES,
    OFFICIAL_G0_MAX_SIZE,
    PROTOCOL_VERSION,
    official_training_complete,
)
from storage.provenance import collect_provenance
from cognition.state import CognitiveState
from core.limits import DEFAULT_LIMITS, OFFICIAL_TRAINING_LIMITS, Limits
from dataclasses import replace
from storage.checkpoint import CheckpointStore
from storage.events import EventLog
from storage.run_lock import RunLock, RunLockError
from storage.runtime import set_cpu_affinity
from storage.runs import (
    append_session_event,
    arm_name,
    checkpoint_dir,
    format_pair_validation,
    freeze_run_identity,
    infer_exact_only,
    live_dir,
    session_end_record,
    session_start_record,
    sessions_path,
    sibling_run_id,
    validate_pair,
    run_json_path,
    update_run_end,
    write_run_json,
)
from storage.snapshot import export_snapshot, snapshot_dir
from storage.sqlite_store import SqliteStateStore, migrate_json_to_sqlite


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Self-constructing cognitive system (v0)")
    p.add_argument("--verbose", action="store_true", help="print per-tick traces")
    p.add_argument("--reset", action="store_true", help="wipe state and start from t=0")
    p.add_argument("--status", action="store_true", help="print checkpoint status and exit")
    p.add_argument("--ticks", type=int, default=0, help="run this many ticks then stop (0 = forever)")
    p.add_argument("--state-dir", type=Path, default=Path("state"), help="legacy live directory (prefer --run-id)")
    p.add_argument("--run-id", type=str, default="", help="experiment run id, e.g. pilot-P")
    p.add_argument(
        "--import-run",
        type=Path,
        default=None,
        help="import a legacy state directory into --run-id and export its checkpoint",
    )
    p.add_argument(
        "--import-protocol",
        type=str,
        default="",
        help="protocol folder for --import-run (default: current protocol)",
    )
    p.add_argument("--seed", type=int, default=0, help="deterministic seed (reserved)")
    p.add_argument("--ablate", action="store_true", help="run G0 vs G1(L_T) ablation and exit")
    p.add_argument("--eval", action="store_true", help="training-diagnostic G0 eval; does not write the checkpoint")
    p.add_argument("--eval-budget", type=int, default=80, help="held-out G0 candidates for --eval")
    p.add_argument(
        "--confirm",
        action="store_true",
        help="size-15 holdout confirmation; with --run-id writes confirm files into the run checkpoint",
    )
    p.add_argument(
        "--official",
        action="store_true",
        help="freeze source/config identity and enforce it on resume",
    )
    p.add_argument(
        "--cpu-core",
        type=int,
        default=None,
        help="pin this process to one logical CPU",
    )
    p.add_argument(
        "--validate-pair",
        nargs=2,
        metavar=("RUN_A", "RUN_B"),
        default=None,
        help="check that two runs share source_hash and seed",
    )
    p.add_argument(
        "--exact-only",
        action="store_true",
        help="v4 arm E: exact chunks only, no anti-unified schemas",
    )
    p.add_argument(
        "--v3-prior",
        action="store_true",
        help="seed the proposal model from committed v3 probation trials",
    )
    p.add_argument(
        "--train-only",
        action="store_true",
        help="do not run size-15 confirmation when training completes",
    )
    p.add_argument(
        "--snapshot",
        action="store_true",
        help="export a checkpoint for the current run and exit",
    )
    p.add_argument(
        "--snapshot-root",
        type=Path,
        default=Path("."),
        help="legacy root for experiments/ snapshots when --run-id is omitted",
    )
    p.add_argument("--snapshot-notes", type=str, default="", help="notes field in snapshot manifest")
    p.add_argument("--freeze-tick", type=int, default=150, help="ablation freeze tick")
    p.add_argument("--budget", type=int, default=80, help="ablation candidate budget per arm")
    p.add_argument(
        "--controls",
        type=int,
        default=None,
        help="control replicates (confirm default 20, ablate default 1)",
    )
    p.add_argument("--mode", choices=("g0", "g1", "compete"), default="g0", help="live generator mode")
    return p.parse_args(argv)


def confirm_control_count(explicit: int | None) -> int:
    if explicit is None:
        return HOLDOUT_CONTROL_REPLICATES
    return max(1, int(explicit))


def ablate_control_count(explicit: int | None) -> int:
    if explicit is None:
        return 1
    return max(1, int(explicit))


def _resume_guard(state, limits: Limits, *, official: bool) -> tuple[bool, str]:
    """Refuse official resume, or warn, when executable source or config drifted."""
    if state.tick <= 0:
        return False, ""
    current = collect_provenance(limits, state.seed)
    if state.run_source_hash:
        source_mismatch = state.run_source_hash != current.source_hash
    else:
        source_mismatch = bool(state.run_commit) and state.run_commit != current.git_head
    config_mismatch = (
        bool(state.run_config_hash) and state.run_config_hash != current.config_hash
    )
    if not source_mismatch and not config_mismatch:
        return False, ""
    msg = (
        "resume identity mismatch: "
        f"stored_source={state.run_source_hash} "
        f"current_source={current.source_hash} "
        f"stored_config={state.run_config_hash} "
        f"current_config={current.config_hash}"
    )
    if official:
        return True, "official resume refused: " + msg
    return False, "WARNING: " + msg


def make_limits(
    *,
    official: bool = False,
    exact_only: bool = False,
    v3_prior: bool = False,
) -> Limits:
    limits = OFFICIAL_TRAINING_LIMITS if official else DEFAULT_LIMITS
    if official or v3_prior:
        limits = replace(limits, use_v3_prior=True)
    if exact_only:
        limits = replace(limits, allow_schemas=False)
    return limits


def open_store(state_dir: Path) -> SqliteStateStore:
    sql = SqliteStateStore(state_dir)
    if sql.exists():
        return sql
    json_store = CheckpointStore(state_dir)
    if json_store.exists():
        sql.close()
        migrate_json_to_sqlite(state_dir)
        return SqliteStateStore(state_dir)
    return sql


def load_or_init(state_dir: Path, seed: int) -> tuple[SqliteStateStore, CognitiveState]:
    store = open_store(state_dir)
    if store.exists():
        return store, store.load()
    return store, CognitiveState(seed=seed)


def print_status(state: CognitiveState) -> None:
    payload = library_status_payload(state)
    stats = state.stats
    avg_steps = (
        stats.total_reduction_steps / stats.terms_executed if stats.terms_executed else 0.0
    )
    print(f"tick: {state.tick}")
    print(f"cognitive version: {state.version}")
    print(f"protocol: {PROTOCOL_VERSION}")
    try:
        limits = (
            make_limits(official=True)
            if state.search.g0.max_size == OFFICIAL_G0_MAX_SIZE
            else make_limits()
        )
        if state.run_commit or state.run_source_hash:
            print(
                f"git_head: {state.run_commit} source_hash={state.run_source_hash} "
                f"dirty_at_start={state.dirty_at_start} run_config={state.run_config_hash}"
            )
        else:
            prov = collect_provenance(limits, state.seed)
            print(
                f"git_head: {prov.git_head} source_hash={prov.source_hash} "
                f"dirty_now={str(prov.dirty).lower()} config={prov.config_hash}"
            )
    except Exception:
        pass
    print(
        f"generator: mode={state.search.mode} active={state.search.active} "
        f"G0 size={state.search.g0.size} idx={state.search.g0.index} "
        f"emitted G0={state.search.g0_emitted} "
        f"scanned={state.search.g0.scanned} skipped={state.search.g0.skipped_seen} "
        f"G1={state.search.g1_emitted}"
    )
    print(
        f"abstractions: {payload['abstractions']} "
        f"(promoted {payload['active']}, probation {payload.get('probation', 0)})"
    )
    print(f"max abstraction depth: {payload['max_depth']}")
    print(f"archive unique: {len(state.archive)}")
    print(f"behaviors: {payload['behaviors']} computed={payload['computed']}")
    print(f"DL(Y): {payload['outcome_raw']}")
    print(f"DL(Y|L): {payload['outcome_given_l']}  ({payload['outcome_compression']:.2f}x, primary)")
    print(f"diagnostic DL(X,Y)+DL(L): {payload['encoded_size']} / {payload['archive_raw_size']} ({payload['diagnostic_compression']:.2f}x)")
    print(f"terms executed: {stats.terms_executed}")
    print(f"average reduction steps: {avg_steps:.2f}")
    useful = stats.schema_positive + stats.exact_positive
    if stats.proposal_compute or useful:
        per = (stats.proposal_compute / useful) if useful else 0.0
        print(
            f"proposal compute: classify_steps={stats.proposal_classify_reduction_steps} "
            f"exact_score_compressions={stats.proposal_exact_score_compressions} "
            f"total={stats.proposal_compute} per_useful={per:.1f}"
        )
    print(f"probations started: {stats.probations_started}")
    print(f"probations failed: {stats.probations_failed}")
    print(f"discoveries (subsequent utility) / 10k: {stats.discoveries_per(10_000):.3f}")
    print(
        f"predictor: exact {state.predictor.exact_correct}/{state.predictor.attempts} "
        f"({state.predictor.score():.3f}) "
        f"class {state.predictor.class_correct}/{state.predictor.attempts} "
        f"({state.predictor.class_score():.3f}) "
        f"coverage {state.predictor.coverage():.3f}"
    )
    if state.predictor.nll_count:
        print(
            f"predictor bits/obs: spine {state.predictor.bits_per_obs():.3f}  "
            f"head {state.predictor.head_log_loss_bits / state.predictor.nll_count:.3f}  "
            f"arity {state.predictor.arity_log_loss_bits / state.predictor.nll_count:.3f}  "
            f"majority {state.predictor.baseline_bits_per_obs():.3f}  "
            f"({state.predictor.bits_ratio():.2f}x vs majority)"
        )
    print(f"historical rejects: {stats.abstractions_rejected}")
    print(f"macros retired: {stats.macros_retired}")
    print(f"macros promoted: {stats.macros_promoted}")
    print(f"rollbacks: {stats.rollbacks}")
    if stats.last_macro:
        print(f"last macro: {stats.last_macro} at tick {stats.last_macro_tick}")
    if stats.last_discovery:
        print(f"last discovery: {stats.last_discovery} at tick {stats.last_discovery_tick}")
    for item in state.library.live_items():
        print(
            f"  {item.id} [{item.status}] := {item.definition_size} nodes "
            f"gain={item.dl_gain:.1f} hist={item.discovery_occurrences} "
            f"g1={item.g1_reuse} natural={item.natural_future_reuse} "
            f"heldout={item.heldout_reuse} class={item.behavior_class} "
            f"depth={state.library.depth_of(item.id)}"
        )
    for cand in state.probation:
        print(
            f"  {cand.id} [shadow] := {cand.definition_size} nodes "
            f"hist={cand.historical_occurrences} seen={cand.behaviors_seen} "
            f"G={cand.score:.1f} uses={cand.helpful_uses} "
            f"programs={len(cand.helpful_programs)} "
            f"ctx={len(cand.helpful_contexts)} class={cand.behavior_class}"
        )


def _fmt_tick(tick: int) -> str:
    return f"{tick:06d}"


def render_events(
    events: list[StepEvent],
    display: dict,
    verbose: bool,
    state: CognitiveState,
) -> None:
    tick = display.get("tick", state.tick)
    kinds = {e.kind for e in events}

    if display.get("exhausted"):
        if verbose or tick % 100 == 0:
            print(f"[tick {_fmt_tick(tick)}] generator exhausted ({display.get('generator')})")
        return

    highlighted = kinds & {
        "MACRO_ACCEPTED",
        "PROBATION_STARTED",
        "TRANSFER",
        "DISCOVERY",
        "LIBRARY",
        "META",
        "RETIRE",
        "PROMOTE",
        "REJECT",
    }
    early = tick <= 3
    if verbose or early or highlighted:
        if "MACRO_ACCEPTED" in kinds or "PROBATION_STARTED" in kinds:
            _print_macro(events, tick)
        if "REJECT" in kinds:
            _print_reject(events, tick)
        if "TRANSFER" in kinds:
            _print_transfer(events, tick)
        if "DISCOVERY" in kinds:
            _print_discovery(events, tick)
        if "META" in kinds:
            _print_meta(events, tick)
        if "RETIRE" in kinds:
            _print_retire(events, tick)
        if verbose or early:
            print(f"[tick {_fmt_tick(tick)}]")
            print(f"generator={display.get('generator')}")
            print(f"candidate size={display.get('candidate_size')}")
            print(f"context={display.get('context')}")
            print(f"result size={display.get('result_size')}")
            print(f"reductions={display.get('reductions')}")
            if verbose:
                print(f"candidate: {display.get('candidate')}")
                print(f"result: {display.get('result')} ({display.get('status')})")
                print(f"behavior class: {display.get('behavior_class')}")
                print(f"prediction: {display.get('prediction')}")
            print()
    elif tick % DEFAULT_LIMITS.status_every == 0:
        payload = library_status_payload(state)
        print(
            f"[tick {_fmt_tick(tick)}] "
            f"{display.get('generator')} "
            f"size={display.get('candidate_size')} "
            f"ctx={display.get('context')} "
            f"steps={display.get('reductions')} "
            f"lib={display.get('library_size')} "
            f"beh={payload['behaviors']} "
            f"abs={payload['active']} "
            f"Y|L={payload['outcome_compression']:.2f}x"
        )


def _print_macro(events: list[StepEvent], tick: int) -> None:
    for ev in events:
        if ev.kind not in {"MACRO_ACCEPTED", "PROBATION_STARTED"}:
            continue
        p = ev.payload
        print()
        label = "PROBATION STARTED" if ev.kind == "PROBATION_STARTED" else "MACRO ACCEPTED"
        print(f"[tick {_fmt_tick(tick)}] {label} {p['id']}")
        print(f"syntax: {p['syntax']}")
        print(f"normal form: {p['normal_form']}")
        print(f"historical occurrences: {p['historical_occurrences']}")
        print(f"past DL gain: {p['past_dl_gain']}")
        print(f"behavior class: {p['behavior_class']}")
        print()


def _print_reject(events: list[StepEvent], tick: int) -> None:
    for ev in events:
        if ev.kind != "REJECT":
            continue
        p = ev.payload
        if p.get("reason") != "failed_probation":
            continue
        print(
            f"[tick {_fmt_tick(tick)}] REJECT {p.get('id', '?')} failed_probation "
            f"G={p.get('future_dl_gain')} programs={p.get('helpful_programs')} "
            f"ctx={p.get('contexts')} uses={p.get('helpful_uses')}"
        )


def _print_transfer(events: list[StepEvent], tick: int) -> None:
    for ev in events:
        if ev.kind != "TRANSFER":
            continue
        p = ev.payload
        print()
        print(f"[tick {_fmt_tick(tick)}] TRANSFER {p['id']}")
        print(f"natural={p.get('natural_future_reuse')} heldout={p.get('heldout_reuse')} g1={p.get('g1_reuse')}")
        print(f"context: {p.get('context')}")
        print(f"applied: {p.get('applied')}")
        print(f"outcome: {p.get('outcome')}")
        print()


def _print_discovery(events: list[StepEvent], tick: int) -> None:
    for ev in events:
        if ev.kind != "DISCOVERY":
            continue
        p = ev.payload
        print()
        print(f"[tick {_fmt_tick(tick)}] DISCOVERY {p['id']}")
        print(f"future DL gain: {p.get('future_dl_gain')}")
        print(f"contexts: {p.get('contexts')}")
        print(f"natural={p.get('natural_future_reuse')} heldout={p.get('heldout_reuse')}")
        print()


def _print_meta(events: list[StepEvent], tick: int) -> None:
    for ev in events:
        if ev.kind != "META":
            continue
        p = ev.payload
        print(f"[tick {_fmt_tick(tick)}] META")
        print(f"abstraction {p['id']} parents={p['parents']}")
        print(f"multi-level dependency depth: {p['depth']}")
        print()


def _print_retire(events: list[StepEvent], tick: int) -> None:
    for ev in events:
        if ev.kind != "RETIRE":
            continue
        p = ev.payload
        ident = p.get("id", "?")
        if "old_dl" in p and "new_dl" in p:
            print(f"[tick {_fmt_tick(tick)}] RETIRE {ident} dl {p['old_dl']}->{p['new_dl']}")
            continue
        reason = p.get("reason", "retired")
        extras: list[str] = [reason]
        if "future_dl_gain" in p:
            extras.append(f"gain={p['future_dl_gain']}")
        if "contexts" in p:
            extras.append(f"contexts={p['contexts']}")
        if "tau" in p:
            extras.append(f"tau={p['tau']}")
        if "min_contexts" in p:
            extras.append(f"min_contexts={p['min_contexts']}")
        print(f"[tick {_fmt_tick(tick)}] RETIRE {ident} {' '.join(extras)}")


def resolve_live_dir(args: argparse.Namespace) -> Path:
    if args.run_id:
        return live_dir(args.run_id)
    return args.state_dir


def _write_exit_snapshot(
    state: CognitiveState,
    limits: Limits,
    state_dir: Path,
    notes: str,
    root: Path | None = None,
    run_id: str = "",
) -> Path | None:
    try:
        if run_id:
            dest = checkpoint_dir(run_id, state.tick)
            include_sqlite = False
        else:
            dest = snapshot_dir(root or Path("."), PROTOCOL_VERSION, state.tick)
            include_sqlite = True
        sqlite_path = state_dir / "state.sqlite"
        return export_snapshot(
            state,
            limits,
            sqlite_path if sqlite_path.exists() else None,
            dest,
            notes=notes,
            include_sqlite=include_sqlite,
        )
    except OSError as exc:
        print(f"snapshot failed: {exc}")
        return None


def _write_confirm_files(dest: Path, report) -> None:
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    summary = dest / "summary"
    summary.mkdir(parents=True, exist_ok=True)
    (dest / "confirm.txt").write_text(format_confirm(report) + "\n", encoding="utf-8")
    from storage.snapshot import _write_csv

    if getattr(report, "leave_one_out", None):
        _write_csv(summary / "leave_one_out.csv", list(report.leave_one_out))
    if getattr(report, "confirm_detail", None):
        _write_csv(summary / "confirm_detail.csv", list(report.confirm_detail))


def persist_events(log: EventLog, events: list[StepEvent], tick: int) -> None:
    for ev in events:
        log.append(ev.kind, tick, **ev.payload)
    log.flush()


def run_session(
    state_dir: Path,
    ticks: int = 0,
    verbose: bool = False,
    reset: bool = False,
    seed: int = 0,
    report: bool = True,
    mode: str = "g0",
    official: bool = False,
    snapshot_root: Path | None = None,
    exact_only: bool = False,
    v3_prior: bool = False,
    train_only: bool = False,
    run_id: str = "",
    n_controls: int = HOLDOUT_CONTROL_REPLICATES,
    cpu_affinity: tuple[int, ...] = (),
) -> CognitiveState:
    if reset and state_dir.exists():
        shutil.rmtree(state_dir)
        if run_id:
            from storage.runs import run_root

            root = run_root(run_id)
            if root.exists():
                shutil.rmtree(root)
    state_dir.mkdir(parents=True, exist_ok=True)

    limits = make_limits(official=official, exact_only=exact_only, v3_prior=v3_prior)
    store, state = load_or_init(state_dir, seed)
    if run_id:
        state.run_id = run_id
    refuse, warning = _resume_guard(state, limits, official=official)
    if refuse:
        store.close()
        raise SystemExit(warning)
    if warning and report:
        print(warning)
        print()
    freeze_run_identity(state, limits, seed)
    if run_id:
        write_run_json(
            run_json_path(run_id),
            run_id=run_id,
            arm=arm_name(exact_only=exact_only),
            state=state,
            limits=limits,
            seed=seed,
            cpu_affinity=cpu_affinity,
        )
        append_session_event(
            sessions_path(run_id),
            session_start_record(
                pid=os.getpid(),
                cpu_affinity=cpu_affinity,
                source_hash=state.run_source_hash,
                start_tick=state.tick,
            ),
        )
    if state.tick == 0 and limits.use_v3_prior and state.proposal_model.n_trials == 0:
        from cognition.prior import apply_v3_prior

        seeded = apply_v3_prior(state.proposal_model)
        if report:
            print(f"proposal model seeded from v3 prior: {seeded} trials")
    log = EventLog(state_dir / "events.jsonl")
    state.search.enumerator.max_size = limits.max_generated_size
    if mode:
        state.search.mode = mode

    if report:
        if state.tick == 0:
            print("cognition v0 — SK substrate, G0/G1 compete, behavioral probes")
            if official:
                print(
                    f"official training: G0 max size {limits.max_generated_size}; "
                    "stop when the size-13 enumerator is exhausted"
                )
            print("ctrl+c checkpoints and exits")
            print()
        else:
            print(f"resumed at tick {state.tick}, version {state.version}")
            print()

    ran = 0
    interrupted = False
    started_complete = official and official_training_complete(state)
    reached_horizon = started_complete
    try:
        while True:
            if official and official_training_complete(state):
                reached_horizon = True
                if report:
                    print(
                        f"[tick {_fmt_tick(state.tick)}] official G0 size-13 exhausted "
                        f"(emitted={state.search.g0_emitted} scanned={state.search.g0.scanned} "
                        f"skipped={state.search.g0.skipped_seen}) — stopping"
                    )
                break
            if ticks > 0 and ran >= ticks:
                break
            result = cognitive_step(state, limits)
            persist_events(log, result.events, state.tick)
            store.persist_step(state, limits)
            if report:
                render_events(result.events, result.display, verbose, state)
                sys.stdout.flush()
            ran += 1
            if state.tick in EVAL_POINTS:
                snap = _write_exit_snapshot(
                    state,
                    limits,
                    state_dir,
                    notes="training diagnostic",
                    root=snapshot_root,
                    run_id=run_id,
                )
                if report and snap is not None:
                    print(f"snapshot: {snap}")
            if official and official_training_complete(state):
                reached_horizon = True
                break
            if result.display.get("exhausted") and state.search.exhausted(state.library):
                if report:
                    print(f"[tick {_fmt_tick(state.tick)}] both generators exhausted — stopping")
                if official:
                    reached_horizon = True
                break
            if state.tick % 500 == 0 and report:
                payload = library_status_payload(state)
                print()
                print(f"[tick {_fmt_tick(state.tick)}] LIBRARY")
                print(f"abstractions: {payload['abstractions']}")
                print(f"active: {payload['active']}")
                print(f"DL(Y|L): {payload['outcome_given_l']} / {payload['outcome_raw']}")
                print(f"diagnostic two-part: {payload['encoded_size']} / {payload['archive_raw_size']}")
                print()
    except KeyboardInterrupt:
        interrupted = True
        if report:
            print("\ninterrupted — writing checkpoint")
    finally:
        store.save(state, limits)
        log.append("CHECKPOINT", state.tick, version=state.version, archive=len(state.archive))
        log.flush()
        log.close()
        store.close()
        snap = _write_exit_snapshot(
            state,
            limits,
            state_dir,
            notes="session exit" if not reached_horizon else "size-13 training completion",
            root=snapshot_root,
            run_id=run_id,
        )
        if run_id:
            update_run_end(
                run_json_path(run_id),
                state.tick,
                complete=bool(reached_horizon),
            )
            if interrupted:
                reason = "interrupt"
            elif reached_horizon:
                reason = "complete"
            else:
                reason = "session_exit"
            append_session_event(
                sessions_path(run_id),
                session_end_record(pid=os.getpid(), end_tick=state.tick, reason=reason),
            )
        if report:
            print()
            print_status(state)
            if snap is not None:
                print(f"snapshot: {snap}")
        finished_now = official and reached_horizon and not started_complete
        if finished_now and not interrupted and not train_only:
            if report:
                print()
                print("official horizon reached — running untouched size-15 confirmation")
            conf = evaluate_holdout(
                state, limits=limits, seed=seed, n_controls=n_controls
            )
            if report:
                print(format_confirm(conf))
            if snap is not None:
                _write_confirm_files(snap, conf)
    return state


def import_legacy_run(
    src: Path,
    run_id: str,
    *,
    exact_only: bool,
    seed: int,
    root: Path | None = None,
    protocol: str = PROTOCOL_VERSION,
) -> Path:
    """Load a legacy state directory and write the new run checkpoint (no sqlite)."""
    from storage.provenance import canonical_config, config_hash

    store = SqliteStateStore(src)
    try:
        state = store.load()
    finally:
        store.close()
    source_man: dict = {}
    man = src / "manifest.json"
    if man.exists():
        source_man = json.loads(man.read_text(encoding="utf-8"))
    if not state.run_commit:
        state.run_commit = str(source_man.get("source_commit", "") or "")
    if source_man.get("dirty_at_start") is True or source_man.get("dirty") is True:
        state.dirty_at_start = True
    state.run_id = run_id
    if protocol == PROTOCOL_VERSION:
        # Current protocol: reconstruct arm config so P and E hashes differ.
        limits = make_limits(exact_only=exact_only, v3_prior=True)
        state.run_config = canonical_config(limits, seed)
        state.run_config_hash = config_hash(state.run_config)
    else:
        # Historical protocol: never rewrite provenance from current defaults.
        limits = Limits()
        src_hash = str(source_man.get("config_hash") or state.run_config_hash or "")
        state.run_config_hash = src_hash
        if isinstance(source_man.get("config"), dict):
            state.run_config = dict(source_man["config"])
        elif not state.run_config:
            state.run_config = {"protocol": protocol, "seed": seed}
    dest_root = live_dir(run_id, protocol=protocol, root=root)
    dest_root.mkdir(parents=True, exist_ok=True)
    write_run_json(
        run_json_path(run_id, protocol=protocol, root=root),
        run_id=run_id,
        arm=arm_name(exact_only=exact_only),
        state=state,
        limits=limits,
        seed=seed,
        protocol=protocol,
    )
    dest = checkpoint_dir(run_id, state.tick, protocol=protocol, root=root)
    export_snapshot(
        state,
        limits,
        None,
        dest,
        notes=f"imported from {src.as_posix()} (proposal_compute unavailable)",
        include_sqlite=False,
        proposal_compute="unavailable",
        protocol=protocol,
    )
    update_run_end(run_json_path(run_id, protocol=protocol, root=root), state.tick, complete=True)
    return dest


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, OSError):
        pass
    args = parse_args(argv)
    try:
        affinity = set_cpu_affinity(args.cpu_core)
    except ValueError as exc:
        print(exc)
        return 2
    if args.cpu_core is not None:
        print(f"cpu affinity: logical CPU {args.cpu_core}")
    if args.validate_pair:
        result = validate_pair(args.validate_pair[0], args.validate_pair[1])
        print(format_pair_validation(result))
        return 0 if result.compatible else 2
    if args.import_run:
        if not args.run_id:
            print("--import-run requires --run-id")
            return 2
        dest = import_legacy_run(
            args.import_run,
            args.run_id,
            exact_only=args.exact_only or infer_exact_only(args.run_id),
            seed=args.seed,
            protocol=args.import_protocol or PROTOCOL_VERSION,
        )
        print(f"imported {args.import_run} -> {dest}")
        return 0
    state_dir: Path = resolve_live_dir(args)
    if args.reset and not (
        args.ablate or args.snapshot or args.eval or args.confirm or args.status
    ):
        if args.run_id:
            from storage.runs import run_root as _run_root

            doomed = _run_root(args.run_id)
            if doomed.exists():
                shutil.rmtree(doomed)
        elif state_dir.exists():
            shutil.rmtree(state_dir)
        args.reset = False
    if args.confirm and args.run_id:
        other = sibling_run_id(args.run_id)
        if other is not None:
            pair = validate_pair(args.run_id, other)
            if pair.errors or pair.warnings or pair.compatible:
                if Path(run_json_path(other)).exists():
                    print(format_pair_validation(pair))
                    print()
                    if args.official and not pair.compatible:
                        return 2
    if args.ablate:
        store, frozen = load_or_init(state_dir, args.seed)
        try:
            if store.exists() and frozen.tick > 0:
                report = run_ablation(
                    freeze_tick=frozen.tick,
                    budget=args.budget,
                    limits=make_limits(official=args.official, exact_only=args.exact_only),
                    seed=args.seed,
                    frozen=frozen,
                    n_controls=ablate_control_count(args.controls),
                )
            else:
                report = run_ablation(
                    freeze_tick=args.freeze_tick,
                    budget=args.budget,
                    limits=make_limits(),
                    seed=args.seed,
                    n_controls=ablate_control_count(args.controls),
                )
        finally:
            store.close()
        print(format_report(report))
        return 0
    if args.snapshot:
        store, state = load_or_init(state_dir, args.seed)
        try:
            if args.run_id:
                dest = checkpoint_dir(args.run_id, state.tick)
                include_sqlite = False
            else:
                dest = snapshot_dir(args.snapshot_root, PROTOCOL_VERSION, state.tick)
                include_sqlite = True
            export_snapshot(
                state,
                make_limits(),
                store.path if store.path.exists() else None,
                dest,
                notes=args.snapshot_notes or "manual snapshot",
                include_sqlite=include_sqlite,
            )
        finally:
            store.close()
        print(f"snapshot: {dest}")
        return 0
    if args.eval:
        store, state = load_or_init(state_dir, args.seed)
        try:
            ev = evaluate_future(state, args.eval_budget, limits=make_limits(), seed=args.seed)
        finally:
            store.close()
        print(format_eval(ev))
        return 0
    if args.confirm:
        lock = RunLock(state_dir / "run.lock")
        try:
            lock.__enter__()
        except RunLockError as exc:
            print(exc)
            return 2
        store, state = load_or_init(state_dir, args.seed)
        try:
            if args.official and not official_training_complete(state):
                print(
                    "official confirm refused: G0 size-13 enumerator is not exhausted "
                    f"(size={state.search.g0.size} max={state.search.g0.max_size} "
                    f"emitted={state.search.g0_emitted})"
                )
                return 2
            terms = select_holdout()
            leak = holdout_overlap(state.archive, terms)
            if args.official and leak["any_overlap"] > 0:
                print(
                    "official confirm refused: holdout leakage "
                    f"candidates={leak['candidate_overlap']} applied={leak['applied_overlap']}"
                )
                return 2
            limits = limits_for_frozen(
                state,
                make_limits(official=args.official, exact_only=args.exact_only),
            )
            report = evaluate_holdout(
                state,
                limits=limits,
                seed=args.seed,
                n_controls=confirm_control_count(args.controls),
            )
            dest = None
            if args.run_id:
                dest = checkpoint_dir(args.run_id, state.tick)
                _write_confirm_files(dest, report)
        finally:
            store.close()
            lock.__exit__(None, None, None)
        print(format_confirm(report))
        if args.run_id and dest is not None:
            print(f"confirm: {dest}")
        return 0
    if args.status:
        try:
            store = open_store(state_dir)
        except Exception:
            store = None
        if store is None or not store.exists():
            json_store = CheckpointStore(state_dir)
            if not json_store.exists():
                print("no checkpoint found")
                return 1
            print_status(json_store.load())
            return 0
        loaded = store.load()
        store.close()
        print_status(loaded)
        return 0
    try:
        with RunLock(state_dir / "run.lock"):
            run_session(
                state_dir=state_dir,
                ticks=args.ticks,
                verbose=args.verbose,
                reset=args.reset,
                seed=args.seed,
                report=True,
                mode=args.mode,
                official=args.official,
                snapshot_root=args.snapshot_root,
                exact_only=args.exact_only,
                v3_prior=args.v3_prior,
                train_only=args.train_only,
                run_id=args.run_id,
                n_controls=confirm_control_count(args.controls),
                cpu_affinity=affinity,
            )
    except RunLockError as exc:
        print(exc)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
