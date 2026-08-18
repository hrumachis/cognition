"""Behavioral contexts and semantic classification.

Generated SK terms are often under-applied (S K is a function, not a
computation). The host therefore places a program in a small fixed
set of argument contexts and records outcomes.

Inductive bias: the probe arguments are {S, K} and arities 1..3.
That is a measurement device, not a learned exploration policy.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.limits import Limits
from core.reducer import reduce_term
from core.term import Apply, Atom, Term, expand_references, pretty, PRIMITIVES
from storage.objects import content_hash


def apply_args(program: Term, args: tuple[Term, ...]) -> Term:
    term = program
    for arg in args:
        term = Apply(term, arg)
    return term


def peel_spine(term: Term) -> tuple[str, list[Term]]:
    """Leftmost leaf name and the arguments it is applied to."""
    args: list[Term] = []
    cur = term
    while isinstance(cur, Apply):
        args.append(cur.arg)
        cur = cur.func
    args.reverse()
    if isinstance(cur, Atom):
        return cur.name, args
    if hasattr(cur, "name"):
        return str(getattr(cur, "name")), args
    return "?", args


@dataclass
class Behavior:
    program: Term
    args: tuple[Term, ...]
    applied: Term
    outcome: Term
    status: str
    steps: int
    tick: int
    behavior_class: str
    generator: str = "G0"

    @property
    def computed(self) -> bool:
        return self.steps > 0 and self.status == "NORMAL"

    @property
    def nontrivial(self) -> bool:
        return self.computed and not self.behavior_class.startswith("existing primitive")

    def to_obj(self) -> dict:
        from core.term import to_obj

        return {
            "program": to_obj(self.program),
            "args": [to_obj(a) for a in self.args],
            "applied": to_obj(self.applied),
            "outcome": to_obj(self.outcome),
            "status": self.status,
            "steps": self.steps,
            "tick": self.tick,
            "behavior_class": self.behavior_class,
            "generator": self.generator,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Behavior":
        from core.term import from_obj

        return cls(
            program=from_obj(obj["program"]),
            args=tuple(from_obj(a) for a in obj.get("args", [])),
            applied=from_obj(obj["applied"]),
            outcome=from_obj(obj["outcome"]),
            status=obj["status"],
            steps=int(obj["steps"]),
            tick=int(obj["tick"]),
            behavior_class=str(obj.get("behavior_class", "unknown")),
            generator=str(obj.get("generator", "G0")),
        )


def classify_outcome(applied: Term, outcome: Term, status: str, steps: int) -> str:
    if status != "NORMAL":
        return f"diverged:{status}"
    _, args = peel_spine(applied)
    for i, arg in enumerate(args):
        if outcome == arg:
            if len(args) == 1:
                return "identity"
            return f"copy_arg_{i}"
    if isinstance(outcome, Atom) and outcome.name in PRIMITIVES:
        if outcome != applied:
            return f"existing primitive {outcome.name}"
        return "stuck"
    if steps == 0 or outcome == applied:
        return "stuck"
    return "novel"


def classify_definition(definition: Term, lookup, limits: Limits) -> tuple[str, Term]:
    """Semantic class of a macro from its NF and a few probes."""
    expanded = expand_references(definition, lookup)
    raw = reduce_term(expanded, lookup=lookup, limits=limits)
    if raw.ok and isinstance(raw.term, Atom) and raw.term.name in PRIMITIVES:
        return f"existing primitive {raw.term.name}", raw.term

    s, k = Atom("S"), Atom("K")
    id_hits = 0
    for probe in (s, k):
        result = reduce_term(Apply(expanded, probe), lookup=lookup, limits=limits)
        if result.ok and result.term == probe:
            id_hits += 1
    if id_hits == 2:
        return "identity", raw.term

    const_hits = 0
    for x, y in ((s, k), (k, s)):
        result = reduce_term(apply_args(expanded, (x, y)), lookup=lookup, limits=limits)
        if result.ok and result.term == x:
            const_hits += 1
    if const_hits == 2:
        return "constant", raw.term

    if raw.steps == 0:
        return "stuck", raw.term
    return "novel", raw.term


# Host probe set. Documented bias: only S and K, arities 1–3.
_PROBE_S = Atom("S")
_PROBE_K = Atom("K")
ARITY1: tuple[tuple[Term, ...], ...] = ((_PROBE_S,), (_PROBE_K,))
ARITY2: tuple[tuple[Term, ...], ...] = (
    (_PROBE_S, _PROBE_K),
    (_PROBE_K, _PROBE_S),
)
ARITY3: tuple[tuple[Term, ...], ...] = ((_PROBE_S, _PROBE_K, _PROBE_S),)


def observe_program(
    program: Term,
    lookup,
    limits: Limits,
    tick: int,
    generator: str,
) -> list[Behavior]:
    """Reduce the program, then apply probes until computation appears."""
    expanded = expand_references(program, lookup)
    observed: list[Behavior] = []

    def record(args: tuple[Term, ...], applied: Term, result) -> Behavior:
        bclass = classify_outcome(applied, result.term, result.status, result.steps)
        beh = Behavior(
            program=program,
            args=args,
            applied=applied,
            outcome=result.term,
            status=result.status,
            steps=result.steps,
            tick=tick,
            behavior_class=bclass,
            generator=generator,
        )
        observed.append(beh)
        return beh

    bare = reduce_term(expanded, lookup=lookup, limits=limits)
    record((), expanded, bare)
    if bare.steps > 0 or bare.status != "NORMAL":
        return observed

    computed = False
    for args in ARITY1:
        result = reduce_term(apply_args(expanded, args), lookup=lookup, limits=limits)
        beh = record(args, apply_args(expanded, args), result)
        computed = computed or beh.computed
    if computed:
        return observed

    for args in ARITY2:
        result = reduce_term(apply_args(expanded, args), lookup=lookup, limits=limits)
        beh = record(args, apply_args(expanded, args), result)
        computed = computed or beh.computed
    if computed:
        return observed

    for args in ARITY3:
        result = reduce_term(apply_args(expanded, args), lookup=lookup, limits=limits)
        record(args, apply_args(expanded, args), result)
    return observed


def behavior_key(behavior: Behavior) -> str:
    return content_hash(behavior.applied)


def pretty_context(args: tuple[Term, ...]) -> str:
    if not args:
        return "(bare)"
    return " ".join(pretty(a) for a in args)
