from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.term import Apply, Atom, Term


def S() -> Atom:
    return Atom("S")


def K() -> Atom:
    return Atom("K")


def app(func: Term, *args: Term) -> Term:
    term: Term = func
    for arg in args:
        term = Apply(term, arg)
    return term


def I_term() -> Term:
    """I = S K K"""
    return app(S(), K(), K())
