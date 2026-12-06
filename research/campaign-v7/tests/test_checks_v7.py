"""Campaign v7: the analysis's global and per-arm checks (checks_v7.py, draft C.10), the D4 rule (C.7), the controls
U and S (B.1), the calibration cost (A.9) and the placeholder inputs of the budget and the nominal predictor (C.5,
D.2). No simulation.

  python -B tests/test_checks_v7.py
"""
from fractions import Fraction
import hashlib
import re
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analysis_v7 as A  # noqa: E402
import checks_v7 as K  # noqa: E402
import draw_v7 as D  # noqa: E402

ROUND = {"randomness": "b22aad4794f7451896f7a371aa46106fd84d919f3f569acd5b2fddf1d1440af3", "round": 1000000,
         "signature": "83ad29e4c409f9470fc2ef02f90214df49e02b441a1a241a82d622d9f608ef98fd8b11a029f1bee9d9e83b45088abe72"}
PUSH = "2023-09-27T08:19:24Z"


def ok_verify(chain, rnd):
    return dict(ok=True)


class Src:
    """A stand-in source (checks_v7's interface)."""

    def __init__(self, machine, rec, rc=None, pf=None, pairs=None, top="."):
        self.machine, self.rec, self.rc, self.pf, self._pairs, self.top = machine, rec, rc, pf, pairs or {}, Path(top)

    def record(self):
        return self.rec

    def record_commit(self):
        return self.rc

    def preflight_bytes(self):
        return self.pf

    def pairs(self):
        return self._pairs


def reruns(status="done", attempts=1, audited=True, audit_ok=True, moved=True, found=True):
    atts = [dict(attempt=k, status="interrupted", found_at="t" if found else None, rerun_at="t",
                 moved_to=[f"selftrim/N1.interrupted{k}"] if moved else [], log=None) for k in range(1, attempts + 1)]
    r = dict(rerun=attempts, attempts=atts)
    if audited:
        r.update(audited="t", audit_ok=audit_ok)
    return dict(steps={"N1_selftrim": dict(status=status)}, reruns={"N1_selftrim": r})


class Reruns(unittest.TestCase):
    def test_ok_and_failures(self):
        with tempfile.TemporaryDirectory() as t:
            pd = Path(t)
            for k in (1, 2, 3, 4):
                (pd / "selftrim" / f"N1.interrupted{k}").mkdir(parents=True)
            self.assertEqual(K.reruns_problems(pd, reruns()), dict(selftrim=[], sham=[]))
            self.assertEqual(K.reruns_problems(pd, reruns(attempts=3))["selftrim"], [])
            p = K.reruns_problems(pd, reruns(attempts=4))["selftrim"]
            self.assertTrue(any("4 attempts" in x for x in p), p)                       # at most three
            p = K.reruns_problems(pd, reruns(audited=False))["selftrim"]
            self.assertTrue(any("without its prefix audit" in x for x in p), p)
            p = K.reruns_problems(pd, reruns(status="failed", audited=False))["selftrim"]
            self.assertTrue(any("finished (failed) without" in x for x in p), p)        # a failed final attempt too
            p = K.reruns_problems(pd, reruns(audit_ok=False))["selftrim"]
            self.assertTrue(any("not recorded as 'rerun audit failed'" in x for x in p), p)
            self.assertEqual(K.reruns_problems(pd, reruns(status="rerun audit failed", audit_ok=False))["selftrim"], [])
            p = K.reruns_problems(pd, reruns(found=False))["selftrim"]
            self.assertTrue(any("not a platform interruption" in x for x in p), p)
            st = reruns()
            st["reruns"]["N1_selftrim"]["attempts"][0]["moved_to"] = ["selftrim/N1.interrupted9"]
            p = K.reruns_problems(pd, st)
            self.assertTrue(any("not published" in x for x in p["selftrim"]), p)
            self.assertEqual(p["sham"], [])                                              # an arm's step: that arm only
            st = dict(steps={"calib": dict(status="done")},
                      reruns={"calib": dict(rerun=1, attempts=[dict(attempt=1, status="interrupted", found_at="t",
                                                                    rerun_at="t", moved_to=["calib.interrupted1"])])})
            p = K.reruns_problems(pd, st)
            self.assertTrue(p["selftrim"] and p["sham"])                                 # a shared step: both arms


