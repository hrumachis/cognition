"""Candidate generation interface.

v0 ships only G0, the size-ordered enumerator. The registry exists
so a later learned generator can be installed without rewriting the
cycle. G0 is never deleted; it is the fallback.

No planning, no heuristic scoring, no curiosity module.

v0 inductive bias: G0 enumerates only S and K. Learned names compress
the archive; they do not automatically become generators. That coupling
produced a wrapper tower that gamed description length.
"""

from __future__ import annotations

from core.generator import SizeEnumerator
from core.term import Term


G0 = "G0"


class Search:
    def __init__(self, enumerator: SizeEnumerator | None = None) -> None:
        self.active = G0
        self.enumerator = enumerator or SizeEnumerator()
        self.promotions = 0

    def next_candidate(self, seen: set[str]) -> Term | None:
        return self.enumerator.next_term(seen)

    def set_alphabet(self, names: tuple[str, ...]) -> None:
        # Reserved for a future learned generator. G0 ignores this and
        # keeps enumerating {S, K} so library names cannot hijack search.
        if self.active != G0:
            self.enumerator.set_alphabet(names)

    def exhausted(self) -> bool:
        return self.enumerator.exhausted()

    def snapshot(self) -> dict:
        return {
            "active": self.active,
            "promotions": self.promotions,
            "enumerator": self.enumerator.snapshot(),
        }

    @classmethod
    def restore(cls, data: dict) -> "Search":
        search = cls(SizeEnumerator.restore(data["enumerator"]))
        search.active = str(data.get("active", G0))
        search.promotions = int(data.get("promotions", 0))
        return search
