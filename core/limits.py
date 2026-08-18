"""Resource bounds. Host-enforced; not cognitive concepts."""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class Limits:
    max_reductions: int = 512
    max_term_size: int = 128
    max_depth: int = 48
    max_generated_size: int = 13
    max_candidates_per_tick: int = 1
    max_archive_growth_per_cycle: int = 64
    max_output_size: int = 128
    max_proposals_per_tick: int = 4
    max_abstractions_accepted_per_tick: int = 1
    checkpoint_every: int = 250
    retire_every: int = 200
    status_every: int = 25
    propose_every: int = 10
    predictor_memory: int = 4096
    # Future-test window: unique later G0 computed behaviors, not ticks.
    probation_window: int = 20
    # Gate: distinct future source programs with g_A(b) > 0. Probe
    # argument tuples stay diagnostic only.
    probation_min_helpful_programs: int = 2
    probation_min_contexts: int = 2
    probation_tau: int = 2
    # v4: anti-unified schemas compete with exact chunks. Arm E sets False.
    allow_schemas: bool = True
    # Replay the committed v3 probation-trial prior into ProposalModel at t=0.
    use_v3_prior: bool = False


DEFAULT_LIMITS = Limits()
# Official v4 trains through size 13; confirmation is an untouched size-15 sample.
OFFICIAL_TRAINING_LIMITS = replace(DEFAULT_LIMITS, max_generated_size=13)


# Description-length accounting (host measurement, not a "goodness" concept).
# DL is integer node-count after greedy compression, plus definition cost.
# BIND_COST is the charge for introducing a new name.
BIND_COST = 2

# Subterms smaller than this are never proposed as abstractions.
# Size 3 is a single application of two leaves (e.g. S S). Naming those
# creates a cheap wrapper tower and games the two-part code. Size 5 is
# the smallest term with two applications (e.g. S K K).
MIN_ABSTRACTION_SIZE = 5

# A chunk must actually recur. Two sightings can be coincidence.
MIN_OCCURRENCES = 4

# Accept only if the exact two-part code shrinks by at least this many nodes.
MIN_DL_GAIN = 2
