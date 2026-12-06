"""Campaign v7: unit tests of the runner (campaign_v7.py): the pair graph, the D-5 rerun, the D-13 option, the plan
checks. No simulation: v6's child launcher is replaced, in this test only, by a fake that writes the step's outputs.

  python -B tests/test_campaign_v7.py
"""
from fractions import Fraction
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import campaign_v7 as R  # noqa: E402

LIMITS = {k: 60 for k in R.KINDS}


def plan(**kw):
    p = dict(mode="test", machine="K01", seeds=[11111, 22222], draw_sha256="0" * 64, overlay="config_inverter_c5.json",
             testError_rule="one-port", kit_tree="/kit", noise_tree="/noise", kit_commit="k", noise_commit="n",
             threads=1, cores=4, disk_guard_gb=0, time_limits_s=dict(LIMITS), remote="/remote.git", base="0" * 40,
             tau_min="1/64", single_port=False, eta_k3=0, d4_bound=None, d4_audit=[])
    p.update(kw)
    return p


class FakeChildren:
    """Writes every output of the step (V6.Instance.step checks they exist); FAIL: names that exit 1."""

    def __init__(self, fail=()):
        self.calls, self.fail = [], set(fail)

    def __call__(self, argv, cwd, log, timeout):
        name = Path(log).stem
        self.calls.append(name)
        if name in self.fail:
            return 1, 0.0, False
        pair = Path(log).parent
        for o in self.outputs[(pair.name, name)]:
            (pair / o).parent.mkdir(parents=True, exist_ok=True)
            (pair / o).write_text("{}\n" if o.endswith(".json") else f"{name}\n")
        return 0, 0.0, False


def run(tmp, p, fake, publisher=None):
    pl = R.Plan(p, "test")
    root = Path(tmp)
    m = R.Machine(pl, root, dict(LAYERED_ENV_SHA256="e"))
    fake.outputs = {}
    for s in pl.seeds:
        pr = R.Pair(m, s)
        for st in pr.steps_chain() + [pr.step_round(a, n, dict(commit="c", branch="b")) for n in (0, 1, 2, 3)
                                      for a in R.ARMS] + [pr.step_d4(a) for a in R.ARMS]:
            fake.outputs[(pr.dir.name, st[0])] = st[2]
    saved = R.V6.run_child
    R.V6.run_child = fake
    try:
        return R.run_pairs(pl, root, dict(LAYERED_ENV_SHA256="e"), (publisher or R.LocalPublisher)(*((pl, root) if publisher else (root,))))
    finally:
        R.V6.run_child = saved


class Graph(unittest.TestCase):
    def test_steps(self):
        with tempfile.TemporaryDirectory() as t:
            pl = R.Plan(plan(), "test")
            pr = R.Pair(R.Machine(pl, Path(t), dict(LAYERED_ENV_SHA256="e")), 11111)
            names = [s[0] for s in pr.steps_chain()]
            self.assertEqual(names, ["deck", "inverters", "calib", "D_selftrim", "v5_selftrim", "seal_selftrim",
                                     "D_sham", "v5_sham", "seal_sham"])
            d = dict((s[0], s) for s in pr.steps_chain())
            self.assertIn("calib", [str(x) for x in d["calib"][1]])
            self.assertIn("sham", [str(x) for x in d["D_sham"][1]])
            n = pr.step_round("sham", 2, dict(commit="c", branch="b"))
            self.assertEqual(n[0], "N2_sham")
            self.assertTrue(str(n[1][n[1].index("stagen") + 2]).endswith("calib/PLAN.json"))
            self.assertIn("sham/N2/TRIM_ACTIONS.json", n[2])

    def test_threads_option(self):
        with tempfile.TemporaryDirectory() as t:
            pl = R.Plan(plan(threads="2x2"), "test")
            pr = R.Pair(R.Machine(pl, Path(t), dict(LAYERED_ENV_SHA256="e")), 11111)
            st = pr.step_round("selftrim", 0, dict(commit="c", branch="b"))
            self.assertEqual(st[1][:2], ["env", "OMP_NUM_THREADS=2"])
            self.assertEqual(st[5], 2)
            pl1 = R.Plan(plan(), "test")
            st1 = R.Pair(R.Machine(pl1, Path(t) / "x", dict(LAYERED_ENV_SHA256="e")), 11111).step_round("selftrim", 0, {
                "commit": "c", "branch": "b"})
            self.assertNotEqual(st1[1][0], "env")
            self.assertEqual(st1[5], 1)


