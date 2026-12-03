"""Campaign v7: unit tests of the two-arm statistics (analysis_v7.py). Pure Python, no simulation.

  python -B tests/test_analysis_v7.py
"""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analysis_v7 as A  # noqa: E402

OK = dict(status="finished", out_of_range=False, comparison="held")
BAD = dict(status="finished", out_of_range=False, comparison="refuted")


def runs(*w):
    return dict(zip(A.RUNS, w))


class Words(unittest.TestCase):
    def test_run_word(self):
        self.assertEqual(A.run_word(OK), A.HELD)
        self.assertEqual(A.run_word(BAD), A.NOT_HELD)
        self.assertEqual(A.run_word(dict(status="stopped_by_check")), A.NOT_HELD)
        self.assertEqual(A.run_word(dict(OK, out_of_range=True)), A.NOT_COUNTED)
        self.assertEqual(A.run_word(dict(status="stopped_by_check", out_of_range=True)), A.NOT_COUNTED)
        self.assertEqual(A.run_word(None), A.NOT_COUNTED)
        self.assertEqual(A.run_word(dict(status="not completed")), A.NOT_COUNTED)

    def test_arm_word_all4(self):
        self.assertEqual(A.arm_word(runs(OK, OK, OK, OK)), A.HELD)
        self.assertEqual(A.arm_word(runs(OK, OK, BAD, OK)), A.NOT_HELD)
        self.assertEqual(A.arm_word(runs(OK, OK, OK)), A.NOT_COUNTED)
        self.assertEqual(A.arm_word(runs(OK, None, BAD, OK)), A.NOT_HELD)       # a refutation decides
        with self.assertRaises(ValueError):
            A.arm_word(runs(OK, OK, OK, OK), rule="any")


class McNemar(unittest.TestCase):
    def test_values(self):
        self.assertEqual(A.mcnemar_one_sided(0, 0), 1)
        self.assertEqual(A.mcnemar_one_sided(5, 0), Fraction(1, 32))
        self.assertEqual(A.mcnemar_one_sided(0, 5), 1)
        self.assertEqual(A.mcnemar_one_sided(7, 1), Fraction(9, 256))
        # symmetry check: P(X >= b) + P(X <= b - 1) = 1
        for b, c in ((3, 4), (10, 2), (1, 9)):
            n = b + c
            low = sum(__import__("math").comb(n, i) for i in range(0, b))
            self.assertEqual(A.mcnemar_one_sided(b, c) + Fraction(low, 2 ** n), 1)


class Tables(unittest.TestCase):
    def test_primary(self):
        H, N, X = A.HELD, A.NOT_HELD, A.NOT_COUNTED
        pairs = [(H, H)] * 40 + [(H, N)] * 12 + [(N, H)] * 2 + [(N, N)] * 4 + [(X, H), (H, X)]
        r = A.primary(pairs)
        self.assertEqual(r["pairs"], 60)
        self.assertEqual(r["not_counted_in_an_arm"], 2)
        self.assertEqual(sum(r["table"].values()), 58)
        self.assertEqual(r["discordant"], dict(b_selftrim_only=12, c_sham_only=2))
        self.assertEqual(r["held"], dict(selftrim=53, sham=43))
        self.assertEqual(Fraction(r["mcnemar_one_sided"]["p"]), A.mcnemar_one_sided(12, 2))

    def test_secondary(self):
        per = [dict(selftrim=runs(OK, OK, OK, OK), sham=runs(OK, BAD, OK, OK)),
               dict(selftrim=runs(OK, OK, BAD, OK), sham=runs(BAD, OK, OK, OK))]
        s = A.secondary(per)
        self.assertEqual(s["selftrim"]["per_run"], dict(N0=2, N1=2, N2=1, N3=2))
        self.assertEqual(s["selftrim"]["all_four"], 1)
        self.assertEqual(s["sham"]["all_four"], 0)


if __name__ == "__main__":
    unittest.main()
