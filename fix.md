I checked the current v4 code at 07f3d237.... The direction is right, and the early pilot is genuinely encouraging: by tick 450 it had promoted three parameterized schemas—S K X0, S (S X0), and X0 (S S)—with 62, 25, and 41 natural reuses respectively. That is qualitatively different from v3, where exact chunks mostly saturated.

But I would not launch the full official v4 yet. There are a few things worth fixing first so we don't spend another five hours producing ambiguous evidence.

1. Fix schema execution semantics

There is a real reducer bug.

A schema reference used as the argument of another term is currently expanded unconditionally:

if isinstance(term.arg, Reference):
    defn = lookup(term.arg.name)
    if defn is not None:
        return Apply(term.func, defn)

For an exact macro that's fine. For a schema such as:

A(X)=S(KX)

it can expose the body containing free X0 instead of keeping A as an underapplied first-class operator.

Change that branch to avoid expanding schema definitions just as you already do in the function/head case.

Then add tests for:

schema as argument stays opaque
partial schema application stays valid
fully applied schema instantiates
reduce(original) == reduce(compressed, library)

That is P0.

2. Fix the predictor evaluation before trusting H3

The new mixture predictor is a good design:

P=w
r
	​

P
raw
	​

+w
a
	​

P
exact+schema
	​

+w
s
	​

P
schema
	​

.

The weights update prequentially, which is exactly the principle we wanted: representations earn influence.

But your current CL frozen raw evaluation is no longer actually pure raw.

evaluate_holdout() clones the whole predictor and calls it with library=None, but that cloned predictor still has three tables and mixture weights. Its log-loss remains a mixture.

So explicitly report four frozen quantities:

CL_mix
CL_raw
CL_exact/compressed
CL_schema
CL_majority

and:

w_raw
w_abs
w_schema

For a frozen expert comparison, score the probability from that expert's table directly.

Otherwise v4 Question 2—

CL(Y
15
	​

∣L
P
	​

)<CL(Y
15
	​

∣raw)

—cannot be answered correctly.

3. The proposal model isn't yet using one of its strongest features

This one is subtle.

When probation finishes, the model learns using the actual candidate behavior class:

stuck
identity
novel
...

But while ranking new proposals you call:

behavior_class="unknown"

for every candidate.

So although ProposalModel contains a class feature, the ranking system cannot use it. This matters because v3 told us that behavior class was extremely informative.

The unit test that says “novel gets downranked after failures” only tests the model directly—it does not test the actual propose() path.

I would make proposal selection two-stage:

all eligible candidates
        ↓
cheap structural shortlist (~32)
        ↓
fixed semantic classify_definition()
        ↓
proposal model ranking
        ↓
exactly score top 4

Then the learner really can discover:

“Candidates of this semantic type historically don't transfer.”

That is actual learned hypothesis selection rather than a model feature that exists only on paper.

Also change what “useful” means

Currently:

useful = cand.helpful_uses > 0

That means one tiny positive occurrence labels a candidate useful even if the definition costs far more than it ever saves.

A1191 taught us precisely why that's dangerous.

I'd train the proposal model toward net utility instead:

G
A
	​

=future saving−definition cost.

For example:

useful = cand.score > 0

while still storing the actual continuous cand.score.

Do not use “was promoted” as the only positive label—it is too sparse.

4. Give the proposal learner some exploration

Right now learned expected value greedily controls the shortlist.

That creates a self-confirming loop:

model thinks type X is bad
→ never tests X
→ gets no new evidence about X
→ continues thinking X is bad

That's not the meta-learning we want.

With four proposal tests available, I'd reserve:

3 = best according to learned model
1 = deterministic exploration

The exploration candidate can come from the legacy MDL ranking or a seeded choice among reasonable eligible candidates.

Then:

experience→policy belief→exploration→corrected policy belief.

That's an important step toward genuine self-tuning.

5. Use the v3 history—or explicitly decide not to

At the moment ProposalModel() starts empty.

So Cognition is not actually remembering the 1,656 abstraction experiments from v3. It will relearn candidate utility from scratch in v4.

If our goal is cumulative meta-learning, I would change that.

Don't hard-code conclusions like:

novel = bad
small = good

Instead, replay the historical v3 ProbationTrials through the same proposal model before v4 starts.

That gives:

M
0
	​

