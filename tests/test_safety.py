from __future__ import annotations

import ast
import unittest
from pathlib import Path

from tests.helpers import ROOT, S, app

from core.limits import Limits
from core.reducer import reduce_term
from core.term import Atom, Reference


FORBIDDEN = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "system",
    "popen",
    "Popen",
}


class TestSafety(unittest.TestCase):
    def test_unknown_atom_is_stuck_not_executed(self) -> None:
        result = reduce_term(Atom("eval"))
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.term, Atom("eval"))
        self.assertEqual(result.steps, 0)

    def test_open_atom_does_not_touch_filesystem(self) -> None:
        result = reduce_term(app(Atom("open"), Atom("__file__")))
        self.assertEqual(result.status, "NORMAL")
        self.assertIsInstance(result.term, type(app(Atom("open"), Atom("__file__"))))

    def test_unknown_reference_is_stuck(self) -> None:
        result = reduce_term(Reference("A9999"))
        self.assertEqual(result.status, "NORMAL")
        self.assertEqual(result.term, Reference("A9999"))

    def test_socket_atom_does_not_network(self) -> None:
        result = reduce_term(app(Atom("socket"), S()))
        self.assertEqual(result.status, "NORMAL")

    def test_omega_does_not_hang(self) -> None:
        from tests.helpers import I_term

        omega = app(S(), I_term(), I_term())
        result = reduce_term(app(omega, omega), limits=Limits(max_reductions=16))
        self.assertEqual(result.status, "REDUCTION_LIMIT")

    def test_kernel_source_has_no_eval_or_exec(self) -> None:
        roots = [ROOT / "core", ROOT / "cognition"]
        for root in roots:
            for path in root.rglob("*.py"):
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                        self.assertNotIn(
                            node.func.id,
                            {"eval", "exec", "__import__"},
                            msg=f"{path} calls {node.func.id}",
                        )
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotIn(alias.name.split(".")[0], {"subprocess", "socket", "ctypes"})
                    if isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotIn(node.module.split(".")[0], {"subprocess", "socket", "ctypes"})

    def test_terms_hold_no_python_callables(self) -> None:
        term = app(Atom("S"), Atom("K"))
        self.assertFalse(callable(term))
        for attr in vars(term).values() if hasattr(term, "__dict__") else ():
            self.assertFalse(callable(attr))


if __name__ == "__main__":
    unittest.main()
