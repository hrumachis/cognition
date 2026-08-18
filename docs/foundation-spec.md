Build a runnable Python research project that explores a \*\*self-constructing cognitive system\*\*.



This is \*\*not\*\* an LLM agent, not a chatbot, not RAG, not GraphRAG, not a reinforcement-learning game agent, and not a conventional neural network training project.



The research question is:



> Can a minimal universal computational system discover reusable abstractions, representations, programs, search procedures, and eventually better ways of learning—without those cognitive abilities being explicitly programmed into it?



The system should begin with almost no conceptual knowledge and should progressively construct its own internal computational language.



\## Core principle



Separate two levels:



\### 1. Fixed host/kernel



Implemented in Python.



This exists only to provide:



\* deterministic execution

\* persistent storage

\* resource limits

\* checkpoint/recovery

\* primitive measurements

\* terminal observability

\* a tiny universal computational substrate



The kernel must remain small, boring, deterministic, and non-self-modifying.



\### 2. Mutable cognition



This is the actual experimental system.



Its mutable state should eventually contain things analogous to:



\* learned reusable programs

\* abstractions

\* internal representations

\* concept hierarchies

\* learned candidate-generation methods

\* learned search strategies

\* learned evaluation heuristics

\* learned predictive models

\* learned transformations

\* learned meta-strategies



These should be treated as \*\*data/program structures inside the system\*\*, not Python source code.



Learning means:



\[

C\_t \\rightarrow C\_{t+1}

]



where the cognitive state itself changes structurally.



Do not define intelligence as optimization of millions of neural-network parameters.



Version 0 should contain \*\*zero trainable neural-network parameters\*\*.



Neural networks may potentially be discovered or added later as optional learned computational structures, but they are not the foundation.



\---



\# Minimal initial world



At startup the system has:



\* no English

\* no natural language

\* no mathematics vocabulary

\* no integers as semantic concepts unless required internally by the host implementation

\* no graph structures as cognitive primitives

\* no planner

\* no reasoning module

\* no abstraction module with human-defined concepts

\* no loops as explicit cognitive primitives

\* no filesystem knowledge

\* no Internet

\* no images

\* no audio

\* no external data

\* no pretrained model

\* no human task dataset



Its first environment is \*\*computation itself\*\*.



It should generate computational structures, execute/reduce them, observe the resulting traces, predict outcomes where possible, find repeated structure, and construct reusable abstractions.



\---



\# Computational substrate



Start with a tiny universal term-rewriting/combinatory substrate.



Prefer a minimal system inspired by SK combinatory logic or another similarly tiny universal calculus.



For example:



\[

Kxy \\rightarrow x

]



\[

Sxyz \\rightarrow xz(yz)

]



with application as the basic structural operation.



Internally these may be represented using Python dataclasses such as:



\* `Atom`

\* `Apply`

\* `Reference`



but these Python classes are host implementation details.



The evolving system should only perceive/manipulate its own term structures.



Do not expose arbitrary Python execution.



Do not use:



\* `eval`

\* `exec`

\* generated Python execution

\* shell execution

\* subprocesses

\* arbitrary imports

\* networking

\* host filesystem APIs from learned programs



Learned terms must remain inert data interpreted only by the trusted reducer/runtime.



\---



\# Important distinction



The system does NOT initially “know” concepts like:



\* error

\* surprise

\* strategy

\* usefulness

\* abstraction

\* planning

\* recursion



The host may expose primitive measurable quantities, but their conceptual meaning should not be embedded into cognition.



For example, the host can compute:



\[

e = d(\\hat y,y)

]



between a predicted result and actual result.



But the learner should not be given an `understand\_surprise()` function.



Likewise, the host may measure description length, execution steps, and memory cost without defining a human concept of “good idea.”



\---



\# Initial immutable measurements



Keep the bottom-level evaluation extremely small.



Use primarily:



\### Description length



How costly is the current representation of accumulated experience?



\[

DL(L)+DL(D\\mid L)

]



where:



\* (L) is the current learned library/language

