"""Inert term structures for the SK combinatory substrate.

Python classes here are host implementation details. Learned programs
never see these objects as Python objects; they only exist as term
trees interpreted by the trusted reducer.

Inductive bias: the only primitive constructors are atoms, application,
and library references. There are no numbers, lists, or named control
operators as cognitive primitives.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Iterator, Union


PRIMITIVE_S = "S"
PRIMITIVE_K = "K"
PRIMITIVES = (PRIMITIVE_S, PRIMITIVE_K)


@dataclass(frozen=True, slots=True)
class Atom:
    """Primitive combinator. Only S and K are generated as atoms."""

    name: str

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("atom name must be non-empty")


@dataclass(frozen=True, slots=True)
class Reference:
    """Pointer to a library abstraction. Expanded only by the reducer."""

    name: str

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("reference name must be non-empty")


@dataclass(frozen=True, slots=True)
class Quote:
    """Quoted syntax. The body is data; the reducer does not enter it.

    This is a kernel constructor, not a learned cognitive primitive. It
    exists so a program can be handed its own AST as a term.
    """

    body: "Term"


@dataclass(frozen=True, slots=True)
class Apply:
    func: Term
    arg: Term


Term = Union[Atom, Reference, Quote, Apply]


def is_primitive(term: Term, name: str) -> bool:
    return isinstance(term, Atom) and term.name == name


@lru_cache(maxsize=65536)
def term_size(term: Term) -> int:
    """Node count. Atom/Reference = 1; Quote = 1 + |body|; Apply = 1 + |func| + |arg|."""
    if isinstance(term, Apply):
        return 1 + term_size(term.func) + term_size(term.arg)
    if isinstance(term, Quote):
        return 1 + term_size(term.body)
    return 1


@lru_cache(maxsize=65536)
def term_depth(term: Term) -> int:
    if isinstance(term, Apply):
        return 1 + max(term_depth(term.func), term_depth(term.arg))
    if isinstance(term, Quote):
        return 1 + term_depth(term.body)
    return 1


def leaf_count(term: Term) -> int:
    if isinstance(term, Apply):
        return leaf_count(term.func) + leaf_count(term.arg)
    if isinstance(term, Quote):
        return leaf_count(term.body)
    return 1


def subterms(term: Term) -> Iterator[Term]:
    """Yield every subterm, root first, including the term itself."""
    yield term
    if isinstance(term, Apply):
        yield from subterms(term.func)
        yield from subterms(term.arg)
    elif isinstance(term, Quote):
        yield from subterms(term.body)


def fold_term(term: Term, on_leaf: Callable[[Term], Term]) -> Term:
    if isinstance(term, Apply):
        return Apply(fold_term(term.func, on_leaf), fold_term(term.arg, on_leaf))
    if isinstance(term, Quote):
        return Quote(fold_term(term.body, on_leaf))
    return on_leaf(term)


def replace_subterm(term: Term, target: Term, replacement: Term) -> Term:
    """Replace every occurrence of target with replacement."""
    if term == target:
        return replacement
    if isinstance(term, Apply):
        return Apply(
            replace_subterm(term.func, target, replacement),
            replace_subterm(term.arg, target, replacement),
        )
    if isinstance(term, Quote):
        return Quote(replace_subterm(term.body, target, replacement))
    return term


def referenced_names(term: Term) -> tuple[str, ...]:
    from core.schema import is_schema_var

    names: list[str] = []
    seen: set[str] = set()
    for sub in subterms(term):
        if isinstance(sub, Reference) and sub.name not in seen:
            if is_schema_var(sub):
                continue
            seen.add(sub.name)
            names.append(sub.name)
    return tuple(names)


def expand_references(term: Term, lookup: Callable[[str], Term | None]) -> Term:
    """Fully expand library references. Unknown refs stay stuck. Quote is opaque."""

    def go(t: Term) -> Term:
        if isinstance(t, Reference):
            defn = lookup(t.name)
            if defn is None:
                return t
            from core.schema import is_schema_pattern

            if is_schema_pattern(defn):
                return t
            return go(defn)
        if isinstance(t, Apply):
            return Apply(go(t.func), go(t.arg))
        if isinstance(t, Quote):
            return t
        return t

    return go(term)


def pretty(term: Term) -> str:
    """Left-associative pretty printer: SKK vs S (K K). Quotes are […]."""
    if isinstance(term, (Atom, Reference)):
        return term.name
    if isinstance(term, Quote):
        return f"[{pretty(term.body)}]"
    func_s = pretty(term.func)
    arg_s = pretty(term.arg)
    if isinstance(term.arg, Apply):
        arg_s = f"({arg_s})"
    return f"{func_s} {arg_s}"


def parse_pretty(text: str) -> Term:
    """Parse a pretty-printed term. Host/testing helper only."""
    tokens = _tokenize(text)
    term, rest = _parse_app(tokens)
    if rest:
        raise ValueError(f"trailing tokens: {rest}")
    return term


def _tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    buf: list[str] = []
    for ch in text.strip():
        if ch.isspace():
            if buf:
                tokens.append("".join(buf))
                buf = []
        elif ch in "()[]":
            if buf:
                tokens.append("".join(buf))
                buf = []
            tokens.append(ch)
        else:
            buf.append(ch)
    if buf:
        tokens.append("".join(buf))
    return tokens


def _parse_app(tokens: list[str]) -> tuple[Term, list[str]]:
    first, tokens = _parse_atom(tokens)
    while tokens and tokens[0] not in ")]":
        nxt, tokens = _parse_atom(tokens)
        first = Apply(first, nxt)
    return first, tokens


def _parse_atom(tokens: list[str]) -> tuple[Term, list[str]]:
    if not tokens:
        raise ValueError("unexpected end of term")
    tok, rest = tokens[0], tokens[1:]
    if tok == "(":
        inner, rest = _parse_app(rest)
        if not rest or rest[0] != ")":
            raise ValueError("missing closing paren")
        return inner, rest[1:]
    if tok == "[":
        inner, rest = _parse_app(rest)
        if not rest or rest[0] != "]":
            raise ValueError("missing closing bracket")
        return Quote(inner), rest[1:]
    if tok in ")]":
        raise ValueError(f"unexpected {tok!r}")
    if tok in PRIMITIVES:
        return Atom(tok), rest
    return Reference(tok), rest


def to_obj(term: Term) -> dict:
    if isinstance(term, Atom):
        return {"t": "atom", "n": term.name}
    if isinstance(term, Reference):
        return {"t": "ref", "n": term.name}
    if isinstance(term, Quote):
        return {"t": "quote", "b": to_obj(term.body)}
    return {"t": "ap", "f": to_obj(term.func), "a": to_obj(term.arg)}


def from_obj(obj: object) -> Term:
    if not isinstance(obj, dict) or "t" not in obj:
        raise ValueError(f"malformed term object: {obj!r}")
    kind = obj["t"]
    if kind == "atom":
        return Atom(str(obj["n"]))
    if kind == "ref":
        return Reference(str(obj["n"]))
    if kind == "quote":
        return Quote(from_obj(obj["b"]))
    if kind == "ap":
        return Apply(from_obj(obj["f"]), from_obj(obj["a"]))
    raise ValueError(f"unknown term kind: {kind!r}")
