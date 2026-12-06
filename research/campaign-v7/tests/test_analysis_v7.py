"""Campaign v7: unit tests of the two-arm analysis rules (analysis_v7.py, draft Appendix C). Pure Python, no simulation.

  python -B tests/test_analysis_v7.py
"""
from fractions import Fraction
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analysis_v7 as A  # noqa: E402

LESSONS = [dict(layer=1, cell=0, group=0, round=j, slot=10 + j) for j in range(3)] + \
          [dict(layer=3, cell=0, group=0, round=j, slot=20 + j) for j in range(2)]
TESTS = {"0": 30, "1": 31, "2": 32, "3": 33}


def run(diffs=(), step="done", status="done", outside=(), own=False, why=None):
    return dict(step=step, record_status=status, own_check=own, outside=list(outside), why=why,
                diffs=None if diffs is None else list(diffs), lessons=LESSONS, tests=TESTS)


def arm(seal=True, eligible=True, room=True, refused=(), runs=None, checks=()):
    return dict(seal=seal, eligible=eligible, room=room, trim_refused=list(refused), chain_cause=None if seal else "D_x failed",
                runs=runs if runs is not None else {n: run() for n in A.RUNS}, checks=list(checks))


LETTER = dict(what="letter", key="1/0/0", position=1, predicted="F", observed="s")
LETTER_TOP = dict(what="letter", key="3/0/0", position=0, predicted="s", observed="F")
CELL_LOW = dict(what="cell", pattern="2", cell="c1_0", predicted=True, observed=False)
CELL_TOP = dict(what="cell", pattern="1", cell="c3_0", predicted=True, observed=False)
OUT = dict(what="output", pattern="1", predicted=True, observed=False)


class Categories(unittest.TestCase):
    def test_holds(self):
        self.assertEqual(A.category(arm(), "selftrim"), (None, None))
        self.assertTrue(A.holds(arm(), "sham"))

    def test_order(self):
        self.assertEqual(A.category(arm(eligible=False, room=False), "sham")[0], "not eligible")
        self.assertEqual(A.category(arm(room=False), "sham")[0], "no room at K3")
        self.assertEqual(A.category(arm(refused=["c1_0/g0: k outside"]), "selftrim")[0], "trim not applicable")
        self.assertEqual(A.category(arm(refused=["x"]), "sham"), (None, None))             # sham: not a trim
        self.assertEqual(A.category(arm(seal=False), "sham")[0], "stage D failed")
        runs = {n: run() for n in A.RUNS}
        runs["N3"] = run(None, step="rerun audit failed", status=None, why="attempt 1: x: bytes differ")
        runs["N1"] = run([LETTER])
        self.assertEqual(A.category(arm(runs=runs), "sham")[0], "rerun audit failed")     # category order wins
        runs["N2"] = run(None, step="interrupted beyond the D-5 limit", status=None)
        self.assertEqual(A.category(arm(runs=runs), "sham")[0], "interrupted beyond the D-5 limit")
        runs["N2"] = run()
        runs["N3"] = run()
        c, d = A.category(arm(runs=runs), "sham")
        self.assertEqual((c, d["round"], d["detail"]["slot"]), ("differs", "N1", 11))
        runs["N2"] = run(outside=[dict(port="c1_0/2", slot=12, round="N2")])
        c, d = A.category(arm(runs=runs), "sham")
        self.assertEqual((c, d["detail"]["port"]), ("arrival out of range", "c1_0/2"))
        runs["N0"] = run(None, step="failed", status="failed: own", own=True)
        self.assertEqual(A.category(arm(runs=runs), "sham")[0], "stopped by its own check")
        runs["N0"] = run(None, step="timeout", status=None)
        self.assertEqual(A.category(arm(runs=runs), "sham")[0], "timeout")
        runs["N0"] = run(None, step="failed", status="failed: ngspice")
        self.assertEqual(A.category(arm(runs=runs), "sham")[0], "simulator failure")
        self.assertEqual(A.category(arm(checks=["boundary"]), "selftrim")[0], "check failed")
        runs = {n: run() for n in A.RUNS}
        runs["N2"] = run(None, step="missing", status=None)
        self.assertEqual(A.category(arm(runs=runs), "sham"), ("check failed", dict(round="N2", detail="run not started")))

    def test_levels_and_conformity(self):
        runs = {n: run() for n in A.RUNS}
        runs["N2"] = run([LETTER])
        a = arm(runs=runs)
        self.assertTrue(A.holds_k0(a, "sham"))
        self.assertFalse(A.holds_k3(a, "sham"))
        self.assertFalse(A.conforms(a))
        nr = arm(room=False)
        self.assertFalse(A.holds(nr, "sham"))
        self.assertTrue(A.conforms(nr))                 # room not required for conformity
        self.assertFalse(A.holds_k3(nr, "sham"))
        self.assertFalse(A.conforms(arm(eligible=False)))


