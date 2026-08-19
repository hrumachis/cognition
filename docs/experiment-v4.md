# Experiment v4

Official protocol after closing v3. Learner thresholds (`τ`, `MIN_OCCURRENCES`, `MIN_DL_GAIN`, probation window, G1 grammar) are unchanged.

v3 showed that exact subtree naming can discover transferable chunks (A0001) but does not build hierarchy, does not improve prediction over raw SK, and does not beat G0 search. Historical DL gain was uncorrelated with future utility (AUC ≈ 0.51). v4 changes the *representation* and the *proposal ranking*, not the promotion bar.

## What changed

**Parameterized schemas.** Alongside exact chunks, Cognition anti-unifies frequent ground subterms. `S(KS)` and `S(KK)` can yield `S(K X0)`. Compression matches the pattern; reduction instantiates it. Hierarchy becomes possible because a schema can mention an earlier name: `B(X,Y) = A(X) A(Y)`.

**Proposal-utility model.** Completed probation trials update `P(future useful | features)` from definition size, historical occurrences, historical gain, behavior class, whether the definition names a learned abstraction, depth, and exact-vs-schema. Proposals are ranked by `P(useful) · E[G | useful]`. Probation is still the only promotion test. An empty model is uniform, so ranking equals historical compression until evidence exists.

**Mixture predictor.** Raw spine, **full-compressed** spine (the whole live library: exact chunks and schemas), and schema-only spine are separate experts. Do not call the full-library expert "exact." Arm E (`--exact-only`) is the exact-chunk baseline. Mixture weights update prequentially. A representation earns influence only by improving predictions.

**Arm E vs arm P.** `--exact-only` is the exact-chunk control (arm E). Default is exact + schemas (arm P). Official training and `--v3-prior` seed the proposal model from the committed v3 overnight trial records (`experiments/experiment-v3/proposal_prior.json`) so both arms start from the same M0. `--train-only` trains through size 13 without revealing the size-15 holdout.

Proposal ranking is two-stage: MDL shortlist (~32), semantic classify, then 3 model picks + 1 deterministic MDL exploration slot. The model labels a trial useful when `G_A = future saving − definition cost > 0`, not from a single positive occurrence.

Official resume refuses if `run_commit` or `run_config_hash` drifted. Development resume warns.

## Completion

Training is complete when **official G0 max size is 13 and the G0 enumerator is exhausted**.

There are `SIZE13_RAW_TERM_COUNT = 20134` raw SK terms through size 13.

## Holdout

- Universe: size-15 `{S,K}` terms that are **not** `P` applied to 1–3 `{S,K}` arguments with `|P| ≤ 13`.
- Salt: `experiment-v4-size15-holdout-v1`
- Sample: 512 smallest `SHA-256(salt || pretty_key)`.
- Official confirm **refuses** if any holdout program appears as a training candidate or as `behavior.applied`.

## Questions

1. `DL(Y_15 | L_P) < DL(Y_15 | L_E)` — do schemas compress unseen programs better than exact chunks? This is the **primary** v4 comparison. Ground-macro random/rejected libraries are secondary diagnostics only; they are not schema-matched.
2. `CL(Y_15 | L_P) < CL(Y_15 | raw)` — does the full-compressed or schema expert beat raw?
3. Does parameterized learning produce useful depth > 1?
4. Does the proposal model raise `P(future useful)` among tested candidates relative to v3's historical-gain ranking?

Report also: promoted schemas, natural future reuse, holdout gain, max useful depth, and compute per useful abstraction. Proposal compute is `proposal_classify_reduction_steps + proposal_exact_score_compressions` (semantic-class reductions plus exact-score compressions). It is not counted as program-execution reduction steps.

## What we will not do

Do not loosen `τ`, shrink `MIN_OCCURRENCES`, inflate the probation window, hard-reject `novel`, redesign G1, or add an LLM.

## How to run

```bash
python -u main.py --run-id official-P --official --reset --train-only --cpu-core 2
python -u main.py --run-id official-E --official --reset --train-only --exact-only --cpu-core 3
python main.py --validate-pair official-P official-E
python -u main.py --run-id official-P --official --confirm --controls 20 --cpu-core 2
python -u main.py --run-id official-E --official --confirm --controls 20 --cpu-core 3
```

P and E can run at the same time. `--official` freezes `source_hash` + `config_hash` and enforces them on resume. A dirty working tree does not block execution. `--cpu-core` pins the process to one logical CPU and is not part of scientific identity.

Train both arms before either confirmation. `--confirm` with `--run-id` writes `confirm.txt`, `summary/confirm_detail.csv`, and `summary/leave_one_out.csv` into the completion checkpoint. Official confirmation uses 20 controls unless `--controls` is set.

Each `--run-id` lives under `experiments/experiment-v4/runs/<id>/`: `run.json` (frozen at start), ignored `live/` runtime, and committed `checkpoints/tick-N/summary/*.csv`. `--state-dir` remains for tests and one-off work.
