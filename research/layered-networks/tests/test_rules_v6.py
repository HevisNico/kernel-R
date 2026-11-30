"""Campaign v6: unit tests of the Appendix A rules (rules_v6.py) and the draw (draw_v6.py). Pure Python, no simulation.

  python -B tests/test_rules_v6.py
"""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import draw_seeds  # noqa: E402
import draw_v6 as D  # noqa: E402
import rules_v6 as R  # noqa: E402

FIN = dict(status="finished", out_of_range=False)


def run(comparison="held", status="finished", out_of_range=False):
    return dict(status=status, out_of_range=out_of_range, comparison=comparison)


class A3(unittest.TestCase):
    def test_no_stage_d(self):
        self.assertEqual(R.k0_instance(False, None, None), R.NO_PREDICTION)

    def test_ineligible_is_observed(self):
        self.assertEqual(R.k0_instance(True, False, run("refuted")), R.OBSERVED)

    def test_held_and_refuted(self):
        self.assertEqual(R.k0_instance(True, True, run("held")), R.HELD)
        self.assertEqual(R.k0_instance(True, True, run("refuted")), R.REFUTED)

    def test_dates_first(self):
        self.assertEqual(R.k0_instance(True, True, run("refuted", out_of_range=True)), R.PREMISE_VIOLATED)
        self.assertEqual(R.k0_instance(True, True, run(None, "stopped_by_check", True)), R.PREMISE_VIOLATED)

    def test_stopped_by_own_check_in_range_counts_refuted(self):
        self.assertEqual(R.k0_instance(True, True, run(None, "stopped_by_check")), R.REFUTED)

    def test_not_completed(self):
        for n0 in (None, run(None, "timeout"), run(None, "finished")):
            self.assertEqual(R.k0_instance(True, True, n0), R.NOT_COMPLETED)


class A4(unittest.TestCase):
    def k3(self, rounds, room=True, el=True):
        return R.k3_instance(True, el, room, rounds)[0]

    def test_candidates(self):
        self.assertEqual(self.k3({}, room=False), R.NO_ROOM)
        self.assertEqual(self.k3({}, el=False), R.OBSERVED)

    def test_held(self):
        self.assertEqual(self.k3({k: run() for k in ("N1", "N2", "N3")}), R.HELD)

    def test_refuted_prevails_over_out_of_range(self):
        r = {"N1": run(out_of_range=True), "N2": run("refuted"), "N3": run()}
        self.assertEqual(self.k3(r), R.REFUTED)

    def test_stopped_in_range_refutes(self):
        self.assertEqual(self.k3({"N1": run(None, "stopped_by_check"), "N2": run(), "N3": run()}), R.REFUTED)

    def test_out_of_range_letters_not_judged(self):
        r = {"N1": run("refuted", out_of_range=True), "N2": run(), "N3": run()}
        self.assertEqual(self.k3(r), R.PREMISE_VIOLATED)

    def test_missing_round(self):
        self.assertEqual(self.k3({"N1": run(), "N2": run()}), R.NOT_COMPLETED)