class TrimLean(unittest.TestCase):
    """A.6 after stage D, on hand-made sealed lean cells (threshold 100 000)."""

    def cell(self, name, gate, help_, g1, g2, dose, maxw, te=10, tr=10):
        lc = dict(gate=gate, help=help_, gain={"1": g1, "2": g2}, dose=dose, threshold=100000, maxWrites=maxw,
                  rail=1000000, trainError=tr, testError=te)
        return dict(cell=name, measured=True, lean_cell=dict(K0=lc, K3=lc))

    def plan(self, *cells):
        return dict(writes=[dict(group=f"{c}/g0") for c in cells])

    def test_good_cell_passes(self):
        pred = dict(cells=[self.cell("c2_0", "copy", 0, 20000, 0, 30000, 4)])      # stop 3 <= 4, start 80 000 below
        self.assertEqual(A.trim_lean_conditions(pred, self.plan("c2_0")), [])

    def test_stop_above_max_writes(self):
        pred = dict(cells=[self.cell("c2_0", "copy", 0, 20000, 0, 30000, 2)])
        r = A.trim_lean_conditions(pred, self.plan("c2_0"))
        self.assertTrue(any("stop above maxWrites" in x for x in r), r)
        r = A.trim_lean_conditions(pred, self.plan("c3_0"))                     # skipped write: judged too (A.5)
        self.assertTrue(any("stop above maxWrites" in x for x in r), r)
        self.assertEqual(A.trim_lean_conditions(pred, dict(writes=[])), r)

    def test_post_trim_start_near_threshold_not_judged(self):
        # a stop-1 group after a centred trim sits about T steps below the threshold: not a condition here (the
        # crossing case s* < T is a controller refusal before any write)
        pred = dict(cells=[self.cell("c2_0", "copy", 0, 85000, 0, 30000, 4)])
        self.assertEqual(A.trim_lean_conditions(pred, self.plan("c2_0")), [])

    def test_both_single_port_silent(self):
        # both cell: each port alone must stay silent; a port gain this high fires alone after its writes
        pred = dict(cells=[self.cell("c1_0", "both", 0, 90000, -40000, 10000, 4)])   # stop 3; port 1 alone 120 000
        r = A.trim_lean_conditions(pred, self.plan("c1_0"))
        self.assertTrue(any("equal split breaks silent mask (1,)" in x for x in r), r)
        r = A.trim_lean_conditions(pred, dict(writes=[]))                       # no write: no split to judge
        self.assertFalse(any("equal split" in x for x in r), r)


class Statistics(unittest.TestCase):
    def test_mcnemar(self):
        self.assertIsNone(A.mcnemar_one_sided(0, 0))
        self.assertEqual(A.mcnemar_one_sided(5, 0), Fraction(1, 32))
        self.assertEqual(A.mcnemar_one_sided(4, 0), Fraction(1, 16))
        self.assertEqual(A.mcnemar_one_sided(7, 1), Fraction(9, 256))
        for b, c in ((3, 4), (10, 2), (1, 9)):
            low = sum(math.comb(b + c, i) for i in range(b))
            self.assertEqual(A.mcnemar_one_sided(b, c) + Fraction(low, 2 ** (b + c)), 1)

    def test_paired_result_words(self):
        self.assertEqual(A.paired([(True, True)])["mcnemar_one_sided"]["result"], "not defined")
        self.assertEqual(A.paired([(True, False)] * 5)["mcnemar_one_sided"]["result"], "significant")
        self.assertEqual(A.paired([(True, False)] * 4)["mcnemar_one_sided"]["result"], "not significant")

    def test_clopper_pearson(self):
        self.assertAlmostEqual(A.clopper_pearson_upper(0, 60), 1 - 0.05 ** (1 / 60))
        self.assertAlmostEqual(A.clopper_pearson_upper(0, 60), 0.0487, places=4)
        u = A.clopper_pearson_upper(3, 60)
        cdf = sum(math.comb(60, i) * u ** i * (1 - u) ** (60 - i) for i in range(4))
        self.assertAlmostEqual(cdf, 0.05, places=9)
        self.assertEqual(A.clopper_pearson_upper(60, 60), 1.0)


