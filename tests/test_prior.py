from __future__ import annotations

import unittest

from cognition.prior import apply_v3_prior, load_v3_prior_records, prior_path
from cognition.proposal_model import ProposalModel


class TestV3Prior(unittest.TestCase):
    def test_committed_prior_has_overnight_trials(self) -> None:
        records = load_v3_prior_records()
        self.assertTrue(prior_path().exists())
        self.assertEqual(len(records), 1656)
        self.assertTrue(any(r.get("behavior_class") == "novel" for r in records))
        self.assertTrue(any(float(r.get("score", 0)) > 0 for r in records))

    def test_seed_changes_class_probabilities(self) -> None:
        model = ProposalModel()
        n = apply_v3_prior(model)
        self.assertEqual(n, 1656)
        self.assertEqual(model.n_trials, 1656)
        novel = {
            "size": "5",
            "occ": "4-5",
            "gain": "2-4",
            "class": "novel",
            "learned": "0",
            "depth": "1",
            "kind": "exact",
        }
        stuck = dict(novel)
        stuck["class"] = "stuck"
        self.assertGreater(model.p_useful(stuck), model.p_useful(novel))
        self.assertEqual(apply_v3_prior(model), 0)
