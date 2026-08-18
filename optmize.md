should we improve state data? now it is in json that is costy

Yes. I would change the state storage now. JSON was a good v0 choice because it is transparent and easy to debug, but the workload has outgrown it.

The current design rewrites the complete checkpoint and the complete archive with json.dumps(..., indent=2) whenever it saves. Your committed state is already about 6.44 MB for archive.json, plus ~272 KB checkpoint and ~457 KB events. As the run grows, the problem is not just disk size; it is repeated serialization, parsing, allocation, and rewriting of data that barely changed.

I recommend SQLite, not another snapshot format

I would use:

SQLite + WAL + normalized/interned terms
	​


rather than replacing JSON with MessagePack/Pickle alone.

MessagePack/CBOR would make snapshots smaller and faster, but we'd still have:

every checkpoint→serialize entire state→rewrite entire file.

SQLite lets us write only what changed.

For this project it is a particularly good fit because we have:

one authoritative writer;
append-heavy archive/behavior data;
lots of deduplication by hash;
structured queries for experiments;
need for crash consistency;
no external database server;
Python ships with sqlite3.
The biggest storage improvement: intern the term trees

Right now the same SK structures are serialized repeatedly as nested JSON:

{
  "f": {
    "n": "K",
    "t": "atom"
  },
  "a": {
    ...
  },
  "t": "ap"
}

But the whole experiment is about repeated symbolic structure.

Instead store each unique structural term once:

terms
-------------------------------------------------
id   kind    left_id   right_id   name   hash
1    ATOM      -          -        S     ...
2    ATOM      -          -        K     ...
3    APPLY     1          2        -     ...
4    APPLY     3          1        -     ...

Then:

K

might be node 2, and:

S K

might simply be node 3.

A behavior becomes something like:

behaviors
----------------------------------------------------------------
tick   program_id   applied_id   outcome_id   steps   class
1060      18372        19201        1442        1     copy_arg_0

rather than embedding three complete ASTs.

That gives us a hash-consed DAG:

identical subtree⇒same node ID.

This should save much more space than merely compressing JSON because your corpus deliberately contains enormous structural reuse.

It also gives performance benefits:

term_size[id]
term_depth[id]
hash[id]

can be stored once instead of recursively recomputed.

Suggested database layout

I would use roughly:

state.sqlite
│
├── meta
│     schema_version
│     tick
│     cognitive_version
│     seed
│     source_commit
│
├── terms
│     id
│     kind
│     name
│     func_id
│     arg_id
│     body_id
│     hash
│     size
│     depth
│
├── archive
│     term_id
│     result_id
│     status
│     steps
│     first_tick
│     frequency
│     generator
│
├── behaviors
│     id
│     tick
│     program_id
│     applied_id
│     outcome_id
│     context_id
│     status
│     steps
│     behavior_class
│     generator
│
├── abstractions
│     id
│     definition_id
│     discovery_tick
│     dl_gain
│     natural_reuse
│     heldout_reuse
│     g1_reuse
│     active
│     behavior_class
│
├── abstraction_parents
│
├── predictor_counts
│
├── search_state
│
├── stats
│
└── events

Since probe contexts are fixed, we don't even need to serialize:

()
(S)
(K)
(S,K)
(K,S)
(S,K,S)

repeatedly. Give them IDs 0..5.

Use one transaction per cognitive tick

This is the part I particularly like.

Currently you can get the situation we just saw:

checkpoint: tick 1050
events:     tick 1079

because those files are persisted independently.

SQLite lets one tick be atomic:

BEGIN;


-- insert new terms
-- insert archive entry
-- insert behaviors
-- update predictor counts
-- update macro/reuse state
-- update search cursor
-- update tick
-- append events


COMMIT;

Either the entire cognitive tick exists on disk or none of it does.

So after a crash:

database state corresponds to one exact tick
	​


No more checkpoint/archive/event skew.

Use WAL mode:

