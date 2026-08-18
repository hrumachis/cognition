# Experiment v2

Historical developmental protocol. Official claims now use [`experiment-v3.md`](experiment-v3.md). Do not rewrite v2 snapshot provenance.

This supersedes `experiment-v1` as the claim-making protocol. v1 remains a historical document. Ticks 0–1000 (and later development trajectories) are **not** confirmatory evidence: those G0 outcomes were inspected while the methodology was still moving.

## Identity

| Field | Value |
|---|---|
| Protocol | `experiment-v2` |
| Training horizon | tick **3238** (all `{S,K}` terms through size 11) |
| Confirmation | 512 predeclared size-13 terms; never reduced during development |
| Official runs | `python main.py --official` refuses a dirty working tree |

Every report records: 40-character Git SHA, `dirty`, protocol, seed, full limits, and SHA-256 of the canonical configuration.

## Learner parameters (frozen)

Same as v1. Do not retune.

| Limit | Value |
|---|---|
| `probation_window` W | 20 unique later G0 computed behaviors |
| `probation_tau` τ | 2 |
| `probation_min_helpful_programs` | 2 |
| `MIN_OCCURRENCES` | 4 |
| `MIN_DL_GAIN` | 2 |
| `MIN_ABSTRACTION_SIZE` | 5 |
| `BIND_COST` | 2 |
| `max_proposals_per_tick` | 4 **eligible** hypotheses |

Promotion: `G_A > 2` and ≥ 2 distinct future source programs with `g_A(b) > 0`.

## Official training (stop at size 11)

```bash
python main.py --official --reset --ticks 3238
```

G0 `max_generated_size` is **11**. The run stops at tick 3238 and does not emit size-13 terms. Snapshots are written at 500, 1000, 2000, and 3238. After the 3238 snapshot the process immediately runs `--confirm` on the untouched size-13 holdout.

Longer development trajectories (e.g. tick 6810 / 7090) live under `experiments/experiment-v2-development/` and are **not** confirmation data.

## Training diagnostics (not confirmation)

At ticks 500, 1000, 2000, 3238 the official runner also writes snapshots. Extra diagnostics:

```bash
python main.py --eval --eval-budget 80
python main.py --ablate --freeze-tick T --budget 80
```

## Confirmatory holdout

Before any official run, the size-13 sample is fixed by a committed rule:

- Universe: all 16,896 applicative `{S,K}` terms of node count 13 (same recurrence as G0).
- Salt: `experiment-v2-size13-holdout-v1`
- Key: `SHA-256(salt || "\n" || pretty_key(term))`
- Sample: the 512 terms with the smallest keys.

Do not reduce or inspect those programs until training through size 11 is finished.

```bash
python main.py --official --confirm
```

`--confirm` does not write the checkpoint. Official confirm refuses `tick < 3238`.

## Hypotheses (size-13 confirmation)

**H1 (abstraction).** `DL(Y_13 | L_real) < DL(Y_13 | L_control)` for

- `L_empty`
- `L_random` (size-matched random SK chunks)
- `L_rejected` (size- and occurrence-matched probation failures)

Shuffled-name libraries are **not** an H1 null. They remain a G1/order diagnostic only.

**H2 (search).** `Eff(G1_real) > Eff(G1_controls)` on a matched candidate budget, and separately G1_real vs G0. Efficiency:

- novel nontrivial / candidates
- novel nontrivial / reduction steps

**H3 (prediction).** On the size-13 holdout, report both

- `CL_frozen` — trained predictor, **no** count updates
- `CL_prequential` — allowed to adapt on the holdout

Frozen is the cleaner transfer score. Also report **frozen raw SK** head/arity (no library compression) versus **frozen compressed**. If raw ≈ compressed, abstractions are not carrying the predictor.

Offline leave-one-out on the same Y_13:

`Δ_i = DL(Y_13 | L \ {A_i}) − DL(Y_13 | L)`

written to `summary/leave_one_out.csv`. Does not change the learner.

## How to run the official experiment

1. Clean commit of this protocol. Tag `experiment-v2-freeze`.
2. `python main.py --official --reset --ticks 3238`
3. The runner snapshots 500/1000/2000/3238, then immediately confirms on the size-13 holdout.
4. Optional H2: `python main.py --official --ablate --freeze-tick 3238 --budget 80` (does not emit further G0 training terms if you only ablate from the freeze).

Zero promotions, a negative G1 result, and a failed H1 are all acceptable. Do not retune thresholds to rescue a hypothesis.

## Decision tree

- H1 fails → abstraction is not transferring; strategy learning is premature.
- H1 succeeds, H2 fails → useful representations, useless handcrafted G1. Next work is *learning how to use* abstractions.
- H1, H2, H3 all succeed on untouched size-13 data → first result worth treating as important.
