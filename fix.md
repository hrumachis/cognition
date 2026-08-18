I double-checked the current main branch. Codex’s verdict is correct, and I would stop using the current state as an experimental baseline. The engineering is healthy; the remaining problems are now mostly experimental-design problems.

I also found a few issues beyond Codex’s list that should go into the same fix pass.

What I confirmed

1. Probation context accounting is wrong. _note_probation_window() takes every computed behavior on the tick, collects all their contexts, then adds those contexts to every probationary macro, regardless of whether that macro compressed or helped that behavior.

So if A0150 never appears in a computation but the system happens to observe contexts S and K, A0150 can receive those contexts. That invalidates the probation_min_contexts=2 test.

2. Probation macros are already part of cognition before passing probation. active_items() explicitly means “probation + promoted,” and lookup(), compress(), alphabet(), dependency logic and transfer logic all treat probation macros as live.

This is actually broader than Codex stated. Probation macros currently influence:

compression
	​

future macro proposals
	​

transfer counts
	​


and, because the predictor calls library.compress(), also:

predictor features
	​


before they have passed their future test.

That defeats the point of probation.

3. G1 cache invalidation is genuinely broken. MacroInstantiator.sync() uses:

sig = library.active_names()

but build_schedule() uses only:

library.promoted_items()

Changing a macro from probation to active doesn't change active_names(), so G1 can retain an old schedule that doesn't contain the newly promoted macro.

4. promotions is corrupted by retirement. The normal retirement path does:

state.stats.abstractions_retired += 1
state.stats.promotions += 1

So yes, that counter cannot currently be interpreted as “successful promotions.”

5. The legacy-state contamination is real. Older serialized macros that have no status field are automatically interpreted as STATUS_ACTIVE on load.

And your history contains clear evidence of the transition. At tick 1370, macros were still immediately followed by a PROMOTE; later, around tick 1570+, new macros enter with status:"probation" and fail future tests.

So the current library mixes:

grandfathered pre-probation macros

with

new probation-tested macros.

That makes the current checkpoint inappropriate for evaluating whether probation works.

6. The probation mechanism really is rejecting things now. The event log confirms, for example, A0152 being retired at tick 1620 with

future_dl_gain=−7,contexts=1.

That is good. Negative selection exists now—it just isn't isolated correctly yet.

7. Runtime state is still tracked. .gitignore ignores only SQLite WAL/SHM sidecars; it does not ignore state.sqlite, manifest.json, or events.jsonl.

And all three are currently present in Git.

8. Predictor reporting is still too weak. The predictor stores only attempts, unknowns, exact hits and class hits; there is no predictive probability, log-loss/codelength, or baseline model.

9. Quotation remains unreachable cognition. G1 generates a quote and an AST encoding, but it never generates U, QH, QT or QC. So Codex is correct: those operations exist in the substrate, but ordinary search can't discover programs that use them.

The ablation is also not actually equal-budget

This is confirmed.

run_arm() says:

for _ in range(budget):
    ...
    if exhausted:
        break

Therefore budget=50 means “up to 50 attempted ticks,” not 50 emitted candidates.

If G1 has only 33 available candidates, you get:

N
G0
	​

=50,N
G1
	​

=33.

The unit test is even named test_g0_vs_g1_equal_budget, but it never asserts equal candidate counts; it only requires G1 to emit at least one candidate.

So Codex is right to reject the “equal budget” wording.

The negative qualitative result is still useful—G1 looks poor—but the exact comparison should be rerun after fixing the denominator.

Two additional problems I found
Probation's “20” does not currently have one consistent unit

The limits describe:

probation_window = 20

as a future-test window of computed behaviors.

But _note_probation_window() increments:

probation_g0_seen += 1

once per G0 tick containing any computed behavior.

Then _review_probation() takes:

outcomes = [... individual behaviors ...][:20]

A tick can produce several behavioral probes.

So one quantity means:

20 G0 ticks

while another means:

20 behavior outcomes.

Pick one. Given that the metric is outcome codelength, I recommend:

20 unique future computed behaviors
	​


rather than ticks.

Multiple probation candidates interfere with each other's test

When A0150 is tested, state.library may also contain A0151, A0152, etc. as live probation macros.

The code computes:

DL(Y∣L
all probation
	​

)

versus the same library with only A0150 disabled.

That is not an isolated test of A0150.

Each candidate should be evaluated against the promoted library frozen when that candidate was proposed.