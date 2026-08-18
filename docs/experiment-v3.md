# Experiment v3

Closed. Official claims now use [`experiment-v4.md`](experiment-v4.md). Do not rewrite v3 snapshot provenance.

Official protocol after the v2 developmental size-11 run. Learner thresholds are unchanged.

v2 confirmation used a holdout that could overlap training `behavior.applied` (size-11 programs probed with `{S,K}` are size 13). That holdout has been inspected. v3 uses a new salt and excludes probe-reachable size-13 terms.

## Completion

Training is complete when **official G0 max size is 11 and the G0 enumerator is exhausted**, not when `tick >= 3238`.

There are `SIZE11_RAW_TERM_COUNT = 3238` raw SK terms through size 11. Emitted ticks can be lower because probe-applied programs are already in `seen_keys` and are skipped. Track `g0_scanned`, `g0_emitted`, `g0_skipped_seen`.

Automatic confirmation and `python main.py --official --confirm` use this same predicate.

## Holdout

- Universe: size-13 `{S,K}` terms that are **not** `P` applied to 1–3 `{S,K}` arguments with `|P| ≤ 11`.
- Salt: `experiment-v3-size13-holdout-v1`
- Sample: 512 smallest `SHA-256(salt || pretty_key)`.
- Official confirm **refuses** if any holdout program appears as a training candidate or as `behavior.applied`.

## Provenance

Captured once at official start and never rewritten:

- `run_commit` (40-char SHA)
- `run_config_hash`
- `dirty_at_start`

Snapshots may also record `dirty_now`. Do not mutate old `source_commit` values. Status printing uses the actual run limits (`max_generated_size=11` when that is the enumerator cap).

## Controls and H2

Rejected-matched controls **primitive-expand** failed definitions before install. Confirmation reports many random/rejected libraries (default 20) plus `confirm_detail.csv` for paired per-program DL differences.

`--ablate` loads the existing checkpoint when present (exact frozen state). It does not reconstruct a warmup.

## How to run

```bash
python main.py --official --reset
# runs until size-11 G0 is exhausted, snapshots 500/1000/2000 and completion, then confirms
python main.py --official --ablate --budget 80
```
