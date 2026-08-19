"""SQLite + interned term DAG. Authoritative live checkpoint.

One transaction per persist_step so a crash never mixes ticks.
JSONL events remain a diagnostic audit log, not source of truth.
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path

from cognition.behavior import Behavior
from cognition.library import Abstraction, Library
from cognition.predictor import Predictor
from cognition.proposal_model import ProposalModel
from cognition.probation import ProbationCandidate, ProbationTrial, extract_legacy_probation
from cognition.protocol import PROTOCOL_VERSION, source_commit
from storage.provenance import collect_provenance
from cognition.search import Search
from cognition.state import Archive, ArchiveEntry, CognitiveState, Stats, VersionRecord
from core.limits import Limits
from core.term import Apply, Atom, Quote, Reference, Term, term_depth, term_size
from storage.checkpoint import CheckpointStore
from storage.objects import content_hash


SCHEMA_VERSION = 6

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS terms (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    name TEXT,
    func_id INTEGER,
    arg_id INTEGER,
    body_id INTEGER,
    hash TEXT NOT NULL UNIQUE,
    size INTEGER NOT NULL,
    depth INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS archive (
    term_id INTEGER PRIMARY KEY,
    result_id INTEGER,
    status TEXT NOT NULL,
    steps INTEGER NOT NULL,
    first_tick INTEGER NOT NULL,
    frequency INTEGER NOT NULL,
    generator TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS behaviors (
    id INTEGER PRIMARY KEY,
    tick INTEGER NOT NULL,
    program_id INTEGER NOT NULL,
    applied_id INTEGER NOT NULL,
    outcome_id INTEGER NOT NULL,
    context_json TEXT NOT NULL,
    status TEXT NOT NULL,
    steps INTEGER NOT NULL,
    behavior_class TEXT NOT NULL,
    generator TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS abstractions (
    role TEXT NOT NULL,
    name TEXT NOT NULL,
    definition_id INTEGER NOT NULL,
    discovery_tick INTEGER NOT NULL,
    discovery_context TEXT NOT NULL,
    dl_gain REAL NOT NULL,
    discovery_occurrences INTEGER NOT NULL,
    future_reuse INTEGER NOT NULL,
    g1_reuse INTEGER NOT NULL,
    natural_future_reuse INTEGER NOT NULL,
    heldout_reuse INTEGER NOT NULL,
    execution_cost INTEGER NOT NULL,
    helped INTEGER NOT NULL,
    failed INTEGER NOT NULL,
    active INTEGER NOT NULL,
    status TEXT NOT NULL,
    behavior_class TEXT NOT NULL,
    normal_form_pretty TEXT NOT NULL,
    probation_g0_seen INTEGER NOT NULL,
    probation_contexts TEXT NOT NULL,
    future_dl_gain REAL NOT NULL,
    next_serial INTEGER,
    probation_baseline TEXT NOT NULL DEFAULT '[]',
    PRIMARY KEY (role, name)
);
CREATE TABLE IF NOT EXISTS abstraction_parents (
    role TEXT NOT NULL,
    name TEXT NOT NULL,
    parent TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS predictor_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    attempts INTEGER NOT NULL,
    exact_correct INTEGER NOT NULL,
    class_correct INTEGER NOT NULL,
    unknown INTEGER NOT NULL,
    capacity INTEGER NOT NULL,
    log_loss_bits REAL NOT NULL DEFAULT 0,
    baseline_log_loss_bits REAL NOT NULL DEFAULT 0,
    nll_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS predictor_global (
    klass TEXT PRIMARY KEY,
    count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS predictor_counts (
    spine TEXT NOT NULL,
    klass TEXT NOT NULL,
    count INTEGER NOT NULL,
    PRIMARY KEY (spine, klass)
);
CREATE TABLE IF NOT EXISTS search_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stats (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history (
    seq INTEGER PRIMARY KEY,
    blob TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rejected (
    hash TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS library_meta (
    role TEXT PRIMARY KEY,
    next_serial INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS probation (
    name TEXT PRIMARY KEY,
    blob TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS probation_log (
    seq INTEGER PRIMARY KEY,
    blob TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS predictor_blob (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
"""


class SqliteStateStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "state.sqlite"
        self.manifest_path = self.directory / "manifest.json"
        self._conn = sqlite3.connect(self.path)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA)
        self._ensure_columns()
        self._term_ids: dict[str, int] = {}
        self._load_term_id_cache()
        self._written_behaviors = self._count("behaviors")

    def exists(self) -> bool:
        row = self._conn.execute(
            "SELECT value FROM meta WHERE key='tick'"
        ).fetchone()
        return row is not None

    def close(self) -> None:
        self._conn.close()

    def persist_step(self, state: CognitiveState, limits: Limits | None = None) -> None:
        self._write_all(state, limits)

    def save(self, state: CognitiveState, limits: Limits | None = None) -> None:
        self._write_all(state, limits)
        self._write_manifest(state)

    def load(self) -> CognitiveState:
        meta = {k: v for k, v in self._conn.execute("SELECT key, value FROM meta")}
        if "tick" not in meta:
            raise ValueError("empty sqlite store")
        terms = self._load_terms()
        library = self._load_library("current", terms)
        state = CognitiveState(
            tick=int(meta["tick"]),
            version=int(meta.get("cognitive_version", 0)),
            seed=int(meta.get("seed", 0)),
            schema_version=SCHEMA_VERSION,
            library=library,
            predictor=self._load_predictor(),
            proposal_model=self._load_proposal_model(meta),
            search=Search.restore(json.loads(self._one("search_state")), library),
            stats=Stats.from_obj(json.loads(self._one("stats"))),
            history=[
                VersionRecord.from_obj(json.loads(blob))
                for (blob,) in self._conn.execute("SELECT blob FROM history ORDER BY seq")
            ],
        )
        state.heldout = meta.get("heldout", "0") == "1"
        state.run_commit = str(meta.get("run_commit", "") or "")
        state.run_config_hash = str(meta.get("run_config_hash", "") or "")
        state.run_id = str(meta.get("run_id", "") or "")
        state.run_source_hash = str(meta.get("run_source_hash", "") or "")
        raw_dirty_paths = meta.get("run_dirty_paths")
        if raw_dirty_paths:
            try:
                loaded_paths = json.loads(raw_dirty_paths)
                if isinstance(loaded_paths, list):
                    state.run_dirty_paths = [str(p) for p in loaded_paths]
            except json.JSONDecodeError:
                state.run_dirty_paths = []
        raw_cfg = meta.get("run_config")
        if raw_cfg:
            try:
                state.run_config = json.loads(raw_cfg)
            except json.JSONDecodeError:
                state.run_config = {}
        if "dirty_at_start" in meta:
            state.dirty_at_start = meta.get("dirty_at_start") == "1"
        boot = self._load_library("boot", terms)
        if boot.items or boot.next_serial:
            state.library_snapshots = {0: boot}
        prev = self._load_library("prev", terms)
        if prev.items or prev.next_serial != 1:
            state.prev_library = prev
        state.archive = self._load_archive(terms)
        state.probation = self._load_probation()
        if not state.probation:
            state.probation = extract_legacy_probation(state.library)
        state.probation_log = self._load_probation_log()
        if not state.history:
            state.__post_init__()
        self._written_behaviors = len(state.archive.behaviors)
        return state

    def _write_all(self, state: CognitiveState, limits: Limits | None) -> None:
        conn = self._conn
        with conn:
            self._upsert_meta(state, limits)
            self._write_library(state.library, "current")
            if 0 in state.library_snapshots:
                self._write_library(state.library_snapshots[0], "boot")
            if state.prev_library is not None:
                self._write_library(state.prev_library, "prev")
            else:
                conn.execute("DELETE FROM abstractions WHERE role='prev'")
                conn.execute("DELETE FROM abstraction_parents WHERE role='prev'")
            self._write_predictor(state.predictor)
            conn.execute("DELETE FROM search_state")
            conn.execute(
                "INSERT INTO search_state(id, blob) VALUES (1, ?)",
                (json.dumps(state.search.snapshot(), sort_keys=True),),
            )
            conn.execute("DELETE FROM stats")
            conn.execute(
                "INSERT INTO stats(id, blob) VALUES (1, ?)",
                (json.dumps(state.stats.to_obj(), sort_keys=True),),
            )
            conn.execute("DELETE FROM history")
            for i, rec in enumerate(state.history):
                conn.execute(
                    "INSERT INTO history(seq, blob) VALUES (?, ?)",
                    (i, json.dumps(rec.to_obj(), sort_keys=True)),
                )
            self._write_archive(state.archive)
            self._write_new_behaviors(state.archive)
            conn.execute("DELETE FROM rejected")
            conn.executemany(
                "INSERT INTO rejected(hash) VALUES (?)",
                [(h,) for h in sorted(state.archive.rejected_hashes)],
            )
            self._write_probation(state.probation)
            self._write_probation_log(state.probation_log)

    def intern(self, term: Term | None) -> int | None:
        if term is None:
            return None
        h = content_hash(term)
        cached = self._term_ids.get(h)
        if cached is not None:
            return cached
        row = self._conn.execute("SELECT id FROM terms WHERE hash=?", (h,)).fetchone()
        if row:
            self._term_ids[h] = row[0]
            return row[0]
        size = term_size(term)
        depth = term_depth(term)
        if isinstance(term, Atom):
            self._conn.execute(
                "INSERT INTO terms(kind,name,hash,size,depth) VALUES (?,?,?,?,?)",
                ("atom", term.name, h, size, depth),
            )
        elif isinstance(term, Reference):
            self._conn.execute(
                "INSERT INTO terms(kind,name,hash,size,depth) VALUES (?,?,?,?,?)",
                ("ref", term.name, h, size, depth),
            )
        elif isinstance(term, Quote):
            body_id = self.intern(term.body)
            self._conn.execute(
                "INSERT INTO terms(kind,body_id,hash,size,depth) VALUES (?,?,?,?,?)",
                ("quote", body_id, h, size, depth),
            )
        elif isinstance(term, Apply):
            func_id = self.intern(term.func)
            arg_id = self.intern(term.arg)
            self._conn.execute(
                "INSERT INTO terms(kind,func_id,arg_id,hash,size,depth) VALUES (?,?,?,?,?,?)",
                ("apply", func_id, arg_id, h, size, depth),
            )
        else:
            raise TypeError(f"unknown term {type(term)}")
        tid = int(self._conn.execute("SELECT id FROM terms WHERE hash=?", (h,)).fetchone()[0])
        self._term_ids[h] = tid
        return tid

    def _write_archive(self, archive: Archive) -> None:
        for entry in archive.entries.values():
            tid = self.intern(entry.term)
            rid = self.intern(entry.result)
            self._conn.execute(
                """
                INSERT INTO archive(term_id,result_id,status,steps,first_tick,frequency,generator)
                VALUES (?,?,?,?,?,?,?)
                ON CONFLICT(term_id) DO UPDATE SET
                    result_id=excluded.result_id,
                    status=excluded.status,
                    steps=excluded.steps,
                    frequency=excluded.frequency
                """,
                (
                    tid,
                    rid,
                    entry.status,
                    entry.steps,
                    entry.tick,
                    entry.frequency,
                    entry.generator,
                ),
            )

    def _write_new_behaviors(self, archive: Archive) -> None:
        start = self._written_behaviors
        for beh in archive.behaviors[start:]:
            ctx = [self.intern(a) for a in beh.args]
            self._conn.execute(
                """
                INSERT INTO behaviors(
                    tick,program_id,applied_id,outcome_id,context_json,
                    status,steps,behavior_class,generator
                ) VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (
                    beh.tick,
                    self.intern(beh.program),
                    self.intern(beh.applied),
                    self.intern(beh.outcome),
                    json.dumps(ctx),
                    beh.status,
                    beh.steps,
                    beh.behavior_class,
                    beh.generator,
                ),
            )
        self._written_behaviors = len(archive.behaviors)

    def _write_library(self, library: Library, role: str) -> None:
        self._conn.execute("DELETE FROM abstractions WHERE role=?", (role,))
        self._conn.execute("DELETE FROM abstraction_parents WHERE role=?", (role,))
        self._conn.execute(
            "INSERT INTO library_meta(role,next_serial) VALUES (?,?) ON CONFLICT(role) DO UPDATE SET next_serial=excluded.next_serial",
            (role, library.next_serial),
        )
        for item in library.items.values():
            self._conn.execute(
                """
                INSERT INTO abstractions(
                    role,name,definition_id,discovery_tick,discovery_context,dl_gain,
                    discovery_occurrences,future_reuse,g1_reuse,natural_future_reuse,
                    heldout_reuse,execution_cost,helped,failed,active,status,
                    behavior_class,normal_form_pretty,probation_g0_seen,
                    probation_contexts,future_dl_gain,next_serial,probation_baseline
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    role,
                    item.id,
                    self.intern(item.definition),
                    item.discovery_tick,
                    item.discovery_context,
                    item.dl_gain,
                    item.discovery_occurrences,
                    item.future_reuse,
                    item.g1_reuse,
                    item.natural_future_reuse,
                    item.heldout_reuse,
                    item.execution_cost,
                    item.helped,
                    item.failed,
                    1 if item.is_live else 0,
                    item.status,
                    item.behavior_class,
                    item.normal_form_pretty,
                    item.probation_g0_seen,
                    json.dumps(list(item.probation_contexts)),
                    item.future_dl_gain,
                    None,
                    json.dumps(list(item.probation_baseline_ids)),
                ),
            )
            for parent in item.parents:
                self._conn.execute(
                    "INSERT INTO abstraction_parents(role,name,parent) VALUES (?,?,?)",
                    (role, item.id, parent),
                )
        return None

    def _write_predictor(self, predictor: Predictor) -> None:
        self._conn.execute("DELETE FROM predictor_meta")
        self._conn.execute("DELETE FROM predictor_counts")
        self._conn.execute("DELETE FROM predictor_global")
        self._conn.execute(
            """
            INSERT INTO predictor_meta(
                id,attempts,exact_correct,class_correct,unknown,capacity,
                log_loss_bits,baseline_log_loss_bits,nll_count
            )
            VALUES (1,?,?,?,?,?,?,?,?)
            """,
            (
                predictor.attempts,
                predictor.exact_correct,
                predictor.class_correct,
                predictor.unknown,
                int(getattr(predictor, "capacity", 0) or 0),
                float(getattr(predictor, "log_loss_bits", 0.0) or 0.0),
                float(getattr(predictor, "baseline_log_loss_bits", 0.0) or 0.0),
                int(getattr(predictor, "nll_count", 0) or 0),
            ),
        )
        for spine, counter in predictor.table.items():
            for klass, count in counter.items():
                self._conn.execute(
                    "INSERT INTO predictor_counts(spine,klass,count) VALUES (?,?,?)",
                    (spine, klass, int(count)),
                )
        for klass, count in getattr(predictor, "global_counts", {}).items():
            self._conn.execute(
                "INSERT INTO predictor_global(klass,count) VALUES (?,?)",
                (klass, int(count)),
            )
        self._conn.execute("DELETE FROM predictor_blob")
        self._conn.execute(
            "INSERT INTO predictor_blob(id, blob) VALUES (1, ?)",
            (json.dumps(predictor.to_obj(), sort_keys=True),),
        )

    def _upsert_meta(self, state: CognitiveState, limits: Limits | None) -> None:
        pairs = {
            "schema_version": str(SCHEMA_VERSION),
            "tick": str(state.tick),
            "cognitive_version": str(state.version),
            "seed": str(state.seed),
            "heldout": "1" if state.heldout else "0",
            "source_commit": source_commit(),
            "protocol": PROTOCOL_VERSION,
            "run_commit": state.run_commit,
            "run_config_hash": state.run_config_hash,
            "run_config": json.dumps(state.run_config or {}, sort_keys=True),
            "run_id": state.run_id,
            "run_source_hash": state.run_source_hash,
            "run_dirty_paths": json.dumps(list(state.run_dirty_paths), sort_keys=True),
            "dirty_at_start": (
                "" if state.dirty_at_start is None else ("1" if state.dirty_at_start else "0")
            ),
            "proposal_model": json.dumps(state.proposal_model.to_obj(), sort_keys=True),
        }
        if state.run_commit:
            pairs["source_commit"] = state.run_commit
            pairs["config_hash"] = state.run_config_hash
            pairs["limits"] = json.dumps(state.run_config or {}, sort_keys=True)
        elif limits is not None:
            prov = collect_provenance(limits, state.seed)
            pairs["source_commit"] = prov.git_head
            pairs["dirty"] = "1" if prov.dirty else "0"
            pairs["config_hash"] = prov.config_hash
            pairs["limits"] = json.dumps(prov.config, sort_keys=True)
        self._conn.executemany(
            "INSERT INTO meta(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            list(pairs.items()),
        )

    def _write_manifest(self, state: CognitiveState) -> None:
        payload = {
            "tick": state.tick,
            "schema": SCHEMA_VERSION,
            "backend": "sqlite",
            "database": "state.sqlite",
            "source_commit": state.run_commit,
            "git_head": state.run_commit,
            "source_hash": state.run_source_hash,
            "protocol": PROTOCOL_VERSION,
            "dirty_at_start": state.dirty_at_start,
            "config_hash": state.run_config_hash,
            "run_id": state.run_id,
        }
        text = json.dumps(payload, indent=2, sort_keys=True)
        try:
            _write_sidecar(self.manifest_path, text)
        except OSError:
            # Sidecar only. SQLite already committed; a locked Windows dest
            # must not abort a live run.
            return

    def _load_terms(self) -> dict[int, Term]:
        rows = list(
            self._conn.execute(
                "SELECT id,kind,name,func_id,arg_id,body_id,hash FROM terms ORDER BY id"
            )
        )
        built: dict[int, Term] = {}
        pending = rows
        while pending:
            leftover = []
            for tid, kind, name, func_id, arg_id, body_id, hsh in pending:
                term: Term | None = None
                if kind == "atom":
                    term = Atom(str(name))
                elif kind == "ref":
                    term = Reference(str(name))
                elif kind == "quote" and body_id in built:
                    term = Quote(built[int(body_id)])
                elif kind == "apply" and func_id in built and arg_id in built:
                    term = Apply(built[int(func_id)], built[int(arg_id)])
                if term is None:
                    leftover.append((tid, kind, name, func_id, arg_id, body_id, hsh))
                    continue
                built[int(tid)] = term
                self._term_ids[str(hsh)] = int(tid)
            if len(leftover) == len(pending):
                raise ValueError("cyclic or incomplete term table")
            pending = leftover
        return built

    def _load_library(self, role: str, terms: dict[int, Term]) -> Library:
        lib = Library()
        rows = list(
            self._conn.execute(
                """
                SELECT name,definition_id,discovery_tick,discovery_context,dl_gain,
                       discovery_occurrences,future_reuse,g1_reuse,natural_future_reuse,
                       heldout_reuse,execution_cost,helped,failed,active,status,
                       behavior_class,normal_form_pretty,probation_g0_seen,
                       probation_contexts,future_dl_gain,next_serial,probation_baseline
                FROM abstractions WHERE role=?
                """,
                (role,),
            )
        )
        meta = self._conn.execute(
            "SELECT next_serial FROM library_meta WHERE role=?", (role,)
        ).fetchone()
        next_serial = int(meta[0]) if meta else 1
        for row in rows:
            name = row[0]
            if name == "":
                continue
            parents = tuple(
                p
                for (p,) in self._conn.execute(
                    "SELECT parent FROM abstraction_parents WHERE role=? AND name=?",
                    (role, name),
                )
            )
            lib.add(
                Abstraction(
                    id=name,
                    definition=terms[int(row[1])],
                    parents=parents,
                    discovery_tick=int(row[2]),
                    discovery_context=str(row[3]),
                    dl_gain=float(row[4]),
                    discovery_occurrences=int(row[5]),
                    future_reuse=int(row[6]),
                    g1_reuse=int(row[7]),
                    natural_future_reuse=int(row[8]),
                    heldout_reuse=int(row[9]),
                    execution_cost=int(row[10]),
                    helped=int(row[11]),
                    failed=int(row[12]),
                    active=bool(row[13]),
                    status=str(row[14]),
                    behavior_class=str(row[15]),
                    normal_form_pretty=str(row[16]),
                    probation_g0_seen=int(row[17]),
                    probation_contexts=tuple(json.loads(row[18] or "[]")),
                    future_dl_gain=float(row[19]),
                    probation_baseline_ids=tuple(json.loads(row[21] or "[]")),
                )
            )
        lib.next_serial = next_serial
        return lib

    def _load_proposal_model(self, meta: dict[str, str]) -> ProposalModel:
        raw = meta.get("proposal_model")
        if not raw:
            return ProposalModel()
        try:
            return ProposalModel.from_obj(json.loads(raw))
        except (TypeError, ValueError, json.JSONDecodeError):
            return ProposalModel()

    def _load_predictor(self) -> Predictor:
        blob = self._conn.execute("SELECT blob FROM predictor_blob WHERE id=1").fetchone()
        if blob:
            return Predictor.from_obj(json.loads(blob[0]))
        row = self._conn.execute(
            """
            SELECT attempts,exact_correct,class_correct,unknown,capacity,
                   log_loss_bits,baseline_log_loss_bits,nll_count
            FROM predictor_meta WHERE id=1
            """
        ).fetchone()
        pred = Predictor()
        if not row:
            return pred
        pred.attempts = int(row[0])
        pred.exact_correct = int(row[1])
        pred.class_correct = int(row[2])
        pred.unknown = int(row[3])
        pred.capacity = int(row[4])
        pred.log_loss_bits = float(row[5] or 0.0)
        pred.baseline_log_loss_bits = float(row[6] or 0.0)
        pred.nll_count = int(row[7] or 0)
        from collections import Counter

        for spine, klass, count in self._conn.execute(
            "SELECT spine,klass,count FROM predictor_counts"
        ):
            pred.table[str(spine)][str(klass)] = int(count)
        for key, counter in list(pred.table.items()):
            if not isinstance(counter, Counter):
                pred.table[key] = Counter(counter)
        pred.global_counts = Counter()
        for klass, count in self._conn.execute("SELECT klass,count FROM predictor_global"):
            pred.global_counts[str(klass)] = int(count)
        return pred

    def _load_archive(self, terms: dict[int, Term]) -> Archive:
        archive = Archive()
        for term_id, result_id, status, steps, first_tick, frequency, generator in self._conn.execute(
            "SELECT term_id,result_id,status,steps,first_tick,frequency,generator FROM archive"
        ):
            term = terms[int(term_id)]
            result = terms[int(result_id)] if result_id is not None else None
            h = content_hash(term)
            archive.entries[h] = ArchiveEntry(
                term=term,
                term_hash=h,
                result=result,
                result_hash=content_hash(result) if result is not None else None,
                status=str(status),
                steps=int(steps),
                tick=int(first_tick),
                frequency=int(frequency),
                generator=str(generator),
            )
            archive.raw_size += term_size(term) * int(frequency)
            from core.generator import pretty_key

            archive._seen_keys.add(pretty_key(term))
        for row in self._conn.execute(
            """
            SELECT tick,program_id,applied_id,outcome_id,context_json,status,steps,behavior_class,generator
            FROM behaviors ORDER BY id
            """
        ):
            ctx_ids = json.loads(row[4] or "[]")
            args = tuple(terms[int(i)] for i in ctx_ids)
            archive.add_behavior(
                Behavior(
                    program=terms[int(row[1])],
                    args=args,
                    applied=terms[int(row[2])],
                    outcome=terms[int(row[3])],
                    status=str(row[5]),
                    steps=int(row[6]),
                    tick=int(row[0]),
                    behavior_class=str(row[7]),
                    generator=str(row[8]),
                )
            )
        archive.rejected_hashes = {
            h for (h,) in self._conn.execute("SELECT hash FROM rejected")
        }
        return archive

    def _load_term_id_cache(self) -> None:
        for tid, hsh in self._conn.execute("SELECT id, hash FROM terms"):
            self._term_ids[str(hsh)] = int(tid)

    def _write_probation(self, items: list) -> None:
        self._conn.execute("DELETE FROM probation")
        for cand in items:
            self._conn.execute(
                "INSERT INTO probation(name, blob) VALUES (?, ?)",
                (cand.id, json.dumps(cand.to_obj(), sort_keys=True)),
            )

    def _load_probation(self) -> list:
        rows = list(self._conn.execute("SELECT blob FROM probation ORDER BY name"))
        return [ProbationCandidate.from_obj(json.loads(blob)) for (blob,) in rows]

    def _write_probation_log(self, items: list) -> None:
        self._conn.execute("DELETE FROM probation_log")
        for i, trial in enumerate(items):
            self._conn.execute(
                "INSERT INTO probation_log(seq, blob) VALUES (?, ?)",
                (i, json.dumps(trial.to_obj(), sort_keys=True)),
            )

    def _load_probation_log(self) -> list:
        try:
            rows = list(self._conn.execute("SELECT blob FROM probation_log ORDER BY seq"))
        except Exception:
            return []
        return [ProbationTrial.from_obj(json.loads(blob)) for (blob,) in rows]

    def _ensure_columns(self) -> None:
        self._add_column("abstractions", "probation_baseline", "TEXT NOT NULL DEFAULT '[]'")
        self._add_column("predictor_meta", "log_loss_bits", "REAL NOT NULL DEFAULT 0")
        self._add_column("predictor_meta", "baseline_log_loss_bits", "REAL NOT NULL DEFAULT 0")
        self._add_column("predictor_meta", "nll_count", "INTEGER NOT NULL DEFAULT 0")

    def _add_column(self, table: str, name: str, decl: str) -> None:
        cols = {row[1] for row in self._conn.execute(f"PRAGMA table_info({table})")}
        if name not in cols:
            self._conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")

    def _count(self, table: str) -> int:
        return int(self._conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    def _one(self, table: str) -> str:
        row = self._conn.execute(f"SELECT blob FROM {table} WHERE id=1").fetchone()
        if not row:
            raise ValueError(f"missing {table}")
        return str(row[0])


def _write_sidecar(path: Path, text: str, *, retries: int = 4, delay: float = 0.05) -> None:
    """Replace dest with text. Windows often denies os.replace while AV holds dest."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        os.replace(tmp, path)
        return
    except PermissionError:
        pass
    for _ in range(retries):
        time.sleep(delay)
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            continue
    try:
        path.write_text(text, encoding="utf-8")
    finally:
        tmp.unlink(missing_ok=True)


def migrate_json_to_sqlite(directory: Path) -> CognitiveState:
    """Load a JSON checkpoint and write the same cognition into SQLite."""
    json_store = CheckpointStore(directory)
    state = json_store.load()
    sql = SqliteStateStore(directory)
    try:
        sql.save(state)
    finally:
        sql.close()
    return state


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""
