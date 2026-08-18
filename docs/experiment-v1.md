# Experiment v1

Historical. Official claims use [`experiment-v2.md`](experiment-v2.md). This document is not silently updated.

## Identity

| Field | Value |
|---|---|
| Protocol | `experiment-v1` |
| Lineage SHA at freeze | `0e78963` (pre-patch parent). Every result also records the live `git rev-parse --short HEAD`. |
| Reset | `python main.py --reset` then run from tick 0. Prior 0–1000 trajectories are development data, not confirmation. |

## Limits (unchanged)

| Limit | Value |
|---|---|
| `max_generated_size` | 13 (enumerator cap); size-11 completion is tick **3238** |
| `probation_window` W | 20 unique later G0 computed behaviors |
| `probation_tau` τ | 2 |
| `probation_min_helpful_programs` | 2 |
| `MIN_OCCURRENCES` | 4 |
| `MIN_DL_GAIN` | 2 |
| `MIN_ABSTRACTION_SIZE` | 5 |
| `BIND_COST` | 2 |
| `max_proposals_per_tick` | 4 eligible hypotheses (ineligible hashes filtered **before** cutoff) |

## Promotion rule

Shadow score, unique future G0 computed behaviors `b = 1..20`:

```
g_A(b) = DL(y_b | L_base) − DL(y_b | L_base + A)
G_A    = Σ g_A(b) − (BIND_COST + |A|)
```

Promote iff

```
G_A > 2  AND  N_helpful_source_programs ≥ 2
```

A helpful source program is a distinct `hash(behavior.program)` with `g_A(b) > 0`. Multiple `{S,K}` probes of one program count as one source. Probe argument tuples (`(bare)`, `S`, `K`, …) are diagnostic only.

Starting or failing probation does not change the live library or the cognitive version. Promotion and successful retirement do.

## Evaluation points

Clone the checkpoint (do not write it back) at

```
T ∈ {500, 1000, 2000, 3238}
```

```bash
python main.py --eval --eval-budget 80
python main.py --ablate --freeze-tick T --budget 80
```

`--eval` runs an untouched future G0 block with learning disabled.

## Primary questions

**H1 (abstraction).** `DL(Y_future | L_T) < DL(Y_future | L_controls)` for empty / random / shuffled languages.

**H2 (search).** Efficiency of G1(L_T) beats G0 on the matched candidate budget, using both

- novel nontrivial / candidates
- novel nontrivial / reduction steps

**H3 (prediction).** Prequential spine-model codelength is shorter than global-majority, head-only, and arity-only baselines, under the fixed class codebook.

Zero promotions, ten promotions, and a negative G1 result are all acceptable. Follow the protocol; do not rescue the hypothesis.

## Ablation

Equal-budget table: G0, G1(real), G1(random), G1(shuffled) at

```
m = min(B, N_real, N_random, N_shuffled)
```

G1(empty) is a sanity check only. Optional `--controls 20` adds a random/shuffled replicate distribution.

## Predictor codebook

Fixed before any observation: `identity`, `stuck`, `novel`, `existing primitive S/K`, `constant`, `copy_arg_0..15`, `diverged:{REDUCTION,SIZE,DEPTH}_LIMIT`, `other`. Laplace-1 over this alphabet. The first observation costs `log2(|codebook|)` bits, not 0.

## What this run is not

The 0–1000 development trajectory that motivated this protocol is not confirmatory evidence. After these rules are frozen, reset and run 0 → 3238 without further methodology changes.
