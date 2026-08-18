"""Bootstrap size-ordered enumerator (G0).

This is host machinery, not the final intelligence. It exists so the
system has something to do at t=0. Learned generators should later
be able to compete with it; G0 remains the fallback.

Inductive bias: candidates are produced in strictly increasing node
count, and within a size, in a fixed lexicographic order over the
current alphabet (S, K, then active abstraction ids).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

from core.term import Apply, Atom, Reference, Term, PRIMITIVES, term_size


def _leaf_for(name: str) -> Term:
    if name in PRIMITIVES:
        return Atom(name)
    return Reference(name)


@dataclass
class SizeEnumerator:
    alphabet: tuple[str, ...] = PRIMITIVES
    max_size: int = 13
    size: int = 1
    index: int = 0
    scanned: int = 0
    skipped_seen: int = 0
    _by_size: dict[int, list[Term]] = field(default_factory=dict, repr=False)
    _built_for: tuple[str, ...] | None = field(default=None, repr=False)

    def set_alphabet(self, names: tuple[str, ...]) -> None:
        if names == self.alphabet:
            return
        self.alphabet = names
        self.size = 1
        self.index = 0
        self._by_size = {}
        self._built_for = None

    def snapshot(self) -> dict:
        return {
            "alphabet": list(self.alphabet),
            "max_size": self.max_size,
            "size": self.size,
            "index": self.index,
            "scanned": self.scanned,
            "skipped_seen": self.skipped_seen,
        }

    @classmethod
    def restore(cls, data: dict) -> "SizeEnumerator":
        enum = cls(
            alphabet=tuple(data["alphabet"]),
            max_size=int(data.get("max_size", 13)),
            size=int(data.get("size", 1)),
            index=int(data.get("index", 0)),
            scanned=int(data.get("scanned", 0)),
            skipped_seen=int(data.get("skipped_seen", 0)),
        )
        return enum

    def next_term(self, seen: set[str] | None = None) -> Term | None:
        """Return the next unseen term, or None if the size cap is hit."""
        seen = seen or set()
        while self.size <= self.max_size:
            bucket = self._terms_of_size(self.size)
            while self.index < len(bucket):
                term = bucket[self.index]
                self.index += 1
                self.scanned += 1
                key = _term_key(term)
                if key not in seen:
                    return term
                self.skipped_seen += 1
            self.size += 1
            self.index = 0
        return None

    def exhausted(self) -> bool:
        return self.size > self.max_size

    def _terms_of_size(self, n: int) -> list[Term]:
        self._ensure_built()
        return self._by_size.get(n, [])

    def _ensure_built(self) -> None:
        if self._built_for == self.alphabet and self._by_size:
            # Build lazily up to current size + a little headroom.
            if self.size in self._by_size or self.size > self.max_size:
                return
        if self._built_for != self.alphabet:
            self._by_size = {}
            self._built_for = self.alphabet
        self._build_up_to(min(self.size, self.max_size))

    def _build_up_to(self, n: int) -> None:
        if 1 not in self._by_size:
            self._by_size[1] = [_leaf_for(name) for name in self.alphabet]
        # Only odd sizes exist: size = 1 + |f| + |a|, leaves have size 1.
        for size in range(2, n + 1):
            if size in self._by_size:
                continue
            bucket: list[Term] = []
            # |f| + |a| = size - 1
            need = size - 1
            overflow = False
            for fsz in range(1, need):
                asz = need - fsz
                funcs = self._by_size.get(fsz, ())
                args = self._by_size.get(asz, ())
                if len(bucket) + len(funcs) * len(args) > 150_000:
                    overflow = True
                    break
                for func in funcs:
                    for arg in args:
                        bucket.append(Apply(func, arg))
            self._by_size[size] = bucket
            if overflow:
                # Stop the enumerator from walking into a combinatorial explosion.
                self.max_size = min(self.max_size, size)


def _term_key(term: Term) -> str:
    """Stable in-process identity. Persistence uses content hashes."""
    return pretty_key(term)


@lru_cache(maxsize=65536)
def pretty_key(term: Term) -> str:
    # Compact structural key; cheaper than JSON for the seen-set.
    if isinstance(term, Atom):
        return f"A:{term.name}"
    if isinstance(term, Reference):
        return f"R:{term.name}"
    from core.term import Quote

    if isinstance(term, Quote):
        return f"Q({pretty_key(term.body)})"
    return f"P({pretty_key(term.func)},{pretty_key(term.arg)})"


# Imported at bottom to avoid a circular type-check only; pretty_key is local.
# term_size is imported for callers that want it alongside the enumerator.
_ = term_size
