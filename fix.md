What I verified

Shadow probation is now genuinely separated from the live language. A probation candidate is stored in state.probation, scored against a frozen promoted-language view, and only enters the real library through _promote_candidate(). lookup(), compression, alphabet and G1 now see promoted macros only.

The G1 cache issue is fixed: its signature now uses promoted_names(), and G1 actually generates operational quotation expressions such as U [definition], QH encoded, QT encoded, and QC encoded.

The ablation is also materially better. It computes a common matched candidate count and runs G0, G1(real), G1(random), and G1(shuffled) at exactly that budget; G1(empty) is now only a sanity check. If there are zero promoted macros, matched=0, which is correct—the search ablation is simply not evaluable yet, rather than pretending to run an experiment.

Runtime state is properly ignored now, and the committed tree no longer contains state/.

One small correction to Codex: it isn't literally true that “only promotions change cognitive version.” Successful retirement increments the version too, and rollback changes it. The important improvement is that starting or failing probation does not install a macro or increment the cognitive version.

I can't independently execute the local “95 tests pass” run through the GitHub connector, so I treat that number as Codex's execution result rather than something I separately reproduced.

The two blockers are real

Proposal starvation is definitely a bug. propose() ranks all candidates and takes:

top = ranked[:max_proposals]

before knowing which candidates were already rejected or are already on probation. Only afterward does evolution.py filter those hashes. Thus four permanently rejected high-ranked structures can block candidate #5 forever.

The correct fix is not “increase 4 to 20.” It is:

filter ineligible candidates before ranking/truncation
	​


so max_proposals_per_tick=4 means “score the best four currently eligible hypotheses.”

The context gate is also conceptually wrong. Right now a helpful use records:

pretty_context(behavior.args)

so diversity means (bare), S, K, S K, etc. But those argument tuples are part of our measurement apparatus, not necessarily meaningful independent situations. The probes themselves are explicitly a fixed host bias.

A macro helping four different future G0 programs, all of which happen to compute bare, is real future evidence. Rejecting it merely because all four say (bare) confuses experimental probe context with generalization.

And the predictor bug is real: it constructs

vocab = set(self.global_counts) | {actual_class}

before scoring. On the first-ever observation there is exactly one class in the vocabulary, giving probability 1 and therefore

−log
2
	​

1=0

bits. That is not a valid prequential code.

The README is indeed stale: it still calls the first event MACRO ACCEPTED and describes five equal-budget arms, while the implementation now uses PROBATION_STARTED and four matched arms plus the empty sanity arm.

Scientific plan

I would now make exactly three methodological changes, and deliberately leave the other thresholds alone.

Keep the current shadow score:

g
A
	​

(b)=DL(y
b
	​

∣L
base
	​

)−DL(y
b
	​

∣L
base
	​

+A)

and

G
A
	​

=
b=1
∑
20
	​

g
A
	​

(b)−(BIND_COST+∣A∣).

The current code already implements that cleanly using 20 unique future computed behaviors.

Then use this promotion rule:

G
A
	​

>2∧N
helpful source programs
	​

≥2
	​


rather than:

G
A
	​

>2∧N
argument contexts
	​

≥2.

A “helpful source program” means a distinct hash of behavior.program for which g
A
	​

(b)>0. Multiple S/K probes from the same program therefore count as one source program.

That is a much cleaner criterion:

The abstraction must pay for itself on untouched future data and must help at least two distinct future programs.

Keep helpful_contexts in the diagnostics—we just should not use it as the gate.

I would not change:

W=20,τ=2,MIN_OCCURRENCES=4,

or the historical MDL threshold yet.

Changing everything simultaneously after observing zero promotions would make the next run difficult to interpret.

For the predictor, establish a fixed predeclared coding alphabet before observation. Under the current bounded experiment this can include primitive/stuck/novel/identity, known divergence statuses, and all possible copy_arg_i values under the experiment's fixed limits. Then the first observation pays a real prior cost rather than zero bits.

More important: the current tick-0–1000 run is development data

Because we've already looked at its outcome and are using it to correct the protocol, do not reuse that trajectory as confirmatory evidence.

After the three fixes, freeze the rules in something like:

docs/experiment-v1.md

including exact source SHA, limits, promotion rule, evaluation points and metrics.

Then reset.

I would run the first confirmatory trajectory:

T=0→3238

because tick 3238 completes all SK terms through structural size 11.

Predeclare measurements at:

T∈{500,1000,2000,3238}.

At each freeze, clone the state and evaluate an untouched future G0 block with learning disabled. The main run does not consume that evaluation state.

The three primary scientific questions should be:

H
1
	​

:DL(Y
future
	​

∣L
T
	​

)<DL(Y
future
	​

∣L
controls
	​

)

Does the learned language genuinely describe unseen outcomes better than empty/random/shuffled languages?

H
2
	​

:Efficiency(G1(L
T
	​

))>Efficiency(G0)

Does learned structure actually improve search?

And:

H
3
	​

:CL
predictor
	​

<CL
trivial baselines
	​


Does the predictor encode the stream in fewer prequential bits than global-majority, head-only and arity-only predictors?

Those three correspond nicely to:

abstraction→strategy→prediction
	​


rather than judging the system merely by “number of macros.”

For G1, keep both primary efficiency measures:

candidates
novel nontrivial computations
	​


and

reduction steps
novel nontrivial computations
	​

.

The current ablation already exposes both.

I'd also eventually run many random/shuffled controls—e.g. 20 matched random libraries—not just one random seed. That lets us ask whether the real learned library is exceptional relative to an actual control distribution rather than one lucky/unlucky random draw.

Upgrade plan

I would proceed in this order:

v0.3 — validity patch. Move rejected/busy filtering inside propose() before the top-four cutoff. Replace probation_min_contexts with probation_min_helpful_programs=2; track program hashes while retaining context counts only diagnostically. Give the predictor a fixed predeclared class codebook. Update README terminology. Add regression tests specifically proving rejected top-four candidates cannot starve #5, two probes of one program count as one support source, two different programs in the same (bare) context count as two, and the first predictor observation costs >0 bits.
v0.4 — experiment infrastructure. Persist every probation trial as a structured record: historical gain, base version, 20 future gains, helpful programs, helpful contexts, cost, final score and verdict. Add immutable evaluation commands that fork a checkpoint without modifying it. Record source SHA, limits and protocol version with every result. Add multi-seed random/shuffled ablation controls.
Run Experiment v1 from zero to 3238. No rule changes during the run. Zero promotions is an acceptable result. Ten promotions is acceptable. A negative G1 result is acceptable. We follow the protocol rather than rescuing the hypothesis.
Only if abstraction transfer exists, build the strategy-learning layer. The next meaningful upgrade should not be a bigger handcrafted G1. Let the learner estimate which generic search operations are productive—primitive composition, applying a macro, composing macros, quotation operations, etc.—and allocate future search budget according to learned expected information/discovery per compute. Then compare that learned policy against fixed G0 and fixed G1.
Only after the scientific loop works, scale aggressively. Continue multicore exact-gain scoring and ablations, parallelize control replicates and shadow evaluations, then consider a native Rust/C++ symbolic kernel. GPU remains low priority until we have very large batched symbolic evaluation.

The crucial transition we are trying to demonstrate is not:

more macros over time.

It is:

past experience→useful abstraction→better future prediction/search→less compute needed
	​


The current code is now close enough that the next clean run can actually begin testing the first arrow credibly. I would fix the three blockers, freeze experiment-v1, and then stop modifying the methodology until the size-11 run is finished.