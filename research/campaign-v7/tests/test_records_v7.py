"""Campaign v7: the record commit, barrier and results publications (records_v7.py) against a local bare repository.
No network, no simulation.

  python -B tests/test_records_v7.py
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import records_v7 as RC  # noqa: E402

ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True, env=ENV).stdout.strip()


def make_pair(root, seed, sham_failed=False):
    d = Path(root) / f"XOR3_{seed}"
    files = {"deck.spice": "deck", "inv/inverter_gate.json": "{}", "calib/PLAN.json": json.dumps(dict(sha256="p" * 64)),
             "calib/CALIB.json": "{}", "calib/CALIB_ACTIONS.json": "{}", "calib/CELLS.json": "{}",
             "calib/session/input.spice": "skipped"}
    for arm in RC.ARMS:
        if arm == "sham" and sham_failed:
            files[f"{arm}/D/record.json"] = "failed"
            continue
        files |= {f"{arm}/D/record.json": arm, f"{arm}/D/TRIM_ACTIONS.json": arm, f"{arm}/V5/prediction.json": "{}",
                  f"{arm}/seal/SHA256SUMS": arm, f"{arm}/seal/MANIFEST.json": arm}
    for rel, txt in files.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(txt)
    pred = dict(v5=dict(eligibility=dict(eligible=True)), room_K3=True)
    arms = {a: dict(stage_d_done=not (a == "sham" and sham_failed), cause="D failed" if a == "sham" and sham_failed else None,
                    prediction=None if a == "sham" and sham_failed else pred) for a in RC.ARMS}
    return dict(seed=seed, dir=d, arms=arms)


class Setup(unittest.TestCase):
    def setUp(self):
        os.environ.update({k: ENV[k] for k in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")})
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.remote = t / "remote.git"
        git("init", "-q", "--bare", str(self.remote), cwd=t)
        seed = t / "seedrepo"
        git("init", "-q", str(seed), cwd=t)
        (seed / "README").write_text("base\n")
        git("add", "README", cwd=seed)
        git("commit", "-q", "-m", "base", cwd=seed)
        git("push", "-q", str(self.remote), "HEAD:refs/heads/main", cwd=seed)
        self.base = git("rev-parse", "HEAD", cwd=seed)
        self.work = t / "out"
        self.pairs = [make_pair(self.work, 11111), make_pair(self.work, 22222, sham_failed=True)]
        self.dirs = {p["dir"].name: p["dir"] for p in self.pairs}
        self.rec = RC.record("rehearsal", "K01", self.base, "a" * 64, self.pairs)
        self.rb, self.res = RC.branches("rehearsal", "K01")

    def tearDown(self):
        self.tmp.cleanup()


class Records(Setup):
    def test_reruns_and_env_resumes_in_record(self):
        rr = dict(D_sham=dict(rerun=1, attempts=[dict(attempt=1, status="interrupted", moved_to=["sham/D.interrupted1"],
                                                   audit=dict(ok=True, files=1, logs=1))], audited="t", audit_ok=True))
        er = [dict(static_sha256="b" * 64, kernel_change=dict(old="k1", new="k2", stale_steps=["XOR3_11111/D_sham"]))]
        rec = RC.record("rehearsal", "K01", self.base, "a" * 64, [dict(self.pairs[0], reruns=rr), self.pairs[1]],
                        None, er)
        r = {x["seed"]: x for x in rec["seeds"]}
        self.assertEqual(r[11111]["reruns"]["D_sham"]["rerun"], 1)
        self.assertTrue(r[11111]["reruns"]["D_sham"]["attempts"][0]["audit"]["ok"])
        self.assertEqual(r[22222]["reruns"], {})
        self.assertEqual(rec["env_resumes"][0]["kernel_change"]["new"], "k2")
        self.assertIn("env_resumes", json.loads(RC.dumps(rec)))

    def test_record_content(self):
        r = {x["seed"]: x for x in self.rec["seeds"]}
        self.assertEqual(r[22222]["arms"]["sham"]["status"], "failed")
        self.assertEqual(r[11111]["arms"]["sham"]["room_K3"], True)
        self.assertIn("calib/PLAN.json", r[11111]["sealed_commands"])
        self.assertIn("selftrim/seal/MANIFEST.json", r[11111]["arms"]["selftrim"]["files"])
        self.assertNotIn("sham/seal/MANIFEST.json", r[11111]["arms"]["selftrim"]["files"])
        self.assertFalse(any("session" in k for k in r[11111]["arms"]["selftrim"]["files"]))
        files = RC.record_files(self.rec, self.dirs)
        self.assertIn("research/campaign-v7/records/K01/XOR3_11111/sham/seal/SHA256SUMS", files)
        self.assertIn("research/campaign-v7/records/K01/XOR3_11111/selftrim/D/TRIM_ACTIONS.json", files)
        self.assertNotIn("research/campaign-v7/records/K01/XOR3_22222/sham/D/record.json", files)

    def test_push_barrier_publications(self):
        out = self.work / "record_push.json"
        log = self.work / "results_log.json"
        RC.push_record(self.remote, self.rb, self.base, self.rec, self.dirs, out)
        self.assertEqual(RC.barrier(self.remote, self.rb, out, self.rec, self.dirs, log),
                         (False, "the stage D files are not published"))
        RC.push_results(self.remote, self.res, self.base, "K01", "stage_d",
                        {"XOR3_11111/deck.spice": self.dirs["XOR3_11111"] / "deck.spice"}, log)
        self.assertEqual(RC.barrier(self.remote, self.rb, out, self.rec, self.dirs, log), (True, None))
        with self.assertRaises(SystemExit):                                   # one record commit per machine
            RC.push_record(self.remote, self.rb, self.base, self.rec, self.dirs, out)
        out.unlink()                                                          # the crash window: the same record is adopted
        self.assertTrue(RC.push_record(self.remote, self.rb, self.base, self.rec, self.dirs, out))
        self.assertTrue(json.loads(out.read_text())["adopted"])
        (self.dirs["XOR3_11111"] / "selftrim" / "seal" / "MANIFEST.json").write_text("changed")
        ok, why = RC.barrier(self.remote, self.rb, out, self.rec, self.dirs, log)
        self.assertFalse(ok)
        self.assertIn("XOR3_11111/selftrim/seal/MANIFEST.json", why)
        RC.push_results(self.remote, self.res, self.base, "K01", "N0", {"XOR3_11111/a.json": b"{}"}, log)
        with self.assertRaises(SystemExit):                                   # a publication only adds
            RC.push_results(self.remote, self.res, self.base, "K01", "N1", {"XOR3_11111/a.json": b"{1}"}, log)
        with self.assertRaises(SystemExit):
            RC.push_results(self.remote, self.res, self.base, "K01", "N0", {"x": b"1"}, log)

    def test_other_record_refused(self):
        out = self.work / "record_push.json"
        RC.push_record(self.remote, self.rb, self.base, self.rec, self.dirs, out)
        out.unlink()
        other = dict(self.rec, plan_sha256="b" * 64)
        with self.assertRaises(SystemExit):
            RC.push_record(self.remote, self.rb, self.base, other, self.dirs, out)

    def test_branch_names(self):
        self.assertEqual(RC.branches("campaign", "K03"), ("evidence/campaign-v7-records-K03", "evidence/campaign-v7-K03"))
        with self.assertRaises(SystemExit):
            RC.branches("campaign", "K3")


if __name__ == "__main__":
    unittest.main()