\* (D) is accumulated experience



A new abstraction is useful when adding it reduces total description length after accounting for the abstraction's own complexity.



\### Prediction performance



When the system predicts a computational result or trace, compare prediction with actual execution.



Track prediction loss/error.



\### Computation cost



Measure:



\* reduction steps

\* search effort

\* memory use

\* candidate count

\* wall-clock only for diagnostics, not cognition



\### Transfer/reuse



A discovered abstraction becomes more interesting if it is reused successfully across structurally different later problems.



Do not invent a single arbitrary “intelligence score.”



Keep these metrics separately observable.



\---



\# Bootstrap exploration



The initial search strategy should deliberately be very simple.



For example:



\* enumerate valid terms by increasing structural size

\* execute/reduce them

\* deduplicate equivalent results where practical

\* record execution traces

\* store recurring structures

\* search for candidate reusable subexpressions



The initial generator is bootstrap machinery, \*\*not the final intelligence\*\*.



Design the architecture so that learned candidate-generation procedures can eventually compete with or replace parts of this primitive enumerator.



\---



\# Learned abstractions



Suppose repeated structures occur throughout successful/compressible terms.



The system should be able to propose a new internal symbol/reference:



\[

A := T

]



where (T) is an existing term.



Then compare archive encoding before and after introducing (A).



Accept (A) when the total representation improves enough after accounting for:



\* cost of defining (A)

\* references to (A)

\* complexity

\* execution implications



The internal language therefore evolves:



\[

L\_0 = {S,K}

]



\[

L\_1 = {S,K,A\_1}

]



\[

L\_2 = {S,K,A\_1,A\_2,\\ldots}

]



Abstractions may depend on earlier abstractions.



Maintain full genealogy.



For every abstraction store information such as:



\* unique ID

\* definition

\* parent abstractions

\* discovery tick

\* discovery context

\* description-length gain

\* later reuse count

\* execution cost

\* situations in which it helped

\* situations in which it failed



Never assume that an abstraction is permanently useful.



Support retirement/deprioritization without destroying history.



\---



\# Abstraction of strategies



This is essential.



Eventually, programs should not only represent problem solutions.



They should be capable of representing procedures that manipulate/search/generate other programs.



The system should gradually become capable of discovering transformations equivalent to:



\* better candidate generation

\* pruning

\* decomposition

\* repeated application

\* recursive construction

\* alternative representations

\* search ordering

\* hypothesis generation

\* comparison

\* planning-like lookahead



Do NOT explicitly create modules named after these cognitive abilities.



If such behavior appears, it should arise because a discovered reusable computation improves future performance.



For example, if search procedure (G\_1) discovers useful structures more efficiently than bootstrap generator (G\_0), allow (G\_1) to gain greater control over candidate generation.



Preserve (G\_0) as a fallback.



\---



\# Self-improvement model



Do not allow the learner to modify host Python source code.



Self-improvement initially means modifying its own cognitive structures.



For each candidate cognitive change:



\[

C\_t \\rightarrow C\_{t+1}^{candidate}

]



evaluate the candidate against the previous state.



Never destructively overwrite the previous state.



Use:



\* immutable candidate versions

\* evaluation

\* promotion

\* rollback



Promotion should conceptually be a pointer/reference change to the active cognitive state.



If the new state performs worse or becomes corrupted, revert immediately.



\---



\# Persistence and recovery



The project must survive interruption.



A user should be able to stop it with Ctrl+C and resume later.



Use a simple local structure such as:



```text

project/

├── main.py

├── core/

├── cognition/

├── storage/

├── tests/

└── state/

```



Suggested modules:



```text

core/

&#x20;   term.py

&#x20;   reducer.py

&#x20;   generator.py

&#x20;   limits.py



cognition/

&#x20;   library.py

&#x20;   abstraction.py

&#x20;   predictor.py

&#x20;   search.py

&#x20;   evolution.py

&#x20;   state.py



storage/

&#x20;   events.py

&#x20;   checkpoint.py

&#x20;   objects.py

```



