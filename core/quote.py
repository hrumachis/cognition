"""Quotation and AST encoding.

Quote is a kernel constructor: the reducer does not enter it.
encode_ast / decode_ast turn a term into a stuck SK-like tree of tags
so syntax can be handed to a program as data.

Kernel operations (reducer, not G0 alphabet):
  U [M] → M
  QH (QA f x) → f
  QT (QA f x) → x
  QC <encoding> → QS | QK | QA | QR | QQ

Inductive bias: quotation and these destructors are host substrate,
not something the learner invented. Without them a program cannot
inspect Apply(f, x) as syntax.
"""

from __future__ import annotations

from core.term import Apply, Atom, Quote, Reference, Term


TAG_S = Atom("QS")
TAG_K = Atom("QK")
TAG_APPLY = Atom("QA")
TAG_REF = Atom("QR")
TAG_QUOTE = Atom("QQ")


def quote(term: Term) -> Quote:
    return Quote(term)


def unquote(term: Term) -> Term:
    if not isinstance(term, Quote):
        raise ValueError("unquote expects a Quote")
    return term.body


def encode_ast(term: Term) -> Term:
    """Reify syntax as a stuck tag tree. QS/QK/QA/QR/QQ are not S/K redexes."""
    if isinstance(term, Atom):
        if term.name == "S":
            return TAG_S
        if term.name == "K":
            return TAG_K
        return Apply(TAG_REF, Atom(term.name))
    if isinstance(term, Reference):
        return Apply(TAG_REF, Atom(term.name))
    if isinstance(term, Quote):
        return Apply(TAG_QUOTE, encode_ast(term.body))
    return Apply(Apply(TAG_APPLY, encode_ast(term.func)), encode_ast(term.arg))


def decode_ast(term: Term) -> Term:
    if term == TAG_S:
        return Atom("S")
    if term == TAG_K:
        return Atom("K")
    if isinstance(term, Apply) and term.func == TAG_QUOTE:
        return Quote(decode_ast(term.arg))
    if isinstance(term, Apply) and term.func == TAG_REF and isinstance(term.arg, Atom):
        name = term.arg.name
        if name in ("S", "K"):
            return Atom(name)
        return Reference(name)
    if (
        isinstance(term, Apply)
        and isinstance(term.func, Apply)
        and term.func.func == TAG_APPLY
    ):
        return Apply(decode_ast(term.func.arg), decode_ast(term.arg))
    raise ValueError(f"not an AST encoding: {term!r}")
