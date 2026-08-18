I checked the pushed code, the tick-2874 snapshot, and your terminal log. The result is more encouraging than the terminal’s training=incomplete label suggests, but I found several protocol/tooling issues that should be fixed before the next claim-making run.

What the run actually completed

The run did finish the entire size≤11 G0 enumeration.

The protocol currently assumes SIZE11_TICK = 3238, because there are 3,238 raw SK terms through size 11. But a cognitive tick is not the same thing as an enumerator slot. Archive.seen_keys() includes not only previously generated candidates but also programs encountered as behavioral probes. When G0 reaches one of those later, it skips it rather than emitting another tick.

Your final state has G0 at size=12,index=0, with the official maximum set to 11, so it has walked through the entire size-11 bucket. The run emitted 2,873 programs. Therefore:

3238−2873=365

raw G0 terms had already been encountered through probes and were skipped.

So 2874 is effectively the completion point of this run: 2,873 emitted candidate ticks plus the final exhausted tick.

The code currently has an inconsistency here. Generator exhaustion sets reached_horizon=True and triggers automatic confirmation, while evaluate_holdout() and manual --official --confirm still call training incomplete until tick >= 3238. That's why your program both said “horizon reached” and then printed “training=incomplete.”

That should be fixed.

Scientific result #1: abstraction transfer looks positive

On the size-13 confirmation set:

DL(Y)=4056
DL(Y∣L
real
	​

)=3808.

That's a reduction of:

4056
4056−3808
	​

=6.11%.

Random and empty libraries get no compression:

4056.

More interestingly, the matched rejected library gets:

3872.

So historically plausible but rejected abstractions already capture about 4.54% compression, while the promoted library gets 6.11%.

The promoted library therefore improves over the rejected control by another:

3872−3808=64

symbols.

That's the comparison I care about much more than real versus empty.

So the current developmental evidence says:

future selection appears to add value beyond historical MDL alone
	​


but not by a huge margin yet.

Almost all of that gain comes from A0001

Leave-one-out gives:

A0001:Δ=216
A0008:Δ=32.

Those exactly sum to the 248-symbol advantage over empty.

Thus A0001 accounts for:

216/248≈87.1%

of the learned library's holdout compression.

A0001 also accumulated 148 natural future reuses during training, while A0008 accumulated only 3.

So we have strong evidence for:

one highly reusable learned pattern

and weaker evidence for:

a growing general abstraction system.

The run started 287 probations, failed 283, promoted only 2, and left 2 unfinished.

That's about a 0.7% promotion rate.

I would not loosen that threshold. The rejection system is doing its job.

But there is still no hierarchical abstraction:

max depth=1.

So we have not yet demonstrated:

A
1
	​

→A
2
	​

(A
1
	​

)→A
3
	​

(A
2
	​

,…).

That remains a major target.

Scientific result #2: prediction learning is strong

Training ended at:

1.274 bits/observation

versus majority:

1.933.

That's a roughly 34% reduction in predictive codelength. Coverage is 99.6%.

On the size-13 holdout:

CL
frozen,compressed
	​

=813.58

versus majority:

1234.84.

That's strong predictive transfer.

But there is a very important result hiding immediately below it:

CL
frozen,rawSK
	​

=806.33.

The raw SK predictor actually beats the abstraction-compressed predictor by 7.25 bits.

So:

the predictor learned strongly
	​


but:

the learned macros did not improve prediction
	​


on this holdout.

That's an important distinction for the future logic-core architecture.

The predictor's success currently comes mainly from its structural inductive bias—head/arity regularity—not from the learned abstraction library.

I would split the future hypothesis into:

H
3a
	​

:learned predictor beats trivial predictor

and

H
3b
	​

:learned abstractions improve the predictor.

Current developmental evidence says:

H
3a
	​

:yes
H
3b
	​

:no / slightly negative.

That is highly useful information.

One thing we must check before trusting the size-13 confirmation

Even though G0 itself stopped at size 11, the training probes apply arguments S and K at arities 1–3.

A size-11 candidate probed as:

PS

is itself a size-13 program.

Therefore some of the 512 supposedly unseen size-13 holdout programs could conceivably have appeared during training as behavior.applied, even though they were never generated directly by G0.

We need one explicit diagnostic:

N
overlap
	​

=∣H
13
	​

∩{training behavior.applied}∣.

