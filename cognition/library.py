"""Learned symbol library.

An abstraction is a name bound to a term. The library is the system's
evolving internal language. Genealogy is preserved; retirement hides a
symbol from the active alphabet without erasing history.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from core.term import Reference, Term, referenced_names, replace_subterm, term_size


@dataclass
class Abstraction:
    id: str
    definition: Term
    parents: tuple[str, ...]
    discovery_tick: int
    discovery_context: str
    dl_gain: float
    reuse_count: int = 0
    execution_cost: int = 0
    helped: int = 0
    failed: int = 0
    active: bool = True

    @property
    def definition_size(self) -> int:
        return term_size(self.definition)

    @property
    def depth(self) -> int:
        return 0  # filled by Library.depth

    def to_obj(self) -> dict:
        from core.term import to_obj

        return {
            "id": self.id,
            "definition": to_obj(self.definition),
            "parents": list(self.parents),
            "discovery_tick": self.discovery_tick,
            "discovery_context": self.discovery_context,
            "dl_gain": self.dl_gain,
            "reuse_count": self.reuse_count,
            "execution_cost": self.execution_cost,
            "helped": self.helped,
            "failed": self.failed,
            "active": self.active,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Abstraction":
        from core.term import from_obj

        return cls(
            id=obj["id"],
            definition=from_obj(obj["definition"]),
            parents=tuple(obj.get("parents", ())),
            discovery_tick=int(obj.get("discovery_tick", 0)),
            discovery_context=str(obj.get("discovery_context", "")),
            dl_gain=float(obj.get("dl_gain", 0.0)),
            reuse_count=int(obj.get("reuse_count", 0)),
            execution_cost=int(obj.get("execution_cost", 0)),
            helped=int(obj.get("helped", 0)),
            failed=int(obj.get("failed", 0)),
            active=bool(obj.get("active", True)),
        )


@dataclass
class Library:
    items: dict[str, Abstraction] = field(default_factory=dict)
    next_serial: int = 1

    def copy(self) -> "Library":
        cloned = Library(next_serial=self.next_serial)
        cloned.items = {
            k: replace(v, parents=tuple(v.parents)) for k, v in self.items.items()
        }
        return cloned

    def lookup(self, name: str) -> Term | None:
        item = self.items.get(name)
        if item is None or not item.active:
            return None
        return item.definition

    def get(self, name: str) -> Abstraction | None:
        return self.items.get(name)

    def active_items(self) -> list[Abstraction]:
        return [a for a in self.items.values() if a.active]

    def active_names(self) -> tuple[str, ...]:
        return tuple(a.id for a in self.active_items())

    def alphabet(self) -> tuple[str, ...]:
        return ("S", "K") + self.active_names()

    def allocate_id(self) -> str:
        name = f"A{self.next_serial:04d}"
        self.next_serial += 1
        return name

    def add(self, abstr: Abstraction) -> None:
        self.items[abstr.id] = abstr

    def retire(self, name: str) -> bool:
        item = self.items.get(name)
        if item is None or not item.active:
            return False
        item.active = False
        return True

    def activate(self, name: str) -> bool:
        item = self.items.get(name)
        if item is None or item.active:
            return False
        item.active = True
        return True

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

    def compress(self, term: Term) -> Term:
        """Greedy largest-first replacement of definitions by references."""
        changed = True
        current = term
        active = self.by_size_desc()
        if not active:
            return current
        # Bounded passes: each pass must shrink node count to continue.
        for _ in range(1 + len(active)):
            changed = False
            for abstr in active:
                nxt = replace_subterm(current, abstr.definition, Reference(abstr.id))
                if nxt != current:
                    current = nxt
                    changed = True
            if not changed:
                break
        return current

    def reuse_hits(self, compressed: Term) -> list[str]:
        hits = []
        for name in referenced_names(compressed):
            item = self.items.get(name)
            if item is not None:
                item.reuse_count += 1
                item.helped += 1
                hits.append(name)
        return hits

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