class A5(unittest.TestCase):
    def test_words(self):
        self.assertEqual(R.group_word(30, 0, 30), "established")
        self.assertEqual(R.group_word(40, 1, 30), "refuted")
        self.assertEqual(R.group_word(5, 0, 20), "held on 5 instances, not established")
        self.assertEqual(R.group_word(1, 0, 20), "held on one instance")
        self.assertEqual(R.group_word(0, 0, 5), "not established")

    def test_observed_and_flagged_not_counted(self):
        v = R.group_verdict([R.HELD, R.OBSERVED, R.FLAGGED_D4, R.PREMISE_VIOLATED, R.REFUTED], 1)
        self.assertEqual((v["held"], v["refuted"], v["counted"], v["verdict"]), (1, 1, 2, "refuted"))

    def test_all_groups(self):
        self.assertEqual(R.all_groups(dict(NOT1="established", ANDOR3="refuted", XOR3="established")), "refuted")
        self.assertEqual(R.all_groups(dict(NOT1="established", ANDOR3="established", XOR3="established")), "established")
        self.assertEqual(R.all_groups(dict(NOT1="established", ANDOR3="not established", XOR3="established")),
                         "worded per group")

    def test_u(self):
        slot = lambda e: dict(info=dict(pattern=[0, 1]), reads=[dict(layer=1, index=0, emission=e)])
        self.assertEqual(R.u_verdict(dict(status="done", tests=[0], slots=[slot(None)]))[0], R.HELD)
        self.assertEqual(R.u_verdict(dict(status="done", tests=[0], slots=[slot(123)]))[0], R.REFUTED)
        self.assertEqual(R.u_verdict(dict(status="failed: x", tests=[0], slots=[slot(None)]))[0], R.NOT_COMPLETED)
        # an emission refutes U whatever the record's status
        self.assertEqual(R.u_verdict(dict(status="failed: x", tests=[0], slots=[slot(7)]))[0], R.REFUTED)
        self.assertEqual(R.u_verdict(None)[0], R.NOT_COMPLETED)

    def test_s(self):
        rec = lambda e, st="done": dict(status=st, skews=[0], slots=[dict(info=dict(cell="c1_0"),
                                                                           reads=[dict(emission=e)])])
        self.assertEqual(R.s_verdict([("a", rec(None)), ("b", rec(None))])["verdict"], R.HELD)
        self.assertEqual(R.s_verdict([("a", rec(None)), ("b", rec(5))])["verdict"], R.REFUTED)
        # judged on the recorded skew slots whatever the status; the runs that did not finish are listed
        s = R.s_verdict([("a", rec(None)), ("b", rec(None, "timeout"))])
        self.assertEqual((s["verdict"], s["skew_slots"]), (R.HELD, 2))
        self.assertEqual(s["not_finished"], [dict(run="b", status="timeout")])
        self.assertEqual(R.s_verdict([("b", rec(5, "failed: x"))])["verdict"], R.REFUTED)


class A9(unittest.TestCase):
    def test_no_exceedance_changes_nothing(self):
        out = R.d4_effect(0.004, 0.005, [dict(id="a", word=R.HELD, keeps_margin=False)])
        self.assertEqual(out["a"], (R.HELD, False))
        self.assertEqual(R.d4_effect(0.005, 0.005, [dict(id="a", word=R.HELD, keeps_margin=False)])["a"], (R.HELD, False))

    def test_exceedance(self):
        rows = [dict(id="a", word=R.HELD, keeps_margin=True), dict(id="b", word=R.HELD, keeps_margin=False),
                dict(id="c", word=R.REFUTED, keeps_margin=False)]
        out = R.d4_effect(0.006, 0.005, rows)
        self.assertEqual(out["a"], (R.HELD, False))
        self.assertEqual(out["b"], (R.FLAGGED_D4, True))
        self.assertEqual(out["c"], (R.REFUTED, True))          # a refutation stays counted, with the mark


class A10(unittest.TestCase):
    def test_designation(self):
        self.assertEqual(R.u_designation([1, 2, 3], {1: False, 2: True}), ("designated", 2))
        self.assertEqual(R.u_designation([1, 2, 3], {2: True}), ("waiting", [1]))
        self.assertEqual(R.u_designation([1, 2], {1: False, 2: False}), ("no eligible U", None))
        self.assertEqual(R.u_designation([1, 2], {1: False}), ("waiting", [2]))

    def test_deadline_and_no_fallback(self):
        des = ("waiting", [1])
        self.assertEqual(R.u_status(des, lambda s: True, 0, R.U_DEADLINE_S - 1, ["K03"]), "wait")
        self.assertEqual(R.u_status(des, lambda s: True, 0, R.U_DEADLINE_S, ["K03"]), ("U not designated", ["K03"]))
        self.assertEqual(R.u_status(("designated", 2), lambda s: s == 2, 0, 10 ** 9, []), "run U")
        self.assertEqual(R.u_status(("designated", 2), lambda s: False, 0, 0, []), "not this machine")


