"""Campaign v6: analysis_v6.py on a synthetic rehearsal 2 published on a local bare remote (15 machines, 44
instances). Pure Python: the regeneration and compare_d2.compare are stubbed (the end-to-end test on real roots runs
them), everything else is the real code: the draw check, the text check, the record and results branches, push times
from the bare remote's hook, the A.12 scopes, the K0/K3 words, U, S, the measures, A.8 and A.11's statuses.

  python -B tests/test_analysis_v6.py
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))
import analysis_v6 as AV  # noqa: E402
import draw_v6 as D  # noqa: E402
import records_v6 as RV  # noqa: E402
import rules_v6 as R  # noqa: E402
import seal as sealmod  # noqa: E402
import sealpush  # noqa: E402


def g(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


TEXT = "# title\n\nrules\n\n## Appendix B. Rehearsal 2\n\nfilled later\n"


def pred(tag, seed, eligible, room):
    return dict(tag=tag, seed=seed, status="done", eligible_K0=eligible, room_K3=room, inverter_gate=dict(source="x"),
                applies=dict(noiseless=eligible, noisy=room), prediction=dict(words={}, outputs={}, cells={}),
                code={"stage_d6.py": "x"}, kernel={}, v5=dict(eligibility=dict(eligible=eligible), designated_noisy=eligible))


def rec(tag, seed, status="done", verdict="agrees", skew_fire=None, rnd=0):
    slots = [dict(kind="skew", info=dict(cell="c1_0"), reads=[dict(layer=1, index=0, emission=skew_fire)], T=0)]
    return dict(tag=tag, seed=seed, status=status, lessons=[], tests=[], skews=[0], slots=slots, words={},
                round=rnd, noise_seed=None if rnd == 0 else 10 * seed + rnd, noise_scale=0 if rnd == 0 else 1,
                fake_verdict=verdict)


class Campaign:
    """A synthetic rehearsal 2: the freeze, the draw, and 15 machines' publications."""

    def __init__(self, t, plan_of=None):
        self.t = Path(t)
        self.remote = self.t / "remote.git"
        g("init", "-q", "--bare", str(self.remote), cwd=self.t)
        g("config", "uploadpack.allowAnySHA1InWant", "true", cwd=self.remote)
        sealpush.install_hook(self.remote)
        src = self.t / "src"
        g("init", "-q", str(src), cwd=self.t)
        for k, v in (("user.email", "none"), ("user.name", "test")):
            g("config", k, v, cwd=src)
        L = src / "research" / "layered-networks"
        (L / "campaign-v6").mkdir(parents=True)
        (L / "campaign-v6" / "PREDICTION.md").write_text(TEXT)
        head = TEXT.split("## Appendix B")[0].encode()
        (L / "campaign-v6" / "FREEZE_V6.json").write_text(json.dumps(dict(
            prediction_text_sha256=hashlib.sha256(head).hexdigest())))
        (L / "FREEZE_PINS.json").write_text(json.dumps(dict(groups=dict(code={"research/layered-networks/campaign.py": "x"}))))
        ex = D.canon(dict(format=D.EXCLUDED_FORMAT, seeds=[]))
        (src / D.EXCLUDED_PATH["rehearsal2"]).write_bytes(ex)
        g("add", ".", cwd=src)
        g("commit", "-q", "-m", "freeze", cwd=src)
        self.freeze = g("rev-parse", "HEAD", cwd=src)
        self.draw = D.draw("rehearsal2", self.freeze, ex)
        (src / D.DRAW_PATH["rehearsal2"]).write_bytes(D.canon(self.draw))
        g("add", ".", cwd=src)
        g("commit", "-q", "-m", "draw", cwd=src)
        self.draw_commit = g("rev-parse", "HEAD", cwd=src)
        g("push", "-q", str(self.remote), "HEAD:refs/heads/main", cwd=src)
        self.plan_of = plan_of or (lambda gname, seed, i: dict(eligible=True, room=i % 4 == 0, verdict="agrees"))

    def publish(self, machines=D.MACHINES, skip_record=(), tamper=(), extra=None, drop=()):
        for k in machines:
            root = self.t / "roots" / k
            insts, dirs = [], {}
            for gname, v in self.draw["machines"][k].items():
                for s in v["seeds"]:
                    i = self.draw["groups"][gname].index(s)
                    c = self.plan_of(gname, s, i)
                    name = f"{gname}_{s}"
                    d = root / name
                    dirs[name] = d
                    if c.get("stage_d_failed"):
                        d.mkdir(parents=True)
                        insts.append(dict(instance=name, group=gname, seed=s, dir=d, stage_d_done=False,
                                          cause="D failed: exit 1", prediction=None))
                        continue
                    p = pred(gname, s, c["eligible"], c["room"])
                    for sub in ("D", "V5"):
                        (d / sub).mkdir(parents=True)
                        (d / sub / "prediction.json").write_bytes(sealmod.canon(p))
                    (d / "D" / "record.json").write_text("{}\n")
                    (d / "D" / "overlay_d.json").write_text("{}\n")
                    sealmod.seal(d / "seal", d / "V5")
                    insts.append(dict(instance=name, group=gname, seed=s, dir=d, stage_d_done=True, cause=None,
                                      prediction=p))
            for name in (extra or {}).get(k, []):                  # a record that lists an instance not drawn for it
                d = root / name
                d.mkdir(parents=True, exist_ok=True)
                insts.append(dict(instance=name, group=name.split("_")[0], seed=int(name.split("_")[1]), dir=d,
                                  stage_d_done=False, cause="D failed: exit 1", prediction=None))
            insts = [x for x in insts if x["instance"] not in drop]
            rb, xb = RV.branches("rehearsal2", k)
            r = RV.record("rehearsal2", k, self.draw_commit, "p" * 64, insts)
            if k in skip_record:
                continue
            RV.push_record(self.remote, rb, self.draw_commit, r, dirs, root / "record_push.json")
            RV.push_results(self.remote, xb, self.draw_commit, k, "stage_d",
                            {f"{x['instance']}/{rel}": dirs[x["instance"]] / rel for x in r["instances"]
                             for rel in x["files"]}, root / "results_log.json")
            files = {}
            for x in insts:
                if not x["stage_d_done"]:
                    continue
                c = self.plan_of(x["group"], x["seed"], self.draw["groups"][x["group"]].index(x["seed"]))
                d = dirs[x["instance"]]
                st = dict(env_sha256="e", steps={"N0": dict(status="done", started="2999-01-01T00:00:00Z")})
                runs = [0] + ([1, 2, 3] if x["prediction"]["v5"]["designated_noisy"] else [])
                for n in runs:
                    (d / f"N{n}").mkdir(exist_ok=True)
                    v = c.get("verdict", "agrees") if n == 0 else c.get(f"verdict{n}", "agrees")
                    st_n = c.get("status", "done") if n == 0 else "done"
                    (d / f"N{n}" / "noisy_record.json").write_text(json.dumps(rec(x["group"], x["seed"], status=st_n,
                                                                                  verdict=v, rnd=n,
                                                                                  skew_fire=c.get("skew"))))
                    files[f"{x['instance']}/N{n}/noisy_record.json"] = d / f"N{n}" / "noisy_record.json"
                    if x["instance"] in tamper:
                        st["steps"]["N0"]["started"] = "2000-01-01T00:00:00Z"
                (d / "status.json").write_text(json.dumps(st))
                files[f"{x['instance']}/status/N0.json"] = d / "status.json"
            RV.push_results(self.remote, xb, self.draw_commit, k, "N0", files, root / "results_log.json")