class LettersVsOutputs(unittest.TestCase):
    def cls(self, diffs):
        return A.letter_class(run(diffs), "c3_0")

    def test_classes(self):
        self.assertEqual(self.cls([])["cls"], A.LETTER_CLASSES[0])
        self.assertEqual(self.cls([LETTER])["cls"], A.LETTER_CLASSES[1])
        self.assertEqual(self.cls([CELL_LOW])["cls"], A.LETTER_CLASSES[2])
        self.assertEqual(self.cls([CELL_LOW])["first_cell_bit"], dict(slot=32, pattern="2", cell="c1_0"))   # class 3 too
        self.assertNotIn("first_cell_bit", self.cls([LETTER]))
        self.assertEqual(self.cls([LETTER, CELL_LOW])["cls"], A.LETTER_CLASSES[2])
        self.assertEqual(self.cls([LETTER, OUT, CELL_TOP])["cls"], A.LETTER_CLASSES[3])
        r = self.cls([OUT, CELL_TOP, CELL_LOW])
        self.assertEqual(r["cls"], A.LETTER_CLASSES[4])
        self.assertEqual(r["first_cell_bit"], dict(slot=31, pattern="1", cell="c3_0"))
        self.assertEqual(self.cls([dict(what="skew", slot=40, cell="c1_0", predicted=False, observed=True)])["cls"],
                         A.LETTER_CLASSES[0])

    def test_first_letter_and_direction(self):
        r = self.cls([LETTER_TOP, LETTER])
        self.assertEqual(r["first_letter"], dict(layer=1, cell="c1_0", group=0, index=1, slot=11,
                                                 direction="sealed F observed s"))
        r = self.cls([LETTER_TOP])
        self.assertEqual(r["first_letter"]["direction"], "sealed s observed F")
        self.assertEqual(r["first_letter"]["slot"], 20)

    def test_table_by_room(self):
        runs = {n: run() for n in A.RUNS}
        runs["N1"] = run([LETTER])
        facts = {1: dict(selftrim=arm(runs=runs), sham=arm(room=False, runs=dict(runs, N2=run([OUT, CELL_TOP])))),
                 2: dict(selftrim=arm(eligible=False), sham=arm(seal=False))}
        t = A.letters_vs_outputs(facts, "c3_0")
        self.assertEqual(t["selftrim"]["table"]["room at K3"][A.LETTER_CLASSES[1]], 1)
        self.assertEqual(sum(t["selftrim"]["table"]["room at K3"].values()), 4)
        self.assertEqual(sum(t["selftrim"]["table"]["no room at K3"].values()), 0)
        self.assertEqual(t["sham"]["table"]["no room at K3"][A.LETTER_CLASSES[4]], 1)
        self.assertEqual(len(t["sham"]["deviating"]), 2)


class Whole(unittest.TestCase):
    def test_sixty(self):
        facts = {}
        for s in range(60):
            st = arm()
            sh = arm(room=s >= 55) if s % 2 else arm()
            facts[s] = dict(selftrim=st, sham=sh)
        facts[0]["selftrim"] = arm(refused=["c2_0/g0: crossing outside"])
        r = A.analyse_facts(facts)
        self.assertEqual(r["primary"]["held"], dict(selftrim=59, sham=33))
        self.assertEqual(r["primary"]["claim"], "not established")
        self.assertEqual(r["primary"]["table"], dict(both=32, trim_only=27, sham_only=1, neither=0))
        self.assertEqual(r["categories"]["selftrim"]["trim not applicable"], 1)
        self.assertEqual(r["categories"]["sham"]["no room at K3"], 27)
        self.assertAlmostEqual(r["primary"]["clopper_pearson_upper_95"], A.clopper_pearson_upper(1, 60))
        self.assertEqual(r["conformity"]["table"]["both"], 60)          # C.4.1 does not ask for the trim to apply
        self.assertEqual(r["restricted"]["K3"]["seeds"], 33)

    def test_naive_and_budget_wired(self):
        obs = dict(words={"1/0/0": "sF"}, cells={"1": {"c3_0": True}})
        runs = {n: dict(run(), obs=obs) for n in A.RUNS}
        lc = dict(gate="copy", help=0, gain={"1": 0, "2": 0}, dose=1000, threshold=100000, maxWrites=4, rail=10 ** 6,
                  trainError=10, testError=10)
        cells = [dict(cell="c3_0", measured=True, lean_cell=dict(K0=lc, K3=lc))]
        facts = {1: dict(selftrim=dict(arm(runs=runs), sealed_cells=cells),
                         sham=dict(arm(runs=runs), sealed_cells=cells, sealed_prediction=obs))}
        r = A.analyse_facts(facts, n_pairs=1)
        self.assertEqual(r["naive_predictors"]["untrimmed seal"]["selftrim"]["K3"]["letter_accuracy"], 1.0)
        self.assertIsInstance(r["budget"], str)
        r = A.analyse_facts(facts, n_pairs=1, eps_steps="0.05", tau_steps="1/64")
        self.assertTrue(r["budget"]["1"]["sham"][0]["guarded"])

    def test_all_held(self):
        r = A.analyse_facts({s: dict(selftrim=arm(), sham=arm(room=False)) for s in range(60)})
        self.assertEqual(r["primary"]["claim"], "established")
        self.assertEqual(r["primary"]["mcnemar_one_sided"]["result"], "significant")

    def test_missing_seed_is_a_failure(self):
        facts = {s: dict(selftrim=arm(), sham=arm()) for s in range(59)}
        facts[99] = {a: dict(seal=False, chain_cause="no records", runs={}, checks=["no records"]) for a in A.ARMS}
        r = A.analyse_facts(facts)
        self.assertEqual(r["primary"]["held"]["selftrim"], 59)
        self.assertEqual(r["rows"]["99"]["selftrim"]["category"], "stage D failed")


if __name__ == "__main__":
    unittest.main()