class A11(unittest.TestCase):
    def test_status(self):
        self.assertEqual(R.zero_noise_status(False, None, "stage D not done")["status"], "not run")
        self.assertFalse(R.zero_noise_status(False, None)["verified"])
        self.assertEqual(R.zero_noise_status(True, True)["status"], "verified")
        self.assertEqual(R.zero_noise_status(True, False)["status"], "failed")

    def test_rehearsal2(self):
        ok = R.zero_noise_status(True, True)
        self.assertEqual(R.rehearsal2_outcome(False, 8, 3, ok)["outcome"], "conclusive")
        self.assertEqual(R.rehearsal2_outcome(True, 30, 9, ok)["outcome"], "new freeze")
        self.assertEqual(R.rehearsal2_outcome(False, 7, 3, ok)["outcome"], "not conclusive")
        self.assertEqual(R.rehearsal2_outcome(False, 8, 2, ok)["outcome"], "not conclusive")
        self.assertEqual(R.rehearsal2_outcome(False, 8, 3, R.zero_noise_status(False, None))["outcome"], "not conclusive")
        self.assertEqual(R.rehearsal2_outcome(False, 8, 3, R.zero_noise_status(True, False))["outcome"], "new freeze")


class A12(unittest.TestCase):
    def test_machine_failure_removes_held_only(self):
        rows = [dict(id="a", machine="K01", level="K0", word=R.HELD), dict(id="b", machine="K01", level="K0", word=R.REFUTED),
                dict(id="c", machine="K02", level="K0", word=R.HELD)]
        out, g = R.apply_checks(rows, {"K01": True}, False)
        self.assertEqual([r["word"] for r in out][1:], [R.REFUTED, R.HELD])
        self.assertNotEqual(out[0]["word"], R.HELD)
        self.assertFalse(g)

    def test_global_failure(self):
        v = R.group_verdict([R.HELD] * 40, 30)
        self.assertEqual(R.final_group_verdict(v, True)["verdict"], "not established")
        v = R.group_verdict([R.HELD] * 40 + [R.REFUTED], 30)
        self.assertEqual(R.final_group_verdict(v, True)["verdict"], "refuted")   # a refutation stays