class Plans(unittest.TestCase):
    def test_refusals(self):
        with self.assertRaises(SystemExit):
            R.Plan(plan(), "campaign")
        with self.assertRaises(SystemExit):
            R.Plan(plan(threads=2), "test")
        with self.assertRaises(SystemExit):
            R.Plan(plan(threads="2x2", cores=8), "test")
        with self.assertRaises(SystemExit):
            R.Plan(dict(plan(), extra=1), "test")
        with self.assertRaises(SystemExit):
            R.Plan(plan(time_limits_s={"N": 1}), "test")
        for bad in (dict(tau_min="0"), dict(tau_min="x"), dict(single_port=1), dict(eta_k3=-1)):
            with self.assertRaises(SystemExit):
                R.Plan(plan(**bad), "test")
        pr = R.Pair(R.Machine(R.Plan(plan(tau_min="1/32", single_port=True), "test"), Path(tempfile.mkdtemp()),
                              dict(LAYERED_ENV_SHA256="e")), 11111)
        argv = [str(x) for x in dict((s[0], s) for s in pr.steps_chain())["calib"][1]]
        self.assertIn("tau_min=1/32", argv)
        self.assertIn("single_port=1", argv)

    def test_d4_bound_and_audit(self):
        def d_argv(pl):
            pr = R.Pair(R.Machine(R.Plan(pl, "test"), Path(tempfile.mkdtemp()), dict(LAYERED_ENV_SHA256="e")), 11111)
            return pr, [str(x) for x in dict((s[0], s) for s in pr.steps_chain())["D_selftrim"][1]]
        _, argv = d_argv(plan())
        self.assertFalse(any(a.startswith("d4=") for a in argv))           # test mode, no P-11: v6's 0.005
        pr, argv = d_argv(plan(d4_bound="0.006", d4_audit=[11111]))
        self.assertIn("d4=3/500", argv)
        name, a4, outs, kind, *_ = pr.step_d4("sham")
        self.assertEqual((name, kind, outs), ("D4_sham", "D4", ["sham/D4/record.json", "sham/D4/prediction.json"]))
        self.assertIn("solo=1", [str(x) for x in a4])
        self.assertIn("d4=3/500", [str(x) for x in a4])
        for bad in (dict(d4_audit=[99999]), dict(d4_bound="-1"), dict(d4_bound="x")):
            with self.assertRaises(SystemExit):
                R.Plan(plan(**bad), "test")

    def test_placeholders_listed(self):
        miss = R.placeholders_missing()
        for k in ("epsilon_P1.P-1_total", "epsilon_P1.P-1a_probe", "epsilon_P1.P-1f_rule", "d4_bound_P11",
                  "deck_P28.sha256", "n_machines_P19", "freeze_commit"):
            self.assertIn(k, miss)
        v = R.placeholders.values()
        for gone in ("rerun_wait_s", "disk_launch_gb", "epsilon", "n_machines"):
            self.assertNotIn(gone, v)

    def test_placeholder_cross_check(self):
        import placeholders as PH
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "P.json"
            v = json.loads(PH.PATH.read_text())
            v["values"].update(tau_min_P2="1/64", single_port_P25=False, eta_k3_P26="0")
            f.write_text(json.dumps(v))
            self.assertEqual(PH.plan_mismatches(plan(), f), [])                  # 1/64, False, 0 as the plan
            bad = PH.plan_mismatches(plan(tau_min="1/32", single_port=True, eta_k3="0.001"), f)
            self.assertEqual(sorted(k for k, *_ in bad), ["eta_k3", "single_port", "tau_min"])
            v["values"]["epsilon_P1"] = {"P-1a_probe": "0.01", "P-1b_interp": "0.02", "P-1c_write": "0.01",
                                         "P-1d_reset": "0", "P-1e_noise": "0.01", "P-1f_rule": "sum", "P-1_total": "0.05"}
            f.write_text(json.dumps(v))
            self.assertEqual(PH.epsilon(f), Fraction(1, 20))
            v["values"]["epsilon_P1"]["P-1_total"] = "0.04"
            f.write_text(json.dumps(v))
            with self.assertRaises(ValueError):
                PH.epsilon(f)
            v["values"]["epsilon_P1"]["P-1f_rule"] = "root sum of squares"           # another rule: the total given
            f.write_text(json.dumps(v))
            self.assertEqual(PH.epsilon(f), Fraction(1, 25))


class Runs(unittest.TestCase):
    def test_full_pair_graph(self):
        with tempfile.TemporaryDirectory() as t:
            fake = FakeChildren()
            res = run(t, plan(), fake)
            self.assertEqual(res["job_errors"], [])
            for p in res["pairs"]:
                self.assertTrue(all(v == "done" for v in p["steps"].values()), p["steps"])
                self.assertEqual(len(p["steps"]), 9 + 8)
            for k in ("record", "N0", "N1", "N2", "N3", "result"):
                self.assertTrue((Path(t) / "PUBLISHED" / k).is_dir(), k)
            self.assertTrue((Path(t) / "PUBLISHED" / "record" / "XOR3_11111" / "calib" / "PLAN.json").is_file())

    def test_d4_audit_runs_alongside_n0_and_is_published(self):
        with tempfile.TemporaryDirectory() as t:
            fake = FakeChildren()
            pl = plan(seeds=[11111, 22222], d4_audit=[22222])
            res = run(t, pl, fake)
            self.assertEqual(res["job_errors"], [])
            self.assertEqual(sorted(c for c in fake.calls if c.startswith("D4")), ["D4_selftrim", "D4_sham"])
            pub = Path(t) / "PUBLISHED" / "D4" / "XOR3_22222"
            self.assertTrue((pub / "status" / "D4.json").is_file())
            self.assertTrue((pub / "sham" / "D4" / "record.json").is_file())
            self.assertFalse((Path(t) / "PUBLISHED" / "D4" / "XOR3_11111").exists())

    def test_failed_arm_skips_only_that_arm(self):
        with tempfile.TemporaryDirectory() as t:
            res = run(t, plan(seeds=[11111]), FakeChildren(fail={"D_sham"}))
            st = res["pairs"][0]["steps"]
            self.assertEqual(st["D_sham"], "failed")
            self.assertNotIn("v5_sham", st)
            self.assertNotIn("N0_sham", st)
            self.assertEqual(st["N3_selftrim"], "done")


class Died(BaseException):
    """The driver stops (a platform interruption), as raised by a DyingPublisher."""


LOG = [b"line %d of the session" % i for i in range(10)]


def full_log(n):
    """The completed attempt's session.log: LOG with ngspice progress lines (their values depend on the call N)."""
    out = b""
    for i, ln in enumerate(LOG):
        out += ln + b"\n" + b" Reference value :  %d.%de-06 \r\n" % (n, i)
    return out


def partial_log(n, lines=4, extra=b""):
    """An interrupted attempt's session.log: the first LINES lines, other progress lines, CR/LF and trailing blanks,
    then a line cut mid-write."""
    out = b""
    for i, ln in enumerate(LOG[:lines]):
        out += b" Reference value :  9.%d%de-06 \r" % (n, i) + ln + b"  \r\n"
    return out + extra + LOG[lines][:7]


