c:\Projects\cognition (main -> origin)
λ python main.py --official --ablate --budget 80 --controls 20
ablation protocol=experiment-v3 commit=96c3e79799f8261616469e8a795ba3cbb0c0df09 freeze_tick=2874 asked=80 matched=29 macros=2  (training=G0 only, learning frozen, equal candidate budget)

This compares a handcrafted G1 grammar under content controls.
A G1(real) < G0 result is evidence about this G1 policy on this benchmark,
not about learned abstractions in general.

metric                              G0      G1(real)    G1(random)  G1(rejected)
--------------------------------------------------------------------------------
candidates                           0            29            29            29
exhausted                            1             0             0             0
novel applied                        0            36            36            38
novel normal forms                   0            29            29            29
novel input->output                  0            36            36            38
novel classes                        0             0             0             0
novel computed                       0            12            12            13
novel nontrivial                     0            12            12            13
nontriv / candidate             0.0000        0.4138        0.4138        0.4483
nontriv / step                  0.0000        0.2069        0.1791        0.1250
reduction steps                      0            58            67           104
DL(Y_future)                         0            52            52            81
DL(Y|L_real)                         0            36            52            81
DL(Y|L_arm)                          0            36            44            57
g1_reuse                             0            20            20            20
natural reuse                        0             0             0             0
heldout reuse                        0             0             0             0
proposals evaluated                  0             0             0             0

sanity G1(empty): candidates=0 exhausted=False (not in the equal-budget table)
diagnostic G1(shuffled): candidates=29 nontriv=13  (name-order diagnostic only; not an H1 compression null)

controls random n=20: DL(Y|L_real) 51.65±11.50  nontriv 11.60±0.66
controls shuffled n=20: DL(Y|L_real) 38.25±2.49  nontriv 12.45±0.50

This H2 run is not valid for G1 vs G0, because G0 was still capped at size 11 in the ablation clone. At the frozen state, size≤11 is exhausted, so G0 correctly produced zero candidates. The ablation code passes the official limits through unchanged, and does not reopen the cloned G0 enumerator to size 13.

So do not record:

G1>G0

from this output.

What we can learn from it is the comparison among the G1 arms.

For the equal 29-candidate budget:

G1
real
	​

=12,G1
random
	​

=12,G1
rejected
	​

=13

novel nontrivial results.

So on the primary novelty per candidate metric, learned content did not win:

0.4138,0.4138,0.4483.

The 20 random-control distribution has mean 11.6±0.66 novel nontrivial results; real's 12 is only mildly above that. Shuffled controls average 12.45. This is not evidence that learned abstractions improve candidate-level discovery.

There is, however, one interesting secondary signal:

reduction steps
nontrivial
	​


is:

G1
real
	​

=0.2069
G1
random
	​

=0.1791
G1
rejected
	​

=0.1250.

So the real macros obtained their 12 useful results in only 58 reduction steps, versus 67 for random and 104 for rejected. That's potentially important because our long-term objective is useful results per compute, not simply useful results per candidate.

But we don't yet have a 20-control distribution for reduction-step efficiency, so I would call that suggestive, not established.

Fix H2 without rerunning training

Do not reset Cognition. Keep the exact frozen v3 checkpoint.

The ablation evaluator should use an evaluation-only search horizon:

training max=11,H2 G0 continuation max=13
	​


without mutating the frozen checkpoint.

Inside run_arm(), for the G0 evaluation clone, set the cloned enumerator's maximum to 13:

state = copy.deepcopy(frozen)


if mode == "g0":
    state.search.g0.max_size = 13

and make the evaluation Limits.max_generated_size=13.

Since the frozen enumerator is sitting just beyond size 11, it will then proceed into size 13.

The current code instead inherits the official max-size-11 limits into every arm, which is why G0 immediately exhausts.

I would also explicitly exclude the 512 v3 H1 confirmation programs from G0's H2 candidate stream. Not because H1 is now invalid—it is already complete—but because it gives H2 its own untouched search-evaluation space.

Conceptually:

training:
    all G0 ≤ size11


H1/H3:
    fixed 512 size13 confirmation programs


H2:
    remaining size13 programs

So the experiment becomes cleanly separated:

D
train
	​

∩D
H1
	​

=∅
D
train
	​

∩D
H2
	​

=∅
D
H1
	​

∩D
H2
	​

=∅.

Then run exactly the same matched-budget comparison:

G0(size13 continuation)
G1(real)
G1(random)
G1(rejected)

with:

m=min(80,N
G0
	​

,N
real
	​

,N
random
	​

,N
rejected
	​

).

It will probably remain 29 because G1 is the bottleneck.

Add one metric before rerunning H2

Your control summaries currently give:

DL mean/std
nontrivial mean/std

but the potentially interesting real-macro advantage is in reduction cost.

So add control distributions for:

reduction_steps
nontrivial_per_candidate
nontrivial_per_step

For the 20 random controls, we want to know something like:

E
random
	​

=0.176±0.018

and then compare real:

E
real
	​

=0.2069.

Without that distribution we cannot judge whether 0.2069 is unusual.

Don't change G1

This is important.

Do not improve G1 before this repair. Do not change its grammar, ordering, budgets, macros, or learner thresholds.

This is an evaluation bug, not a learning-method change.

Use exactly the same frozen v3 state and exactly the same G1.

Then H2 becomes interpretable.

Where v3 stands right now

After H1/H3 plus this partial H2 result:

Prediction: strong success.

736–742 bits vs 1299

on untouched size-13.

Abstraction transfer versus empty/random: positive.

4099→3863.

Promotion versus rejected abstractions: not demonstrated.

3863 vs 3835

with no convincing paired difference.

Abstraction improves prediction: no.

Raw SK is slightly better.

Hierarchical abstraction: no.

Only depth-1 abstractions.

G1 learned-content advantage per candidate: no evidence.

Real = 12, random = 12, rejected = 13.

G1 learned-content advantage per compute: interesting preliminary signal.

0.2069>0.1791>0.1250.

G1 versus G0: not tested because of the evaluation bug.

So I would make one small H2 evaluation patch, rerun only:

python main.py --official --ablate --budget 80 --controls 20

on this same checkpoint, and then stop v3.

After that, we'll have enough evidence to choose between two major directions:

richer abstraction learning
	​


versus

learned strategy/control
	​


rather than continuing to tweak this SK experiment indefinitely.