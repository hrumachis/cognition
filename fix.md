What we should do now
1. Stop this trajectory

I would stop extending tick 7090.

Do not delete it. Rename/describe it conceptually as:

experiment-v2-development

because it is already very useful for:

probation analysis;
long-run reuse;
predictor learning curves;
detecting abstraction plateau;
debugging the system.

But it should not be our confirmation dataset.

2. Freeze the current clean implementation

Current main includes the machinery we wanted:

full SHA/config provenance;
dirty-tree detection;
--official;
size-13 holdout;
rejected-matched controls;
frozen predictor evaluation;
snapshot export.

Experiment v2 already specifies the correct procedure.

I would make sure:

git status

is absolutely clean and tag the exact commit used for the run.

Then do not modify learner semantics until the experiment finishes.

3. Start a clean official run

Run:

python main.py --official --reset --ticks 3238

The critical point is:

STOP AT 3238
	​


Do not let ordinary G0 proceed into size 13.

Snapshot:

tick-500
tick-1000
tick-2000
tick-3238

for developmental learning curves.

At tick 3238, make the immutable snapshot first.

Then immediately perform:

python main.py --official --confirm

before executing another ordinary G0 term.

What we should measure at 3238

I would make the size-13 confirmation decisive.

H1 — learned representation

Compare:

DL(Y
13
	​

∣L
real
	​

)

against:

L
empty
	​

,L
random
	​

,L
rejected
	​

.

The current code now has the rejected-matched control, which is particularly useful: it compares promoted structures against historically plausible structures that failed future testing.

That is much stronger than shuffled names.

H2 — search

Run matched candidate counts for:

G0
G1(real)
G1(random)
G1(rejected)

and measure both:

candidate
novel nontrivial
	​


and

reduction step
novel nontrivial
	​

.

If G1 still loses, accept that result.

H3 — prediction

On exactly the same untouched size-13 set:

CL
frozen
	​


is the critical measure.

The current confirmation implementation already supports frozen and prequential predictor scoring.

Frozen asks:

What did the system know before seeing size 13?

That is much cleaner than allowing learning during the test.

I would add two analyses, but not alter the learner

These can be offline diagnostics and therefore don't need to perturb the official algorithm.

First: macro leave-one-out attribution.

For each promoted A
i
	​

, calculate:

Δ
i
	​

=DL(Y
13
	​

∣L∖{A
i
	​

})−DL(Y
13
	​

∣L).

This tells us whether:

A0001 does 95% of everything

or whether several abstractions contribute independently.

That matters enormously for judging cumulative representation.

Second: abstraction contribution to prediction.

Compare the same frozen predictor concept using:

raw SK head/arity

versus

library-compressed head/arity.

Without that control, the excellent 0.878 bits/obs predictor result mostly establishes that head+arity is a useful inductive bias, not that self-constructed abstractions improved prediction.

Then the project branches based on the result
If H1 fails

Do not build strategy learning yet.

Fix abstraction formation/generalization.

The likely research targets would be:

longer or temporally separated probation windows;
semantic rather than predominantly syntactic abstractions;
better proposal ranking;
explicit long-horizon utility;
retirement based on future utility.

A0472 is exactly the failure mode we'd investigate.

If H1 succeeds but H2 fails

This is currently the result I consider most plausible.

Then we have:

useful representation but bad search policy
	​


and the next major project becomes a learned strategy layer.

Do not hand-design G1-v2, G1-v3, G1-v4 forever.

Instead define generic search operators:

use primitive
apply abstraction
compose abstractions
specialize abstraction
quote / inspect
reuse successful transformation

and let the system learn:

P(useful discovery∣state,operator)

or more directly:

U(a)=
E[compute cost∣a]
E[information/discovery gain∣a]
	​

.

Then the logic core decides how to allocate its own search budget.

That would be our first real strategy-learning system.

If H1 and H3 succeed and H2 eventually succeeds

Then we have the beginning of:

experience→representation→prediction→strategy→better experience.

At that point I would start extracting Cognition from “SK experiment” into the more general adaptive logic core architecture we discussed.

My current assessment

Right now I would score the project conceptually like this:

Memory/experience: working well.

Negative selection/probation: working and scientifically useful.

Prediction learning: strongest success so far.

Reusable abstraction: partial success; one macro is genuinely very reusable.

Multiple independent abstractions: weak.

Hierarchical/cumulative abstraction: not demonstrated.

Learned search strategy: not implemented.

Current handcrafted G1: development evidence says weak.

Recursive self-improvement: not demonstrated.

That is not a disappointing result. It tells us exactly where the architecture currently stops.

The next step is therefore not more runtime on tick 7090 and not more performance optimization. The next step is a clean 0→3238 official run, immediate untouched size-13 confirmation, then decide whether the bottleneck is abstraction or strategy.