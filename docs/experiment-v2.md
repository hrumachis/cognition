# Experiment v2

Official protocol. Do not change learner parameters during the size-11 training run.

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

## Training diagnostics (not confirmation)

At ticks 500, 1000, 2000, 3238 save status, probation rates, compression and predictor curves.

```bash
python main.py --eval --eval-budget 80
python main.py --ablate --freeze-tick T --budget 80
```

Label these **development / training trajectory**.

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

Frozen is the cleaner transfer score. Compare each to the majority-class baseline.

## How to run the official experiment

1. Clean commit of this protocol. Tag `experiment-v2-freeze`.
2. `python main.py --official --reset` then train 0 → 3238 with no rule changes.
3. Diagnostics at 500/1000/2000/3238 (`--eval`, `--ablate`).
4. `python main.py --official --confirm` for H1/H3 on the size-13 sample.

Zero promotions, a negative G1 result, and a failed H1 are all acceptable. Do not retune thresholds to rescue a hypothesis.

## Decision tree

- H1 fails → abstraction is not transferring; strategy learning is premature.
- H1 succeeds, H2 fails → useful representations, useless handcrafted G1. Next work is *learning how to use* abstractions.
- H1, H2, H3 all succeed on untouched size-13 data → first result worth treating as important.