PRAGMA journal_mode=WAL;

and probably:

PRAGMA synchronous=NORMAL;

for good performance. If maximum crash durability matters more than throughput, use FULL.

We can probably eliminate traditional checkpoints

Once mutable state is written transactionally, you don't really need:

rewrite checkpoint.json every 50 ticks
rewrite archive.json every 50 ticks

anymore.

The database is the live checkpoint.

For experimental provenance, periodically create an immutable snapshot:

snapshots/
    tick-0500.sqlite.zst
    tick-1000.sqlite.zst
    tick-1500.sqlite.zst

or use SQLite's online backup API.

I'd also keep a tiny human-readable:

{
  "tick": 1500,
  "schema": 3,
  "source_commit": "...",
  "database_sha256": "..."
}

as state/manifest.json.

That gives us human-readable provenance without keeping the entire cognitive state in human-readable JSON.

What about events.jsonl?

I don't mind JSONL nearly as much.

It is:

append-only;
useful for debugging;
useful for grep;
relatively small;
not rewritten in full.

So two reasonable designs are:

state.sqlite     authoritative state/archive
events.jsonl     human-readable audit trail
manifest.json    snapshot metadata

or put events into SQLite too.

I slightly prefer keeping JSONL as a secondary audit log, but buffer it and flush once per tick rather than once per event. Currently every event calls .flush().

The database is authoritative; JSONL is diagnostic.

Git is the one complication

SQLite is binary.

If you commit a changing .sqlite file repeatedly, Git diffs are not useful and repository history can grow substantially.

So I would not commit the live DB every few minutes.

Instead:

state/
    manifest.json
    snapshots/
        baseline-t1050.sqlite.zst
        baseline-t1500.sqlite.zst
        baseline-t2000.sqlite.zst
        baseline-t3238.sqlite.zst

and make explicit experimental snapshot commits:

experiment: snapshot G0 baseline at tick 1500

That is much cleaner than constantly committing the live state.

If you specifically want every live-state update in Git, JSON is ironically friendlier to Git's delta compression than an opaque database. But I don't think Git should serve as the database journal.

Expected benefits

I wouldn't promise an exact ratio before benchmarking, but structurally I'd expect:

Storage: potentially several-fold smaller because terms/subterms are interned rather than repeatedly serialized.

Checkpoint cost: instead of

O(entire state)

every 50 ticks, ordinary persistence becomes approximately

O(new data this tick).

Startup: no parsing a multi-megabyte nested JSON document into thousands of Python dictionaries before reconstructing objects.

Queries: questions such as

Which abstractions had natural reuse > 0 after 500 ticks?

or

Plot predictor accuracy by 100-tick window

become direct SQL queries instead of loading the entire archive.

Future multicore work: worker processes can remain read-only while the main process is the single DB writer.

Migration should not change the current experiment

This is critical.

I would create a storage interface:

class StateStore:
    def load(self) -> CognitiveState: ...
    def persist_step(...): ...
    def snapshot(...): ...

and have:

JsonStateStore    # legacy/reference
SqliteStateStore  # new implementation

Then migrate the existing JSON checkpoint into SQLite and test:

load
JSON
	​

(S)=load
SQLite
	​

(migrate(S)).

After that, run both implementations from the same checkpoint for, say, 200 ticks and require identical cognitive state.

The storage change should produce:

same cognition, different persistence
	​


not a new experiment.

Priority relative to the speed work

I would actually combine them:

intern immutable terms;
SQLite transactional state;
incremental seen-set/hash/size caches;
buffered event writes;
compression caching;
parallel proposal scoring.

Term interning is especially valuable because it improves both storage and CPU performance.

So yes: JSON has served its purpose. For the next engineering pass, I'd move the authoritative state to SQLite with interned term DAGs, retain a small JSON manifest and optionally JSONL audit log, and make Git contain deliberate compressed experimental snapshots rather than acting as the live state database.