=learn(D
v3
	​

).

Then both v4 Arm E and Arm P start from the same frozen learned prior.

This is a much stronger demonstration:

past learning experiments improve future learning decisions
	​


If you don't want that in v4, that's also defensible—but explicitly call v4 within-run proposal learning, not cumulative meta-learning.

I favor importing the v3 history.

6. Optimize schema proposal support before the long run

Current propose_schemas() can generate roughly (
2
48
	​

) candidate anti-unifications and, for every pattern, scan essentially the entire compressed corpus again to count matches.

That will become expensive around 20k training programs.

You already receive:

subterm_counts
subterm_terms

which are an index over the same compressed corpus.

Instead of rescanning every term, calculate schema support approximately/equivalently as:

matches = sum(
    count
    for h, count in subterm_counts.items()
    if match_schema(pattern, subterm_terms[h]) is not None
)

One schema match per unique subterm, multiplied by its count.

Add a test:

support
indexed
	​

=support
brute
	​


on small deterministic corpora.

That should make v4 considerably cheaper without changing cognition.

7. Improve the experiment exports

Right now the snapshot CSV doesn't record some of the main v4 variables.

For example, probation_trials.csv doesn't say whether a candidate was exact or schema, despite the underlying ProbationTrial already storing kind.

Before the run export:

abstractions.csv
    kind
    n_schema_vars
    depth


probation_trials.csv
    kind
    n_schema_vars
    model_p_useful_at_proposal
    model_expected_value
    historical_rank
    model_rank


predictor.csv
    mix_bits
    raw_bits
    exact/abs_bits
    schema_bits
    mix_raw
    mix_abs
    mix_schema


proposal_model.csv
    n_trials
    n_useful
    learned feature probabilities

Also track counts like:

schema candidates considered
schema candidates exactly tested
schema probations
schema positive
schema promoted


same fields for exact

Otherwise v4 may succeed and we'll still have to reverse-engineer why.

One provenance issue to fix

Your tick-450 pilot manifest says it started clean from commit 711f53b....

But the schema/proposal-model implementation is introduced in the following 07f3d... change set. That suggests the pilot state was probably resumed across a source change while retaining its original run_commit.

Developmentally that's fine. Scientifically it means tick 450 is a pilot only.

Add a resume guard:

stored run_commit != current commit
or
stored run_config_hash != current config
        ↓
official resume refused
development resume warns loudly

That removes this ambiguity permanently.

Then run a short v4 pilot — not full v4

After those fixes:

pytest -q

Then use two separate states:

python main.py --reset --ticks 1000 ^
  --state-dir state-v4-pilot-P ^
  --snapshot-root C:\cognition-results\v4-pilot\P

and:

python main.py --reset --ticks 1000 --exact-only ^
  --state-dir state-v4-pilot-E ^
  --snapshot-root C:\cognition-results\v4-pilot\E

No official flag and do not touch the size-15 holdout.

At tick 1000 I want to compare exactly these things:

useful trials/tested trials

for model-ranked versus historical-ranked candidates,

schema promotions vs exact promotions,
natural reuse per promoted abstraction,
max(depth),
CL
raw
	​

,CL
schema
	​

,CL
mix
	​

,

and mixture weights.

Most importantly:

does anything useful reach depth>1?
	​


The current tick-450 pilot is already promising because schemas are surviving probation and being naturally reused.

Only after that freeze the official protocol

For the eventual official v4, I would add one operational feature first:

--train-only

Then do:

train Arm P through size13
train Arm E through size13

without revealing the size15 holdout.

Only after both are frozen do we evaluate the same 512 size15 programs.

Conceptually:

D
≤13
	​

→{
L
P
	​

L
E
	​

	​

→D
15
unseen
	​

.

That's a much cleaner test than confirming P, seeing the result, and only then running E.

Also keep the states/results separated so one --reset cannot overwrite the other.

Overall assessment

The new architecture is heading in the right direction.

v3 learned essentially words.

v4 is beginning to learn schemas.

And the proposal model is the first mechanism that could let it learn:

“Which kinds of ideas should I spend computation testing?”

That's exactly where Cognition starts moving from learning knowledge toward learning how to learn.

So my next move would be very focused:

fix semantic/evaluation bugs→instrument meta-learning→1000-tick P/E pilot
	​


—not another full overnight run yet.