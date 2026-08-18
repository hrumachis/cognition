"""Cognitive state and experience archive.

The archive is append-only experience. Library/predictor/search are
the mutable cognitive structures. Promotion is a version-pointer
change; older versions remain for rollback.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from cognition.library import Library
from cognition.predictor import Predictor
from cognition.search import Search
from core.term import Term, subterms, term_size
from storage.objects import content_hash, dump_term, load_term


@dataclass
class Stats:
    ticks: int = 0
    terms_executed: int = 0
    unique_terms: int = 0
    unique_results: int = 0
    abstractions_accepted: int = 0
    abstractions_rejected: int = 0
    abstractions_retired: int = 0
    total_reduction_steps: int = 0
    promotions: int = 0
    rollbacks: int = 0
    discovery_ticks: list[int] = field(default_factory=list)
    last_discovery: str = ""
    last_discovery_tick: int = 0

    def discoveries_per(self, window: int) -> float:
        if self.ticks <= 0:
            return 0.0
        lo = self.ticks - window
        n = sum(1 for t in self.discovery_ticks if t > lo)
        # Scale to "per window" even if we have run fewer ticks.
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
            "abstractions_accepted": self.abstractions_accepted,
            "abstractions_rejected": self.abstractions_rejected,
            "abstractions_retired": self.abstractions_retired,
            "total_reduction_steps": self.total_reduction_steps,
            "promotions": self.promotions,
            "rollbacks": self.rollbacks,
            "discovery_ticks": list(self.discovery_ticks),
            "last_discovery": self.last_discovery,
            "last_discovery_tick": self.last_discovery_tick,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Stats":
        return cls(
            ticks=int(obj.get("ticks", 0)),
            terms_executed=int(obj.get("terms_executed", 0)),
            unique_terms=int(obj.get("unique_terms", 0)),
            unique_results=int(obj.get("unique_results", 0)),
            abstractions_accepted=int(obj.get("abstractions_accepted", 0)),
            abstractions_rejected=int(obj.get("abstractions_rejected", 0)),
            abstractions_retired=int(obj.get("abstractions_retired", 0)),
            total_reduction_steps=int(obj.get("total_reduction_steps", 0)),
            promotions=int(obj.get("promotions", 0)),
            rollbacks=int(obj.get("rollbacks", 0)),
            discovery_ticks=[int(x) for x in obj.get("discovery_ticks", [])],
            last_discovery=str(obj.get("last_discovery", "")),
            last_discovery_tick=int(obj.get("last_discovery_tick", 0)),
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
        )


class Archive:
    def __init__(self) -> None:
        self.entries: dict[str, ArchiveEntry] = {}
        self.subterm_counts: dict[str, int] = {}
        self.subterm_terms: dict[str, Term] = {}
        self.raw_size: int = 0
        self.rejected_hashes: set[str] = set()

    def __len__(self) -> int:
        return len(self.entries)

    def seen_keys(self) -> set[str]:
        from core.generator import pretty_key

        return {pretty_key(e.term) for e in self.entries.values()}

    def terms(self) -> list[Term]:
        # Multiset: repeat by frequency so DL reflects experience, not just support.
        out: list[Term] = []
        for entry in self.entries.values():
            out.extend([entry.term] * entry.frequency)
        return out

    def experience_terms(self) -> list[Term]:
        """Candidates plus successful results. D in DL(L)+DL(D|L)."""
        out: list[Term] = []
        for entry in self.entries.values():
            out.extend([entry.term] * entry.frequency)
            if entry.result is not None and entry.status == "NORMAL":
                if entry.result_hash != entry.term_hash:
                    out.extend([entry.result] * entry.frequency)
        return out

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
    ) -> bool:
        """Record experience. Returns True if this was a new unique term."""
        h = content_hash(term)
        if h in self.entries:
            self.entries[h].frequency += 1
            self._count_subterms(term, max_new_subterms)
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
        )
        self.raw_size += term_size(term)
        self._count_subterms(term, max_new_subterms)
        return True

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

    def to_obj(self) -> dict:
        return {
            "entries": [e.to_obj() for e in self.entries.values()],
            "rejected_hashes": sorted(self.rejected_hashes),
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Archive":
        archive = cls()
        for raw in obj.get("entries", []):
            entry = ArchiveEntry.from_obj(raw)
            archive.entries[entry.term_hash] = entry
            archive.raw_size += term_size(entry.term) * entry.frequency
            for _ in range(entry.frequency):
                archive._count_subterms(entry.term, max_new=10_000)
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
    schema_version: int = 1
    library: Library = field(default_factory=Library)
    predictor: Predictor = field(default_factory=Predictor)
    search: Search = field(default_factory=Search)
    archive: Archive = field(default_factory=Archive)
    stats: Stats = field(default_factory=Stats)
    history: list[VersionRecord] = field(default_factory=list)
    # Snapshots of previous libraries, keyed by version. Used for rollback.
    library_snapshots: dict[int, Library] = field(default_factory=dict)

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
