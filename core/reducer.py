"""Trusted SK reducer.

Learned terms are inert data. This module is the only thing that
interprets them. There is no eval, exec, import, or host I/O here.

Reduction order is leftmost-outermost (normal order). This is an
inductive bias: it finds normal forms when they exist, at the cost
of sometimes doing more work than an applicative-order reducer.

Statuses:
  NORMAL           — no redex remains (or only stuck unknown symbols)
  REDUCTION_LIMIT  — step budget exhausted
  SIZE_LIMIT       — term grew past max_term_size
  DEPTH_LIMIT      — tree depth exceeded
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from core.limits import Limits
from core.term import Apply, Atom, Quote, Reference, Term, is_primitive, term_depth, term_size


Lookup = Callable[[str], Optional[Term]]


@dataclass(frozen=True, slots=True)
class ReductionResult:
    status: str
    term: Term
    steps: int
    max_size_seen: int

    @property
    def ok(self) -> bool:
        return self.status == "NORMAL"


def reduce_term(
    term: Term,
    lookup: Lookup | None = None,
    limits: Limits | None = None,
) -> ReductionResult:
    limits = limits or Limits()
    lookup = lookup or (lambda _name: None)

    size_now = term_size(term)
    if size_now > limits.max_term_size or term_depth(term) > limits.max_depth:
        return ReductionResult("SIZE_LIMIT", term, 0, size_now)

    steps = 0
    max_size = size_now
    current = term

    while steps < limits.max_reductions:
        nxt = _step(current, lookup, limits.max_depth, 0)
        if nxt is None:
            return ReductionResult("NORMAL", current, steps, max_size)
        if nxt is _DEPTH_SENTINEL:
            return ReductionResult("DEPTH_LIMIT", current, steps, max_size)
        current = nxt
        steps += 1
        size_now = term_size(current)
        if size_now > max_size:
            max_size = size_now
        if size_now > limits.max_term_size or size_now > limits.max_output_size:
            return ReductionResult("SIZE_LIMIT", current, steps, max_size)
        if term_depth(current) > limits.max_depth:
            return ReductionResult("DEPTH_LIMIT", current, steps, max_size)

    return ReductionResult("REDUCTION_LIMIT", current, steps, max_size)


# Distinct object used as a depth-limit signal from _step.
_DEPTH_SENTINEL = Atom("__DEPTH__")


def _step(term: Term, lookup: Lookup, max_depth: int, depth: int) -> Term | None:
    if depth > max_depth:
        return _DEPTH_SENTINEL

    k_red = _k_redex(term)
    if k_red is not None:
        return k_red

    s_red = _s_redex(term)
    if s_red is not None:
        return s_red

    if isinstance(term, Quote):
        # Quoted syntax is data. Never reduce under a quote.
        return None

    if isinstance(term, Reference):
        defn = lookup(term.name)
        if defn is not None:
            return defn
        return None

    if isinstance(term, Apply):
        if isinstance(term.func, Reference):
            defn = lookup(term.func.name)
            if defn is not None:
                return Apply(defn, term.arg)

        reduced_func = _step(term.func, lookup, max_depth, depth + 1)
        if reduced_func is _DEPTH_SENTINEL:
            return _DEPTH_SENTINEL
        if reduced_func is not None:
            return Apply(reduced_func, term.arg)

        reduced_arg = _step(term.arg, lookup, max_depth, depth + 1)
        if reduced_arg is _DEPTH_SENTINEL:
            return _DEPTH_SENTINEL
        if reduced_arg is not None:
            return Apply(term.func, reduced_arg)

        if isinstance(term.arg, Reference):
            defn = lookup(term.arg.name)
            if defn is not None:
                return Apply(term.func, defn)

    return None


def _k_redex(term: Term) -> Term | None:
    # ((K x) y) -> x
    if not isinstance(term, Apply):
        return None
    inner = term.func
    if not isinstance(inner, Apply):
        return None
    if is_primitive(inner.func, "K"):
        return inner.arg
    return None


def _s_redex(term: Term) -> Term | None:
    # (((S x) y) z) -> ((x z) (y z))
    if not isinstance(term, Apply):
        return None
    inner = term.func
    if not isinstance(inner, Apply):
        return None
    inner2 = inner.func
    if not isinstance(inner2, Apply):
        return None
    if is_primitive(inner2.func, "S"):
        x = inner2.arg
        y = inner.arg
        z = term.arg
        return Apply(Apply(x, z), Apply(y, z))
    return None