def urec(status="done", emission=None):
    return dict(status=status, tests=[0], slots=[dict(info=dict(pattern=[0, 1]),
                                                      reads=[dict(layer=1, index=0, emission=emission)])])


def publish_u(c, k, runs):
    """The final U publication on machine K's results branch: RUNS {(group, seed): untrained_record}."""
    root = c.t / "roots" / k
    files = {}
    for (g, seed), rec in runs.items():
        f = root / f"U_{g}_{seed}" / "U" / "untrained_record.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(rec))
        files[f"U_{g}_{seed}/U/untrained_record.json"] = f
    st = root / "U_STATUS.json"
    st.write_text("{}\n")
    files["U_STATUS.json"] = st
    xb = RV.branches("rehearsal2", k)[1]
    RV.push_results(c.remote, xb, c.draw_commit, k, "U", files, root / "results_log.json")


def stub_compare(sealdir, spec, f, kind):
    return dict(verdict=json.loads(Path(f).read_text())["fake_verdict"])


def guarded():
    """Every analysis.py function but its library helpers made to raise (tests/old_paths_v6.py): the analysis must
    never reach one of its verdict paths."""
    import old_paths_v6
    return old_paths_v6.guard("analysis")


def run(c, machines=None):
    w = Path(tempfile.mkdtemp()) / "work"
    with mock.patch("compare_d2.compare", stub_compare), guarded():
        return AV.analyse("rehearsal2", c.remote, w, c.freeze, c.draw_commit, c.freeze, times="bare",
                          kernel_build="/none", machines=machines, regenerate_fn=lambda *a: (True, None))