class FakeD5(FakeChildren):
    """Writes the step's outputs and a session.log in its first output's folder. DIE: names whose call writes a
    partial attempt (partial_log and the first output; PARTIAL(folder, n) instead) and leaves the step running, as a
    machine stopping mid-step does."""

    def __init__(self, die=(), partial=None, fail=()):
        super().__init__()
        self.die, self.partial, self.n, self.fail_late = set(die), partial, 0, set(fail)

    def __call__(self, argv, cwd, log, timeout):
        name, pair = Path(log).stem, Path(log).parent
        self.calls.append(name)
        self.n += 1
        outs = self.outputs[(pair.name, name)]
        folder = pair / Path(outs[0]).parent
        folder.mkdir(parents=True, exist_ok=True)
        if name in self.die:
            if self.partial:
                self.partial(folder, self.n)
            else:                                                        # its log so far, its first output
                (folder / "session.log").write_bytes(partial_log(self.n))
                (pair / outs[0]).write_text("{}\n")
            Path(log).write_text(f"partial attempt in {pair}\n")         # a local path, neutralised when published
            raise Died(name)
        if name in self.fail_late:                                      # runs on, then fails: its first output only
            (pair / outs[0]).write_text("{}\n")
            (folder / "session.log").write_bytes(full_log(self.n))
            return 1, 0.0, False
        for o in outs:
            (pair / o).write_text("{}\n" if o.endswith(".json") else f"{name}\n")
        (folder / "session.log").write_bytes(full_log(self.n))
        return 0, 0.0, False


class DyingPublisher(R.LocalPublisher):
    """The local publisher, but the driver dies at the first publication of a kind in DIE_ON (a step of that stage
    was left running): nothing of that stage is published."""

    def __init__(self, root, die_on=()):
        super().__init__(root)
        self.die_on = set(die_on)

    def publish(self, kind, files):
        if kind in self.die_on:
            raise Died(kind)
        super().publish(kind, files)


def run_dying(t, fake, die_on=(), seeds=(11111,)):
    """One driver run that may die (Died): the status left as the machine left it, a step still "running"."""
    def pub(pl, root):
        return DyingPublisher(root, die_on)
    try:
        return run(t, plan(seeds=list(seeds)), fake, publisher=pub)
    except Died:
        return None


def n1_status(t):
    return json.loads((Path(t) / "XOR3_11111" / "status.json").read_text())


