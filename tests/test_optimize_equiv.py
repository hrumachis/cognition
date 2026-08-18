from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests.helpers import I_term, S, app

from cognition.abstraction import exact_gain, exact_gain_full, propose
from cognition.evolution import cognitive_step
from cognition.fingerprint import fingerprint_json
from cognition.library import Library
from cognition.state import CognitiveState
from core.generator import pretty_key
from core.limits import Limits
from core.term import term_size


BASELINE = Path(__file__).resolve().parent / "baseline_fp_80.json"


class TestOptimizeEquivalence(unittest.TestCase):
    def test_fingerprint_matches_experimental_baseline(self) -> None:
        self.assertTrue(BASELINE.exists(), "baseline fingerprint missing")
        state = CognitiveState(seed=0)
        state.search.mode = "g0"
        limits = Limits(
            max_generated_size=9,
            retire_every=10_000,
            checkpoint_every=10**9,
        )
        for _ in range(80):
            cognitive_step(state, limits)
        expected = BASELINE.read_text(encoding="utf-8").strip()
        actual = fingerprint_json(state)
        self.assertEqual(actual, expected)

    def test_exact_gain_matches_full_recompute(self) -> None:
        state = CognitiveState(seed=0)
        state.search.mode = "g0"
        limits = Limits(max_generated_size=9, retire_every=10_000, propose_every=5)
        for _ in range(40):
            cognitive_step(state, limits)
        terms = state.archive.experience_terms()
        if len(terms) < 4:
            self.skipTest("not enough experience")
        chunk = I_term()
        fast = exact_gain(chunk, state.library, terms)
        full = exact_gain_full(chunk, state.library, terms)
        self.assertEqual(fast, full)
        proposals = propose(state.library, terms, max_proposals=4)
        for prop in proposals:
            self.assertEqual(
                exact_gain(prop.term, state.library, terms),
                exact_gain_full(prop.term, state.library, terms),
            )

    def test_seen_keys_match_full_rebuild(self) -> None:
        state = CognitiveState(seed=0)
        limits = Limits(max_generated_size=7, retire_every=10_000)
        for _ in range(20):
            cognitive_step(state, limits)
        rebuilt = {pretty_key(e.term) for e in state.archive.entries.values()}
        for beh in state.archive.behaviors:
            rebuilt.add(pretty_key(beh.applied))
        self.assertEqual(state.archive.seen_keys(), rebuilt)

    def test_parallel_exact_gain_job_matches_direct(self) -> None:
        from cognition.abstraction import _exact_gain_job, exact_gain

        state = CognitiveState(seed=0)
        for _ in range(25):
            cognitive_step(state, Limits(max_generated_size=7, retire_every=10_000))
        terms = state.archive.experience_terms()
        if not terms:
            self.skipTest("no experience")
        chunk = I_term()
        old = exact_gain(chunk, state.library, terms)
        via_job = _exact_gain_job((chunk, state.library, terms, None))
        self.assertEqual(old, via_job)

    def test_compress_cache_matches_fresh_library(self) -> None:
        lib = Library()
        term = app(I_term(), S())
        first = lib.compress(term)
        second = lib.compress(term)
        self.assertEqual(first, second)
        self.assertEqual(term_size(first), term_size(term))