Use:



\* JSONL and/or SQLite for metadata/events

\* content hashes for immutable objects where useful

\* atomic checkpoint writes

\* deterministic random seeds

\* schema/version numbers



Do not overengineer infrastructure.



The user should be able to clone/open the project and run:



```bash

python main.py

```



No Docker requirement.



No VM setup.



No cloud services.



No database server.



No API keys.



No external model downloads.



\---



\# Safety



Since learned programs are represented as inert internal terms and interpreted by our reducer, they must have no mechanism to access the host operating system.



Enforce:



\* maximum reductions per execution

\* maximum term size

\* maximum generated candidates

\* maximum archive growth per cycle

\* maximum recursion/rewrite depth

\* bounded output sizes

\* graceful timeout/failure states



A malformed or infinitely reducing term must produce a safe result such as:



```text

REDUCTION\_LIMIT

```



rather than hanging the process.



The learned cognition should have no references to Python objects capable of escaping the interpreter.



Write tests specifically attempting to violate these boundaries.



\---



\# Continuous operation



The program should run continuously until interrupted.



The system should have an integer cognitive tick:



\[

t=0,1,2,\\ldots

]



A rough initial cycle may look like:



1\. select or generate candidate structure

2\. optionally predict its behavior

3\. reduce/execute it

4\. capture result and trace

5\. record event

6\. update predictive structures

7\. inspect recurring structures

8\. propose abstractions

9\. evaluate candidate abstractions

10\. update learned library

11\. periodically evaluate candidate search procedures

12\. checkpoint

13\. continue



This cycle itself should eventually become less hard-coded where possible.



The fixed loop should primarily guarantee execution and persistence.



The learned system should increasingly determine \*what happens inside each cycle\*.



\---



\# Terminal experience



This is a research system intended to be observed while running.



Make terminal output useful and alive without flooding it.



I want to see important developmental events such as:



```text

\[tick 000001]

candidate size=3

result size=1

reductions=1



\[tick 001482] DISCOVERY

new abstraction: A0001

definition size: 11

archive saving: 86 symbols

reuse opportunities: 17

accepted: yes



\[tick 008911] LIBRARY

abstractions: 14

active: 12

archive raw size: 182431

encoded size: 99102

compression: 1.84x



\[tick 021447] SEARCH CANDIDATE

candidate generator: G0003

baseline useful-discoveries/10k: 1.72

candidate useful-discoveries/10k: 2.38

promoted: yes



\[tick 091884] META

abstraction A0017 used by A0031

A0031 used in generator G0008

multi-level dependency depth: 4

```



Use concise periodic status lines plus highlighted discovery events.



Track statistics such as:



\* ticks

\* terms executed

\* unique terms

\* learned abstractions

\* abstraction dependency depth

\* abstraction reuse

\* compression ratio

\* average execution steps

\* useful discoveries per unit compute

\* predictor performance

\* active search strategy

\* rejected abstractions

\* promoted cognitive versions

\* rollbacks



Provide a `--verbose` mode for detailed traces.



\---



\# Experimental metrics



The main research question is not whether it can talk.



Track whether:



\[

\\text{useful discoveries per unit compute}

]



improves over time.



We want to distinguish:



\### Failure mode



Discovery efficiency decreases as easy structures are exhausted.



\### Weak success



Discovery efficiency stays approximately constant.



\### Strong result



Previously learned abstractions and strategies allow future abstractions to be discovered increasingly efficiently.



Also measure:



\[

\\text{reuse depth}

]



For example:



```text

primitive

&#x20; ↓

A1

&#x20; ↓

A7

&#x20; ↓

A32

&#x20; ↓

search procedure G4

```



A system producing increasingly deep useful abstraction hierarchies is more interesting than one accumulating thousands of unrelated macros.



\---



\# Avoid fake progress



Do not count something as a meaningful discovery just because it has never appeared before.



Novelty alone is worthless.



A candidate should demonstrate some combination of:



\* compression improvement

\* prediction improvement

\* reuse