class D5(unittest.TestCase):
    """Up to three reruns per step, the 4th interruption final, the prefix audit (module docstring of campaign_v7)."""

    def test_reruns_1_to_3_then_final(self):
        with tempfile.TemporaryDirectory() as t:
            for k in range(1, 4):
                self.assertIsNone(run_dying(t, FakeD5(die={"N1_selftrim"}), die_on={"N1"}))
                st = n1_status(t)
                self.assertEqual(st["steps"]["N1_selftrim"]["status"], "running")
                self.assertEqual(st.get("reruns", {}).get("N1_selftrim", {}).get("rerun", 0), k - 1)
            fake = FakeD5(die={"N1_selftrim"})
            self.assertIsNone(run_dying(t, fake, die_on={"N1"}))      # rerun 3, interrupted again (the 4th time)
            st = n1_status(t)
            self.assertEqual(st["reruns"]["N1_selftrim"]["rerun"], 3)
            fake = FakeD5()
            res = run_dying(t, fake)                                     # the 4th interruption is final
            self.assertNotIn("N1_selftrim", fake.calls)
            st = n1_status(t)
            self.assertEqual(st["steps"]["N1_selftrim"]["status"], R.BEYOND)
            atts = st["reruns"]["N1_selftrim"]["attempts"]
            self.assertEqual([a["attempt"] for a in atts], [1, 2, 3])
            for a in atts:
                self.assertEqual(a["status"], "interrupted")
                for key in ("started", "found_at", "rerun_at", "moved_to", "argv"):
                    self.assertIn(key, a)
                self.assertEqual(a["moved_to"], [f"selftrim/N1.interrupted{a['attempt']}"])
                self.assertEqual(a["log"], f"N1_selftrim.interrupted{a['attempt']}.log")
                self.assertTrue((Path(t) / "XOR3_11111" / a["log"]).is_file())
            self.assertTrue((Path(t) / "XOR3_11111" / "selftrim" / "N1").is_dir())  # the 4th attempt stays in place
            self.assertEqual(res["pairs"][0]["steps"]["N1_selftrim"], R.BEYOND)
            pub = json.loads((Path(t) / "PUBLISHED" / "N1" / "XOR3_11111" / "status" / "N1.json").read_text())
            self.assertEqual(pub["steps"]["N1_selftrim"]["status"], R.BEYOND)
            self.assertEqual(len(pub["reruns"]["N1_selftrim"]["attempts"]), 3)
            for k in (1, 2, 3):                                          # every attempt's files are published, whole
                pub_dir = Path(t) / "PUBLISHED" / "N1" / "XOR3_11111"
                for f in ("noisy_record.json", "session.log"):
                    self.assertTrue((pub_dir / "selftrim" / f"N1.interrupted{k}" / f).is_file())
                self.assertEqual((pub_dir / f"N1_selftrim.interrupted{k}.log").read_text(),
                                 "partial attempt in $OUTROOT/XOR3_11111\n")
            fake = FakeD5()
            run_dying(t, fake)                                           # final: never run again
            self.assertNotIn("N1_selftrim", fake.calls)

    def test_two_reruns_audit_passes(self):
        with tempfile.TemporaryDirectory() as t:
            run_dying(t, FakeD5(die={"N1_selftrim"}), die_on={"N1"})
            run_dying(t, FakeD5(die={"N1_selftrim"}), die_on={"N1"})
            fake = FakeD5()
            res = run_dying(t, fake)
            self.assertEqual(sorted(fake.calls), sorted(["N1_selftrim"] + [f"N{n}_{a}" for n in (2, 3) for a in R.ARMS]))
            self.assertEqual(res["pairs"][0]["steps"]["N1_selftrim"], "done")
            r = n1_status(t)["reruns"]["N1_selftrim"]
            self.assertEqual(r["rerun"], 2)
            self.assertTrue(r["audit_ok"])
            self.assertEqual([a["audit"] for a in r["attempts"]], [dict(ok=True, files=1, logs=1)] * 2)
            pub = json.loads((Path(t) / "PUBLISHED" / "N1" / "XOR3_11111" / "status" / "N1.json").read_text())
            self.assertTrue(pub["reruns"]["N1_selftrim"]["audit_ok"])
            self.assertEqual(pub["reruns"]["N1_selftrim"]["attempts"][1]["audit"]["ok"], True)

    def audit_fails(self, partial, why):
        with tempfile.TemporaryDirectory() as t:
            run_dying(t, FakeD5(die={"N1_selftrim"}, partial=partial), die_on={"N1"})
            res = run_dying(t, FakeD5())
            st = n1_status(t)
            self.assertEqual(st["steps"]["N1_selftrim"]["status"], R.AUDIT_FAILED)
            self.assertEqual(res["pairs"][0]["steps"]["N1_selftrim"], R.AUDIT_FAILED)
            r = st["reruns"]["N1_selftrim"]
            self.assertFalse(r["audit_ok"])
            self.assertFalse(r["attempts"][0]["audit"]["ok"])
            self.assertIn(why, r["attempts"][0]["audit"]["first_mismatch"])
            self.assertIn(why, st["steps"]["N1_selftrim"]["why"])
            self.assertIn("outputs", st["steps"]["N1_selftrim"])       # the completed outputs are kept, recorded
            self.assertEqual(st["steps"]["N2_selftrim"]["status"], "done")
            pub = json.loads((Path(t) / "PUBLISHED" / "N1" / "XOR3_11111" / "status" / "N1.json").read_text())
            self.assertFalse(pub["reruns"]["N1_selftrim"]["audit_ok"])
            fake = FakeD5()
            run_dying(t, fake)                                           # a result: never rerun
            self.assertNotIn("N1_selftrim", fake.calls)

    def test_audit_fails_on_a_differing_file(self):
        def partial(f, n):
            (f / "session.log").write_bytes(partial_log(n))
            (f / "TRIM_ACTIONS.json").write_text('{"other": 1}\n')
        self.audit_fails(partial, "selftrim/N1/TRIM_ACTIONS.json: bytes differ")

    def test_audit_fails_on_a_non_prefix_log(self):
        def partial(f, n):
            (f / "session.log").write_bytes(partial_log(n, extra=b"an extra line\n"))
        self.audit_fails(partial, "selftrim/N1/session.log: line 5 differs")

    def test_audit_fails_on_a_file_the_completed_attempt_lacks(self):
        def partial(f, n):
            (f / "stray.json").write_text("{}\n")
        self.audit_fails(partial, "selftrim/N1/stray.json: not in the completed attempt")

    def test_audit_runs_when_the_final_attempt_fails(self):
        with tempfile.TemporaryDirectory() as t:
            run_dying(t, FakeD5(die={"N1_selftrim"}), die_on={"N1"})
            run_dying(t, FakeD5(fail={"N1_selftrim"}))
            st = n1_status(t)
            self.assertEqual(st["steps"]["N1_selftrim"]["status"], "failed")       # a passed audit leaves it failed
            r = st["reruns"]["N1_selftrim"]
            self.assertEqual((r["audit_ok"], r["audited_against"]), (True, "failed"))
            self.assertEqual(r["attempts"][0]["audit"], dict(ok=True, files=1, logs=1))

    def test_failed_audit_of_a_failed_final_attempt(self):
        def partial(f, n):
            (f / "noisy_record.json").write_text('{"other": 1}\n')
        with tempfile.TemporaryDirectory() as t:
            run_dying(t, FakeD5(die={"N1_selftrim"}, partial=partial), die_on={"N1"})
            run_dying(t, FakeD5(fail={"N1_selftrim"}))
            st = n1_status(t)["steps"]["N1_selftrim"]
            self.assertEqual((st["status"], st["finished_as"]), (R.AUDIT_FAILED, "failed"))
            self.assertIn("noisy_record.json: bytes differ", st["why"])
            self.assertTrue(st["finished_why"].startswith("exit 1"))
            fake = FakeD5()
            run_dying(t, fake)
            self.assertNotIn("N1_selftrim", fake.calls)

    def test_log_prefix_rules(self):
        full = full_log(1)
        self.assertIsNone(R.log_prefix(partial_log(2), full))           # progress lines, CR/LF, blanks, a cut line
        self.assertIsNone(R.log_prefix(b"", full))
        self.assertIsNone(R.log_prefix(full.replace(b"\r\n", b"\n"), full))
        self.assertIsNone(R.log_prefix(partial_log(2)[:-7] + b" Reference val", full))   # a cut progress line
        self.assertIn("line 5 differs", R.log_prefix(partial_log(2) + b"\r\n", full))   # a short line, complete
        self.assertIn("line 1 differs", R.log_prefix(b"line 0 of the sessioN\n", full))
        self.assertIn("line 5 differs", R.log_prefix(partial_log(2)[:-7] + b"line 4 of the sessionX", full))
        self.assertIn("beyond", R.log_prefix(full + b"line 10\n", full))

    def test_stage_d_rerun_audit_in_record(self):
        self.record_case("D_sham", "sham/D.interrupted1")

    def test_calib_rerun_audit_in_record(self):
        self.record_case("calib", "calib.interrupted1")

    def record_case(self, step, moved):
        """STEP stops mid-step before the record commit: the record commit carries its rerun and the audit."""
        import os
        import subprocess
        os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        class DyingGit(R.GitPublisher):
            die = True

            def record(self, pairs):
                if DyingGit.die:
                    raise Died("record")
                return super().record(pairs)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            g = lambda *a, cwd=t: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
            g("init", "-q", "--bare", str(t / "r.git"))
            g("init", "-q", str(t / "s"))
            (t / "s" / "README").write_text("x")
            g("add", "README", cwd=t / "s")
            g("commit", "-q", "-m", "base", cwd=t / "s")
            g("push", "-q", str(t / "r.git"), "HEAD:refs/heads/main", cwd=t / "s")
            p = plan(mode="rehearsal", seeds=[11111], remote=str(t / "r.git"), base=g("rev-parse", "HEAD", cwd=t / "s"))
            with self.assertRaises(Died):
                run(t / "out", p, FakeD5(die={step}), publisher=DyingGit)
            st = json.loads((t / "out" / "XOR3_11111" / "status.json").read_text())
            self.assertEqual(st["steps"][step]["status"], "running")
            DyingGit.die = False
            res = run(t / "out", p, FakeD5(), publisher=DyingGit)
            self.assertEqual(res["job_errors"], [])
            rec = json.loads((t / "out" / "RECORD.json").read_text())
            r = rec["seeds"][0]["reruns"][step]
            self.assertEqual((r["rerun"], r["audit_ok"]), (1, True))
            self.assertEqual(r["attempts"][0]["audit"], dict(ok=True, files=1, logs=1))
            self.assertEqual(r["attempts"][0]["moved_to"], [moved])
            self.assertEqual([rec["seeds"][0]["arms"][a]["status"] for a in R.ARMS], ["done", "done"])
            rb = "evidence/campaign-v7-rehearsal-K01"                     # C.8: the attempt is published, whole
            top = "research/campaign-v7/results/K01/XOR3_11111"
            files = g("--git-dir", str(t / "r.git"), "ls-tree", "-r", "--name-only", rb).split()
            self.assertIn(f"{top}/{moved}/session.log", files)
            self.assertIn(f"{top}/{step}.interrupted1.log", files)
            self.assertIn(f"{top}/status/stage_d.json", files)
            log = g("--git-dir", str(t / "r.git"), "show", f"{rb}:{top}/{step}.interrupted1.log")
            self.assertEqual(log, "partial attempt in $OUTROOT/XOR3_11111")
            st = json.loads(g("--git-dir", str(t / "r.git"), "show", f"{rb}:{top}/status/stage_d.json"))
            self.assertTrue(st["reruns"][step]["audit_ok"])
            hits, n = local_hits(t, p["base"])
            self.assertEqual(hits, [])


