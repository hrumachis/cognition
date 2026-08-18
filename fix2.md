I checked the latest code at b9e7ed3e... and the v4 summaries currently in the repo. The project has moved forward substantially. My verdict is:

ready for a clean 1000-tick P-vs-E pilot
	​


but I would not start the full 20,134-term official v4 yet.

The important fixes are now in place

The schema execution bug is fixed: schema references remain opaque when underapplied or used as arguments, while a fully applied schema instantiates normally. You also added equivalence tests showing a compressed schema instance reduces to the same result as the original term, plus indexed schema-support versus brute-force support.

The proposal learner is now actually being used correctly. The pipeline is roughly:

eligible candidates→top-32 MDL shortlist→semantic classification→learned ranking→3 model picks+1 exploration pick→exact DL scoring.

It records historical rank, model rank, predicted utility and whether the candidate came from model or exploration.

Most importantly, a trial is now learned as useful when:

G
A
	​

=future saving−definition cost>0

rather than simply having one helpful occurrence.

And you implemented the cumulative-learning idea: the committed v3 prior contains 1,656 previous probation experiments, and v4 can replay those into its proposal model rather than relearning everything from zero. Official runs seed this automatically; development runs can use --v3-prior.

That is significant. Cognition is now starting with:

M
0
	​

=learn(previous learning experiments)

which is the first real piece of cumulative meta-learning in the project.

The existing tick-450 pilot is encouraging

But remember: this particular pilot had dirty_at_start=true and use_v3_prior=false, so it does not test the final b9 implementation or the v3 prior. Treat it only as development evidence.

Even so, the behavior changed dramatically from v3.

At tick 450 there are five promoted abstractions: three schemas and two exact abstractions. The schema abstractions have 64, 61 and 3 natural reuses, versus 19 and 15 for the two exact chunks.

So:

schema natural reuse=128

versus:

exact natural reuse=34.

About 79% of observed reuse is coming from schemas.

That's a strong early indication that parameterization is solving something the exact dictionary could not.

The selection statistics are also interesting. There were 32 schema probations and 13 exact probations; five of each achieved positive net future utility, while three schemas and two exact abstractions were promoted.

Even more interesting, the learned model is already making useful reorderings. A0012 was only historical rank 14, but model rank 2, and it was later promoted with G=9. A0023, a schema, moved from historical rank 8 to model rank 2 and was promoted with G=23.

That is exactly the behavior we wanted:

past learning results→different future hypothesis allocation
	​


rather than merely reproducing the MDL ranking.

There is also already a hierarchical candidate such as X0 (A0006 K), so the new representation can propose structures containing previous learned concepts. It failed probation, but hierarchy is now entering the hypothesis space much earlier.

Prediction is giving us a different answer

At tick 450:

CL
raw
	​

=1363.42
CL
mix
	​

=1365.00
CL
schema
	​

=1486.23
CL
compressed
	​

=1547.89.

And the mixture weight has gone almost completely to raw SK:

w
raw
	​

≈1.

That means schemas are currently very useful for compression/reuse but not useful for prediction.

That's not a problem we should hide. It is exactly the distinction the architecture is supposed to discover.

I would not change the mixture update yet. On the new clean pilot, compare the incremental expert codelength from tick 500→1000. If the schema/full expert becomes better during that later interval but its weight cannot recover from near zero, then we have evidence the mixture needs forgetting/fixed-share adaptation. Until then, raw winning is simply a valid result.

Three small things before the full official experiment
Fix the predictor terminology. In the current code the abs expert uses library.compress(applied), meaning the full library, including both exact abstractions and schemas. Yet "exact" is currently treated as an alias for that expert. Call it full-compressed, not exact/compressed. The exact-only Arm E is your real exact baseline. If desired later, add a fourth exact-only predictor expert.

Do not treat current random/rejected controls as the primary v4 comparison. They were designed for ground macros. A v4 schema should ideally be matched against a rejected/random schema with the same variable count and approximately the same size/support. The clean primary test is already better:

DL(Y
15
	​

∣L
P
	​

)vsDL(Y
15
	​

∣L
E
	​

).

Either schema-match the old controls before official confirmation or label them secondary diagnostics.

Instrument proposal compute before making “compute efficiency” claims. Semantic classification of up to 32 candidates now executes reductions, but those reduction steps aren't included in the normal program-execution counter. The v4 protocol says to report compute per useful abstraction, so eventually count at least semantic-classification reduction steps and candidate exact-score work. This does not block the pilot.
What I would run now

Commit those small reporting/instrumentation fixes first. Then freeze the code and run two fresh 1000-tick development pilots from zero, using the same v3 prior:

python main.py --reset --ticks 1000 --v3-prior ^
  --state-dir state-v4-pilot-P ^
  --snapshot-root C:\cognition-results\v4-pilot\P

Then:

python main.py --reset --ticks 1000 --v3-prior --exact-only ^
  --state-dir state-v4-pilot-E ^
  --snapshot-root C:\cognition-results\v4-pilot\E

Do not run --confirm. Do not touch the size-15 holdout. And don't change code between P and E.

The G0 stream should be identical in both arms because G0 enumerates only S/K and does not depend on the learned library.

When those finish, send me from each tick-1000 snapshot:

manifest.json
summary/abstractions.csv
summary/probation_trials.csv
summary/proposal_model.csv
summary/predictor.csv
summary/stats.csv
summary/search.csv

Then we make the decision.

What I want to see is whether P versus E shows:

model trials
net-positive trials
model
	​

	​

>
explore trials
net-positive trials
explore
	​

	​

,

whether schemas continue producing substantially more natural reuse, whether useful depth >1 appears, whether P gets better training compression than E on identical experience, and whether the later predictor interval starts showing any benefit from full/schema representations.

If those signals remain positive at 1000 ticks, then I would freeze v4 and run the two full size≤13 training arms with --train-only, followed by one untouched size-15 confirmation on both.

We're very close to that point now. The biggest change is conceptual: v3 demonstrated that Cognition could learn reusable objects; this code is beginning to test whether it can learn generalized objects and use previous learning experiments to decide what ideas deserve computation next.