\* transfer

\* search acceleration

\* reduced computation



Avoid metric gaming.



Report raw measurements.



\---



\# Testing



Create tests for at least:



\* SK reduction correctness

\* deterministic execution

\* reduction limits

\* malformed terms

\* serialization roundtrip

\* checkpoint/resume

\* abstraction definition/reuse

\* description-length calculations

\* candidate rejection

\* promotion and rollback

\* term-size limits

\* no Python evaluation

\* no filesystem access from terms

\* no network access from terms



Also create at least one deterministic integration test where the system runs several thousand ticks and demonstrates that:



\* events accumulate

\* checkpointing works

\* at least simple reusable structures can be discovered

\* restarting continues from the saved state



Do not fake discoveries specifically to satisfy the test.



Use a sufficiently small deterministic toy search space where emergence of at least basic compression abstractions is expected.



\---



\# README



Write a clear README explaining:



\## What this project is



A research prototype for cumulative self-constructed cognition.



\## What it is not



\* not AGI

\* not an LLM

\* not consciousness

\* not a chatbot

\* not a conventional neural network

\* not an autonomous host-level self-modifying program



\## Research hypothesis



A minimal universal system may bootstrap increasingly useful internal abstractions and eventually improve the mechanisms by which it discovers further abstractions.



\## Main falsifiable question



Does cumulative abstraction improve future discovery efficiency?



\## Run instructions



Prefer:



```bash

python main.py

```



Optional:



```bash

python main.py --verbose

python main.py --reset

python main.py --status

```



\---



\# Development philosophy



Keep version 0 small enough that one person can understand nearly every line.



Prefer:



\* simple code

\* deterministic behavior

\* explicit data structures

\* mathematical clarity

\* instrumentation

\* reproducibility

\* testability



Avoid:



\* frameworks

\* unnecessary abstractions

\* distributed systems

\* giant dependencies

\* agent frameworks

\* LangChain

\* LlamaIndex

\* vector databases

\* pretrained LLMs

\* PyTorch unless a later experiment genuinely requires it

\* hidden heuristic complexity



The first implementation should be scientifically inspectable.



\---



\# Important intellectual constraint



Do not accidentally hard-code the abilities we are attempting to observe emerging.



For every feature, ask:



> Is this required for universal computation and experimental measurement, or am I inserting a human cognitive strategy?



If it is something like:



\* planning

\* graph reasoning

\* decomposition

\* recursion as a named cognitive strategy

\* abstraction selection heuristics

\* curiosity

\* creativity

\* exploration policy

\* theorem proving

\* mathematical notation



prefer not to provide it directly.



Instead provide only the primitive conditions from which something functionally equivalent could potentially emerge.



Document unavoidable inductive biases explicitly.



\---



\# First implementation target



Build a \*\*minimal but actually runnable version\*\*, not a speculative architecture document.



When complete I should be able to run:



```bash

python main.py

```



and immediately see the system:



\* generating terms

\* reducing them

\* storing history

\* measuring structure

\* proposing reusable abstractions

\* accepting/rejecting them

\* building a persistent library

\* checkpointing itself

\* reporting its progress continuously



The implementation should be structured so we can later add, one at a time:



1\. learned candidate-generation strategies

2\. prediction of execution traces

3\. learned evaluators built on primitive metrics

4\. richer universal substrates

5\. self-generated computational challenges

6\. representation discovery

7\. raw unknown external byte streams

8\. audio

9\. images

10\. text

11\. optional access to conventional neural networks as computational tools



But \*\*do not build those later stages yet unless naturally required by the minimal implementation\*\*.



Start by implementing the smallest coherent foundation and make it runnable end-to-end.



Before finishing, run the tests and run the system for enough ticks to verify that persistence, abstraction discovery, terminal reporting, and recovery actually work.



At the end, report:



\* project structure

\* architectural decisions

\* what is truly learned versus hard-coded

\* what inductive biases remain

\* exact run command

\* tests executed

\* first observed behavior/discoveries

\* the most important limitation of version 0



