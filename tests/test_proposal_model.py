from __future__ import annotations

import unittest

from tests.helpers import K, S, app

from cognition.abstraction import propose
from cognition.library import Library
from cognition.proposal_model import ProposalModel, candidate_features
from core.term import pretty


class TestProposalModel(unittest.TestCase):
    def test_empty_model_is_uniform(self) -> None:
        model = ProposalModel()
        feats = candidate_features(
            app(S(), S()),
            occurrences=4,
            historical_gain=8.0,
            behavior_class="stuck",
            depth=1,
            kind="exact",
        )
        self.assertAlmostEqual(model.p_useful(feats), 0.5, places=6)
        self.assertAlmostEqual(model.expected_value(feats, 8.0), 4.0, places=6)

    def test_novel_class_is_downranked_after_failures(self) -> None:
        model = ProposalModel()
        stuck = candidate_features(
            app(S(), S()),
            occurrences=5,
            historical_gain=6.0,
            behavior_class="stuck",
            depth=1,
            kind="exact",
        )
        novel = candidate_features(
            app(S(), app(S(), S())),
            occurrences=5,
            historical_gain=6.0,
            behavior_class="novel",
            depth=1,
            kind="exact",
        )
        for _ in range(8):
            model.observe(novel, False, 0.0)
        for _ in range(4):
            model.observe(stuck, True, 10.0)
        self.assertGreater(model.p_useful(stuck), model.p_useful(novel))
        self.assertGreater(model.expected_value(stuck, 6.0), model.expected_value(novel, 6.0))

    def test_roundtrip(self) -> None:
        model = ProposalModel()
        feats = candidate_features(
            app(S(), S()),
            occurrences=4,
            historical_gain=3.0,
            behavior_class="identity",
            depth=1,
            kind="schema",
        )
        model.observe(feats, True, 5.0)
        restored = ProposalModel.from_obj(model.to_obj())
        self.assertEqual(restored.n_trials, 1)
        self.assertEqual(restored.n_useful, 1)
        self.assertAlmostEqual(restored.p_useful(feats), model.p_useful(feats))
        self.assertIn("S", pretty(app(S(), S())))

    def test_propose_uses_behavior_class_not_unknown(self) -> None:
        model = ProposalModel()
        stuck = candidate_features(
            app(S(), S()),
            occurrences=5,
            historical_gain=8.0,
            behavior_class="stuck",
            depth=1,
            kind="exact",
        )
        novel = candidate_features(
            app(S(), app(S(), S())),
            occurrences=5,
            historical_gain=8.0,
            behavior_class="novel",
            depth=1,
            kind="exact",
        )
        for _ in range(12):
            model.observe(novel, False, -4.0)
        for _ in range(8):
            model.observe(stuck, True, 6.0)

        terms: list = []
        # SKK is identity-like; S(SS) style trees tend to be stuck/novel after probes.
        skk = app(S(), K(), K())
        other = app(S(), app(S(), S()), K())
        terms.extend([skk] * 6)
        terms.extend([other] * 6)
        props = propose(Library(), terms, max_proposals=2, model=model, allow_schemas=False)
        self.assertTrue(props)
        self.assertTrue(all(p.behavior_class != "unknown" for p in props))
        self.assertTrue(any(p.selection == "explore" for p in props) or len(props) == 1)

    def test_propose_records_classification_and_score_compute(self) -> None:
        terms = []
        for chunk in (app(S(), K(), K()), app(S(), K(), S()), app(K(), S(), S())):
            terms.extend([chunk] * 5)
        compute: dict[str, int] = {}
        propose(Library(), terms, max_proposals=2, allow_schemas=False, compute=compute)
        self.assertGreater(compute.get("classify_calls", 0), 0)
        self.assertGreater(compute.get("classify_steps", 0), 0)
        self.assertGreater(compute.get("exact_score_calls", 0), 0)
        self.assertGreaterEqual(compute.get("exact_score_compressions", 0), 0)
