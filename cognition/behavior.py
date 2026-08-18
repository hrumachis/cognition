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


def classify_definition(
    definition: Term,
    lookup,
    limits: Limits,
    steps_out: list[int] | None = None,
) -> tuple[str, Term]:
    """Semantic class of a macro from its NF and a few probes.

    Reducer steps used here are proposal compute, not program execution.
    Pass ``steps_out`` to record them.
    """
    used = 0
    expanded = expand_references(definition, lookup)
    raw = reduce_term(expanded, lookup=lookup, limits=limits)
    used += raw.steps
    klass = ""
    nf = raw.term
    if raw.ok and isinstance(raw.term, Atom) and raw.term.name in PRIMITIVES:
        klass = f"existing primitive {raw.term.name}"
    else:
        s, k = Atom("S"), Atom("K")
        id_hits = 0
        for probe in (s, k):
            result = reduce_term(Apply(expanded, probe), lookup=lookup, limits=limits)
            used += result.steps
            if result.ok and result.term == probe:
                id_hits += 1
        if id_hits == 2:
            klass = "identity"
        else:
            const_hits = 0
            for x, y in ((s, k), (k, s)):
                result = reduce_term(apply_args(expanded, (x, y)), lookup=lookup, limits=limits)
                used += result.steps
                if result.ok and result.term == x:
                    const_hits += 1
            if const_hits == 2:
                klass = "constant"
            elif raw.steps == 0:
                klass = "stuck"
            else:
                klass = "novel"
    if steps_out is not None:
        steps_out.append(used)
    return klass, nf


# Host probe set. Documented bias: only S and K, arities 1–3.
_PROBE_S = Atom("S")
_PROBE_K = Atom("K")
ARITY1: tuple[tuple[Term, ...], ...] = ((_PROBE_S,), (_PROBE_K,))
ARITY2: tuple[tuple[Term, ...], ...] = (
    (_PROBE_S, _PROBE_K),
    (_PROBE_K, _PROBE_S),
)
ARITY3: tuple[tuple[Term, ...], ...] = ((_PROBE_S, _PROBE_K, _PROBE_S),)


# Predeclared probe order. Early-stop is allowed after a group, but each
# probe in a group is predicted before it is executed.
PROBE_GROUPS: tuple[tuple[tuple[Term, ...], ...], ...] = (
    ((),),
    ARITY1,
    ARITY2,
    ARITY3,
)


def observe_program(
    program: Term,
    lookup,
    limits: Limits,
    tick: int,
    generator: str,
    predictor=None,
    library=None,
    predictor_update: bool = True,
) -> list[Behavior]:
    """Prequential probes: predict → execute → score → learn, per context."""
    expanded = expand_references(program, lookup)
    observed: list[Behavior] = []

    for group in PROBE_GROUPS:
        group_computed = False
        for args in group:
            applied = apply_args(expanded, args) if args else expanded
            pred_term = pred_class = None
            if predictor is not None:
                pred_term, pred_class = predictor.predict(applied, library)
            result = reduce_term(applied, lookup=lookup, limits=limits)
            if predictor is not None:
                predictor.observe(
                    applied,
                    result.term,
                    result.status,
                    result.steps,
                    library,
                    predicted=pred_term,
                    predicted_class=pred_class,
                    update=predictor_update,
                )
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
            group_computed = group_computed or beh.computed
        if group == ((),) and (observed[0].steps > 0 or observed[0].status != "NORMAL"):
            break
        if group != ((),) and group_computed:
            break
    return observed


def behavior_key(behavior: Behavior) -> str:
    return content_hash(behavior.applied)


def pretty_context(args: tuple[Term, ...]) -> str:
    if not args:
        return "(bare)"
    return " ".join(pretty(a) for a in args)
