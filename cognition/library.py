"""Learned symbol library.

An abstraction is a name bound to a term. Genealogy is preserved;
retirement hides a symbol without erasing history.

Historical occurrence count at acceptance is not reuse. Reuse is
only counted on ticks strictly after discovery_tick.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from core.schema import is_schema_pattern, replace_schema
from core.term import Reference, Term, referenced_names, replace_subterm, term_size

STATUS_PROBATION = "probation"
STATUS_ACTIVE = "active"
STATUS_RETIRED = "retired"


@dataclass
class Abstraction:
    id: str
    definition: Term
    parents: tuple[str, ...]
    discovery_tick: int
    discovery_context: str
    dl_gain: float
    discovery_occurrences: int = 0
    future_reuse: int = 0
    g1_reuse: int = 0
    natural_future_reuse: int = 0
    heldout_reuse: int = 0
    execution_cost: int = 0
    helped: int = 0
    failed: int = 0
    active: bool = True
    status: str = STATUS_ACTIVE
    behavior_class: str = "unknown"
    normal_form_pretty: str = ""
    probation_g0_seen: int = 0
    probation_contexts: tuple[str, ...] = ()
    future_dl_gain: float = 0.0
    probation_baseline_ids: tuple[str, ...] = ()

    @property
    def definition_size(self) -> int:
        return term_size(self.definition)

    @property
    def reuse_count(self) -> int:
        """Natural + held-out transfer only. G1-induced uses do not count."""
        return self.natural_future_reuse + self.heldout_reuse

    @property
    def qualifies_for_transfer(self) -> bool:
        return (self.natural_future_reuse + self.heldout_reuse) > 0

    @property
    def is_live(self) -> bool:
        return self.status != STATUS_RETIRED

    @property
    def is_promoted(self) -> bool:
        return self.status == STATUS_ACTIVE

    def to_obj(self) -> dict:
        from core.term import to_obj

        return {
            "id": self.id,
            "definition": to_obj(self.definition),
            "parents": list(self.parents),
            "discovery_tick": self.discovery_tick,
            "discovery_context": self.discovery_context,
            "dl_gain": self.dl_gain,
            "discovery_occurrences": self.discovery_occurrences,
            "future_reuse": self.future_reuse,
            "g1_reuse": self.g1_reuse,
            "natural_future_reuse": self.natural_future_reuse,
            "heldout_reuse": self.heldout_reuse,
            "execution_cost": self.execution_cost,
            "helped": self.helped,
            "failed": self.failed,
            "active": self.status != STATUS_RETIRED,
            "status": self.status,
            "behavior_class": self.behavior_class,
            "normal_form_pretty": self.normal_form_pretty,
            "probation_g0_seen": self.probation_g0_seen,
            "probation_contexts": list(self.probation_contexts),
            "future_dl_gain": self.future_dl_gain,
            "probation_baseline_ids": list(self.probation_baseline_ids),
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Abstraction":
        from core.term import from_obj

        hist = obj.get("discovery_occurrences")
        if hist is None:
            hist = obj.get("reuse_count", 0)
        return cls(
            id=obj["id"],
            definition=from_obj(obj["definition"]),
            parents=tuple(obj.get("parents", ())),
            discovery_tick=int(obj.get("discovery_tick", 0)),
            discovery_context=str(obj.get("discovery_context", "")),
            dl_gain=float(obj.get("dl_gain", 0.0)),
            discovery_occurrences=int(hist),
            future_reuse=int(obj.get("future_reuse", 0)),
            g1_reuse=int(obj.get("g1_reuse", 0)),
            natural_future_reuse=int(obj.get("natural_future_reuse", 0)),
            heldout_reuse=int(obj.get("heldout_reuse", 0)),
            execution_cost=int(obj.get("execution_cost", 0)),
            helped=int(obj.get("helped", 0)),
            failed=int(obj.get("failed", 0)),
            active=bool(obj.get("active", True)),
            status=_status_from_obj(obj),
            behavior_class=str(obj.get("behavior_class", "unknown")),
            normal_form_pretty=str(obj.get("normal_form_pretty", "")),
            probation_g0_seen=int(obj.get("probation_g0_seen", 0)),
            probation_contexts=tuple(obj.get("probation_contexts", ())),
            future_dl_gain=float(obj.get("future_dl_gain", 0.0)),
            probation_baseline_ids=tuple(obj.get("probation_baseline_ids", ())),
        )


def _status_from_obj(obj: dict) -> str:
    if "status" in obj:
        return str(obj["status"])
    # Pre-probation checkpoints never ran a future test. Do not
    # grandfather those names into the live language.
    if obj.get("active") is False:
        return STATUS_RETIRED
    return STATUS_PROBATION


@dataclass
class Library:
    items: dict[str, Abstraction] = field(default_factory=dict)
    next_serial: int = 1
    generation: int = 0
    _compress_cache: dict = field(default_factory=dict, repr=False, compare=False)

    def copy(self) -> "Library":
        cloned = Library(next_serial=self.next_serial, generation=self.generation)
        cloned.items = {
            k: replace(v, parents=tuple(v.parents)) for k, v in self.items.items()
        }
        return cloned

    def _invalidate_compress(self) -> None:
        self.generation += 1
        self._compress_cache.clear()

    def lookup(self, name: str) -> Term | None:
        item = self.items.get(name)
        if item is None or not item.is_promoted:
            return None
        return item.definition

    def get(self, name: str) -> Abstraction | None:
        return self.items.get(name)

    def live_items(self) -> list[Abstraction]:
        """Not retired. The library itself holds promoted (and retired) names only."""
        return [a for a in self.items.values() if a.is_live]

    def active_items(self) -> list[Abstraction]:
        """Promoted language only. Compression, lookup, G1, DL(Y|L)."""
        return [a for a in self.items.values() if a.is_promoted]

    def promoted_items(self) -> list[Abstraction]:
        """Survived the future test. G1 may instantiate only these."""
        return [a for a in self.items.values() if a.is_promoted]

    def probation_items(self) -> list[Abstraction]:
        return [a for a in self.items.values() if a.status == STATUS_PROBATION]

    def active_names(self) -> tuple[str, ...]:
        return tuple(a.id for a in self.active_items())

    def promoted_names(self) -> tuple[str, ...]:
        return tuple(a.id for a in self.promoted_items())

    def alphabet(self) -> tuple[str, ...]:
        return ("S", "K") + self.active_names()

    def language_view(
        self,
        names: tuple[str, ...] | None = None,
        extra: Abstraction | None = None,
    ) -> "Library":
        """Promoted-only copy, optionally restricted to `names`.

        `extra` is forced into the language so a probation candidate can
        be scored in isolation against a frozen promoted baseline.
        """
        view = Library()
        if names is None:
            source = self.promoted_items()
        else:
            source = [item for name in names if (item := self.items.get(name)) is not None]
        for item in source:
            view.add(
                replace(
                    item,
                    status=STATUS_ACTIVE,
                    active=True,
                    parents=tuple(item.parents),
                )
            )
        if extra is not None and extra.id not in view.items:
            view.add(
                replace(
                    extra,
                    status=STATUS_ACTIVE,
                    active=True,
                    parents=tuple(extra.parents),
                )
            )
        return view

    def promote(self, name: str) -> bool:
        """Mark an already-installed name active. Prefer install() for new names."""
        item = self.items.get(name)
        if item is None or item.status == STATUS_RETIRED:
            return False
        if item.status == STATUS_ACTIVE:
            return True
        item.status = STATUS_ACTIVE
        item.active = True
        self._invalidate_compress()
        return True

    def install(self, abstr: Abstraction) -> None:
        """Add a name to the real language. Invalidates compression."""
        self.add(
            replace(
                abstr,
                status=STATUS_ACTIVE,
                active=True,
                parents=tuple(abstr.parents),
            )
        )

    def allocate_id(self) -> str:
        name = f"A{self.next_serial:04d}"
        self.next_serial += 1
        return name

    def add(self, abstr: Abstraction) -> None:
        self.items[abstr.id] = abstr
        self._invalidate_compress()

    def ancestors(self, name: str) -> set[str]:
        item = self.items.get(name)
        if item is None:
            return set()
        out = set(item.parents)
        for parent in item.parents:
            out |= self.ancestors(parent)
        return out

    def active_dependents(self, name: str) -> list[str]:
        return [
            a.id
            for a in self.live_items()
            if a.id != name and name in self.ancestors(a.id)
        ]

    def can_retire(self, name: str) -> bool:
        """Refuse to retire a parent while an active child still names it."""
        return not self.active_dependents(name)

    def retire(self, name: str) -> bool:
        item = self.items.get(name)
        if item is None or not item.active:
            return False
        if not self.can_retire(name):
            return False
        item.active = False
        item.status = STATUS_RETIRED
        self._invalidate_compress()
        return True

    def activate(self, name: str) -> bool:
        return self.promote(name)

    def parents_of(self, term: Term) -> tuple[str, ...]:
        return referenced_names(term)

    def depth_of(self, name: str) -> int:
        item = self.items.get(name)
        if item is None:
            return 0
        if not item.parents:
            return 1
        return 1 + max(self.depth_of(p) for p in item.parents)

    def max_depth(self) -> int:
        if not self.items:
            return 0
        return max(self.depth_of(name) for name in self.items)

    def by_size_desc(self) -> list[Abstraction]:
        return sorted(
            self.active_items(),
            key=lambda a: (a.definition_size, a.id),
            reverse=True,
        )

    def compress(self, term: Term, *, only_schemas: bool = False, only_exact: bool = False) -> Term:
        """Greedy largest-first replacement of definitions by references."""
        if only_schemas or only_exact:
            return self._compress_filtered(term, only_schemas=only_schemas, only_exact=only_exact)
        cached = self._compress_cache.get(term)
        if cached is not None:
            return cached
        current = self._compress_filtered(term)
        self._compress_cache[term] = current
        return current

    def _compress_filtered(
        self,
        term: Term,
        *,
        only_schemas: bool = False,
        only_exact: bool = False,
    ) -> Term:
        current = term
        active = self.by_size_desc()
        if only_schemas:
            active = [a for a in active if is_schema_pattern(a.definition)]
        elif only_exact:
            active = [a for a in active if not is_schema_pattern(a.definition)]
        if not active:
            return current
        for _ in range(1 + len(active)):
            changed = False
            for abstr in active:
                if is_schema_pattern(abstr.definition):
                    nxt = replace_schema(current, abstr.definition, abstr.id)
                else:
                    nxt = replace_subterm(current, abstr.definition, Reference(abstr.id))
                if nxt != current:
                    current = nxt
                    changed = True
            if not changed:
                break
        return current

    def transfer_hits(
        self,
        compressed: Term,
        tick: int,
        *,
        generator: str,
        heldout: bool,
        already: set[str],
    ) -> tuple[list[str], list[str]]:
        """Count reuse once per (macro, tick).

        g1_reuse: host G1 generated something that names the macro.
        natural_future_reuse: a later G0 computation compresses with the macro.
        heldout_reuse: same, on a stream excluded from learning.

        Only natural and held-out first hits qualify as DISCOVERY.
        """
        hits: list[str] = []
        first_qualifying: list[str] = []
        for name in referenced_names(compressed):
            if name in already:
                continue
            item = self.items.get(name)
            if item is None or not item.is_promoted:
                continue
            if tick <= item.discovery_tick:
                continue
            already.add(name)
            item.future_reuse += 1
            item.helped += 1
            hits.append(name)
            if generator == "G1":
                item.g1_reuse += 1
                continue
            if heldout:
                was = item.heldout_reuse
                item.heldout_reuse += 1
                if was == 0:
                    first_qualifying.append(name)
            else:
                was = item.natural_future_reuse
                item.natural_future_reuse += 1
                if was == 0:
                    first_qualifying.append(name)
        return hits, first_qualifying

    def to_obj(self) -> dict:
        return {
            "next_serial": self.next_serial,
            "items": [a.to_obj() for a in self.items.values()],
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Library":
        lib = cls(next_serial=int(obj.get("next_serial", 1)))
        for raw in obj.get("items", []):
            abstr = Abstraction.from_obj(raw)
            lib.items[abstr.id] = abstr
        return lib
