"""Campaign v7: the eta_K3 wrapper of v6's K3 budget (eta.py). With eta = 0, or without a trimmed cell, the prediction
re-fitted from a real stage D record is byte-identical to v6's; with eta > 0 only the trimmed cells' K3 budgets grow.
The same holds for eta.regate, v6's D4 regate with the term (C.7).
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
FILES = ("record.json", "overlay_d.json", "prediction.json")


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
        import fit
        ms = fit.model_score
        audit = []
        big = self.predict("big", eta.k3("1/8", ["c1_0"], audit))
        self.assertNotEqual(big, v6)
        a, b = json.loads(v6[0]), json.loads(big[0])
        ca, cb = ({c["cell"]: c for c in x["cells"]} for x in (a, b))
        self.assertGreater(cb["c1_0"]["lean_cell"]["K3"]["testError"], ca["c1_0"]["lean_cell"]["K3"]["testError"])
        self.assertEqual(cb["c1_0"]["lean_cell"]["K0"], ca["c1_0"]["lean_cell"]["K0"])
        for c in ("c1_1", "c2_0", "c3_0"):
            self.assertEqual(cb[c]["lean_cell"], ca[c]["lean_cell"])
        # the conversion (Q7): per port eta_mV = eta_steps * D_mV, and each K3 term = ceil(eta_steps * dose * ports)
        from fractions import Fraction
        self.assertEqual([x["cell"] for x in audit], ["c1_0"])
        row = audit[0]
        dose = Fraction(row["dose"])
        self.assertEqual(dose, cb["c1_0"]["lean_cell"]["K0"]["dose"])
        for q, d in row["D_mV"].items():
            self.assertEqual(Fraction(row["eta_mV"][q]), Fraction(1, 8) * Fraction(d))
        self.assertTrue(row["terms"])
        for x in row["terms"]:
            self.assertEqual(x["term"], -(-Fraction(1, 8) * dose * len(x["ports"]) // 1))
        both_terms = [x["term"] for x in row["terms"] if x["ports"] == [1, 2]]
        self.assertTrue(both_terms)                                     # c1_0 is a both cell: two-port budgets
        b3, a3 = cb["c1_0"]["lean_cell"]["K3"], ca["c1_0"]["lean_cell"]["K3"]
        self.assertEqual(b3["testError"] - a3["testError"], both_terms[-1])
        import fit
        import fit3
        self.assertIs(fit.read_budget, fit3._read_budget)              # restored
        self.assertIs(fit.cell_fit, fit3._cell_fit)
        self.assertIs(fit.model_score, ms)

    def test_negative_refused(self):
        with self.assertRaises(ValueError):
            with eta.k3("-1", ["c1_0"]):
                pass

    def test_regate_zero_is_v6_and_eta_counts(self):
        import json
        import d4_regate
        inst = Path(self.tmp) / "XOR3_36892"
        (inst / "D").mkdir(parents=True)
        for f in FILES:
            shutil.copyfile(self.src / f, inst / "D" / f)
        spec = str(LN / "specs" / "xor3.json")
        v6 = d4_regate.regate(spec, inst, "3/500")
        dump = lambda r: json.dumps(r, sort_keys=True)
        self.assertEqual(dump(eta.regate(spec, inst, "3/500", 0, ["c1_0", "c1_1", "c2_0", "c3_0"])), dump(v6))
        self.assertEqual(dump(eta.regate(spec, inst, "3/500", "1/8", [])), dump(v6))        # the sham arm: no cell
        audit = []
        big = eta.regate(spec, inst, "3/500", "1/8", ["c1_0"], audit=audit)
        self.assertEqual(big["gate_holds_K0"], v6["gate_holds_K0"])                         # K0 never gains the term
        self.assertEqual({x["cell"] for x in audit}, {"c1_0"})                              # the trimmed cell only
        self.assertTrue(all(x["terms"] for x in audit))                                     # its K3 terms, in the refits
        self.assertEqual(len(audit), 2)                                                     # the frozen and the D4* refit
        import fit
        import fit3
        self.assertIs(fit.read_budget, fit3._read_budget)                                  # restored after the block


if __name__ == "__main__":
    unittest.main()
