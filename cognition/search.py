"""Candidate generation: G0 and a controlled G1.

G0 enumerates only S and K by size. It is never deleted.

G1 instantiates known macros in a fixed probe grammar. It does not
put every Axxxx into G0's alphabet.

In compete mode the two generators alternate (equal candidate budget).
If G1 has nothing to emit, G0 fills the slot.
"""

from __future__ import annotations

from cognition.g1 import G1, MacroInstantiator
from cognition.library import Library
from core.generator import SizeEnumerator
from core.term import Term


G0 = "G0"


class Search:
    def __init__(
        self,
        enumerator: SizeEnumerator | None = None,
        mode: str = "g0",
    ) -> None:
        self.g0 = enumerator or SizeEnumerator()
        self.g1 = MacroInstantiator()
        self.active = G0
        self.mode = mode
        self.turn = 0
        self.g0_emitted = 0
        self.g1_emitted = 0
        self.promotions = 0

    @property
    def enumerator(self) -> SizeEnumerator:
        return self.g0

    def next_candidate(
        self,
        seen: set[str],
        library: Library | None = None,
    ) -> tuple[Term | None, str]:
        library = library or Library()
        has_macros = bool(library.promoted_items())

        if self.mode == "g0":
            return self._from_g0(seen)
        if self.mode == "g1":
            if not has_macros:
                self.active = G1
                return None, G1
            return self._from_g1(seen, library)
        if not has_macros:
            return self._from_g0(seen)

        prefer_g1 = self.turn % 2 == 1
        self.turn += 1
        if prefer_g1:
            term, src = self._from_g1(seen, library)
            if term is not None:
                return term, src
            return self._from_g0(seen)
        term, src = self._from_g0(seen)
        if term is not None:
            return term, src
        return self._from_g1(seen, library)

    def _from_g0(self, seen: set[str]) -> tuple[Term | None, str]:
        term = self.g0.next_term(seen)
        self.active = G0
        if term is not None:
            self.g0_emitted += 1
        return term, G0

    def _from_g1(self, seen: set[str], library: Library) -> tuple[Term | None, str]:
        self.g1.sync(library)
        term = self.g1.next_term(seen)
        self.active = G1
        if term is not None:
            self.g1_emitted += 1
        return term, G1

    def exhausted(self, library: Library | None = None) -> bool:
        if self.mode == "g0":
            return self.g0.exhausted()
        if library is not None and library.promoted_items():
            self.g1.sync(library)
        if self.mode == "g1":
            return self.g1.exhausted()
        return self.g0.exhausted() and self.g1.exhausted()

    def snapshot(self) -> dict:
        return {
            "active": self.active,
            "mode": self.mode,
            "turn": self.turn,
            "g0_emitted": self.g0_emitted,
            "g1_emitted": self.g1_emitted,
            "promotions": self.promotions,
            "enumerator": self.g0.snapshot(),
            "g0": self.g0.snapshot(),
            "g1": self.g1.snapshot(),
        }

    @classmethod
    def restore(cls, data: dict, library: Library | None = None) -> "Search":
        g0_data = data.get("g0") or data.get("enumerator") or {}
        search = cls(SizeEnumerator.restore(g0_data), mode=str(data.get("mode", "g0")))
        search.active = str(data.get("active", G0))
        search.turn = int(data.get("turn", 0))
        search.g0_emitted = int(data.get("g0_emitted", 0))
        search.g1_emitted = int(data.get("g1_emitted", 0))
        search.promotions = int(data.get("promotions", 0))
        if "g1" in data:
            search.g1 = MacroInstantiator.restore(data["g1"], library)
        return search
