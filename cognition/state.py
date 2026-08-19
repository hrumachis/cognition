"""Cognitive state and experience archive.

The archive keeps generated syntax for diagnostics and a separate
behavior log. Description length and proposal use behaviors
(computations and outcomes), not raw candidate syntax.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from cognition.behavior import Behavior
from cognition.library import Library
from cognition.predictor import Predictor
from cognition.probation import ProbationCandidate, ProbationTrial
from cognition.proposal_model import ProposalModel
from cognition.search import Search
from core.term import Term, subterms, term_size
from storage.objects import content_hash


@dataclass
class Stats:
    ticks: int = 0
    terms_executed: int = 0
    unique_terms: int = 0
    unique_results: int = 0
    unique_behaviors: int = 0
    computed_behaviors: int = 0
    proposals_evaluated: int = 0
    probations_started: int = 0
    probations_failed: int = 0
    abstractions_rejected: int = 0
    macros_promoted: int = 0
    macros_retired: int = 0
    total_reduction_steps: int = 0
    rollbacks: int = 0

    @property
    def promotions(self) -> int:
        return self.macros_promoted

    @property
    def abstractions_accepted(self) -> int:
        return self.probations_started

    @property
    def abstractions_retired(self) -> int:
        return self.macros_retired
    macro_ticks: list[int] = field(default_factory=list)
    discovery_ticks: list[int] = field(default_factory=list)
    last_macro: str = ""
    last_macro_tick: int = 0
    last_discovery: str = ""
    last_discovery_tick: int = 0
    schema_candidates_considered: int = 0
    schema_candidates_tested: int = 0
    schema_probations: int = 0
    schema_positive: int = 0
    schema_promoted: int = 0
    exact_candidates_considered: int = 0
    exact_candidates_tested: int = 0
    exact_probations: int = 0
    exact_positive: int = 0
    exact_promoted: int = 0
    proposal_classify_calls: int = 0
    proposal_classify_reduction_steps: int = 0
    proposal_exact_score_calls: int = 0
    proposal_exact_score_compressions: int = 0

    @property
    def proposal_compute(self) -> int:
        """Classify reducer steps plus exact-score compressions. Not program execution."""
        return self.proposal_classify_reduction_steps + self.proposal_exact_score_compressions

    def discoveries_per(self, window: int) -> float:
        if self.ticks <= 0:
            return 0.0
        lo = self.ticks - window
        n = sum(1 for t in self.discovery_ticks if t > lo)
        span = min(self.ticks, window)
        if span <= 0:
            return 0.0
        return n * (window / span)

    def to_obj(self) -> dict:
        return {
            "ticks": self.ticks,
            "terms_executed": self.terms_executed,
            "unique_terms": self.unique_terms,
            "unique_results": self.unique_results,
            "unique_behaviors": self.unique_behaviors,
            "computed_behaviors": self.computed_behaviors,
            "proposals_evaluated": self.proposals_evaluated,
            "probations_started": self.probations_started,
            "probations_failed": self.probations_failed,
            "abstractions_rejected": self.abstractions_rejected,
            "macros_promoted": self.macros_promoted,
            "macros_retired": self.macros_retired,
            "abstractions_accepted": self.probations_started,
            "abstractions_retired": self.macros_retired,
            "total_reduction_steps": self.total_reduction_steps,
            "promotions": self.macros_promoted,
            "rollbacks": self.rollbacks,
            "macro_ticks": list(self.macro_ticks),
            "discovery_ticks": list(self.discovery_ticks),
            "last_macro": self.last_macro,
            "last_macro_tick": self.last_macro_tick,
            "last_discovery": self.last_discovery,
            "last_discovery_tick": self.last_discovery_tick,
            "schema_candidates_considered": self.schema_candidates_considered,
            "schema_candidates_tested": self.schema_candidates_tested,
            "schema_probations": self.schema_probations,
            "schema_positive": self.schema_positive,
            "schema_promoted": self.schema_promoted,
            "exact_candidates_considered": self.exact_candidates_considered,
            "exact_candidates_tested": self.exact_candidates_tested,
            "exact_probations": self.exact_probations,
            "exact_positive": self.exact_positive,
            "exact_promoted": self.exact_promoted,
            "proposal_classify_calls": self.proposal_classify_calls,
            "proposal_classify_reduction_steps": self.proposal_classify_reduction_steps,
            "proposal_exact_score_calls": self.proposal_exact_score_calls,
            "proposal_exact_score_compressions": self.proposal_exact_score_compressions,
            "proposal_compute": self.proposal_compute,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Stats":
        return cls(
            ticks=int(obj.get("ticks", 0)),
            terms_executed=int(obj.get("terms_executed", 0)),
            unique_terms=int(obj.get("unique_terms", 0)),
            unique_results=int(obj.get("unique_results", 0)),
            unique_behaviors=int(obj.get("unique_behaviors", 0)),
            computed_behaviors=int(obj.get("computed_behaviors", 0)),
            proposals_evaluated=int(obj.get("proposals_evaluated", 0)),
            probations_started=int(obj.get("probations_started", obj.get("abstractions_accepted", 0))),
            probations_failed=int(obj.get("probations_failed", 0)),
            abstractions_rejected=int(obj.get("abstractions_rejected", 0)),
            macros_promoted=int(obj.get("macros_promoted", obj.get("promotions", 0))),
            macros_retired=int(obj.get("macros_retired", obj.get("abstractions_retired", 0))),
            total_reduction_steps=int(obj.get("total_reduction_steps", 0)),
            rollbacks=int(obj.get("rollbacks", 0)),
            macro_ticks=[int(x) for x in obj.get("macro_ticks", [])],
            discovery_ticks=[int(x) for x in obj.get("discovery_ticks", [])],
            last_macro=str(obj.get("last_macro", "")),
            last_macro_tick=int(obj.get("last_macro_tick", 0)),
            last_discovery=str(obj.get("last_discovery", "")),
            last_discovery_tick=int(obj.get("last_discovery_tick", 0)),
            schema_candidates_considered=int(obj.get("schema_candidates_considered", 0)),
            schema_candidates_tested=int(obj.get("schema_candidates_tested", 0)),
            schema_probations=int(obj.get("schema_probations", 0)),
            schema_positive=int(obj.get("schema_positive", 0)),
            schema_promoted=int(obj.get("schema_promoted", 0)),
            exact_candidates_considered=int(obj.get("exact_candidates_considered", 0)),
            exact_candidates_tested=int(obj.get("exact_candidates_tested", 0)),
            exact_probations=int(obj.get("exact_probations", 0)),
            exact_positive=int(obj.get("exact_positive", 0)),
            exact_promoted=int(obj.get("exact_promoted", 0)),
            proposal_classify_calls=int(obj.get("proposal_classify_calls", 0)),
            proposal_classify_reduction_steps=int(obj.get("proposal_classify_reduction_steps", 0)),
            proposal_exact_score_calls=int(obj.get("proposal_exact_score_calls", 0)),
            proposal_exact_score_compressions=int(obj.get("proposal_exact_score_compressions", 0)),
        )


@dataclass
class ArchiveEntry:
    term: Term
    term_hash: str
    result: Term | None
    result_hash: str | None
    status: str
    steps: int
    tick: int
    frequency: int = 1
    generator: str = "G0"

    def to_obj(self) -> dict:
        from core.term import to_obj

        return {
            "term": to_obj(self.term),
            "term_hash": self.term_hash,
            "result": to_obj(self.result) if self.result is not None else None,
            "result_hash": self.result_hash,
            "status": self.status,
            "steps": self.steps,
            "tick": self.tick,
            "frequency": self.frequency,
            "generator": self.generator,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "ArchiveEntry":
        from core.term import from_obj

        result = from_obj(obj["result"]) if obj.get("result") is not None else None
        return cls(
            term=from_obj(obj["term"]),
            term_hash=obj["term_hash"],
            result=result,
            result_hash=obj.get("result_hash"),
            status=obj["status"],
            steps=int(obj["steps"]),
            tick=int(obj["tick"]),
            frequency=int(obj.get("frequency", 1)),
            generator=str(obj.get("generator", "G0")),
        )


class Archive:
    def __init__(self) -> None:
        self.entries: dict[str, ArchiveEntry] = {}
        self.behaviors: list[Behavior] = []
        self.behavior_hashes: set[str] = set()
        self.result_hashes: set[str] = set()
        self.subterm_counts: dict[str, int] = {}
        self.subterm_terms: dict[str, Term] = {}
        self.raw_size: int = 0
        self.rejected_hashes: set[str] = set()
        self._seen_keys: set[str] = set()
        self.experience: list[Term] = []
        self._raw_inv: dict[str, set[int]] = {}

    def __len__(self) -> int:
        return len(self.entries)

    def seen_keys(self) -> set[str]:
        return self._seen_keys

    def terms(self) -> list[Term]:
        out: list[Term] = []
        for entry in self.entries.values():
            out.extend([entry.term] * entry.frequency)
        return out

    def experience_terms(self) -> list[Term]:
        """Diagnostic corpus: applied computations plus outcomes."""
        out: list[Term] = []
        for beh in self.behaviors:
            if beh.steps <= 0:
                continue
            out.append(beh.applied)
            if beh.outcome != beh.applied:
                out.append(beh.outcome)
        return out

    def outcome_terms(self) -> list[Term]:
        """Y only: observed results of computed behaviors. Primary transfer target."""
        return [beh.outcome for beh in self.behaviors if beh.steps > 0]

    def unique_terms(self) -> list[Term]:
        return [e.term for e in self.entries.values()]

    def add(
        self,
        term: Term,
        result: Term | None,
        status: str,
        steps: int,
        tick: int,
        max_new_subterms: int,
        generator: str = "G0",
    ) -> bool:
        h = content_hash(term)
        if h in self.entries:
            self.entries[h].frequency += 1
            return False
        result_hash = content_hash(result) if result is not None else None
        self.entries[h] = ArchiveEntry(
            term=term,
            term_hash=h,
            result=result,
            result_hash=result_hash,
            status=status,
            steps=steps,
            tick=tick,
            generator=generator,
        )
        self.raw_size += term_size(term)
        from core.generator import pretty_key

        self._seen_keys.add(pretty_key(term))
        return True

    def add_behavior(self, behavior: Behavior, lookup=None) -> bool:
        """Dedup by expanded applied term. Deterministic experiment: no replay weight."""
        from core.term import expand_references

        applied = behavior.applied
        if lookup is not None:
            applied = expand_references(behavior.applied, lookup)
        h = content_hash(applied)
        if h in self.behavior_hashes:
            return False
        self.behaviors.append(behavior)
        self.behavior_hashes.add(h)
        from core.generator import pretty_key

        self._seen_keys.add(pretty_key(behavior.applied))
        if behavior.steps > 0:
            self.result_hashes.add(content_hash(behavior.outcome))
            self._count_subterms(behavior.applied, max_new=64)
            self._index_experience(behavior.applied)
            if behavior.outcome != behavior.applied:
                self._count_subterms(behavior.outcome, max_new=64)
                self._index_experience(behavior.outcome)
        return True

    def _index_experience(self, term: Term) -> None:
        idx = len(self.experience)
        self.experience.append(term)
        for sub in subterms(term):
            h = content_hash(sub)
            bucket = self._raw_inv.get(h)
            if bucket is None:
                bucket = set()
                self._raw_inv[h] = bucket
            bucket.add(idx)

    def terms_containing(self, definition: Term) -> list[Term]:
        """Experience terms that contain definition as a raw subterm."""
        ids = self._raw_inv.get(content_hash(definition), ())
        return [self.experience[i] for i in ids]

    def _count_subterms(self, term: Term, max_new: int) -> None:
        added = 0
        for sub in subterms(term):
            h = content_hash(sub)
            self.subterm_counts[h] = self.subterm_counts.get(h, 0) + 1
            if h not in self.subterm_terms:
                if added >= max_new:
                    continue
                self.subterm_terms[h] = sub
                added += 1

    def mark_rejected(self, term_hash: str) -> None:
        self.rejected_hashes.add(term_hash)

    def outcome_hashes(self) -> set[str]:
        return {content_hash(b.outcome) for b in self.behaviors}

    def to_obj(self) -> dict:
        return {
            "entries": [e.to_obj() for e in self.entries.values()],
            "behaviors": [b.to_obj() for b in self.behaviors],
            "rejected_hashes": sorted(self.rejected_hashes),
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Archive":
        from core.generator import pretty_key

        archive = cls()
        for raw in obj.get("entries", []):
            entry = ArchiveEntry.from_obj(raw)
            archive.entries[entry.term_hash] = entry
            archive.raw_size += term_size(entry.term) * entry.frequency
            archive._seen_keys.add(pretty_key(entry.term))
        for raw in obj.get("behaviors", []):
            archive.add_behavior(Behavior.from_obj(raw))
        archive.rejected_hashes = set(obj.get("rejected_hashes", []))
        return archive


@dataclass
class VersionRecord:
    version: int
    tick: int
    parent: int | None
    reason: str
    library_ids: tuple[str, ...]

    def to_obj(self) -> dict:
        return {
            "version": self.version,
            "tick": self.tick,
            "parent": self.parent,
            "reason": self.reason,
            "library_ids": list(self.library_ids),
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "VersionRecord":
        parent = obj.get("parent")
        return cls(
            version=int(obj["version"]),
            tick=int(obj["tick"]),
            parent=int(parent) if parent is not None else None,
            reason=str(obj.get("reason", "")),
            library_ids=tuple(obj.get("library_ids", ())),
        )


@dataclass
class CognitiveState:
    tick: int = 0
    version: int = 0
    seed: int = 0
    schema_version: int = 2
    library: Library = field(default_factory=Library)
    probation: list[ProbationCandidate] = field(default_factory=list)
    probation_log: list[ProbationTrial] = field(default_factory=list)
    predictor: Predictor = field(default_factory=Predictor)
    proposal_model: ProposalModel = field(default_factory=ProposalModel)
    search: Search = field(default_factory=Search)
    archive: Archive = field(default_factory=Archive)
    stats: Stats = field(default_factory=Stats)
    history: list[VersionRecord] = field(default_factory=list)
    library_snapshots: dict[int, Library] = field(default_factory=dict)
    prev_library: Library | None = None
    heldout: bool = False
    run_commit: str = ""
    run_config_hash: str = ""
    run_config: dict = field(default_factory=dict)
    run_id: str = ""
    dirty_at_start: bool | None = None
    run_source_hash: str = ""
    run_dirty_paths: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.history:
            self.history.append(
                VersionRecord(
                    version=0,
                    tick=0,
                    parent=None,
                    reason="bootstrap",
                    library_ids=(),
                )
            )
            self.library_snapshots[0] = self.library.copy()

    def outcome_code(self, status: str, result: Term | None) -> str:
        if result is None:
            return status
        return f"{status}:{content_hash(result)}"