class A7(unittest.TestCase):
    EX = dict(format=D.EXCLUDED_FORMAT, seeds=[10000, 27735, 88529, 277351, 885290])

    def exb(self, seeds=None):
        return D.canon(dict(self.EX, seeds=sorted(seeds if seeds is not None else self.EX["seeds"])))

    def test_formula_identical_to_draw_seeds(self):
        """With a 64-hex prefix in the beacon's place and the label in the round's, draw_core gives draw_seeds.draw."""
        beacon, rnd = "ab" * 32, 7
        exs = [12345, 99999]
        exc = dict(seeds=exs, seeds_sha256=hashlib.sha256(draw_seeds.canon(sorted(exs))).hexdigest(), count=len(exs))
        old = draw_seeds.draw(beacon, rnd, exc, dict(NOT1=60, ANDOR3=32, XOR3=53))["groups"]
        new, _ = D.draw_core(beacon, str(rnd), set(exs), dict(NOT1=60, ANDOR3=32, XOR3=53))
        self.assertEqual(old, new)

    def test_sizes_split_audit(self):
        c = "1" * 40
        r = D.draw("campaign", c, self.exb())
        self.assertEqual(len(D.MACHINES), 15)
        self.assertEqual({g: len(v) for g, v in r["groups"].items()}, dict(NOT1=60, ANDOR3=39, XOR3=69))
        self.assertEqual([len(r["machines"][m]["NOT1"]["seeds"]) for m in D.MACHINES], [4] * 15)
        andor = [len(r["machines"][m]["ANDOR3"]["seeds"]) for m in D.MACHINES]
        self.assertEqual(andor, [3] * 9 + [2] * 6)
        xor = [len(r["machines"][m]["XOR3"]["seeds"]) for m in D.MACHINES]
        self.assertEqual(xor, [5] * 3 + [4] * 6 + [5] * 6)
        self.assertEqual({g: len(v) for g, v in r["d4_audit"].items()}, dict(NOT1=10, ANDOR3=6, XOR3=11))
        self.assertEqual(r["d4_audit"]["XOR3"][0], r["groups"]["XOR3"][5])
        self.assertIsNone(r["zero_noise_case"])

    def test_sizes_follow_the_rule(self):
        import sizes_v6
        s = sizes_v6.sizes()
        self.assertEqual({g: v["size"] for g, v in s.items()}, D.SIZES["campaign"])
        self.assertEqual((s["ANDOR3"]["rule_N"], s["XOR3"]["rule_N"], s["NOT1"]["rule_N"]), (39, 69, 47))
        self.assertTrue(all(v["p_at_size"] <= 0.05 and (v["fixed_above_rule"] or v["p_at_rule_N_minus_1"] > 0.05)
                            for v in s.values()))
        self.assertTrue(sizes_v6.check_old())

    def test_rehearsal2(self):
        r = D.draw("rehearsal2", "2" * 40, self.exb())
        self.assertEqual([m for m in D.MACHINES if "NOT1" in r["machines"][m]], list(D.MACHINES[:6]))
        self.assertEqual([m for m in D.MACHINES if "ANDOR3" in r["machines"][m]], list(D.MACHINES[6:12]))
        self.assertEqual([len(r["machines"][m]["XOR3"]["seeds"]) for m in D.MACHINES], [2] * 12 + [3, 3, 2])
        self.assertEqual(r["zero_noise_case"], dict(group="XOR3", seed=r["groups"]["XOR3"][0], machine="K13"))
        self.assertEqual({g: len(v) for g, v in r["d4_audit"].items()}, dict(NOT1=1, ANDOR3=1, XOR3=5))

    def test_exclusion(self):
        c = "3" * 40
        first = D.draw("rehearsal2", c, self.exb())["groups"]["NOT1"][0]
        again = D.draw("rehearsal2", c, self.exb(self.EX["seeds"] + [first]))["groups"]["NOT1"]
        self.assertNotIn(first, again)
        noise = D.draw("rehearsal2", c, self.exb(self.EX["seeds"] + [10 * first + 3]))["groups"]["NOT1"]
        self.assertNotIn(first, noise)
        allseeds = [s for v in D.draw("campaign", c, self.exb())["groups"].values() for s in v]
        self.assertEqual(len(allseeds), len(set(allseeds)))
        self.assertTrue(all(10000 <= s <= 99999 for s in allseeds))

    def test_labels_differ(self):
        c = "4" * 40
        self.assertNotEqual(D.draw("rehearsal2", c, self.exb())["groups"]["NOT1"],
                            D.draw("campaign", c, self.exb())["groups"]["NOT1"][:6])

    def test_refusals(self):
        with self.assertRaises(SystemExit):
            D.draw("campaign", "abc", self.exb())
        with self.assertRaises(SystemExit):
            D.draw("campaign", "5" * 40, D.canon(dict(format="x", seeds=[])))
        with self.assertRaises(SystemExit):
            D.draw("campaign", "5" * 40, D.canon(dict(format=D.EXCLUDED_FORMAT, seeds=[3, 2])))

    def test_check_on_a_repository(self):
        with tempfile.TemporaryDirectory() as t:
            g = lambda *a: subprocess.run(["git", "-C", t, *a], capture_output=True, text=True, check=True).stdout.strip()
            g("init", "-q")
            g("config", "user.email", "none")
            g("config", "user.name", "test")
            p = Path(t) / D.EXCLUDED_PATH["rehearsal2"]
            p.parent.mkdir(parents=True)
            p.write_bytes(self.exb())
            g("add", ".")
            g("commit", "-q", "-m", "seed commit")
            seed = g("rev-parse", "HEAD")
            (Path(t) / D.DRAW_PATH["rehearsal2"]).write_bytes(D.canon(D.draw("rehearsal2", seed, self.exb())))
            g("add", ".")
            g("commit", "-q", "-m", "draw")
            ok, why = D.check("rehearsal2", t, seed, g("rev-parse", "HEAD"))
            self.assertTrue(ok, why)
            # a list changed after the seed commit is not the one read
            p.write_bytes(self.exb(self.EX["seeds"] + [11111]))
            r = D.draw("rehearsal2", seed, p.read_bytes())
            (Path(t) / D.DRAW_PATH["rehearsal2"]).write_bytes(D.canon(r))
            g("add", ".")
            g("commit", "-q", "-m", "tampered")
            ok, why = D.check("rehearsal2", t, seed, g("rev-parse", "HEAD"))
            self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main(verbosity=1)
