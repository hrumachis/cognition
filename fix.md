The G1 result is genuinely negative

I agree with Codex here.

Using the numbers you gave:

124
120
	​

≈0.968

novel nontrivial computations per reduction step for G0,

versus:

184
37
	​

≈0.201

for real-macro G1.

That's not a marginal loss.

Under that metric this particular G1 policy is roughly 4.8× less efficient than simply continuing G0.

And:

G1 real = 37
G1 random = 31
G1 shuffled = 42

does not show any advantage for the learned definitions.

The source now explicitly warns against overinterpreting this: the report says a G1 loss means this handcrafted G1 schedule lost, not that abstractions can never help.

That framing is exactly right.

I would weaken Codex's phrase “the conclusion is now quite strong” slightly:

It is strong evidence within this particular deterministic benchmark that the current handcrafted G1 policy provides no search advantage.

It is not yet strong evidence about learned abstractions in general.

That's still an excellent negative result.

I found two ablation details I'd still improve
The compression control uses the real library for every arm

For G1-random and G1-shuffled, the arm searches using its control library, but this line evaluates outcomes using:

dl_y_l = archive_dl(outcomes, frozen.library)

i.e. the real learned library L
T
	​

 for every arm.

That is not necessarily wrong. It answers:

“How compressible are the outcomes produced by each search arm according to the same learned representation?”

That's a perfectly defensible common evaluator.

But I would report two quantities:

DL(Y
arm
	​

∣L
real
	​

)

and

DL(Y
arm
	​

∣L
arm
	​

).

The first tests whether an arm explores regions understood by the real learned language.

The second tests whether each library explains the outcomes generated using itself.

Right now the table does not make that distinction explicit.

Shuffled libraries need care once dependencies deepen

library_shuffled() swaps definitions between macro names and recomputes parent references.

Once macros have deeper dependencies, arbitrary shuffling can potentially create strange dependency graphs, including cycles or invalid semantic relationships.

At depth 2 this is not yet a huge concern, but as hierarchy grows I'd build shuffled controls in a dependency-safe way—for example shuffle only within equal dependency-depth strata or fully expand definitions to primitive SK before shuffling.

The biggest remaining scientific problem is selection

Codex is completely right here.

The committed checkpoint has:

proposals evaluated: 370
accepted macros:      97
rejected:              0
retired:               0
rollbacks:             0

And look at the acceptance schedule:

...
900
910
920
930
940
950
960
970
980
990
1000
1010
1020
1030
1040
1050

It's essentially accepting one macro every proposal opportunity whenever compressible structure exists.

That means current macro formation is still primarily:

historical compression⇒accept.

There is very little Darwinian pressure after that.

I would make the next generation probationary

Instead of:

proposal→active macro,

use:

proposal→probationary macro→future test→{
promote
retire
	​


For example, after discovering A
i
	​

, freeze its definition and evaluate the next W untouched G0 behaviors.

Promote only if something like:

ΔDL
future
	​

(A
i
	​

)−DL(A
i
	​

)>τ

and preferably require reuse in more than one structurally different context.

That would finally give meaning to:

accepted
rejected
retired

rather than almost everything progressing monotonically into the library.

I would also change the meaning of DISCOVERY

The current definition is now honest in one sense:

first post-acceptance natural/held-out reuse.

But I still think the word is a little too strong.

G0 generates highly structured neighboring SK expressions. A macro extracted from one portion of that stream recurring later is evidence of transferable compression, but not necessarily of new computation or conceptual structure.

I would use:

MACRO_ACCEPTED
TRANSFER
DISCOVERY

with increasingly strict meanings:

MACRO_ACCEPTED
    historical MDL benefit


TRANSFER
    naturally reused on later untouched G0 data


DISCOVERY
    survives held-out evaluation and produces measurable
    predictive/computational/search advantage

That gives the project a very useful epistemic hierarchy.

Quotation is still infrastructure, not cognition

Confirmed.

U, QH, QT, and QC have operational reducer rules. Quoted ASTs can now, at the substrate level, be unquoted/decomposed/classified.

But G1 generates things such as:

[definition]
encode_ast(definition)

and does not generate the operational quote primitives themselves.

G0 remains SK-only.

So those capabilities are currently:

reachable by host code

but not:

reachable by ordinary cognitive discovery.

That's fine for this phase. I would not add them during the current baseline run. Doing so would change the experiment midstream.

One thing I would fix immediately without resetting the run

The Windows Unicode issue is confirmed:

"novel input→output"

is still present in ablation.py.

Change it to:

novel input->output

That is presentation-only and does not alter the experiment.

And if you intentionally want state in Git, keep it tracked, but commit state only at coherent checkpoint boundaries. The current latest commit is even titled “Refactor code structure…” while changing only the three state files, which will make experimental provenance confusing later.

I would name those commits something like:

experiment: snapshot G0 baseline at tick 1100

That will matter a lot when you're comparing experiments months later.