class Order(unittest.TestCase):
    def test_runs_after_the_record_commit(self):
        st = dict(steps={"N0_sham": dict(started="2026-12-04T03:00:00Z"), "N1_selftrim": dict(started="2026-12-04T05:00:00Z"),
                         "D_selftrim": dict(started="2026-12-04T01:00:00Z")})
        p = K.order_problems(st, "2026-12-04T04:00:00+00:00")
        self.assertEqual(p["selftrim"], [])                                              # stage D is before, by design
        self.assertTrue(p["sham"] and "N0_sham" in p["sham"][0])
        self.assertTrue(K.order_problems(st, None)["sham"])


class Text(unittest.TestCase):
    FROZEN = "A value ⟨P-23⟩ and ⟨P-1a: eps⟩; switch [OPEN D-13]: two threads.\nStatus [SET not run].\nEnd.\n"
    # an excerpt in the draft's own form: a [SET ...] title and status line, marker names in backticks, a span over
    # two lines
    EXCERPT = ("# Campaign v7: predictions [SET (DRAFT)]\n\n[SET **Status: draft, not frozen.**] Every value written "
               "`⟨P-n⟩` is a placeholder;\nevery `[OPEN D-n]` is a decision, and a status reads `[SET …]`.\n"
               "- **Fallback**: by a criterion fixed now ⟨P-27: criterion, e.g. η_K3 below a\n  stated fraction⟩, "
               "under D-13 [OPEN D-13: two threads or one].\n")

    @staticmethod
    def texts(main, other=""):
        return {n: (main if n.endswith("PREDICTION.md") else other + n) for n in K.TEXT_FILES}

    @staticmethod
    def filled(text):
        """TEXT with every span's content replaced (inline code kept as is)."""
        return re.sub(K.CODE.pattern + "|" + K.PLACEHOLDER.pattern,
                      lambda m: m.group() if m.group().startswith("`") else "filled ⟨x⟩ [y]\n`z`", text)

    def test_only_inside_placeholders(self):
        fr = self.texts(self.FROZEN)
        pin = K.text_manifest(fr)[1]
        good = "A value 0.98 ± 0.01 and 0.012 steps; switch adopted: two threads.\nStatus done (file X, commit Y).\nEnd.\n"
        self.assertEqual(K.text_check(fr, self.texts(good), pin), (True, []))
        ok, p = K.text_check(fr, self.texts(good.replace("End.", "The end.")), pin)
        self.assertFalse(ok)
        self.assertIn("differs outside the placeholders", p[0])
        ok, p = K.text_check(self.texts(self.FROZEN + " "), self.texts(good), pin)
        self.assertEqual((ok, p), (False, ["the frozen text is not the pinned one (manifest sha256)"]))
        ok, p = K.text_check({n: t for n, t in fr.items() if "APPENDIX_E" not in n}, self.texts(good), pin)
        self.assertFalse(ok)                                                             # a file missing
        self.assertEqual(K.text_check({}, {}, None)[0], None)                             # not pinned: not checked

    def test_manifest_is_sha256sum_of_the_six_files(self):
        self.assertEqual([n.rsplit("/", 1)[-1] for n in K.TEXT_FILES],
                         ["PREDICTION.md", "APPENDIX_A_CALIBRATION.md", "APPENDIX_B_NETWORK.md", "APPENDIX_C_RULES.md",
                          "APPENDIX_D_BUDGET.md", "APPENDIX_E_DRAW.md"])                 # not OPEN_ITEMS.md
        fr = self.texts("p", "x")
        m, pin = K.text_manifest(fr)
        self.assertEqual(m.splitlines()[0], hashlib.sha256(b"p").hexdigest() + "  PREDICTION.md")
        self.assertEqual(pin, hashlib.sha256(m.encode()).hexdigest())
        self.assertNotEqual(K.text_manifest(dict(fr, **{K.TEXT_FILES[1]: "y"}))[1], pin)

    def test_backticked_names_are_literal_and_set_spans_are_spans(self):
        fr = self.texts(self.EXCERPT)
        pin = K.text_manifest(fr)[1]
        self.assertEqual(K.text_pattern(self.EXCERPT)[1], [])
        self.assertEqual(len(re.findall(r"\(\.\*\?\)", K.text_pattern(self.EXCERPT)[0])), 4)
        done = (self.EXCERPT.replace("[SET (DRAFT)]", "").replace("[SET **Status: draft, not frozen.**]", "Frozen.")
                .replace("⟨P-27: criterion, e.g. η_K3 below a\n  stated fraction⟩", "0.1 of the slack")
                .replace("[OPEN D-13: two threads or one]", "two threads"))
        self.assertEqual(K.text_check(fr, self.texts(done), pin), (True, []))
        ok, _ = K.text_check(fr, self.texts(done.replace("`[OPEN D-n]`", "`[OPEN D-7]`")), pin)
        self.assertFalse(ok)                                                             # a backticked name is literal
        for bad in ("a [SET x ⟨P-2⟩ y] z", "a [SET x [SET y] z] w", "a ⟨P-2 open", "a [OPEN D-1 x [y] z]"):
            self.assertTrue(K.text_pattern(bad)[1], bad)                                 # malformed: reported
            ok, p = K.text_check(self.texts(bad), self.texts(bad), K.text_manifest(self.texts(bad))[1])
            self.assertFalse(ok, bad)

    def test_real_draft(self):
        """The plan branch's committed draft (45267a2b, else the fetched research/campaign-v7-plan tip; skipped when
        neither is in this clone): against itself with every span's content replaced it passes; one character changed
        outside any span fails."""
        import subprocess
        root = Path(__file__).resolve().parents[3]
        show = lambda c, n: subprocess.run(["git", "show", f"{c}:{n}"], cwd=root, capture_output=True, text=True)
        for commit in ("45267a2b", "origin/research/campaign-v7-plan", "refs/remotes/origin/research/campaign-v7-plan"):
            if show(commit, K.TEXT_FILES[0]).returncode == 0:
                break
        else:
            self.skipTest("the plan branch's draft is not in this clone (git fetch origin research/campaign-v7-plan)")
        fr = {n: show(commit, n).stdout for n in K.TEXT_FILES}
        pin = K.text_manifest(fr)[1]
        for n in K.TEXT_FILES:
            self.assertEqual(K.text_pattern(fr[n])[1], [], n)
        self.assertEqual(K.text_check(fr, fr, pin), (True, []))
        done = {n: self.filled(t) for n, t in fr.items()}
        self.assertNotEqual(done, fr)
        self.assertEqual(K.text_check(fr, done, pin), (True, []))
        for n in K.TEXT_FILES:                                                           # one character outside a span
            t = done[n]
            k = t.index("\n", len(t) // 2) - 1
            while t[k] in "⟩]`":
                k -= 1
            ok, p = K.text_check(fr, dict(done, **{n: t[:k] + ("#" if t[k] != "#" else "%") + t[k + 1:]}), pin)
            self.assertEqual((ok, len(p)), (False, 1), n)

    def test_frozen_and_completed_read_at_their_commits(self):
        import os
        import subprocess
        os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        g = lambda *a, cwd: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
        with tempfile.TemporaryDirectory() as t:
            c = Path(t)
            g("init", "-q", ".", cwd=c)
            (c / "research/campaign-v7").mkdir(parents=True)
            fr = self.texts(self.FROZEN)
            for n, x in fr.items():
                (c / n).write_text(x)
            (c / "research/campaign-v7/OPEN_ITEMS.md").write_text("not part of the frozen text\n")
            g("add", "-A", cwd=c)
            g("commit", "-q", "-m", "frozen", cwd=c)
            frozen = g("rev-parse", "HEAD", cwd=c)
            name = K.TEXT_FILES[0]
            (c / name).write_text(self.FROZEN.replace("⟨P-23⟩", "0.97").replace("[SET not run]", "done"))
            (c / "research/campaign-v7/OPEN_ITEMS.md").write_text("closed\n")
            g("commit", "-q", "-am", "completed", cwd=c)
            done = g("rev-parse", "HEAD", cwd=c)
            pin = K.text_manifest(fr)[1]
            self.assertEqual(K.text_check(*A.texts(c, frozen, done, pin)), (True, []))
            ok, p = K.text_check(*A.texts(c, frozen, None, pin))
            self.assertFalse(ok)                                                        # no completed text given
            self.assertEqual(A.texts(c, None, done, pin), ({}, {}, pin))                # frozen commit not pinned


class Freeze3(unittest.TestCase):
    """The third cross-check: draw source, exclusion pin, one code HEAD, record modes."""

    class Src:
        def __init__(self, machine, mode="campaign", head="a" * 40):
            self.machine, self.mode, self.head = machine, mode, head

        def record(self):
            return {} if self.mode is None else dict(mode=self.mode)

        def preflight_bytes(self):
            return None if self.head is None else json.dumps(dict(items={"code.freeze": dict(got=self.head)})).encode()

    def test_draw_source(self):
        import beacon_chain
        ph = dict(freeze_commit="f" * 40, rehearsal_P12=dict(source=D.COMMIT_SOURCE))
        beacon = dict(beacon=dict(chain_hash=beacon_chain.CHAIN_HASH))
        commit = dict(seed_commit="f" * 40)
        self.assertEqual(K.draw_source_problems(beacon, "campaign", ph), [])
        self.assertIn("commit-hash", K.draw_source_problems(commit, "campaign", ph)[0])     # campaign: drand only
        self.assertTrue(K.draw_source_problems(dict(beacon=dict(chain_hash="x")), "campaign", ph))
        self.assertEqual(K.draw_source_problems(commit, "test", ph), [])                    # rehearsal, freeze, P-12
        self.assertIn("not the freeze commit", K.draw_source_problems(dict(seed_commit="e" * 40), "test", ph)[0])
        ph2 = dict(ph, rehearsal_P12=dict(source=D.DRAND_SOURCE))
        self.assertIn("P-12 names", K.draw_source_problems(commit, "test", ph2)[0])
        self.assertEqual(K.draw_source_problems(beacon, "test", ph2), [])
        self.assertIn("P-12 names", K.draw_source_problems(beacon, "test", ph)[0])

    def test_exclusion_pin(self):
        b = b'{"seeds": [1]}'
        self.assertIsNone(K.exclusion_check(b, {})[0])
        self.assertEqual(K.exclusion_check(b, dict(exclusion_sha256_P21=K.sha_bytes(b))), (True, []))
        self.assertFalse(K.exclusion_check(b + b" ", dict(exclusion_sha256_P21=K.sha_bytes(b)))[0])
        self.assertFalse(K.exclusion_check(None, dict(exclusion_sha256_P21=K.sha_bytes(b)))[0])

    def test_one_code_head_and_its_placeholders(self):
        ph = dict(x=1)
        at = lambda head: dict(x=1) if head == "a" * 40 else None
        self.assertEqual(K.code_check([self.Src("K01"), self.Src("K02")], ph, at), (True, []))
        self.assertIn("different code HEADs", K.code_check([self.Src("K01"), self.Src("K02", head="b" * 40)], ph, at)[1][0])
        self.assertIn("no recorded code HEAD", K.code_check([self.Src("K01", head=None)], ph, at)[1][0])
        self.assertIn("not the one at the code HEAD", K.code_check([self.Src("K01")], dict(x=2), at)[1][0])
        self.assertIn("not readable", K.code_check([self.Src("K01", head="c" * 40)], ph, at)[1][0])

    def test_record_modes(self):
        self.assertEqual(K.modes_check([self.Src("K01"), self.Src("K02")], None), (True, []))
        self.assertFalse(K.modes_check([self.Src("K01"), self.Src("K02", mode="test")], None)[0])   # mixed
        self.assertFalse(K.modes_check([self.Src("K01", mode=None)], None)[0])                      # missing
        self.assertFalse(K.modes_check([self.Src("K01")], "test")[0])                               # not the given
        self.assertEqual(A.record_mode([self.Src("K01"), self.Src("K02", mode="test")]), "campaign")
        self.assertEqual(A.record_mode([self.Src("K01", mode=None)]), "campaign")
        self.assertEqual(A.record_mode([self.Src("K01", mode="test")]), "test")


class Records(unittest.TestCase):
    def rec(self, seeds=(11111,), base="b"):
        return dict(machine="K01", base=base, mode="campaign", preflight_sha256=None,
                    plan=dict(seeds=list(seeds), draw_sha256=None, d4_audit=[]),
                    seeds=[dict(seed=s, pair=f"XOR3_{s}", arms=dict(selftrim={}, sham={})) for s in seeds])

    def test_one_record(self):
        self.assertEqual(K.one_record(Src("K01", self.rec(), dict(parents=["b"]))), [])
        self.assertTrue(K.one_record(Src("K01", self.rec(), dict(parents=["x", "b"]))))
        self.assertTrue(K.one_record(Src("K01", None)))
        r = self.rec()
        r["plan"]["seeds"] = [11111, 22222]
        self.assertTrue(any("lists" in x for x in K.one_record(Src("K01", r, dict(parents=["b"])))))

    def test_draw(self):
        ex = D.canon(dict(format=D.EXCLUDED_FORMAT, seeds=[]))
        d = D.draw("campaign", ROUND, PUSH, ex, n_machines=2, verify=ok_verify)
        db = D.canon(d)
        srcs = []
        for k, seeds in d["machines"].items():
            r = self.rec(seeds)
            r["machine"] = k
            r["plan"].update(draw_sha256=hashlib.sha256(db).hexdigest(), d4_audit=[s for s in d["d4_audit"] if s in seeds])
            srcs.append(Src(k, r))
        self.assertEqual(K.draw_check(srcs, db, ex, "campaign", ok_verify), (True, []))
        srcs[1].rec["plan"]["d4_audit"] = srcs[1].rec["plan"]["d4_audit"][1:]           # one audited seed dropped
        ok, p = K.draw_check(srcs, db, ex, "campaign", ok_verify)
        self.assertFalse(ok)
        self.assertTrue(any("D4 sample" in x for x in p))
        d2 = dict(d, seeds=list(reversed(d["seeds"])))
        ok, p = K.draw_check(srcs[1:], D.canon(d2), ex, "campaign", ok_verify)
        self.assertTrue(any("do not recompute" in x for x in p) and any("cover every drawn seed" in x for x in p), p)
        self.assertEqual(K.draw_check(srcs, None, None, "test")[0], None)
        d3 = dict(d, label="OTHER")                                                        # not the pinned label
        ok, p = K.draw_check(srcs, D.canon(d3), ex, "campaign", ok_verify)
        self.assertTrue(any("not the pinned 60, NET7" in x for x in p), p)

    def test_pins_and_limits(self):
        with tempfile.TemporaryDirectory() as t:
            pd = Path(t) / "XOR3_11111"
            pd.mkdir()
            (pd / "deck.spice").write_text("deck\n")
            pf = json.dumps(dict(outroot_policy="fixed", items={"code.freeze": dict(ok=True, got="f" * 40)})).encode()
            r = self.rec()
            r["preflight_sha256"] = hashlib.sha256(pf).hexdigest()
            src = Src("K01", r, pf=pf, pairs={11111: pd})
            ph = dict(deck_P28=dict(sha256=hashlib.sha256(b"deck\n").hexdigest()), freeze_commit="f" * 40)
            self.assertEqual(K.pins_check([src], ph, "campaign"), (True, []))
            (pd / "calib").mkdir()
            (pd / "calib" / "CELLS.json").write_text(json.dumps(dict(cells=[["c1_0", "both"], ["c3_0", "either"]])))
            ph["deck_P28"]["cells_by_gate"] = dict(both=1, either=1)
            self.assertEqual(K.pins_check([src], ph, "campaign"), (True, []))
            ph["deck_P28"]["cells_by_gate"] = dict(both=2, either=1)
            self.assertTrue(any("cells by gate" in x for x in K.pins_check([src], ph, "campaign")[1]))
            ph["deck_P28"].update(sha256="0" * 64, cells_by_gate=None)
            self.assertTrue(any("not P-28's deck" in x for x in K.pins_check([src], ph, "campaign")[1]))
            ph = dict(deck_P28=dict(sha256=hashlib.sha256(b"deck\n").hexdigest()), freeze_commit="e" * 40)
            self.assertTrue(any("not the freeze commit" in x for x in K.pins_check([src], ph, "campaign")[1]))
            src.pf = pf + b" "
            self.assertTrue(any("not the one the record commit names" in x for x in K.pins_check([src], ph, "test")[1]))
            r["plan"]["time_limits_s"] = dict(N=10)
            self.assertEqual(K.limits_check([src], dict(time_limits_s_P37=dict(N=None)))[0], None)
            self.assertEqual(K.limits_check([src], dict(time_limits_s_P37=dict(N=10))), (True, []))
            self.assertFalse(K.limits_check([src], dict(time_limits_s_P37=dict(N=11)))[0])

    def test_failed_global_check_lowers_the_claim(self):
        rows = [dict(check="draw", ok=False, problems=["x"]), dict(check="text", ok=None, problems=["not pinned"])]
        self.assertEqual(K.lowers_claim(rows, "campaign"), ["draw", "text"])
        self.assertEqual(K.lowers_claim(rows, "test"), ["draw"])


def fit_doc(d4, source):
    return dict(cells=[dict(cell="c1_0", budgets=dict(K0=dict(D4_stage=d4, D4_source=source),
                                                       K3=dict(D4_stage=d4, D4_source=source)))])


class D4(unittest.TestCase):
    def test_rule(self):
        with tempfile.TemporaryDirectory() as t:
            pairs = {}
            for s in (1, 2):
                pd = Path(t) / f"XOR3_{s}"
                for arm in A.ARMS:
                    (pd / arm / "D").mkdir(parents=True)
                    (pd / arm / "D" / "fit_d.json").write_text(json.dumps(fit_doc("1/200", "calibration.json d4_stage")))
                pairs[s] = pd
            (pairs[2] / "selftrim" / "D4").mkdir()
            (pairs[2] / "selftrim" / "D4" / "fit_d.json").write_text(json.dumps(fit_doc("3/500", "this run's solo scans")))
            facts = {s: {a: dict(seal=True, eligible=True, room=True) for a in A.ARMS} for s in pairs}
            calls = []

            def regate(pd, arm, allowance, spec, rule):
                calls.append((Path(pd).name, arm, allowance, rule))
                return dict(K0=True, K3=not (Path(pd).name == "XOR3_1" and arm == "sham"))
            r = A.d4_rule(pairs, facts, "spec", regate, {1: "one-port", 2: "two-port"})
            self.assertEqual((r["d4_star"], r["sealed"], r["exceeds"]), ("3/500", "1/200", True))
            self.assertEqual(r["audited"], dict(selftrim={"2": "3/500"}, sham={}))
            self.assertEqual(r["flagged"], dict(selftrim={}, sham={"1": ["K3"]}))     # an unaudited arm, rechecked too
            self.assertEqual(sorted(calls), sorted((f"XOR3_{s}", a, Fraction(3, 500), "one-port" if s == 1 else "two-port")
                                                   for s in (1, 2) for a in A.ARMS))   # every sealed arm, its own rule
            f = dict(seal=True, eligible=True, room=True, runs={n: dict(step="done", record_status="done", diffs=[])
                                                                for n in A.RUNS}, d4_flagged=["K3"], checks=[])
            self.assertEqual(A.category(f, "sham"), ("check failed", "premise flagged (D4) at K3"))
            self.assertFalse(A.holds_k3(f, "sham"))
            self.assertTrue(A.holds_k0(f, "sham"))                                            # K0 kept its margin


class Controls(unittest.TestCase):
    def test_u_and_s(self):
        with tempfile.TemporaryDirectory() as t:
            top = Path(t)
            (top / "U_STATUS.json").write_text(json.dumps(dict(
                designations=dict(selftrim=dict(state="designated", seed=5), sham=dict(state="no eligible U")),
                runs=dict(selftrim=dict(seed=5)))))
            u = top / "U_selftrim_5" / "U"
            u.mkdir(parents=True)
            u_rec = dict(status="done", tests=[0], slots=[dict(info=dict(pattern=[0, 1]), reads=[dict(layer=1, index=0,
                                                                                                    emission=None)])])
            (u / "untrained_record.json").write_text(json.dumps(u_rec))
            pd = top / "XOR3_5"
            (pd / "sham" / "N1").mkdir(parents=True)
            (pd / "sham" / "N1" / "noisy_record.json").write_text(json.dumps(dict(status="done", skews=[0], slots=[
                dict(info=dict(cell="c2_0"), reads=[dict(emission=12)])])))
            c = A.controls([Src("K01", None, top=top)], {}, {5: pd})
            self.assertEqual((c["U"]["selftrim"]["verdict"], c["U"]["selftrim"]["ran"]), ("held", True))
            self.assertEqual(c["U"]["sham"]["state"], "no eligible U")
            self.assertEqual(c["S"]["sham"]["verdict"], "refuted")
            self.assertEqual(c["S"]["selftrim"]["skew_slots"], 0)


class Cost(unittest.TestCase):
    def test_calibration_cost(self):
        with tempfile.TemporaryDirectory() as t:
            pd = Path(t)
            (pd / "calib").mkdir()
            acts = [dict(op="levels", k=1.0), dict(op="gates", open=[]), dict(op="probe", amps={}),
                    dict(op="latch", read={"c1_0": False}),
                    dict(op="levels", k=1.0), dict(op="gates", open=["c1_0/1"]), dict(op="probe", amps={}),
                    dict(op="latch", read={"c1_0": False}),
                    dict(op="levels", k=0.25), dict(op="gates", open=["c1_0/1"]), dict(op="probe", amps={}),
                    dict(op="latch", read={"c1_0": False})]
            (pd / "calib" / "CALIB_ACTIONS.json").write_text(json.dumps(dict(actions=acts)))
            (pd / "calib" / "PLAN.json").write_text(json.dumps(dict(groups={"c1_0/g0": dict(cell="c1_0", skipped=True)})))
            (pd / "calib" / "CALIB_VERIFY.json").write_text(json.dumps(dict(records=[
                dict(event="preset"), dict(event="slot", T_ns=100, end_ns=500), dict(event="slot", T_ns=500, end_ns=900)])))
            c = A.calibration_cost(pd, dict(steps=dict(calib=dict(wall_s=12.5, cpu_s=10))))
            self.assertEqual(c["total"], dict(reads=1, nominal_writes=1, fractional_writes=1, skipped_writes=1, slots=3))
            self.assertEqual((c["simulated_ns"], c["wall_s"]), (900, 12.5))                # the last slot's end
            (pd / "calib" / "CALIB_VERIFY.json").write_text(json.dumps(dict(records=[            # older: no end_ns
                dict(event="slot", T_ns=100), dict(event="slot", T_ns=500)])))
            self.assertEqual(A.calibration_cost(pd, {})["simulated_ns"], 900)
            tot = A.cost_total({1: c, 2: c, 3: None})
            self.assertEqual((tot["pairs"], tot["reads"], tot["wall_s"]), (2, 2, 25.0))


class PlaceholderInputs(unittest.TestCase):
    def test_budget_inputs_and_nominal(self):
        import placeholders as PH
        self.assertEqual(A.inputs_from_placeholders(PH.values()), (None, None, None))     # unset: not computed
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "P.json"
            v = json.loads(PH.PATH.read_text())
            v["values"]["epsilon_P1"].update({"P-1_total": "0.05", "P-1f_rule": "other"})
            v["values"].update(tau_min_P2="1/128", p14_P14=dict(score_per_step="dose", ln_per_score="0.0003"))
            f.write_text(json.dumps(v))
            saved = PH.PATH
            PH.PATH = f
            try:
                eps, tau, p14 = A.inputs_from_placeholders(PH.values())
            finally:
                PH.PATH = saved
            self.assertEqual((eps, tau, p14["ln_per_score"]), (Fraction(1, 20), Fraction(1, 64), "0.0003"))   # max(1/128, 1/64)
            lc = dict(gate="copy", help=0, gain={"1": 30000, "2": 0}, dose=25000, threshold=100000, maxWrites=4,
                      rail=10 ** 6, trainError=0, testError=0)
            table = Path(t) / "nominal.json"
            table.write_text(json.dumps({"c2_0": lc}))
            ph = dict(nominal_table_P36=dict(file=table.name, sha256=hashlib.sha256(table.read_bytes()).hexdigest()))
            self.assertEqual(A.pinned_nominal(ph, Path(t)), {"2/0/0": "sssFF"})       # (100000 - 30000) / 25000: 3 writes
            ph["nominal_table_P36"]["sha256"] = "0" * 64
            self.assertIsNone(A.pinned_nominal(ph, Path(t)))                                  # not the pinned file


class KernelPin(unittest.TestCase):
    def test_p39(self):
        with tempfile.TemporaryDirectory() as t:
            b = Path(t) / "build"
            (b / "lib").mkdir(parents=True)
            (b / "lib" / "A.olean").write_bytes(b"x")
            sha = K.kernel_build_sha(b)
            self.assertEqual(K.regen_state(str(b), sha), (True, dict(ok=True, problems=[])))
            run, row = K.regen_state(str(b), "0" * 64)
            self.assertEqual((run, row["ok"]), (False, False))                           # a wrong build: not run, failed
            run, row = K.regen_state(None, sha)
            self.assertEqual((run, row["ok"]), (False, None))                            # no build: not run
            run, row = K.regen_state(str(b), None)
            self.assertEqual((run, row["ok"]), (True, None))                             # no pin: regenerated, not ok
            self.assertEqual(K.lowers_claim([dict(check="seal regeneration", **row)], "campaign"), ["seal regeneration"])
            (b / "lib" / "A.olean").write_bytes(b"y")
            self.assertNotEqual(K.kernel_build_sha(b), sha)


class FreezeInPins(unittest.TestCase):
    def test_completion_commit_accepted_other_change_refused(self):
        import os
        import subprocess
        import preflight as PF
        os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        g = lambda *a, cwd: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
        with tempfile.TemporaryDirectory() as t:
            c = Path(t)
            (c / "research/campaign-v7").mkdir(parents=True)
            (c / PF.COMPLETION_PATH).write_text("{}")
            (c / "research/campaign-v7/x.py").write_text("1")
            g("init", "-q", ".", cwd=c)
            g("add", "-A", cwd=c)
            g("commit", "-q", "-m", "freeze", cwd=c)
            freeze = g("rev-parse", "HEAD", cwd=c)
            (c / PF.COMPLETION_PATH).write_text('{"filled": 1}')
            g("commit", "-q", "-am", "completion", cwd=c)
            done = g("rev-parse", "HEAD", cwd=c)
            (c / "research/campaign-v7/x.py").write_text("2")
            g("commit", "-q", "-am", "other", cwd=c)
            other = g("rev-parse", "HEAD", cwd=c)

            def check(head):
                pf = json.dumps(dict(outroot_policy="fixed", items={"code.freeze": dict(ok=True, got=head)})).encode()
                src = Src("K01", dict(preflight_sha256=hashlib.sha256(pf).hexdigest()), pf=pf)
                return [x for x in K.pins_check([src], dict(freeze_commit=freeze, deck_P28=dict(sha256="d")), "campaign",
                                                repo=c)[1] if "freeze commit" in x]
            self.assertEqual(check(freeze), [])
            self.assertEqual(check(done), [])
            self.assertTrue(check(other))


if __name__ == "__main__":
    unittest.main()
