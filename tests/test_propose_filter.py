from __future__ import annotations

import unittest

from tests.helpers import K, S, app

from cognition.abstraction import propose
from cognition.library import Library
from storage.objects import content_hash


class TestProposeFilter(unittest.TestCase):
    def test_rejected_top_four_do_not_starve_fifth(self) -> None:
        chunks = [
            app(S(), K(), K()),
            app(S(), K(), S()),
            app(S(), S(), K()),
            app(S(), S(), S()),
            app(K(), S(), S()),
        ]
        terms: list = []
        for chunk in chunks:
            terms.extend([chunk] * 4)
        blocked = {content_hash(c) for c in chunks[:4]}
        props = propose(Library(), terms, max_proposals=4, ineligible=blocked, allow_schemas=False)
        hashes = {p.term_hash for p in props}
        self.assertIn(content_hash(chunks[4]), hashes)
        for dead in chunks[:4]:
            self.assertNotIn(content_hash(dead), hashes)
        self.assertLessEqual(len(props), 4)
