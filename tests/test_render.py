from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout

from cognition.evolution import StepEvent
from cognition.state import CognitiveState
from main import render_events


class TestRenderRetire(unittest.TestCase):
    def test_mdl_retire_prints_dl_delta(self) -> None:
        events = [
            StepEvent("RETIRE", {"id": "A0001", "old_dl": 100, "new_dl": 80, "future_reuse": 0})
        ]
        out = self._render(events, tick=250)
        self.assertIn("RETIRE A0001 dl 100->80", out)

    def test_failed_probation_retire_does_not_require_old_dl(self) -> None:
        events = [
            StepEvent(
                "RETIRE",
                {
                    "id": "A0141",
                    "reason": "failed_probation",
                    "future_dl_gain": 0,
                    "contexts": 0,
                    "tau": 1,
                    "min_contexts": 2,
                },
            )
        ]
        out = self._render(events, tick=1500)
        self.assertIn("RETIRE A0141 failed_probation", out)
        self.assertIn("gain=0", out)
        self.assertIn("contexts=0", out)
        self.assertNotIn("dl ", out)

    def _render(self, events: list[StepEvent], tick: int) -> str:
        buf = io.StringIO()
        with redirect_stdout(buf):
            render_events(events, {"tick": tick}, verbose=False, state=CognitiveState())
        return buf.getvalue()


if __name__ == "__main__":
    unittest.main()
