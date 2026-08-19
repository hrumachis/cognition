# Cognition

A research prototype for **cumulative self-constructed cognition**.

A fixed Python kernel runs a tiny universal calculus (SK combinators). Everything that looks like a concept — reusable programs, names, a growing internal language — lives as *data* inside that calculus. Version 0 has zero trainable neural-network parameters.

```bash
python main.py
```

Stop with Ctrl+C; it checkpoints. Run the same command again to resume.

## What this is

A minimal experimental system that starts with almost no conceptual knowledge and tries to construct its own internal computational language by generating terms, reducing them in **behavioral contexts**, measuring structure, and keeping chunks that compress *computational experience*.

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

Event hierarchy:

- **PROBATION STARTED** — historical MDL benefit; the name enters a *shadow* future test (not the live library, no version bump)
- **TRANSFER** — a promoted name is naturally reused on later untouched G0 (or held-out) data
- **DISCOVERY** — the shadow test succeeds (`G_A > τ` and help on ≥ 2 distinct future programs) and the name is promoted

| Outcome | What it looks like |
|---|---|
| Failure | Discovery efficiency falls as easy structure is exhausted |
| Weak success | Discovery efficiency stays roughly constant |
| Strong result | Earlier abstractions make later ones cheaper to find |

Official claims follow [`docs/experiment-v4.md`](docs/experiment-v4.md). v3 trained through size 11 and confirmed on size 13; that run is closed. v4 trains through size 13 and confirms on a predeclared sample of 512 size-15 terms. Default learning proposes exact chunks **and** anti-unified schemas; `--exact-only` is the exact-chunk control arm.

Training-diagnostic ablation (G0, G1(real), G1(random), G1(rejected-matched) at a matched candidate budget; G1(shuffled) is a name-order diagnostic only):

```bash
python main.py --ablate --freeze-tick 150 --budget 80
python main.py --eval --eval-budget 80
python main.py --confirm --controls 20
python main.py --run-id official-P --official --confirm --controls 20
```

DISCOVERY is only natural or held-out G0 reuse — never G1 instantiating the name it just learned. The primary transfer number is **DL(Y_future | L_T)**, not two-part DL including the library.

## Run

No install, no API keys, no Docker, no models.

```bash
python main.py --run-id pilot-P --reset --ticks 1000 --v3-prior
python main.py --status --run-id pilot-P
python -u main.py --official --reset --train-only --run-id official-P --cpu-core 2
python -u main.py --official --reset --train-only --run-id official-E --exact-only --cpu-core 3
python main.py --validate-pair official-P official-E
python -u main.py --run-id official-P --official --confirm --controls 20 --cpu-core 2
```

Tests:

```bash
python -m unittest discover -s tests -v
```

## Layout

```text
.
├── main.py
├── core/           # kernel: terms, reducer, enumerator, quotation, limits
├── cognition/      # library, behavior, G1, predictor, evolution, ablation
├── storage/        # SQLite interned-term store + JSONL audit log
├── tests/
├── state/          # runtime (created on first run)
└── docs/                  # foundation-spec.md, experiment-v1.md
```

## Version 0 scope

Implemented:

- SK combinatory substrate and leftmost-outermost reducer
- quotation / AST encoding (`[S K K]`, `encode_ast`)
- behavioral probes (apply under-applied terms to `{S, K}` until they compute)
- G0 size-ordered enumerator over `{S, K}` only
- G1: instantiate known macros in a fixed probe grammar; competes with G0
- description-length macros over *behaviors*, not raw candidate syntax
- parameterized schemas by anti-unification (`S(K X0)` from several `S(K ·)` trees)
- proposal ranking from completed probation trials, not historical DL alone
- historical occurrences vs future reuse
- semantic class on each macro (identity, existing primitive, stuck, novel, …)
- mixture predictor: raw, compressed, and schema spines compete prequentially
- dependency-safe retirement
- G0 vs G1(L_T) ablation
- checkpoint / resume

Not built yet:

- a *learned* generator (G1 is still host machinery)
- learned evaluators
- richer substrates
- external data (bytes, audio, images, text)
- neural networks as optional tools

## Unavoidable inductive biases (v0)

These are host choices, not learned cognition:

- SK combinators, leftmost-outermost reduction, and a Quote constructor
- G0 enumerates only `{S, K}` by increasing node count
- G1 instantiates macros in a fixed `{S, K}` probe grammar — it does **not** dump every name into G0
- probe arguments are `{S, K}` at arities 1–3
- macros are frequent subterms of size ≥ 5 that shrink `DL(L)+DL(D|L)` where D is computed behaviors
- description length is integer node count, not Kolmogorov complexity
- the first environment is the system's own term space

## What is learned vs hard-coded

| Hard-coded (kernel) | Learned (cognitive state) |
|---|---|
| SK syntax, reducer, Quote | abstraction names and definitions |
| resource limits | which chunks are active |
| G0 enumerator and G1 schedule | library genealogy, future reuse |
| DL formula and probe set | version pointer (promotion / rollback) |
| spine-key predictor *form* | spine → behavior-class counts |
| checkpoint format | archive of behaviors |

The original construction spec is in [`docs/foundation-spec.md`](docs/foundation-spec.md).
