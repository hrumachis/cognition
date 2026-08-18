Yes. I double-checked the repository, and the situation is better than the quoted Codex report because the staged methodological fixes have now been committed.

The current main head I can see is e7a0a3a, not 0e78963. That commit includes the pre-cutoff proposal filtering, distinct-helpful-program criterion, fixed predictor codebook, immutable evaluation helper, and regression tests. I cannot independently reproduce Codex's local “99 tests pass” or the 804/900 and 17/34 runtime results through GitHub; there are currently no GitHub status checks attached to that commit.

What Codex is right about

The provenance issue is partially fixed, but not fully. Results now record a source commit, but source_commit() simply reads .git/HEAD. It does not detect uncommitted modifications or record the actual experimental configuration. So a dirty working tree could still say:

commit=e7a0a3a

even though the executable code differs from that commit.

The shuffled control criticism is also basically correct. library_shuffled() takes the same learned definitions and redistributes them among macro identities. For compression, that does not meaningfully destroy the learned dictionary content, so it is a poor negative control for:

DL(Y
future
	​

∣L).

I would not necessarily delete shuffled entirely—it has some value as an ordering/name-association diagnostic for G1—but I would remove it from the primary H1 compression hypothesis.

And Codex is absolutely right about the word confirmatory. The current protocol document still says “Frozen confirmatory protocol,” then proposes resetting and running 0→3238. But resetting a deterministic generator does not make previously examined G0 outcomes unseen. We have already used early trajectories to make methodology decisions.

So ticks 0–1000—and realistically a substantial portion beyond that from previous development runs—are now development data.

There is one additional issue I would fix: evaluate.py calls these:

novel_computed
novel_nontrivial

but it currently counts all computed future behaviors; it does not subtract behaviors already present at the freeze point. Either calculate actual novelty or rename those fields.

The good scientific signal

The reported developmental result:

DL(Y
future
	​

∣L
learned
	​

)=804

versus

DL(Y
future
	​

∣L
empty/random
	​

)=900

is encouraging.

That's

900
900−804
	​

≈10.7%

less description length on future outcomes.

And the fact that only 2 of roughly 100 probation starts survived by tick 1000 is also healthy conceptually. We do not want an abstraction mechanism that accepts everything.

Meanwhile:

G1=17,G0=34

novel nontrivial computations over the same 29-candidate budget says something different:

The learned representations may have predictive/compressive utility, while the current handcrafted strategy for using them is still bad.

That separation would actually be a useful scientific result:

abstraction works

⇒current strategy works
	​


which matches the architecture we've been discussing.

What I recommend doing next
Freeze one final protocol revision before another serious run. Call it experiment-v2 or experiment-v1.1; don't keep silently modifying experiment-v1. Keep the actual learner parameters unchanged: W=20, τ=2, two helpful source programs, MIN_OCCURRENCES=4, MIN_DL_GAIN=2, size ≥5. The proposal-starvation and context fixes are methodological corrections, not parameters we should continue tuning. The fixed predictor codebook is now implemented correctly: the first observation gets a genuine nonzero prior cost.
Make experimental provenance impossible to fake accidentally. Every report should contain full 40-character Git SHA, dirty=true/false, protocol version, seed, complete limits/configuration, and a SHA-256 hash of the canonical configuration. Add something like --official that refuses to run if the working tree is dirty. A clean commit plus configuration hash is much stronger than today's seven-character HEAD string.

Redesign the controls. For H1 compression, I would use:

L
real
	​

,L
empty
	​

,L
random-size-matched
	​

,L
rejected-matched
	​

.

The last one is particularly valuable: construct a library from candidates that looked historically plausible but failed probation, matched as closely as possible by definition size and perhaps historical occurrence count. Then the question becomes:

Are promoted abstractions better on unseen data than equally plausible abstractions that failed future selection?

Keep shuffled only as a secondary G1/order diagnostic, not as a primary compression null.

Create a genuinely unseen confirmatory test. This is the most important change. Train the official learner through tick 3238, which exhausts all terms through size 11. Then do the primary confirmatory evaluation on a predeclared sample of size-13 programs, whose reduction outcomes have never been inspected during development. For example, before running anything, commit a deterministic rule selecting 512 of the 16,896 size-13 terms—e.g. the 512 smallest SHA-256 hashes under a fixed committed salt. Do not reduce or manually inspect them before the protocol is frozen.

That gives:

training
size≤11
	​

	​

⟶
never-seen confirmation
size=13
	​

	​

.

That's considerably stronger than “reset and replay the same first 1000 deterministic examples.”

Separate training diagnostics from confirmatory evidence. At ticks 500, 1000, 2000 and 3238, continue saving status, probation rates, compression curves and predictor curves. Those are useful diagnostics. But label them development/training trajectory, not confirmatory tests. The primary claims come from the untouched size-13 holdout after the methodology is frozen.

Make the confirmatory hypotheses very explicit. I would use:

H
1
	​

:DL(Y
13
	​

∣L
real
	​

)<DL(Y
13
	​

∣L
controls
	​

)

for abstraction transfer;

H
2
	​

:Eff(G1
real
	​

)>Eff(G1
controls
	​

)

and separately compare G1
real
	​

 against G0 for practical search efficiency; and

H
3
	​

:CL
predictor
	​

(Y
13
	​

)<CL
baseline
	​

(Y
13
	​

)

for predictive generalization.

For H2, continue reporting both:

candidate
novel nontrivial
	​

and
reduction steps
novel nontrivial
	​

.

For prediction, add a frozen-model evaluation. The current --eval clone continues allowing the predictor to learn as the evaluation block progresses. That's useful prequential adaptation, but it mixes transfer with additional learning. I would report both:

CL
frozen predictor
	​


on size-13 outcomes with no parameter/count updates, and

CL
prequential
	​


where it is allowed to adapt. The frozen score is the cleaner test of what was actually learned during size ≤11 training.

Fix the small evaluation bookkeeping issue, so “novel computed” really means not previously observed, or rename it simply to “computed.” The ablation already performs genuine novelty subtraction; the new standalone evaluator currently doesn't.

Run tests, make one clean protocol commit, tag it, and then stop changing methodology. Something like:

experiment-v2-freeze

Then reset the runtime state and execute the complete size-11 training run. Any optimization after that must be proven semantics-preserving; no threshold/probe/search-rule changes during the official run.

How I would interpret the eventual outcomes

This gives us a very useful decision tree.

If:

H
1
	​

 fails

then the abstraction mechanism itself isn't producing transferable representations, so strategy learning is premature.

If:

H
1
	​

 succeeds,H
2
	​

 fails,

then we have learned useful representations but not useful search strategy. Given your reported 804-vs-900 compression and 17-vs-34 G1 result, this is currently the most interesting possibility.

Then the next research target becomes:

learn how to use abstractions for exploration
	​


rather than manually expanding G1.

If:

H
1
	​

,H
2
	​

,H
3
	​


all succeed on untouched size-13 data, that would be the first result I would regard as genuinely important: past computation produced learned structure that both predicts/compresses new computations and can improve what the system chooses to explore.

So my recommendation is: do not do another round of threshold tuning now. Fix provenance, replace the shuffled compression control, define a genuinely unseen size-13 holdout, add frozen predictor evaluation and correct the novelty labels. Then freeze that commit and run the size-11 training → size-13 confirmation experiment.