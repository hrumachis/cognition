"""Shadow future-test for proposed macros.

A candidate is not part of the cognitive library. It is scored against
the promoted language frozen at proposal time:

    g_A(b) = DL(y_b | L_base) - DL(y_b | L_base + A)

Only g_A(b) > 0 counts as a use of A. After W unique future computed
behaviors,

    G_A = sum g_A(b) - DL(A)

Promote into the real library iff G_A > τ and A helped ≥2 distinct
future source programs. Probe argument contexts stay diagnostic only.
"""

from __future__ import annotations

from dataclasses import dataclass

from cognition.abstraction import term_dl
from cognition.behavior import pretty_context
from cognition.library import STATUS_ACTIVE, Abstraction, Library
from core.limits import BIND_COST
from core.term import Term, pretty, term_size
from storage.objects import content_hash


@dataclass
class ProbationCandidate:
    id: str
    definition: Term
    proposal_tick: int
    historical_dl_gain: float
    historical_occurrences: int = 0
    parents: tuple[str, ...] = ()
    base_ids: tuple[str, ...] = ()
    base_version: int = 0
    behaviors_seen: int = 0
    future_dl_saving: float = 0.0
    future_gains: tuple[int, ...] = ()
    helpful_contexts: tuple[str, ...] = ()
    helpful_programs: tuple[str, ...] = ()
    helpful_uses: int = 0
    seen_hashes: tuple[str, ...] = ()
    behavior_class: str = "unknown"
    normal_form_pretty: str = ""
    kind: str = "exact"
    model_p_useful: float = 0.5
    model_expected_value: float = 0.0
    historical_rank: int = 0
    model_rank: int = 0
    selection: str = "model"

    @property
    def definition_size(self) -> int:
        return term_size(self.definition)

    @property
    def definition_cost(self) -> int:
        return BIND_COST + self.definition_size

    @property
    def score(self) -> float:
        return self.future_dl_saving - self.definition_cost

    def ghost(self) -> Abstraction:
        return Abstraction(
            id=self.id,
            definition=self.definition,
            parents=self.parents,
            discovery_tick=self.proposal_tick,
            discovery_context=f"probation@tick{self.proposal_tick}",
            dl_gain=self.historical_dl_gain,
            discovery_occurrences=self.historical_occurrences,
            status=STATUS_ACTIVE,
            active=True,
            behavior_class=self.behavior_class,
            normal_form_pretty=self.normal_form_pretty,
            future_dl_gain=self.score,
        )

    def observe(self, behavior, library: Library) -> int:
        """Score one unique future computed behavior. Returns g_A(b)."""
        key = content_hash(behavior.applied)
        if key in self.seen_hashes:
            return 0
        base = library.language_view(self.base_ids)
        plus = library.language_view(self.base_ids, extra=self.ghost())
        gain = term_dl(base.compress(behavior.outcome)) - term_dl(plus.compress(behavior.outcome))
        self.seen_hashes = tuple(sorted(set(self.seen_hashes) | {key}))
        self.behaviors_seen += 1
        self.future_dl_saving += gain
        self.future_gains = self.future_gains + (int(gain),)
        if gain > 0:
            self.helpful_uses += 1
            ctx = pretty_context(behavior.args)
            if ctx not in self.helpful_contexts:
                self.helpful_contexts = tuple(sorted(self.helpful_contexts + (ctx,)))
            prog = content_hash(behavior.program)
            if prog not in self.helpful_programs:
                self.helpful_programs = tuple(sorted(self.helpful_programs + (prog,)))
        return gain

    def to_trial(self, verdict: str, decided_tick: int) -> "ProbationTrial":
        return ProbationTrial(
            id=self.id,
            definition=self.definition,
            proposal_tick=self.proposal_tick,
            decided_tick=decided_tick,
            historical_dl_gain=self.historical_dl_gain,
            historical_occurrences=self.historical_occurrences,
            base_ids=self.base_ids,
            base_version=self.base_version,
            future_gains=self.future_gains,
            helpful_programs=self.helpful_programs,
            helpful_contexts=self.helpful_contexts,
            helpful_uses=self.helpful_uses,
            cost=self.definition_cost,
            score=self.score,
            verdict=verdict,
            behavior_class=self.behavior_class,
            kind=self.kind,
            model_p_useful=self.model_p_useful,
            model_expected_value=self.model_expected_value,
            historical_rank=self.historical_rank,
            model_rank=self.model_rank,
            selection=self.selection,
        )

    def to_obj(self) -> dict:
        from core.term import to_obj

        return {
            "id": self.id,
            "definition": to_obj(self.definition),
            "proposal_tick": self.proposal_tick,
            "historical_dl_gain": self.historical_dl_gain,
            "historical_occurrences": self.historical_occurrences,
            "parents": list(self.parents),
            "base_ids": list(self.base_ids),
            "base_version": self.base_version,
            "behaviors_seen": self.behaviors_seen,
            "future_dl_saving": self.future_dl_saving,
            "future_gains": list(self.future_gains),
            "helpful_contexts": list(self.helpful_contexts),
            "helpful_programs": list(self.helpful_programs),
            "helpful_uses": self.helpful_uses,
            "seen_hashes": list(self.seen_hashes),
            "behavior_class": self.behavior_class,
            "normal_form_pretty": self.normal_form_pretty,
            "kind": self.kind,
            "model_p_useful": self.model_p_useful,
            "model_expected_value": self.model_expected_value,
            "historical_rank": self.historical_rank,
            "model_rank": self.model_rank,
            "selection": self.selection,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "ProbationCandidate":
        from core.term import from_obj

        return cls(
            id=str(obj["id"]),
            definition=from_obj(obj["definition"]),
            proposal_tick=int(obj.get("proposal_tick", 0)),
            historical_dl_gain=float(obj.get("historical_dl_gain", 0.0)),
            historical_occurrences=int(obj.get("historical_occurrences", 0)),
            parents=tuple(obj.get("parents", ())),
            base_ids=tuple(obj.get("base_ids", ())),
            base_version=int(obj.get("base_version", 0)),
            behaviors_seen=int(obj.get("behaviors_seen", 0)),
            future_dl_saving=float(obj.get("future_dl_saving", 0.0)),
            future_gains=tuple(int(x) for x in obj.get("future_gains", ())),
            helpful_contexts=tuple(obj.get("helpful_contexts", ())),
            helpful_programs=tuple(obj.get("helpful_programs", ())),
            helpful_uses=int(obj.get("helpful_uses", 0)),
            seen_hashes=tuple(obj.get("seen_hashes", ())),
            behavior_class=str(obj.get("behavior_class", "unknown")),
            normal_form_pretty=str(obj.get("normal_form_pretty", "")),
            kind=str(obj.get("kind", "exact")),
            model_p_useful=float(obj.get("model_p_useful", 0.5)),
            model_expected_value=float(obj.get("model_expected_value", 0.0)),
            historical_rank=int(obj.get("historical_rank", 0)),
            model_rank=int(obj.get("model_rank", 0)),
            selection=str(obj.get("selection", "model")),
        )

    @classmethod
    def from_legacy_abstraction(cls, item: Abstraction) -> "ProbationCandidate":
        """Pull a pre-shadow probation item out of the library. Resets the window."""
        return cls(
            id=item.id,
            definition=item.definition,
            proposal_tick=item.discovery_tick,
            historical_dl_gain=item.dl_gain,
            historical_occurrences=item.discovery_occurrences,
            parents=item.parents,
            base_ids=item.probation_baseline_ids,
            base_version=0,
            behavior_class=item.behavior_class,
            normal_form_pretty=item.normal_form_pretty or pretty(item.definition),
        )


@dataclass
class ProbationTrial:
    """Immutable record of a finished shadow test. Not part of cognition."""

    id: str
    definition: Term
    proposal_tick: int
    decided_tick: int
    historical_dl_gain: float
    historical_occurrences: int
    base_ids: tuple[str, ...]
    base_version: int
    future_gains: tuple[int, ...]
    helpful_programs: tuple[str, ...]
    helpful_contexts: tuple[str, ...]
    helpful_uses: int
    cost: int
    score: float
    verdict: str
    behavior_class: str = "unknown"
    kind: str = "exact"
    model_p_useful: float = 0.5
    model_expected_value: float = 0.0
    historical_rank: int = 0
    model_rank: int = 0
    selection: str = "model"

    def to_obj(self) -> dict:
        from core.term import to_obj

        return {
            "id": self.id,
            "definition": to_obj(self.definition),
            "proposal_tick": self.proposal_tick,
            "decided_tick": self.decided_tick,
            "historical_dl_gain": self.historical_dl_gain,
            "historical_occurrences": self.historical_occurrences,
            "base_ids": list(self.base_ids),
            "base_version": self.base_version,
            "future_gains": list(self.future_gains),
            "helpful_programs": list(self.helpful_programs),
            "helpful_contexts": list(self.helpful_contexts),
            "helpful_uses": self.helpful_uses,
            "cost": self.cost,
            "score": self.score,
            "verdict": self.verdict,
            "behavior_class": self.behavior_class,
            "kind": self.kind,
            "model_p_useful": self.model_p_useful,
            "model_expected_value": self.model_expected_value,
            "historical_rank": self.historical_rank,
            "model_rank": self.model_rank,
            "selection": self.selection,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "ProbationTrial":
        from core.term import from_obj

        return cls(
            id=str(obj["id"]),
            definition=from_obj(obj["definition"]),
            proposal_tick=int(obj.get("proposal_tick", 0)),
            decided_tick=int(obj.get("decided_tick", 0)),
            historical_dl_gain=float(obj.get("historical_dl_gain", 0.0)),
            historical_occurrences=int(obj.get("historical_occurrences", 0)),
            base_ids=tuple(obj.get("base_ids", ())),
            base_version=int(obj.get("base_version", 0)),
            future_gains=tuple(int(x) for x in obj.get("future_gains", ())),
            helpful_programs=tuple(obj.get("helpful_programs", ())),
            helpful_contexts=tuple(obj.get("helpful_contexts", ())),
            helpful_uses=int(obj.get("helpful_uses", 0)),
            cost=int(obj.get("cost", 0)),
            score=float(obj.get("score", 0.0)),
            verdict=str(obj.get("verdict", "")),
            behavior_class=str(obj.get("behavior_class", "unknown")),
            kind=str(obj.get("kind", "exact")),
            model_p_useful=float(obj.get("model_p_useful", 0.5)),
            model_expected_value=float(obj.get("model_expected_value", 0.0)),
            historical_rank=int(obj.get("historical_rank", 0)),
            model_rank=int(obj.get("model_rank", 0)),
            selection=str(obj.get("selection", "model")),
        )


def extract_legacy_probation(library: Library) -> list[ProbationCandidate]:
    from cognition.library import STATUS_PROBATION

    found: list[ProbationCandidate] = []
    for item in list(library.items.values()):
        if item.status != STATUS_PROBATION:
            continue
        found.append(ProbationCandidate.from_legacy_abstraction(item))
        del library.items[item.id]
    if found:
        library._invalidate_compress()
    return found