The archive already stores hashes of applied behaviors, so this is easy.

If:

N
overlap
	​

=0,

great—the confirmation is genuinely clean in that respect.

If:

N
overlap
	​

>0,

the current holdout has leakage and this result becomes developmental evidence only.

I would make official confirmation refuse to run if overlap > 0.

Provenance also needs one cleanup

dirty=true at the end does not necessarily mean the source code was dirty when the official run began. --official checks the tree before running and refuses a dirty tree. During the run, snapshot files themselves are created under the repository, so they subsequently make Git dirty. The history even shows tick 500 originally recorded dirty=false, while later snapshots recorded dirty=true.

So this is primarily a provenance-design problem.

More importantly, commit e9ee554 rewrote historical snapshot source_commit fields from 149ff15... to later 0b2c281.... Don't rewrite experiment provenance after the fact. A snapshot should record what produced it permanently.

Also, the terminal's config hash differs from the snapshot because print_status() uses ordinary/default limits even during an official run, while the actual snapshot correctly records max_generated_size=11.

The snapshot manifest is the more authoritative one.

What I would do next
Freeze this result as developmental v2 evidence. Don't extend this state and don't rerun the same size-13 holdout repeatedly. The key findings are already valuable: ~6.1% holdout compression, strong prediction, no hierarchical abstraction, and abstractions do not improve prediction features yet.
Fix training completion semantics without touching learner thresholds. Replace tick >= 3238 with one canonical predicate such as “official G0 max size is 11 and the G0 enumerator is exhausted.” Rename SIZE11_TICK to something like SIZE11_RAW_TERM_COUNT=3238. Track g0_scanned, g0_emitted, and g0_skipped_seen separately. For this run those would conceptually be 3238 / 2873 / 365. Automatic confirmation and manual --confirm must use exactly the same predicate.
Add holdout-leakage auditing. Before confirmation, calculate direct candidate overlap and behavioral-applied overlap with all 512 holdout programs. Refuse official confirmation if either is nonzero. Since this v2 holdout has now been inspected, the next official run should use a new preregistered salt—preferably select size-13 terms from the subset that cannot be generated by the fixed size≤11 probe grammar.
Fix provenance. Capture immutable run_commit, run_config_hash, and dirty_at_start once when the official run starts and persist them. Keep separate dirty_now/snapshot metadata if desired. Never mutate old source_commit values. Also make status printing use the actual run limits instead of default limits.
Strengthen the controls and statistics. library_rejected_matched() currently copies rejected definitions directly; if a rejected candidate contains references to promoted macros, those references can become dangling or accidentally point to unrelated control names. Primitive-expand rejected definitions before constructing the control. Then evaluate many random/rejected matched control libraries, not one. Export a confirm_detail.csv with per-holdout-program DL differences so we can calculate paired uncertainty intervals instead of relying only on aggregate 4056/3808 totals.
Run H2 from the exact frozen snapshot. The current CLI --ablate reconstructs a warmup rather than loading the exact official checkpoint. Add an exact-state ablation mode and compare G0, G1(real), G1(random), and G1(rejected) from this frozen library. After that, the decision becomes clear: if H1 stays positive but H2 fails, stop hand-designing more G1 schedules and build the first learned strategy selector. If H1 weakens against better controls, improve the abstraction representation first.
Architecture implication

The most interesting conclusion from this run is:

Prediction works+one abstraction transfers strongly−hierarchical abstraction−abstraction-enhanced prediction
	​


So I would not spend the next iteration adjusting probation thresholds.

The next abstraction upgrade should eventually move beyond exact repeated subtrees toward things like parameterized patterns, semantic equivalence/rewrite rules, or anti-unification. Exact chunk naming seems to have found A0001 quickly and then largely saturated.

And for prediction, rather than forcing compressed features, build a small mixture of experts:

P(y)=w
raw
	​

P
rawSK
	​

(y)+w
abstract
	​

P
macro
	​

(y),

with weights learned prequentially. Then abstractions influence prediction only when they actually reduce codelength.

That is much closer to how I would want the eventual logic core to operate: new representations compete with existing representations and earn influence through measurable predictive utility, rather than automatically replacing the old representation.

So the immediate priority is: fix the completion/holdout/provenance/evaluation tooling, create experiment-v3, then run one clean size≤11→unseen-size13 test. After that result, we'll know whether the next big engineering step should be richer abstraction or learned strategy.