class Analysis(unittest.TestCase):
    def test_all_held(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            c.publish()
            res = run(c)
        self.assertEqual(res["global_failed"], [])
        self.assertTrue(all(not m["failed"] for m in res["machines"].values()), res["machines"]["K01"])
        k0 = res["groups"]["K0"]
        self.assertEqual((k0["NOT1"]["held"], k0["ANDOR3"]["held"], k0["XOR3"]["held"]), (6, 6, 32))
        self.assertEqual(k0["XOR3"]["verdict"], "established")
        self.assertEqual(k0["NOT1"]["verdict"], "held on 6 instances, not established")
        self.assertEqual(res["groups"]["K3"]["XOR3"]["held"], 8)            # room on every 4th, from index 0
        self.assertEqual(res["S"]["verdict"], R.HELD)
        self.assertEqual(res["rehearsal2"]["xor3_counted_K0"], 32)
        self.assertEqual(res["zero_noise_identity"]["status"], "not run")
        self.assertEqual(res["rehearsal2"]["outcome"], "not conclusive")    # the identity is unverified

    def test_refutation_and_observed(self):
        def plan(gname, seed, i):
            if gname == "XOR3" and i == 3:
                return dict(eligible=True, room=False, verdict="refuted")
            if gname == "NOT1" and i == 0:
                return dict(eligible=False, room=False, verdict="refuted")     # ineligible: observed, no verdict
            if gname == "ANDOR3" and i == 0:
                return dict(stage_d_failed=True)
            if gname == "XOR3" and i == 4:
                return dict(eligible=True, room=True, verdict="agrees", verdict2="refuted")
            return dict(eligible=True, room=False, verdict="agrees")
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t, plan)
            c.publish()
            res = run(c)
        n1 = f"NOT1_{c.draw['groups']['NOT1'][0]}"
        a1 = f"ANDOR3_{c.draw['groups']['ANDOR3'][0]}"
        x3 = f"XOR3_{c.draw['groups']['XOR3'][3]}"
        x4 = f"XOR3_{c.draw['groups']['XOR3'][4]}"
        self.assertEqual(res["instances"][n1]["K0"], R.OBSERVED)
        self.assertEqual(res["instances"][a1]["K0"], R.NO_PREDICTION)
        self.assertEqual(res["instances"][x3]["K0"], R.REFUTED)
        self.assertEqual(res["instances"][x4]["K3"], R.REFUTED)
        self.assertEqual(res["groups"]["K0"]["XOR3"]["verdict"], "refuted")
        self.assertEqual(res["groups"]["K0"]["NOT1"]["held"], 5)
        self.assertEqual(res["groups"]["K0"]["all three groups"], "refuted")
        self.assertEqual(res["rehearsal2"]["outcome"], "new freeze")

    def test_machine_check_lowers_but_refutation_stays(self):
        def plan(gname, seed, i):
            return dict(eligible=True, room=False, verdict="refuted" if (gname, i) == ("XOR3", 0) else "agrees")
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t, plan)
            first = c.draw["groups"]["XOR3"][0]                            # on K01
            other = [s for s in c.draw["machines"]["K01"]["XOR3"]["seeds"] if s != first][0]
            c.publish(tamper={f"XOR3_{other}"})                            # an N0 started before the record commit
            res = run(c)
        self.assertIn("order", res["machines"]["K01"]["failed"])
        self.assertEqual(res["instances"][f"XOR3_{first}"]["K0"], R.REFUTED)          # stays, whatever check failed
        self.assertNotEqual(res["instances"][f"XOR3_{other}"]["K0"], R.HELD)
        held_k01 = [n for n, r in res["instances"].items() if r["machine"] == "K01" and r["K0"] == R.HELD]
        self.assertEqual(held_k01, [])

    def test_missing_machine_fails_its_own_check(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            c.publish(skip_record=("K05",))
            res = run(c)
        self.assertEqual(res["global_failed"], [])
        self.assertEqual(res["machines"]["K05"]["missing"], "no record branch")
        k05 = [r for r in res["instances"].values() if r["machine"] == "K05"]
        self.assertTrue(k05 and all(r["K0"] == R.NO_PREDICTION for r in k05))
        self.assertEqual(res["groups"]["K0"]["XOR3"]["held"], 32 - len(c.draw["machines"]["K05"]["XOR3"]["seeds"]))

    def test_record_commit_deleting_a_base_file_fails_one_record(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            c.publish()
            rb = RV.branches("rehearsal2", "K03")[0]
            w = Path(t) / "rewrite"
            g("init", "-q", str(w), cwd=t)
            g("fetch", "-q", str(c.remote), f"refs/heads/{rb}", cwd=w)
            g("checkout", "-q", "FETCH_HEAD", cwd=w)
            g("rm", "-q", D.DRAW_PATH["rehearsal2"], cwd=w)                 # the draw result dropped from the tree
            g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "--amend", "-m", "x", cwd=w)
            g("push", "-q", "-f", str(c.remote), f"HEAD:refs/heads/{rb}", cwd=w)   # a local test remote
            res = run(c)
        self.assertEqual(res["global_failed"], [])
        self.assertIn("one_record", res["machines"]["K03"]["failed"])
        self.assertIn("does not only add files", str(res["machines"]["K03"]["checks"]["one_record"]))
        self.assertTrue(all(not m["failed"] for k, m in res["machines"].items() if k != "K03"))
        self.assertTrue(all(r["K0"] != R.HELD for r in res["instances"].values() if r["machine"] == "K03"))

    def test_results_branch_that_deletes_a_file_fails_its_machine(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            c.publish()
            xb = RV.branches("rehearsal2", "K04")[1]
            w = Path(t) / "later"
            g("init", "-q", str(w), cwd=t)
            g("fetch", "-q", str(c.remote), f"refs/heads/{xb}", cwd=w)
            g("checkout", "-q", "FETCH_HEAD", cwd=w)
            g("rm", "-q", D.DRAW_PATH["rehearsal2"], cwd=w)                 # a later commit drops a base file
            g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "-m", "x", cwd=w)
            g("push", "-q", str(c.remote), f"HEAD:refs/heads/{xb}", cwd=w)
            res = run(c)
        self.assertEqual(res["global_failed"], [])
        self.assertEqual(res["machines"]["K04"]["failed"], ["results_append"])
        self.assertIn("does not only add files", str(res["machines"]["K04"]["checks"]["results_append"]))
        self.assertTrue(all(not m["failed"] for k, m in res["machines"].items() if k != "K04"))
        self.assertTrue(all(r["K0"] != R.HELD for r in res["instances"].values() if r["machine"] == "K04"))
        # the other machines are read from the new paths: their N0 words are there
        self.assertEqual(res["groups"]["K0"]["XOR3"]["held"], 32 - len(c.draw["machines"]["K04"]["XOR3"]["seeds"]))

    def test_s_lists_the_runs_that_did_not_finish(self):
        def plan(gname, seed, i):
            if (gname, i) == ("NOT1", 2):
                return dict(eligible=True, room=False, status="timeout")
            return dict(eligible=True, room=False, verdict="agrees")
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t, plan)
            c.publish()
            res = run(c)
        n = f"NOT1_{c.draw['groups']['NOT1'][2]}"
        self.assertEqual(res["S"]["verdict"], R.HELD)                   # its recorded skew slot still counts
        self.assertEqual(res["S"]["not_finished"], [dict(run=f"{n}/N0", status="timeout")])
        self.assertGreaterEqual(res["S"]["skew_slots"], 6 + 6 + 32)     # every N0, the timed-out one included
        self.assertEqual(res["instances"][n]["K0"], R.NOT_COMPLETED)

    def test_u_on_the_designated_seed_from_any_machine(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            c.publish()
            x = c.draw["groups"]["XOR3"]
            a = c.draw["groups"]["ANDOR3"]
            self.assertNotEqual(c.draw["machines"]["K02"].get("XOR3", {}).get("seeds", [None])[0], x[0])
            publish_u(c, "K02", {("XOR3", x[0]): urec()})                         # run on K02, held by K13
            publish_u(c, "K05", {("ANDOR3", a[1]): urec(), ("NOT1", c.draw["groups"]["NOT1"][0]):
                                 urec("failed: x", emission=5)})
            res = run(c)
        self.assertEqual(res["U"]["XOR3"]["verdict"], R.HELD)
        self.assertEqual(res["U"]["XOR3"]["designated"], x[0])
        self.assertEqual(res["U"]["XOR3"]["runs"], {x[0]: ["K02"]})
        self.assertEqual(res["U"]["ANDOR3"]["verdict"], R.NOT_COMPLETED)          # it ran on the wrong seed
        self.assertEqual(res["U"]["ANDOR3"]["other_seeds"], {a[1]: ["K05"]})
        self.assertEqual(res["U"]["NOT1"]["verdict"], R.REFUTED)                  # an emission, whatever the status

    def test_partial_test_pass_designates_like_the_launcher(self):
        ms = ["K06", "K12", "K13"]
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            c.publish(machines=ms)
            theirs = [s for s in c.draw["groups"]["XOR3"]
                      if any(s in c.draw["machines"][k].get("XOR3", {}).get("seeds", []) for k in ms)]
            publish_u(c, "K06", {("XOR3", theirs[0]): urec()})
            w = Path(tempfile.mkdtemp()) / "work"
            with mock.patch("compare_d2.compare", stub_compare), guarded():
                res = AV.analyse("test", c.remote, w, c.freeze, c.draw_commit, c.freeze, times="bare",
                                 kernel_build="/none", machines=ms, regenerate_fn=lambda *a: (True, None))
        self.assertEqual(res["U"]["XOR3"]["designated"], theirs[0])
        self.assertEqual(res["U"]["XOR3"]["verdict"], R.HELD)

    def test_no_eligible_u_and_not_run(self):
        def plan(gname, seed, i):
            return dict(eligible=gname != "NOT1", room=False, verdict="agrees")
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t, plan)
            c.publish()
            res = run(c)
        self.assertEqual(res["U"]["NOT1"]["verdict"], "no eligible U")
        self.assertEqual(res["U"]["XOR3"]["verdict"], R.NOT_COMPLETED)
        self.assertEqual(res["U"]["XOR3"]["why"], "U was not run on the designated seed")

    def test_draw_tampered_refuses(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            c.publish(machines=("K01",))
            w = Path(t) / "w"
            with self.assertRaises(SystemExit) as e:
                AV.analyse("test", c.remote, w, c.draw_commit, c.draw_commit, c.freeze, times="bare",
                           kernel_build="/none", machines=["K01"], regenerate_fn=lambda *a: (True, None))
            self.assertIn("draw check", str(e.exception))

    def test_machines_only_in_test_mode(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            for mode in ("rehearsal2", "campaign"):
                with self.assertRaises(SystemExit) as e:
                    AV.analyse(mode, c.remote, Path(t) / f"w_{mode}", c.freeze, c.draw_commit, c.freeze,
                               times="bare", kernel_build="/none", machines=["K01"])
                self.assertIn("machines=", str(e.exception))

    def test_text_check(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            repo = AV.fetch(c.remote, Path(t) / "w")
            AV.fetch_commit(repo, c.remote, c.freeze)
            self.assertTrue(AV.check_text(repo, c.freeze, c.freeze)[0])

    def test_instance_outside_the_draw_is_global(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t, lambda gname, seed, i: dict(eligible=True, room=False,
                                                        verdict="refuted" if (gname, i) == ("XOR3", 0) else "agrees"))
            c.publish(extra={"K02": ["NOT1_99999"]})
            res = run(c)
        self.assertIn("instances", res["global_failed"])
        self.assertEqual(res["groups"]["K0"]["NOT1"]["verdict"], "not established")
        self.assertEqual(res["groups"]["K0"]["XOR3"]["verdict"], "refuted")         # a refutation stays

    def test_instance_listed_twice_is_global(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            first = f"XOR3_{c.draw['groups']['XOR3'][0]}"                          # drawn for K01
            c.publish(extra={"K03": [first]})
            res = run(c)
        self.assertIn("instances", res["global_failed"])
        self.assertEqual(res["groups"]["K0"]["XOR3"]["verdict"], "not established")

    def test_record_missing_an_instance_fails_its_machine_only(self):
        with tempfile.TemporaryDirectory() as t:
            c = Campaign(t)
            gone = f"XOR3_{c.draw['machines']['K04']['XOR3']['seeds'][0]}"
            c.publish(drop={gone})
            res = run(c)
        self.assertEqual(res["global_failed"], [])
        self.assertIn("instances", res["machines"]["K04"]["failed"])
        self.assertEqual([n for n, r in res["instances"].items() if r["machine"] == "K04" and r["K0"] == R.HELD], [])
        self.assertEqual(res["groups"]["K0"]["XOR3"]["held"], 32 - len(c.draw["machines"]["K04"]["XOR3"]["seeds"]))


class Limits(unittest.TestCase):
    def test_limits_check(self):
        with tempfile.TemporaryDirectory() as t:
            src = Path(t) / "src"
            g("init", "-q", str(src), cwd=t)
            L = src / "research" / "layered-networks" / "campaign-v6"
            L.mkdir(parents=True)
            lim = dict(N=100, U=50, D4=8000)
            text = "# t\n\n## Appendix B. Rehearsal 2\n\n**Network limits**\n\n```json\n" + json.dumps(lim) + "\n```\n"
            (L / "PREDICTION.md").write_text(text)
            (L / "LIMITS.json").write_text(json.dumps(dict(format="campaign-v6-limits/1", time_limits_s=lim)))
            g("add", ".", cwd=src)
            g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "-m", "x", cwd=src)
            c1 = g("rev-parse", "HEAD", cwd=src)
            self.assertEqual(AV.check_limits(src, c1), (True, None))
            (L / "LIMITS.json").write_text(json.dumps(dict(format="campaign-v6-limits/1", time_limits_s=dict(lim, N=99))))
            g("add", ".", cwd=src)
            g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "-m", "y", cwd=src)
            self.assertFalse(AV.check_limits(src, g("rev-parse", "HEAD", cwd=src))[0])
            g("rm", "-q", str(L / "LIMITS.json"), cwd=src)
            g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "-m", "z", cwd=src)
            self.assertFalse(AV.check_limits(src, g("rev-parse", "HEAD", cwd=src))[0])


if __name__ == "__main__":
    unittest.main(verbosity=1)
