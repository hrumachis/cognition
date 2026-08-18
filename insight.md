I went through the full overnight snapshot, including the 1,656 completed probation trials and the SQL dump. The overnight state is internally consistent: 18,761 archived programs, 25,190 behaviors, 3 promoted abstractions, and the same run/config provenance you reported.

The data are strong enough now to make a real architectural decision.

The main conclusion

The current system has not run out of computation.

It has run into the limits of its current abstraction hypothesis class.

You scanned all:

20,134

raw SK programs through size 13.

During the whole trajectory:

1656 completed probation trials

produced only:

19 candidates with any positive future saving

and only:

3 promotions.

That alone is selective, but the temporal pattern is even more revealing.

During size≤11:

12/287=4.18%

of completed probation candidates helped at least once in the future.

During the size-13 continuation:

7/1369=0.51%.

So the rate of candidates showing any future utility fell by about:

8.2×
	​


as the search space became richer.

That difference is far too large to dismiss as ordinary sampling fluctuation; descriptively, the exact-chunk proposal mechanism is clearly becoming less productive.

And the hierarchy really did fail

This is important.

It would be easy to say:

“Maybe depth never exceeded 1 because the system simply never proposed combinations of its learned abstractions.”

That is not what happened.

I found:

117
	​


probation candidates whose definitions explicitly contained previously learned macros.

For example, structures using A0001.

Among those 117:

3 had any positive future saving;
0 achieved a positive final score;
0 were promoted.

So:

hierarchy was attempted, but it didn’t survive
	​


This is one of the most important results from the overnight run.

The current machinery can construct things using previous abstractions, but exact subtree naming doesn't turn those compositions into general higher-level concepts.

A0001 is unquestionably real

There is also good news.

A0001 isn't a transient artifact.

At the end of size≤11 it had:

148

natural reuses.

After the size-13 continuation:

1130.

So it gained another:

982

natural reuses on harder programs.

Normalized approximately by emitted programs:

size≤11:5.15%
size13 phase:6.18%.

Its reuse rate actually remained at least as strong when moving to larger programs.

That's exactly what a transferable abstraction should do.

A0008 is much weaker, but it similarly went:

3→23.

So the experiment has established something valuable:

self-discovered reusable structure is possible
	​


The failure isn't “abstraction cannot work.”

It's that the current kind of abstraction doesn't scale into a hierarchy.

A1191 looks like a short-range false positive

A1191 is especially informative.

It was promoted at approximately tick 12620:

S(S(SSS))(S(S(SSS)))

with:

G=15

from 36 symbols of future saving across two helpful source programs.

Yet by tick 18763:

natural reuse=0.

I traced its exact subtree through the term DAG in state.sql.

After actual promotion, it appeared in only two later behaviors, at roughly ticks 12643 and 12647, and then disappeared completely for the remaining ~6,100 ticks.

So its pattern is:

local recurrence→passes W20→never useful again.

That's strong developmental evidence that the fixed 20-observation probation window can occasionally mistake a local structural cluster for persistent generalization.

I would not merely increase W, though.

That treats the symptom rather than the architecture.

Historical DL gain is basically not predicting transfer

This was the biggest statistical surprise in the data.

For all 1,656 candidates I compared:

historical DL gain

against whether the candidate ever subsequently produced positive future saving.

The ROC AUC is:

0.513
	​

.

Random guessing is:

0.5.

The Spearman correlation between historical gain and future saving is essentially zero:

ρ≈0.005.

In other words:

the quantity currently used to identify apparently attractive chunks contains almost no information about future usefulness
	​


once a candidate gets into this proposal population.

That is a major architectural clue.

Historical recurrence is somewhat more informative:

AUC≈0.71.

Definition size also matters strongly: smaller structures are substantially more likely to transfer.

So there are learnable signals—the system just isn't currently learning how to use them.

Another striking result: “novel” candidates are useless here

There were:

556

probation candidates whose behavior class was novel.

Number with positive future saving:

0
	​

.

Compare that with:

stuck: 16 positive out of 791;
identity: 3 positive out of 139.

All 19 candidates that ever helped belonged to those latter categories.

This doesn't mean we should permanently hard-code:

reject novel

That would be exactly the sort of host-designed strategy we're eventually trying to escape.

Instead, this is evidence that the system could learn a proposal-utility model from its own experience.

The predictor is still improving

The move to size 13 made exact prediction harder:

36.7%→23.8%

exact accuracy.

That's expected because the programs got harder.

Yet predictive codelength improved:

1.274→1.153

bits/observation.

The majority baseline moved from about:

1.933→1.810.

And the advantage ratio increased:

1.52×→1.57×.

So the predictor continues extracting systematic regularity despite the harder distribution.

This remains the strongest component of Cognition.

And the behavioral distribution really did change: novel behavior rose from about 50% during size≤11 to about 61% during size13, while stuck fell substantially. So this was not simply five more hours of the identical data distribution.

There is an unmistakable plateau

After A1191's proposal at tick 12610, there were another:

465
	​


completed probation trials.

Number with any positive future saving:

0
	​

.

Not zero promotions.

Zero positive future utility at all.

That is enough for me.

I would stop extending this exact SK learner.

Running size 15 with the same abstraction language would mostly be asking the same mechanism to fail on a much larger corpus.

What I think v4 should be

The next target should be:

parameterized abstractions
	​


rather than exact ground subtrees.

Today Cognition can discover:

S(KS).

What it cannot discover is the underlying schema:

S(KX)
	​

.

Those are profoundly different objects.

The first says:

This exact syntax happens repeatedly.

The second says:

There is a systematic structural relationship here.

That moves us from dictionary learning toward rule learning.

Example

Suppose experience contains:

S(KS)
S(KK)
S(K(SK))
S(K(SS)).

Current abstraction induction sees four concrete trees.

Anti-unification could infer:

S(KX)

where X is a variable.

Then it can ask whether this schema:

occurs across different programs;
predicts similar behavior;
compresses future experience;
composes with other schemas;
supports useful transformations.

Now hierarchy becomes natural:

A(X)=S(KX)

then perhaps:

B(X,Y)=A(X)A(Y),

etc.

That gives you actual abstraction depth.

But I would add one other mechanism at the same time

The probation history has generated a fantastic new dataset:

(candidate features)→(future utility).

So Cognition should start learning:

P(future useful∣candidate).

Features could initially include:

	​

definition size
historical occurrences
historical DL gain
behavior class
contains learned abstractions
abstraction depth
normal-form properties
structural pattern features.
	​


Then proposals would no longer be ranked primarily by historical compression.

They would be ranked by learned expected future value:

E[G
A
	​

∣candidate history]
	​


or perhaps:

cost of testing
P(G
A
	​

>0)⋅E[G
A
	​

∣G
A
	​

>0]
	​

.

This is actually a significant conceptual step.

Today:

host says historical DL is promising
→ test candidate

v4 could become:

system remembers 1,656 previous abstraction experiments
        ↓
learns which kinds of abstractions transferred
        ↓
predicts which new hypotheses deserve testing
        ↓
tests them
        ↓
prediction improves

That is already a primitive form of:

learning how to learn
	​


which is much closer to the ultimate Cognition objective.

I would not make this predictor authoritative

Keep probation.

The learned candidate model says:

“This hypothesis looks promising.”

Probation still asks:

“Did it actually help on future evidence?”

So:

proposal model→probation→ground truth→proposal-model update.

That prevents the meta-model from talking itself into accepting its own predictions.

v4 experimental design

I would make v4 explicitly test representation quality.

Train on:

all size≤13

and confirm on a new untouched sample of:

size=15.

There are vastly more size-15 SK terms, so we can again select a deterministic 512- or 1024-term holdout without enumerating all of them during confirmation.

Have two learner arms operating over the same training experience:

Arm E — Exact

Current abstraction mechanism.

Arm P — Parameterized

Exact abstractions + anti-unified schemas.

Keep the future-validation machinery conceptually identical.

Then ask:

DL(Y
15
	​

∣L
P
	​

)<DL(Y
15
	​

∣L
E
	​

)?

and separately:

CL(Y
15
	​

∣L
P
	​

)<CL(Y
15
	​

∣raw)?

Most importantly:

Does parameterized learning produce depth>1?
	​


We should measure:

number of promoted schemas,
natural future reuse,
unseen holdout gain,
maximum useful abstraction depth,

and

compute
useful abstractions
	​

.
I would change the predictor architecture too—but modestly

v3 showed:

CL
rawSK
	​

<CL
compressed
	​

.

So don't replace raw structure with abstraction features.

Make them compete.

Conceptually:

P(y∣x)=w
r
	​

P
r
	​

(y∣x
raw
	​

)+w
a
	​

P
a
	​

(y∣x
abstraction
	​

)+w
s
	​

P
s
	​

(y∣x
schema
	​

).

Learn the weights prequentially.

If schemas are garbage:

w
s
	​

→0.

If they genuinely predict:

w
s
	​

↑.

That establishes a very general principle for the future logic core:

A representation earns cognitive influence by improving predictions.

I like that much more than simply installing every promoted abstraction into every subsystem.

What I would not do next

I would not:

increase size to 15 with the unchanged learner;
loosen tau;
reduce minimum occurrences to manufacture more abstractions;
increase the probation window until A1191 would have failed;
hand-filter novel candidates;
design G1-v4 manually;
add an LLM yet.

Those would obscure the scientific result we just obtained.

The result is telling us where the bottleneck is.

The trajectory now looks like this
experience acquisition✓
future validation✓
transferable primitive abstraction✓
predictive learning✓✓
hierarchical abstraction×
abstraction improves prediction×
handcrafted abstraction-based search×
learned strategynot yet

So yes: now we decide.

My recommendation is to end experiment-v3 here and make v4 the transition from exact chunk discovery to learned parameterized rule/schema discovery, while beginning to use the accumulated probation history to learn which hypotheses are worth testing.

That is the first next step I see that materially moves Cognition from a compressor toward the adaptive logic core you originally described.