def fake_env(kernel="k1", ngspice="n1"):
    static = dict(os=dict(kernel=kernel, pretty_name="u"), ngspice=dict(sha256=ngspice), pdk_commit="p")
    return dict(static=static, static_sha256=R.V6.sha_bytes(json.dumps([kernel, ngspice]).encode()), uptime_s=1.0)


class OrphanGuard(unittest.TestCase):
    def test_live_child_of_stale_step_refuses_resume(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            run(t, plan(seeds=[11111]), FakeChildren())
            sp = Path(t) / "XOR3_11111" / "status.json"
            argv = [sys.executable, "-c", "import time; time.sleep(60)", "orphan-marker"]
            child = subprocess.Popen(argv, start_new_session=True)
            try:
                st = json.loads(sp.read_text())
                st["steps"]["N3_sham"].update(status="running", argv=argv)
                sp.write_text(json.dumps(st))
                before = sp.read_bytes()
                with self.assertRaises(SystemExit) as e:
                    run(t, plan(seeds=[11111]), FakeChildren())
                self.assertIn(f"XOR3_11111/N3_sham pid {child.pid}", str(e.exception))
                self.assertEqual(sp.read_bytes(), before)                # nothing changed
            finally:
                child.kill()
                child.wait()
            fake = FakeChildren()
            run(t, plan(seeds=[11111]), fake)                            # the orphan gone: an ordinary D-5 rerun
            self.assertEqual(fake.calls, ["N3_sham"])
            r = json.loads(sp.read_text())["reruns"]["N3_sham"]
            self.assertEqual((r["rerun"], r["audit_ok"]), (1, True))

    def test_refused_resume_writes_nothing(self):
        """A live child, a kernel-only difference: cmd_run refuses before the preflight and set_env."""
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / "out"
            d = root / "XOR3_11111"
            d.mkdir(parents=True)
            argv = [sys.executable, "-c", "import time; time.sleep(60)", "orphan-marker-2"]
            (d / "status.json").write_text(json.dumps(dict(steps=dict(D_sham=dict(status="running", argv=argv)))))
            (root / "ENV.json").write_text("{}")
            (root / "ENV_RESUMES.json").write_text("[]\n")
            before = {f: f.read_bytes() for f in root.rglob("*") if f.is_file()}
            (Path(t) / "PLAN.json").write_text(json.dumps(plan(seeds=[11111])))
            called = []
            saved = (R.preflight.run, R.V6.E3.env, R.V6.E4.checks)
            R.preflight.run = lambda *a, **k: called.append("preflight")
            R.V6.E3.env = lambda *a, **k: called.append("env") or fake_env(kernel="k2")
            R.V6.E4.checks = lambda: {}
            child = subprocess.Popen(argv, start_new_session=True)
            try:
                with self.assertRaises(SystemExit) as e:
                    R.cmd_run("test", Path(t) / "PLAN.json", root)
            finally:
                child.kill()
                child.wait()
                R.preflight.run, R.V6.E3.env, R.V6.E4.checks = saved
            self.assertIn("still alive", str(e.exception))
            self.assertEqual(called, [])
            self.assertEqual({f: f.read_bytes() for f in root.rglob("*") if f.is_file()}, before)

    def test_live_pids(self):
        self.assertEqual(R.live_pids(None), [])
        self.assertEqual(R.live_pids(["no-such-command-xyz"]), [])


class EnvResumesPublished(unittest.TestCase):
    def test_no_resume_nothing_published(self):
        with tempfile.TemporaryDirectory() as t:
            run(t, plan(seeds=[11111]), FakeChildren())
            pub = Path(t) / "PUBLISHED"
            self.assertEqual(sorted(pub.glob("*/env/*")), [])

    def test_resume_before_n2_published_with_n2(self):
        with tempfile.TemporaryDirectory() as t:
            run(t, plan(seeds=[11111]), FakeChildren())
            pub, sp = Path(t) / "PUBLISHED", Path(t) / "XOR3_11111" / "status.json"
            for k in ("N2", "N3", "result"):                            # as if the machine stopped during N2
                R.shutil.rmtree(pub / k)
            st = json.loads(sp.read_text())
            st["steps"]["N2_selftrim"]["status"] = "running"
            sp.write_text(json.dumps(st))
            entry = dict(static_sha256="b" * 64, kernel_change=dict(old="k1", new="k2",
                                                                    stale_steps=["XOR3_11111/N2_selftrim"]))
            (Path(t) / "ENV_RESUMES.json").write_text(json.dumps([entry]))
            fake = FakeChildren()
            run(t, plan(seeds=[11111]), fake)
            self.assertEqual(fake.calls, ["N2_selftrim"])
            self.assertFalse((pub / "N1" / "env").exists())
            for k in ("N2", "N3", "result"):
                got = json.loads((pub / k / "env" / f"ENV_RESUMES.{k}.json").read_text())
                self.assertEqual(got[-1]["kernel_change"]["new"], "k2")
            st = json.loads(sp.read_text())
            self.assertEqual(st["reruns"]["N2_selftrim"]["rerun"], 1)
            self.assertTrue((pub / "N2" / "XOR3_11111" / "status" / "N2.json").is_file())


class KernelResume(unittest.TestCase):
    """D-5: a resume on another host kernel (campaign_v7.set_env)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.camp = dict(mode="rehearsal")
        self.saved = (R.V6.E3.env, R.V6.E4.checks)
        R.V6.E4.checks = lambda: {}
        self.use(fake_env())
        R.set_env({}, self.root, self.camp)                            # the first start writes ENV.json
        self.env_bytes = (self.root / "ENV.json").read_bytes()

    def tearDown(self):
        R.V6.E3.env, R.V6.E4.checks = self.saved
        self.tmp.cleanup()

    def use(self, e):
        R.V6.E3.env = lambda plan_raw: dict(e, campaign=None)

    def stale(self, status="running"):
        d = self.root / "XOR3_11111"
        d.mkdir(exist_ok=True)
        (d / "status.json").write_text(json.dumps(dict(steps=dict(calib=dict(status="done"),
                                                                  D_sham=dict(status=status)))))

    def test_kernel_only_on_resume_accepted_and_recorded(self):
        self.stale()
        self.use(fake_env(kernel="k2"))
        sha = R.set_env({}, self.root, self.camp)
        self.assertEqual(sha, R.V6.sha(self.root / "ENV.json"))
        self.assertEqual((self.root / "ENV.json").read_bytes(), self.env_bytes)          # left as first written
        log = json.loads((self.root / "ENV_RESUMES.json").read_text())
        kc = log[-1]["kernel_change"]
        self.assertEqual((kc["old"], kc["new"], kc["stale_steps"]), ("k1", "k2", ["XOR3_11111/D_sham"]))
        self.assertEqual(kc["static_sha256_old"], fake_env()["static_sha256"])
        self.assertEqual(kc["static_sha256_new"], fake_env(kernel="k2")["static_sha256"])
        self.assertIn("at", log[-1])

    def test_kernel_only_without_stale_step_refused(self):
        self.stale(status="done")
        self.use(fake_env(kernel="k2"))
        with self.assertRaises(SystemExit) as e:
            R.set_env({}, self.root, self.camp)
        self.assertIn("mixed environment", str(e.exception))
        self.assertFalse((self.root / "ENV_RESUMES.json").exists())

    def test_kernel_and_other_field_refused(self):
        self.stale()
        self.use(fake_env(kernel="k2", ngspice="n2"))
        with self.assertRaises(SystemExit) as e:
            R.set_env({}, self.root, self.camp)
        self.assertIn("mixed environment", str(e.exception))
        self.assertFalse((self.root / "ENV_RESUMES.json").exists())

    def test_static_diff(self):
        self.assertEqual(R.static_diff(fake_env()["static"], fake_env(kernel="k2", ngspice="n2")["static"]),
                         ["ngspice/sha256", "os/kernel"])


class GitRuns(unittest.TestCase):
    def test_record_barrier_publications(self):
        import os
        import subprocess
        env = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        os.environ.update(env)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            g = lambda *a, cwd: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
            g("init", "-q", "--bare", str(t / "r.git"), cwd=t)
            g("init", "-q", str(t / "s"), cwd=t)
            (t / "s" / "README").write_text("x")
            g("add", "README", cwd=t / "s")
            g("commit", "-q", "-m", "base", cwd=t / "s")
            g("push", "-q", str(t / "r.git"), "HEAD:refs/heads/main", cwd=t / "s")
            base = g("rev-parse", "HEAD", cwd=t / "s")
            res = run(t / "out", plan(mode="rehearsal", seeds=[11111], remote=str(t / "r.git"), base=base),
                      FakeChildren(fail={"D_sham"}), publisher=R.GitPublisher)
            self.assertEqual(res["job_errors"], [])
            log = json.loads((t / "out" / "results_log.json").read_text())
            self.assertEqual([x["kind"] for x in log], ["stage_d", "N0", "N1", "N2", "N3", "result"])
            rec = json.loads((t / "out" / "RECORD.json").read_text())
            self.assertEqual(rec["seeds"][0]["arms"]["sham"]["status"], "failed")
            self.assertTrue(rec["seeds"][0]["arms"]["sham"]["cause"].startswith("D_sham failed"))
            self.assertEqual(rec["seeds"][0]["reruns"], {})
            self.assertEqual(rec["env_resumes"], [])
            refs = g("ls-remote", str(t / "r.git"), cwd=t)
            self.assertIn("evidence/campaign-v7-rehearsal-records-K01", refs)
            self.assertIn("evidence/campaign-v7-rehearsal-K01", refs)


LOCAL = __import__("re").compile(r"(?<![\w.$])/(tmp|home|root|opt|usr|var)/")


class NoLocalPaths(unittest.TestCase):
    def test_neutral(self):
        roots = [("/x/out", "$OUTROOT"), ("/x/out", "$OUTROOT"), ("/kit", "$KIT_TREE"), ("/x", "$REPO")]
        got = R.neutral(dict(a=["/x/out/P/D", "inverters=/x/out/i.json", "/kit", "research/kit", "/kitten", "/x/y"],
                             b={"c": "/x/outside"}, n=3), roots)
        self.assertEqual(got, dict(a=["$OUTROOT/P/D", "inverters=$OUTROOT/i.json", "$KIT_TREE", "research/kit",
                                      "/kitten", "$REPO/y"], b={"c": "$REPO/outside"}, n=3))

    def test_published_files_show_no_local_path(self):
        """A fake-network e2e with a D-5 rerun (a first attempt's absolute argv in status and RECORD): no blob of the
        record or results commits names OUTROOT, the repo, the interpreter or any /tmp, /home, /root, /opt, /usr,
        /var path."""
        import os
        import subprocess
        env = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        os.environ.update(env)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            g = lambda *a, cwd=t: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True).stdout
            g("init", "-q", "--bare", str(t / "r.git"))
            g("init", "-q", str(t / "s"))
            (t / "s" / "README").write_text("x")
            g("add", "README", cwd=t / "s")
            g("commit", "-q", "-m", "base", cwd=t / "s")
            g("push", "-q", str(t / "r.git"), "HEAD:refs/heads/main", cwd=t / "s")
            base = g("rev-parse", "HEAD", cwd=t / "s").decode().strip()
            pd = t / "out" / "XOR3_11111"
            pd.mkdir(parents=True)
            first = [R.PY, "-B", str(R.HERE / "arms.py"), "stage_d", "sham", str(pd / "calib" / "PLAN.json"),
                     str(R.LN / "specs" / "xor3.json"), str(pd / "sham" / "D"), "11111", f"inverters={pd}/inv/x.json"]
            (pd / "status.json").write_text(json.dumps(dict(tag="XOR3", seed=11111, group="XOR3", steps={
                "D_sham": dict(argv=first, started="t0", status="running")})))
            res = run(t / "out", plan(mode="rehearsal", seeds=[11111], remote=str(t / "r.git"), base=base,
                                      kit_tree=str(t / "kit"), noise_tree=str(t / "noise")),
                      FakeChildren(), publisher=R.GitPublisher)
            self.assertEqual(res["job_errors"], [])
            rec = json.loads((t / "out" / "RECORD.json").read_text())
            fa = rec["seeds"][0]["reruns"]["D_sham"]["attempts"][0]["argv"]
            self.assertEqual(fa[0], "$PY")
            self.assertEqual(fa[2], "$REPO/research/campaign-v7/arms.py")
            self.assertEqual(fa[-1], "inverters=$OUTROOT/XOR3_11111/inv/x.json")
            self.assertEqual(json.loads((pd / "status.json").read_text())["reruns"]["D_sham"]["attempts"][0]["argv"],
                             first)                                   # the local status keeps the absolute argv
            bad = [str(t), str(t.resolve()), str(R.HERE.parent.parent), R.PY]
            hits, n = [], 0
            for ref in g("for-each-ref", "--format=%(refname)", "refs/heads/evidence", cwd=t / "r.git").decode().split():
                for c in g("rev-list", ref, "^" + base, cwd=t / "r.git").decode().split():
                    for f in g("diff-tree", "--no-commit-id", "-r", "--name-only", c, cwd=t / "r.git").decode().split():
                        blob = g("show", f"{c}:{f}", cwd=t / "r.git").decode(errors="replace")
                        n += 1
                        if LOCAL.search(blob) or any(b in blob for b in bad):
                            hits.append(f)
            self.assertGreater(n, 20)
            self.assertEqual(sorted(set(hits)), [])


def local_hits(t, base, extra=()):
    """The published files (every blob of every evidence commit above BASE in T/r.git) naming T, the repo, the
    interpreter or a /tmp, /home, /root, /opt, /usr or /var path; and the number of blobs read."""
    import subprocess
    g = lambda *a: subprocess.run(["git", *a], cwd=t / "r.git", check=True, capture_output=True).stdout.decode()
    bad = [str(t), str(t.resolve()), str(R.HERE.parent.parent), R.PY, *extra]
    hits, n = set(), 0
    for ref in g("for-each-ref", "--format=%(refname)", "refs/heads/evidence").split():
        for c in g("rev-list", ref, "^" + base).split():
            for f in g("diff-tree", "--no-commit-id", "-r", "--name-only", c).split():
                blob = g("show", f"{c}:{f}")
                n += 1
                if LOCAL.search(blob) or any(b in blob for b in bad):
                    hits.add(f)
    return sorted(hits), n


class GitE2E(unittest.TestCase):
    def test_two_reruns_audit_passes_published_no_local_path(self):
        """Fake network, git publication: N1_selftrim interrupted twice (the driver dies before N1 is published), then
        completed; the audit passes; status/N1.json on the results branch carries both attempts and their audits; no
        published blob names a local path."""
        import os
        import subprocess
        os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        class DyingGit(R.GitPublisher):
            lives = 2

            def publish(self, kind, files):
                if kind == "N1" and DyingGit.lives:
                    DyingGit.lives -= 1
                    raise Died(kind)
                super().publish(kind, files)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            g = lambda *a, cwd=t: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
            g("init", "-q", "--bare", str(t / "r.git"))
            g("init", "-q", str(t / "s"))
            (t / "s" / "README").write_text("x")
            g("add", "README", cwd=t / "s")
            g("commit", "-q", "-m", "base", cwd=t / "s")
            g("push", "-q", str(t / "r.git"), "HEAD:refs/heads/main", cwd=t / "s")
            base = g("rev-parse", "HEAD", cwd=t / "s")
            p = plan(mode="rehearsal", seeds=[11111], remote=str(t / "r.git"), base=base, kit_tree=str(t / "kit"),
                     noise_tree=str(t / "noise"))
            for _ in range(2):
                with self.assertRaises(Died):
                    run(t / "out", p, FakeD5(die={"N1_selftrim"}), publisher=DyingGit)
            res = run(t / "out", p, FakeD5(), publisher=DyingGit)
            self.assertEqual(res["job_errors"], [])
            self.assertEqual(res["pairs"][0]["steps"]["N1_selftrim"], "done")
            log = json.loads((t / "out" / "results_log.json").read_text())
            self.assertEqual([x["kind"] for x in log], ["stage_d", "N0", "N1", "N2", "N3", "result"])
            rb = "evidence/campaign-v7-rehearsal-K01"
            pub = json.loads(g("--git-dir", str(t / "r.git"), "show",
                               f"{rb}:research/campaign-v7/results/K01/XOR3_11111/status/N1.json"))
            r = pub["reruns"]["N1_selftrim"]
            self.assertEqual((r["rerun"], r["audit_ok"]), (2, True))
            self.assertEqual([a["audit"]["ok"] for a in r["attempts"]], [True, True])
            self.assertEqual(r["attempts"][0]["argv"][0], "$PY")
            files = g("--git-dir", str(t / "r.git"), "ls-tree", "-r", "--name-only", rb).split()
            for k in (1, 2):
                self.assertIn(f"research/campaign-v7/results/K01/XOR3_11111/selftrim/N1.interrupted{k}/noisy_record.json",
                              files)
            hits, n = local_hits(t, base)
            self.assertGreater(n, 20)
            self.assertEqual(hits, [])
            # E.4: the analysis from a fresh clone of the published branches gives the local run's RESULTS.json
            import analysis_v7 as A
            import checks_v7 as K
            spec = str(R.LN / "specs" / "xor3.json")
            local = A.analyse([11111], [t / "out"], spec)
            tree = K.fetch_published(t / "r.git", "rehearsal", t / "fresh")
            published = A.analyse([11111], [tree], spec)
            dump = lambda r: json.dumps(r, indent=1, sort_keys=True, default=str)
            self.assertEqual(dump(published), dump(local))
            rp = json.loads((t / "out" / "record_push.json").read_text())             # read back from git at push
            self.assertEqual(rp["parents"], [base])
            self.assertTrue(rp["commit_time"])
            self.assertTrue(any(x["check"] == "one record" and x["ok"] for x in local["global_checks"]))
            self.assertEqual(local["rows"]["11111"]["selftrim"]["category"], "not eligible")   # fake seals
            self.assertFalse(any("attempts" in c for a in R.ARMS                          # the rerun passed C.10's check
                                 for c in [local["rows"]["11111"][a]["detail"] or ""]))
            fresh_cli = t / "R2.json"
            self.assertEqual(A.main(["published", str(t / "r.git"), "rehearsal", str(fresh_cli)]), 0)
            self.assertEqual(json.loads(fresh_cli.read_text())["rows"], json.loads(dump(local))["rows"])


class ControlU(unittest.TestCase):
    """B.1, v6 A.10: U per arm on the first recorded-eligible seed in draw order, once every record commit is public."""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.root = Path(self.t.name)
        self.plan_path = self.root / "PLAN.json"
        self.plan_path.write_text(json.dumps(plan(seeds=[11111], machine="K01")))
        self.draw = self.root / "DRAW.json"
        self.draw.write_text(json.dumps(dict(seeds=[22222, 11111, 33333], machines=dict(K01=[11111], K02=[22222, 33333]))))
        pj = b'{"sha256": "x"}'
        import hashlib
        self.psha = hashlib.sha256(pj).hexdigest()

        def rec(rows):
            return dict(seeds=[dict(seed=s, pair=f"XOR3_{s}", sealed_commands={"calib/PLAN.json": self.psha},
                                    arms={a: dict(status="done" if ok[a] is not None else "failed", eligible=ok[a])
                                          for a in R.ARMS}) for s, ok in rows])
        self.recs = dict(K01=rec([(11111, dict(selftrim=True, sham=True))]),
                         K02=rec([(22222, dict(selftrim=True, sham=False)), (33333, dict(selftrim=False, sham=False))]))
        self.public = lambda remote, branch, k: ("c" * 40 if k == "K01" else "d" * 40, self.recs[k], ["0" * 40],
                                                 lambda rel: pj)

    def tearDown(self):
        self.t.cleanup()

    def test_designations(self):
        des = R.u_designations(R.Plan(json.loads(self.plan_path.read_text()), "test"), json.loads(self.draw.read_text()),
                               self.public)
        self.assertEqual((des["selftrim"]["seed"], des["selftrim"]["machine"]), (22222, "K02"))   # first in draw order
        self.assertEqual((des["sham"]["seed"], des["sham"]["machine"]), (11111, "K01"))           # 22222 ineligible
        missing = lambda remote, branch, k: None if k == "K02" else self.public(remote, branch, k)
        with self.assertRaises(SystemExit) as e:
            R.u_designations(R.Plan(json.loads(self.plan_path.read_text()), "test"), json.loads(self.draw.read_text()),
                             missing)
        self.assertIn("K02", str(e.exception))

    def test_cmd_u_runs_and_publishes(self):
        calls = []

        def child(argv, cwd, log, timeout):
            calls.append([str(a) for a in argv])
            out = Path(argv[8])
            out.mkdir(parents=True, exist_ok=True)
            (out / "untrained_record.json").write_text("{}\n")
            return 0, 0.0, False
        saved = R.V6.run_child
        R.V6.run_child = child
        try:
            st = R.cmd_u("test", self.plan_path, self.root / "out", self.draw, public=self.public,
                         publisher=R.LocalPublisher(self.root / "out"))
        finally:
            R.V6.run_child = saved
        self.assertEqual(sorted(st["runs"]), ["selftrim", "sham"])
        self.assertEqual(sorted(c[4] for c in calls), ["selftrim", "sham"])
        self.assertTrue(all("untrained" in c and any(a.startswith("seal_log=") for a in c) for c in calls))
        pub = self.root / "out" / "PUBLISHED" / "U"
        self.assertTrue((pub / "U_STATUS.json").is_file())
        self.assertTrue((pub / "U_selftrim_22222" / "U" / "untrained_record.json").is_file())
        self.assertNotIn("files", json.loads((pub / "U_STATUS.json").read_text())["designations"]["sham"])


class AttemptStub(unittest.TestCase):
    def test_an_attempt_with_nothing_publishable_gets_a_stub(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as t:
            pd = Path(t) / "XOR3_11111"
            moved = pd / "selftrim" / "D.interrupted1"
            moved.mkdir(parents=True)
            (moved / "pdk").symlink_to(Path(t))                                    # only a link
            (pd / "calib.interrupted1" / "build").mkdir(parents=True)
            (pd / "calib.interrupted1" / "build" / "x.so").write_bytes(b"x")       # only a build file
            st = dict(reruns=dict(D_selftrim=dict(attempts=[dict(attempt=1, moved_to=["selftrim/D.interrupted1"])]),
                                  calib=dict(attempts=[dict(attempt=1, moved_to=["calib.interrupted1"])])))
            p = SimpleNamespace(dir=pd, status=st, plan=R.Plan(plan(), "test"), m=SimpleNamespace(root=Path(t)))
            files = R.attempt_files(p)
            self.assertEqual(sorted(files), ["XOR3_11111/calib.interrupted1/ATTEMPT.json",
                                             "XOR3_11111/selftrim/D.interrupted1/ATTEMPT.json"])
            doc = json.loads(files["XOR3_11111/selftrim/D.interrupted1/ATTEMPT.json"].read_text())
            self.assertEqual((doc["step"], doc["attempt"]), ("D_selftrim", 1))
            self.assertFalse((moved / "ATTEMPT.json").exists())                     # the attempt itself is untouched


if __name__ == "__main__":
    unittest.main()
