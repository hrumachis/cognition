"""Parameterized term schemas.

A schema is a term containing variables ``X0``, ``X1``, … (library
References that are never allocated as names). Anti-unification
infers the least general pattern shared by two ground terms.

These operations are kernel term algebra, not cognitive strategy.
Proposal, ranking, and probation live in ``cognition``.
"""

from __future__ import annotations

import re

from core.term import Apply, Atom, Quote, Reference, Term, subterms, term_size


_VAR_RE = re.compile(r"^X(\d+)$")


def is_schema_var(term: Term) -> bool:
    return isinstance(term, Reference) and _VAR_RE.fullmatch(term.name) is not None


def schema_var_names(term: Term) -> tuple[str, ...]:
    names: list[str] = []
    seen: set[str] = set()
    for sub in subterms(term):
        if is_schema_var(sub) and sub.name not in seen:
            seen.add(sub.name)
            names.append(sub.name)
    return tuple(sorted(names, key=lambda n: int(n[1:])))


def is_schema_pattern(term: Term) -> bool:
    return bool(schema_var_names(term))


def n_schema_vars(term: Term) -> int:
    return len(schema_var_names(term))


def var_term(index: int) -> Reference:
    return Reference(f"X{index}")


def anti_unify(left: Term, right: Term) -> Term:
    """Least general generalization of two terms (Plotkin)."""
    env: dict[tuple[Term, Term], str] = {}
    return _anti_unify(left, right, env)


def _anti_unify(left: Term, right: Term, env: dict[tuple[Term, Term], str]) -> Term:
    if left == right:
        return left
    if isinstance(left, Apply) and isinstance(right, Apply):
        return Apply(
            _anti_unify(left.func, right.func, env),
            _anti_unify(left.arg, right.arg, env),
        )
    if isinstance(left, Quote) and isinstance(right, Quote):
        return Quote(_anti_unify(left.body, right.body, env))
    key = (left, right)
    if key not in env:
        env[key] = f"X{len(env)}"
    return Reference(env[key])


def match_schema(pattern: Term, term: Term, subst: dict[str, Term] | None = None) -> dict[str, Term] | None:
    """Return a substitution if ``pattern`` matches ``term``, else None."""
    env: dict[str, Term] = {} if subst is None else dict(subst)
    if not _match(pattern, term, env):
        return None
    return env


def _match(pattern: Term, term: Term, env: dict[str, Term]) -> bool:
    if is_schema_var(pattern):
        bound = env.get(pattern.name)
        if bound is None:
            env[pattern.name] = term
            return True
        return bound == term
    if type(pattern) is not type(term):
        return False
    if isinstance(pattern, Atom):
        return pattern == term
    if isinstance(pattern, Reference):
        return pattern == term
    if isinstance(pattern, Quote):
        assert isinstance(term, Quote)
        return _match(pattern.body, term.body, env)
    assert isinstance(pattern, Apply) and isinstance(term, Apply)
    return _match(pattern.func, term.func, env) and _match(pattern.arg, term.arg, env)


def instantiate(pattern: Term, subst: dict[str, Term]) -> Term:
    if is_schema_var(pattern):
        return subst.get(pattern.name, pattern)
    if isinstance(pattern, Apply):
        return Apply(instantiate(pattern.func, subst), instantiate(pattern.arg, subst))
    if isinstance(pattern, Quote):
        return Quote(instantiate(pattern.body, subst))
    return pattern


def schema_use(name: str, subst: dict[str, Term], var_names: tuple[str, ...] | None = None) -> Term:
    """Compressed form: ``A x0 x1 …`` in variable-index order."""
    names = var_names if var_names is not None else tuple(sorted(subst, key=lambda n: int(n[1:])))
    term: Term = Reference(name)
    for var in names:
        term = Apply(term, subst[var])
    return term


def schema_use_size(n_vars: int) -> int:
    return 1 + 2 * n_vars


def replace_schema(term: Term, pattern: Term, name: str) -> Term:
    """Replace every match of ``pattern`` by an application of ``name``."""
    names = schema_var_names(pattern)
    subst = match_schema(pattern, term)
    if subst is not None and all(v in subst for v in names):
        filled = {v: replace_schema(subst[v], pattern, name) for v in names}
        return schema_use(name, filled, names)
    if isinstance(term, Apply):
        return Apply(
            replace_schema(term.func, pattern, name),
            replace_schema(term.arg, pattern, name),
        )
    if isinstance(term, Quote):
        return Quote(replace_schema(term.body, pattern, name))
    return term


def is_valid_schema(pattern: Term, min_size: int = 5, max_vars: int = 3) -> bool:
    names = schema_var_names(pattern)
    if not names or len(names) > max_vars:
        return False
    if term_size(pattern) < min_size:
        return False
    has_structure = False
    for sub in subterms(pattern):
        if isinstance(sub, Atom):
            has_structure = True
            break
        if isinstance(sub, Quote):
            has_structure = True
            break
        if isinstance(sub, Reference) and not is_schema_var(sub):
            has_structure = True
            break
    return has_structure


def peel_head_args(term: Term) -> tuple[Term, list[Term]]:
    args: list[Term] = []
    cur = term
    while isinstance(cur, Apply):
        args.append(cur.arg)
        cur = cur.func
    args.reverse()
    return cur, args


def instantiate_schema_redex(term: Term, lookup) -> Term | None:
    """If ``term`` is ``(A x0 … x_{n-1} …)`` and A is an n-ary schema, expand."""
    head, args = peel_head_args(term)
    if not isinstance(head, Reference):
        return None
    defn = lookup(head.name)
    if defn is None or not is_schema_pattern(defn):
        return None
    names = schema_var_names(defn)
    if len(args) < len(names):
        return None
    subst = {name: args[i] for i, name in enumerate(names)}
    body = instantiate(defn, subst)
    for extra in args[len(names) :]:
        body = Apply(body, extra)
    return body
