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
        r = N.budget_rows([self.cell("copy", 1000, 300, 300)], "0.1", F(1, 64), dict(score_per_step="dose", ln_per_score=None))[0]
        self.assertTrue(r["guarded"])          # 400 < 492.19 and 492.19 + 100 + 14.625 + 300 = 906.8 <= 1000
        r = N.budget_rows([self.cell("copy", 1000, 400, 400)], "0.1", F(1, 64), dict(score_per_step="dose", ln_per_score=None))[0]
        self.assertFalse(r["guarded"])         # 500 >= T
        r = N.budget_rows([self.cell("copy", 1000, 300, 300)], "0.1", F(1, 64))[0]
        self.assertEqual(r["guarded"], "not computed (steps to score units, P-14)")   # no P-14: not computed
        r = N.budget_rows([self.cell("copy", 1000, 400, 400)], "0.1", F(1, 64), dict(score_per_step=500))[0]
        self.assertTrue(r["guarded"])          # P-14 says one step = 500 units: eps 50, tau 7.8125, T 496.09

    def test_both_costs_one_unit(self):
        # both: D = 2 dose = 1000; choose errors so that guarded holds with exactly < 1 unit to spare
        c = self.cell("both", 500, 300, F("392.5625"))
        r = N.budget_rows([c], "0.1", F(1, 64), dict(score_per_step="dose", ln_per_score=None))[0]
        self.assertTrue(r["guarded"])
        self.assertFalse(r["both_group_write"])

    def test_either_two_groups_and_native(self):
        c = self.cell("either", 1000, 10, 10)
        self.assertIsInstance(N.budget_rows([c], 0, F(1, 64))[0]["native"], str)
        # P14 = 3e-4 ln per unit: d_ln = 0.3, E_ln = 0.003; eps 0.01 step = 0.003, tau = 0.3/64
        rows = N.budget_rows([c], "0.01", F(1, 64), p14=dict(score_per_step="dose", ln_per_score="0.0003"),
                             measured_ln={"c/g1": 0.36})
        self.assertEqual(N.budget_rows([c], "0.01", F(1, 64), p14="0.0003")[0]["native"], rows[0]["native"])   # bare number
        # score_per_step a number: eps and tau in ln units scale with it, not with the dose
        tight = dict(score_per_step=100000, ln_per_score="0.0003")                 # one step = 30 ln units
        self.assertFalse(N.budget_rows([c], "0.01", F(1, 64), p14=tight)[0]["native"])
        self.assertEqual([r["group"] for r in rows], [0, 1])
        self.assertTrue(rows[0]["native"])
        self.assertEqual(F(rows[0]["d_ln"]), F("0.3"))
        self.assertTrue(rows[1]["measured_differs_beyond_eps"])
        self.assertNotIn("measured_d_ln", rows[0])

    def test_nominal_words(self):
        lc = dict(gate="either", help=0, gain={"1": 40000, "2": 70000}, dose=25000, threshold=100000, maxWrites=4,
                  rail=10 ** 6, trainError=0, testError=0)
        pred = dict(cells=[dict(cell="c2_0", measured=True, lean_cell=dict(K0=lc, K3=lc)), dict(cell="c1_0", measured=False)])
        tab = N.nominal_table(pred)
        self.assertEqual(list(tab), ["c2_0"])
        self.assertEqual(N.nominal_words(tab), {"2/0/0": "sssFF", "2/0/1": "ssFF"})

    def test_unmeasured(self):
        self.assertEqual(N.budget_rows([dict(cell="c1_0", measured=False)], 0, 0), [dict(cell="c1_0", measured=False)])


if __name__ == "__main__":
    unittest.main()
