"""Campaign v7: the eta_K3 wrapper of v6's K3 budget (eta.py). With eta = 0, or without a trimmed cell, the prediction
re-fitted from a real stage D record is byte-identical to v6's; with eta > 0 only the trimmed cells' K3 budgets grow.
The record is XOR3_36892's stage D of research/self-trim-sim at e7b3e182 (read from git; skipped when absent).

  python -B tests/test_eta.py
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
V7 = HERE.parent
LN = V7.parent / "layered-networks"
sys.path[:0] = [str(V7), str(LN)]
import eta  # noqa: E402

COMMIT = "e7b3e182c76de28104553000a1904736c53c70dc"
SRC = "research/self-trim-sim/phase2/term_XOR3_36892/D"
FILES = ("record.json", "overlay_d.json")


def have():
    return subprocess.run(["git", "cat-file", "-e", f"{COMMIT}:{SRC}/record.json"], cwd=V7, capture_output=True).returncode == 0


@unittest.skipUnless(have(), f"commit {COMMIT[:8]} not in this clone")
class Eta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.src = Path(cls.tmp) / "src"
        cls.src.mkdir()
        for f in FILES:
            (cls.src / f).write_bytes(subprocess.run(["git", "show", f"{COMMIT}:{SRC}/{f}"], cwd=V7, check=True,
                                                     capture_output=True).stdout)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def predict(self, name, ctx):
        import fit3
        import stage_d
        d = Path(self.tmp) / name
        shutil.copytree(self.src, d)
        with ctx, fit3.rule("one-port"):
            stage_d.predict(str(LN / "specs" / "xor3.json"), d)
        return (d / "prediction.json").read_bytes(), (d / "fit_d.json").read_bytes()

    def test_zero_is_identical(self):
        import contextlib
        import json
        v6 = self.predict("v6", contextlib.nullcontext())
        self.assertEqual(self.predict("zero", eta.k3(0, ["c1_0", "c1_1", "c2_0", "c3_0"])), v6)
        self.assertEqual(self.predict("sham", eta.k3("0.5", [])), v6)
        big = self.predict("big", eta.k3("0.5", ["c1_0"]))
        self.assertNotEqual(big, v6)
        a, b = json.loads(v6[0]), json.loads(big[0])
        ca, cb = ({c["cell"]: c for c in x["cells"]} for x in (a, b))
        self.assertGreater(cb["c1_0"]["lean_cell"]["K3"]["testError"], ca["c1_0"]["lean_cell"]["K3"]["testError"])
        self.assertEqual(cb["c1_0"]["lean_cell"]["K0"], ca["c1_0"]["lean_cell"]["K0"])
        for c in ("c1_1", "c2_0", "c3_0"):
            self.assertEqual(cb[c]["lean_cell"], ca[c]["lean_cell"])
        import fit
        import fit3
        self.assertIs(fit.read_budget, fit3._read_budget)              # restored
        self.assertIs(fit.cell_fit, fit3._cell_fit)

    def test_negative_refused(self):
        with self.assertRaises(ValueError):
            with eta.k3("-1", ["c1_0"]):
                pass


if __name__ == "__main__":
    unittest.main()
