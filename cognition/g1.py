"""G1: instantiate known macros in a fixed probe grammar.

G1 may use abstractions. It does not dump every Axxxx into G0's
size-ordered alphabet — that produced the wrapper tower.

Schedule per promoted macro A, in discovery order:
  A
  A S, A K
  A S K, A K S
  A S K S
  S A, K A
  A B          (B an older promoted macro only)
  [definition] (quoted syntax)
  encode_ast(definition)
  U [definition]
  QH / QT / QC of the encoding

This is a host generator that competes with G0 under an equal budget.
It is not a learned search procedure.
"""

from __future__ import annotations

from cognition.behavior import apply_args
from cognition.library import Library
from core.generator import pretty_key
from core.quote import encode_ast, quote
from core.term import Apply, Atom, Reference, Term


G1 = "G1"

_S = Atom("S")
_K = Atom("K")
_U = Atom("U")
_QH = Atom("QH")
_QT = Atom("QT")
_QC = Atom("QC")


class MacroInstantiator:
    def __init__(self) -> None:
        self.index = 0
        self._schedule: list[Term] = []
        self._lib_sig: tuple[str, ...] = ()

    def sync(self, library: Library) -> None:
        sig = library.promoted_names()
        if sig == self._lib_sig and self._schedule:
            return
        self._schedule = build_schedule(library)
        self._lib_sig = sig
        self.index = 0

    def next_term(self, seen: set[str]) -> Term | None:
        while self.index < len(self._schedule):
            term = self._schedule[self.index]
            self.index += 1
            if pretty_key(term) not in seen:
                return term
        return None

    def exhausted(self) -> bool:
        return self.index >= len(self._schedule)

    def snapshot(self) -> dict:
        return {
            "index": self.index,
            "lib_sig": list(self._lib_sig),
        }

    @classmethod
    def restore(cls, data: dict, library: Library | None = None) -> "MacroInstantiator":
        inst = cls()
        inst.index = int(data.get("index", 0))
        inst._lib_sig = tuple(data.get("lib_sig", ()))
        if library is not None:
            inst._schedule = build_schedule(library)
        return inst


def build_schedule(library: Library) -> list[Term]:
    items = sorted(library.promoted_items(), key=lambda a: (a.discovery_tick, a.id))
    schedule: list[Term] = []
    seen_keys: set[str] = set()

    def add(term: Term) -> None:
        key = pretty_key(term)
        if key not in seen_keys:
            seen_keys.add(key)
            schedule.append(term)

    older: list[Reference] = []
    for item in items:
        a = Reference(item.id)
        add(a)
        add(apply_args(a, (_S,)))
        add(apply_args(a, (_K,)))
        add(apply_args(a, (_S, _K)))
        add(apply_args(a, (_K, _S)))
        add(apply_args(a, (_S, _K, _S)))
        add(apply_args(_S, (a,)))
        add(apply_args(_K, (a,)))
        for prev in older:
            add(apply_args(a, (prev,)))
        quoted = quote(item.definition)
        encoded = encode_ast(item.definition)
        add(quoted)
        add(encoded)
        add(Apply(_U, quoted))
        add(Apply(_QH, encoded))
        add(Apply(_QT, encoded))
        add(Apply(_QC, encoded))
        older.append(a)
    return schedule


def available_count(library: Library, seen: set[str]) -> int:
    return sum(1 for term in build_schedule(library) if pretty_key(term) not in seen)
