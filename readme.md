# Cognition

A research prototype for **cumulative self-constructed cognition**.

A fixed Python kernel runs a tiny universal calculus (SK combinators). Everything that looks like a concept — reusable programs, names, a growing internal language — lives as *data* inside that calculus. Version 0 has zero trainable neural-network parameters.

```bash
python main.py
```

Stop with Ctrl+C; it checkpoints. Run the same command again to resume.

## What this is

A minimal experimental system that starts with almost no conceptual knowledge and tries to construct its own internal computational language by generating terms, reducing them, measuring structure, and keeping chunks that compress experience.

## What this is not

- not AGI
- not an LLM
- not consciousness
- not a chatbot
- not a conventional neural network
- not an autonomous host-level self-modifying program

Learned programs are inert term trees. They cannot call Python, touch the filesystem, or open the network. Only the trusted reducer interprets them.

## Research hypothesis

A minimal universal system may bootstrap increasingly useful internal abstractions and eventually improve the mechanisms by which it discovers further abstractions.

## Main falsifiable question

Does cumulative abstraction improve future discovery efficiency?

Track **useful discoveries per unit compute** over time, and **reuse depth** of the abstraction genealogy. Novelty alone is not counted as success.

| Outcome | What it looks like |
|---|---|
| Failure | Discovery efficiency falls as easy structure is exhausted |
| Weak success | Discovery efficiency stays roughly constant |
| Strong result | Earlier abstractions make later ones cheaper to find |

## Run

No install, no API keys, no Docker, no models.

```bash
python main.py
python main.py --verbose
python main.py --reset
python main.py --status
python main.py --ticks 2000
```

Tests:

```bash
python -m unittest discover -s tests -v
```

## Layout

```text
.
├── main.py
├── core/           # fixed kernel: terms, reducer, enumerator, limits
├── cognition/      # mutable state: library, DL proposals, predictor, evolution
├── storage/        # JSONL events, atomic JSON checkpoints
├── tests/
├── state/          # runtime (created on first run)
└── docs/foundation-spec.md
```

## Version 0 scope

Implemented:

- SK combinatory substrate and leftmost-outermost reducer
- size-ordered bootstrap enumerator (G0) over `{S, K}` only
- description-length abstraction proposal / accept / reject (minimum size 5, so a single application cannot become a name)
- promotion as a version-pointer change, with rollback
- memory predictor (expanded-term hash → outcome)
- checkpoint / resume
- live terminal reporting

Not built yet (on purpose):

- learned candidate generators
- learned evaluators
- richer substrates
- external data (bytes, audio, images, text)
- neural networks as optional tools

## Unavoidable inductive biases (v0)

These are host choices, not learned cognition:

- SK combinators and leftmost-outermost reduction
- G0 enumerates only `{S, K}` by increasing node count
- abstractions are frequent subterms of size ≥ 5 that shrink `DL(L)+DL(D|L)`
- G0 does **not** adopt new names as generators (that coupling gamed DL with a wrapper tower)
- description length is integer node count, not Kolmogorov complexity
- the first environment is the system's own term space; there is no external world

## What is learned vs hard-coded

| Hard-coded (kernel) | Learned (cognitive state) |
|---|---|
| SK syntax and reducer | abstraction names and definitions |
| resource limits | which chunks are active |
| G0 enumerator | library genealogy, reuse counts |
| DL formula | version pointer (promotion / rollback) |
| checkpoint format | archive of experience |

The original construction spec is in [`docs/foundation-spec.md`](docs/foundation-spec.md).
