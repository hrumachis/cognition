What I would build next

The central change should be architectural:

probation must become a shadow experiment
	​


not a library state.

The real cognitive library should contain promoted macros only.

Conceptually:

Promoted library L_t
        |
        +---- normal cognition
        |     prediction
        |     compression
        |     proposals
        |     transfer
        |     G1
        |
        +---- probation candidate A
              |
              +-- shadow library L_t + A
              |
              +-- observe next 20 future behaviors
              |
              +-- compare:
                    DL(Y | L_t)
                         vs
                    DL(Y | L_t + A)

A candidate should not enter the real library until it wins this test.

For each future behavior b, calculate:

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

+A).

Only if

g
A
	​

(b)>0

should that behavior count as an actual use of A, and only then should its context count toward A's context diversity.

After exactly W=20 eligible future computed behaviors:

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

(b)−DL(A).

Promote if, for example,

G
A
	​

>τ

and the candidate helped in at least two distinct contexts.

This gives the probation test a very clean interpretation.

I would also change the terminology/state model

Don't put probation candidates into Library.items at all.

Use something conceptually like:

state.library        # promoted cognition only
state.probation      # experimental candidates

A ProbationCandidate should contain roughly:

id
definition
proposal_tick
historical_dl_gain


base_library_snapshot/version


behaviors_seen
future_dl_saving
helpful_contexts
helpful_uses

Then:

proposal found
    ↓
PROBATION_STARTED
    ↓
shadow future evaluation
    ├── PROMOTE → add to real library
    └── REJECT  → discard

Importantly, starting probation should not increment the cognitive version. Nothing in cognition has changed yet.

Only promotion should cause:

C
t
	​

→C
t+1
	​

.

That makes the version number meaningful again.

Fix G1 at the same time

Add:

Library.promoted_names()

and make G1 use that as its cache signature.

Something like:

sig = library.promoted_names()

instead of active_names().

Also don't mutate:

item.status = STATUS_ACTIVE

directly.

Give the library a proper:

promote(name)

operation so cache generation/invalidation happens in one place.

Fix the statistics

I would stop overloading these counters.

Use:

proposals_evaluated
probations_started
probations_failed
macros_promoted
macros_retired
rollbacks

Then:

promotions

means exactly one thing.

Also abstractions_accepted currently really means something closer to “passed historical MDL and entered probation.” That should be renamed.

Fix the ablation before interpreting G1 further

Define budget as candidate count, not loop iterations.

For the main comparison:

G0
G1(real)
G1(random)
G1(shuffled)

find

m=min(B,N
available real
	​

,N
available random
	​

,N
available shuffled
	​

).

Then run/score exactly the first m candidates from every arm.

If G1 can only produce 33:

m=33
	​


and compare:

G0          33
G1 real     33
G1 random   33
G1 shuffled 33

G1(empty) has zero candidates by definition, so I would remove it from the equal-budget performance table and retain it only as a sanity check.

Report both:

candidate
novel nontrivial
	​


and

reduction step
novel nontrivial
	​

.
Upgrade predictor evaluation

Keep the current structural predictor—it is a reasonable primitive model—but report more than accuracy.

At minimum:

coverage=
all prediction opportunities
predictions made
	​

.

Then add simple baselines:

global majority class
arity-only predictor
head-only predictor
current head+arity predictor

Most importantly, turn the counts into smoothed probabilities:

P(c∣head,arity)

and accumulate prequential predictive codelength:

−
t
∑
	​

log
2
	​

P(y
t
	​

∣x
t
	​

,D
<t
	​

).

Then you can ask a much stronger question:

Does the learned model describe future outcomes in fewer bits than a trivial baseline?

That is much more informative than “77.5% class accuracy.”

State/Git hygiene

I would archive the current state, then remove runtime state from normal Git tracking.

The current manifest says tick 1621 and source commit e5eaaaa.

Interestingly, the committed event log continues beyond tick 1621, which reinforces that runtime files should not be treated as one clean experiment snapshot.

Also, persist_step() updates SQLite every tick but only save() writes the manifest sidecar. So manifest.tick should not automatically be interpreted as “the newest SQLite transaction.”

I would tag/archive this state as something like:

legacy-v02-probation-contaminated

Then add:

state/

back to .gitignore.

Because the current state already exists in Git history, you don't need another duplicate copy in the repo. Keep deliberate experiment snapshots separately/tagged.