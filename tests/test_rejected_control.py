from __future__ import annotations

import unittest

from tests.helpers import I_term, S, app

from cognition.ablation import library_rejected_matched
from cognition.library import Abstraction, Library
from cognition.probation import ProbationTrial
from core.term import Reference, pretty, term_size


class TestRejectedMatched(unittest.TestCase):
    def test_uses_failed_definitions_not_promoted_ones(self) -> None:
        lib = Library()
        lib.install(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=10,
                discovery_context="t",
                dl_gain=8.0,
                discovery_occurrences=6,
            )
        )
        fail_def = app(S(), S(), S())
        trial = ProbationTrial(
            id="A0002",
            definition=fail_def,
            proposal_tick=8,
            decided_tick=40,
            historical_dl_gain=5.0,
            historical_occurrences=6,
            base_ids=(),
            base_version=0,
            future_gains=(-1,) * 20,
            helpful_programs=(),
            helpful_contexts=(),
            helpful_uses=0,
            cost=term_size(fail_def) + 2,
            score=-10.0,
            verdict="reject",
        )
        control = library_rejected_matched(lib, [trial], seed=0)
        self.assertEqual(len(control.promoted_items()), 1)
        self.assertEqual(control.promoted_items()[0].definition, fail_def)
        self.assertNotEqual(control.promoted_items()[0].definition, I_term())

    def test_expands_references_to_primitives(self) -> None:
        lib = Library()
        lib.install(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=4.0,
                discovery_occurrences=5,
            )
        )
        dangling = app(Reference("A0001"), S())
        trial = ProbationTrial(
            id="A0009",
            definition=dangling,
            proposal_tick=8,
            decided_tick=40,
            historical_dl_gain=3.0,
            historical_occurrences=5,
            base_ids=(),
            base_version=0,
            future_gains=(),
            helpful_programs=(),
            helpful_contexts=(),
            helpful_uses=0,
            cost=5,
            score=-1.0,
            verdict="reject",
        )
        control = library_rejected_matched(lib, [trial], seed=0)
        got = control.promoted_items()[0].definition
        self.assertEqual(pretty(got), pretty(app(I_term(), S())))
        self.assertNotIn("A0001", pretty(got))

    def test_empty_when_no_rejects(self) -> None:
        lib = Library()
        lib.install(
            Abstraction(
                id="A0001",
                definition=I_term(),
                parents=(),
                discovery_tick=1,
                discovery_context="t",
                dl_gain=1.0,
            )
        )
        self.assertEqual(library_rejected_matched(lib, [], seed=0).promoted_items(), [])
