"""Campaign v7: the naive predictors (C.5) and the proof-budget report (D.2), naive.py. Pure Python.

  python -B tests/test_naive.py
"""
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import naive as N  # noqa: E402

OBS = dict(words={"1/0/0": "ssFF", "3/0/0": "sFF"}, cells={"1": {"c1_0": True, "c3_0": False}, "2": {"c1_0": False, "c3_0": True}})


class Naive(unittest.TestCase):
    def test_score_perfect_and_always_f(self):
        self.assertEqual(N.score(OBS, OBS), (11, 11, 4, 4))
        lr, ln, br, bn = N.score(N.always_f(OBS), OBS)
        self.assertEqual((lr, ln), (4 + 2, 11))           # 4 F letters in words, 2 firing test reads
        self.assertEqual((br, bn), (2, 4))

    def test_missing_counts_wrong(self):
        self.assertEqual(N.score(dict(words={}, cells={}), OBS), (0, 11, 0, 4))

    def test_table(self):
        runs = [dict(seed=1, arm="selftrim", run="N0", obs=OBS, sham_seal=OBS),
                dict(seed=1, arm="selftrim", run="N2", obs=OBS, sham_seal=dict(words={"1/0/0": "sFFF"}, cells={})),
                dict(seed=1, arm="sham", run="N1", obs=OBS, sham_seal=None)]
        t = N.naive_table(runs)
        self.assertEqual(t["untrimmed seal"]["selftrim"]["K0"]["letter_accuracy"], 1.0)
        self.assertEqual(t["untrimmed seal"]["selftrim"]["K3"]["letters_right"], 3)
        self.assertEqual(t["always F"]["sham"]["K3"]["runs"], 1)
        self.assertNotIn("sham", t["untrimmed seal"])
        self.assertIsInstance(t["nominal writes"], str)
        t = N.naive_table(runs, nominal_words={"1/0/0": "ssFF", "3/0/0": "ssF"})
        self.assertEqual(t["nominal writes"]["selftrim"]["K0"]["letters_right"], 6)


class Budget(unittest.TestCase):
    def cell(self, gate, dose, tr, te):
        lc = dict(gate=gate, help=0, gain={"1": 0, "2": 0}, dose=dose, threshold=100000, maxWrites=4, rail=10 ** 6,
                  trainError=tr, testError=te)
        return dict(cell="c", measured=True, lean_cell=dict(K0=lc, K3=lc))

    def test_guarded(self):
        # D = 1000, eps = 0.1 step = 100, tau = 1/64 step = 15.625: T = 492.1875
        r = N.budget_rows([self.cell("copy", 1000, 300, 300)], "0.1", F(1, 64))[0]
        self.assertTrue(r["guarded"])          # 400 < 492.19 and 492.19 + 100 + 14.625 + 300 = 906.8 <= 1000
        r = N.budget_rows([self.cell("copy", 1000, 400, 400)], "0.1", F(1, 64))[0]
        self.assertFalse(r["guarded"])         # 500 >= T

    def test_both_costs_one_unit(self):
        # both: D = 2 dose = 1000; choose errors so that guarded holds with exactly < 1 unit to spare
        c = self.cell("both", 500, 300, F("392.5625"))
        r = N.budget_rows([c], "0.1", F(1, 64))[0]
        self.assertTrue(r["guarded"])
        self.assertFalse(r["both_group_write"])

    def test_either_two_groups_and_native(self):
        rows = N.budget_rows([self.cell("either", 1000, 10, 10)], 0, F(1, 64),
                             native={"c/g1": dict(eps_ln="0.01", tau_ln="0.02", d_ln="0.3", E_ln="0.1")})
        self.assertEqual([r["group"] for r in rows], [0, 1])
        self.assertIsInstance(rows[0]["native"], str)
        self.assertTrue(rows[1]["native"])     # 0.02 < 0.15 - 0.1 - 1/8000

    def test_unmeasured(self):
        self.assertEqual(N.budget_rows([dict(cell="c1_0", measured=False)], 0, 0), [dict(cell="c1_0", measured=False)])


if __name__ == "__main__":
    unittest.main()
