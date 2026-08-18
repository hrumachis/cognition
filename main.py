"""Host entry point. Run the cognitive loop until interrupted.

    python main.py
    python main.py --verbose
    python main.py --reset
    python main.py --status
    python main.py --ticks 1000
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from cognition.evolution import StepEvent, cognitive_step, library_status_payload
from cognition.state import CognitiveState
from core.limits import DEFAULT_LIMITS, Limits
from storage.checkpoint import CheckpointStore
from storage.events import EventLog


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Self-constructing cognitive system (v0)")
    p.add_argument("--verbose", action="store_true", help="print per-tick traces")
    p.add_argument("--reset", action="store_true", help="wipe state and start from t=0")
    p.add_argument("--status", action="store_true", help="print checkpoint status and exit")
    p.add_argument("--ticks", type=int, default=0, help="run this many ticks then stop (0 = forever)")
    p.add_argument("--state-dir", type=Path, default=Path("state"), help="checkpoint directory")
    p.add_argument("--seed", type=int, default=0, help="deterministic seed (reserved)")
    return p.parse_args(argv)


def make_limits() -> Limits:
    return DEFAULT_LIMITS


def load_or_init(store: CheckpointStore, seed: int) -> CognitiveState:
    if store.exists():
        state = store.load()
        return state
    state = CognitiveState(seed=seed)
    return state


def print_status(state: CognitiveState) -> None:
    payload = library_status_payload(state)
    stats = state.stats
    avg_steps = (
        stats.total_reduction_steps / stats.terms_executed if stats.terms_executed else 0.0
    )
    print(f"tick: {state.tick}")
    print(f"cognitive version: {state.version}")
    print(f"generator: {state.search.active} size={state.search.enumerator.size} index={state.search.enumerator.index}")
    print(f"abstractions: {payload['abstractions']} (active {payload['active']})")
    print(f"max abstraction depth: {payload['max_depth']}")
    print(f"archive unique: {len(state.archive)}")
    print(f"archive raw size: {payload['archive_raw_size']}")
    print(f"encoded size: {payload['encoded_size']}")
    print(f"compression: {payload['compression']:.2f}x")
    print(f"terms executed: {stats.terms_executed}")
    print(f"average reduction steps: {avg_steps:.2f}")
    print(f"useful discoveries / 10k ticks: {stats.discoveries_per(10_000):.3f}")
    print(f"predictor: {state.predictor.correct}/{state.predictor.attempts} ({state.predictor.score():.3f})")
    print(f"rejected abstractions: {stats.abstractions_rejected}")
    print(f"retired abstractions: {stats.abstractions_retired}")
    print(f"promotions: {stats.promotions}")
    print(f"rollbacks: {stats.rollbacks}")
    if stats.last_discovery:
        print(f"last discovery: {stats.last_discovery} at tick {stats.last_discovery_tick}")
    for item in state.library.active_items():
        print(
            f"  {item.id} := {item.definition_size} nodes "
            f"gain={item.dl_gain:.1f} reuse={item.reuse_count} "
            f"depth={state.library.depth_of(item.id)}"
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
            print(f"[tick {_fmt_tick(tick)}] generator exhausted at size {state.search.enumerator.size}")
        return

    highlighted = kinds & {"DISCOVERY", "LIBRARY", "SEARCH CANDIDATE", "META", "RETIRE", "PROMOTE"}
    early = tick <= 3
    if verbose or early or highlighted:
        if "DISCOVERY" in kinds:
            _print_discovery(events, tick)
        if "META" in kinds:
            _print_meta(events, tick)
        if "RETIRE" in kinds:
            for ev in events:
                if ev.kind == "RETIRE":
                    print(f"[tick {_fmt_tick(tick)}] RETIRE {ev.payload['id']} dl {ev.payload['old_dl']}->{ev.payload['new_dl']}")
        if verbose or early:
            print(f"[tick {_fmt_tick(tick)}]")
            print(f"candidate size={display.get('candidate_size')}")
            print(f"result size={display.get('result_size')}")
            print(f"reductions={display.get('reductions')}")
            if verbose:
                print(f"candidate: {display.get('candidate')}")
                print(f"result: {display.get('result')} ({display.get('status')})")
                print(f"prediction: {display.get('prediction')}")
            print()
    elif tick % DEFAULT_LIMITS.status_every == 0:
        payload = library_status_payload(state)
        print(
            f"[tick {_fmt_tick(tick)}] "
            f"size={display.get('candidate_size')} "
            f"result={display.get('result_size')} "
            f"steps={display.get('reductions')} "
            f"lib={display.get('library_size')} "
            f"archive={display.get('archive')} "
            f"abs={payload['active']} "
            f"comp={payload['compression']:.2f}x"
        )


def _print_discovery(events: list[StepEvent], tick: int) -> None:
    for ev in events:
        if ev.kind != "DISCOVERY":
            continue
        p = ev.payload
        print()
        print(f"[tick {_fmt_tick(tick)}] DISCOVERY")
        print(f"new abstraction: {p['id']}")
        print(f"definition size: {p['definition_size']}")
        print(f"archive saving: {p['archive_saving']} symbols")
        print(f"reuse opportunities: {p['reuse_opportunities']}")
        print(f"accepted: yes")
        print(f"definition: {p['definition']}")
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


def persist_events(log: EventLog, events: list[StepEvent], tick: int) -> None:
    for ev in events:
        log.append(ev.kind, tick, **ev.payload)


def run_session(
    state_dir: Path,
    ticks: int = 0,
    verbose: bool = False,
    reset: bool = False,
    seed: int = 0,
    report: bool = True,
) -> CognitiveState:
    if reset and state_dir.exists():
        shutil.rmtree(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)

    limits = make_limits()
    store = CheckpointStore(state_dir)
    log = EventLog(state_dir / "events.jsonl")
    state = load_or_init(store, seed)
    state.search.enumerator.max_size = limits.max_generated_size

    if report:
        if state.tick == 0:
            print("cognition v0 — SK substrate, empty library")
            print("ctrl+c checkpoints and exits")
            print()
        else:
            print(f"resumed at tick {state.tick}, version {state.version}")
            print()

    ran = 0
    try:
        while True:
            if ticks > 0 and ran >= ticks:
                break
            result = cognitive_step(state, limits)
            persist_events(log, result.events, state.tick)
            if report:
                render_events(result.events, result.display, verbose, state)
                sys.stdout.flush()
            ran += 1
            if state.tick % limits.checkpoint_every == 0:
                store.save(state, limits)
                if report and verbose:
                    print(f"[tick {_fmt_tick(state.tick)}] CHECKPOINT")
            if state.tick % 500 == 0 and report:
                payload = library_status_payload(state)
                print()
                print(f"[tick {_fmt_tick(state.tick)}] LIBRARY")
                print(f"abstractions: {payload['abstractions']}")
                print(f"active: {payload['active']}")
                print(f"archive raw size: {payload['archive_raw_size']}")
                print(f"encoded size: {payload['encoded_size']}")
                print(f"compression: {payload['compression']:.2f}x")
                print()
    except KeyboardInterrupt:
        if report:
            print("\ninterrupted — writing checkpoint")
    finally:
        store.save(state, limits)
        log.append("CHECKPOINT", state.tick, version=state.version, archive=len(state.archive))
        log.close()
        if report:
            print()
            print_status(state)
    return state


def main(argv: list[str] | None = None) -> int:
    # A research loop is useless if the terminal stays silent under block buffering.
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, OSError):
        pass
    args = parse_args(argv)
    state_dir: Path = args.state_dir
    if args.status:
        store = CheckpointStore(state_dir)
        if not store.exists():
            print("no checkpoint found")
            return 1
        print_status(store.load())
        return 0
    run_session(
        state_dir=state_dir,
        ticks=args.ticks,
        verbose=args.verbose,
        reset=args.reset,
        seed=args.seed,
        report=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
