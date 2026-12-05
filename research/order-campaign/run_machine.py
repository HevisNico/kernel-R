"""One machine's whole share of the race-order campaign (or of its rehearsal), resumable.

  run_machine.py Knn DRAW_<LABEL>.json [cores=N]

The machine's branch is research/order-campaign-<label>-<publishing commit, 8 hex>-Knn (label and publishing commit
from the draw file).
Only one copy runs at a time (a lock on machine_log/Knn.lock; a second copy exits at once).

Steps (PREDICTION.md §9), each skipped if its result is already there, so that the same command resumes after an
interruption. The simulations are deterministic: a step interrupted before writing its result gives the same result
when started again, and a result once written is never recomputed.
 0. Sync: if the machine's branch exists on origin, the local work tree is brought to it (fast-forward only), so
    that a calibration already published is restored from it, never recomputed.
 1. machine_check.py Knn (blocking). On failure: machine_check/Knn.json is committed and pushed, nothing else runs.
    On any later start (a resume, possibly on a new host), the reference replay is run again into
    machine_log/Knn.check_<time>.json and must pass, else the machine stops.
 2. calib_order.py SEED for each of the machine's seeds (the draw file's "machines"), in draw order, if calib/SEED/CALIB.json
    is not there yet.
 3. One calibration record commit (machine_check/Knn.json, calib/SEED/ of its seeds), pushed.
 4. run_instance.py SEED record=origin/<branch> for each eligible seed (barrier, then the 9 runs; a run with any file
    already written is not run again).
 5. Interrupted writes (files ending in .tmp in runs/SEED/) are removed and their number logged; then one run record
    commit (runs/SEED/ of its eligible seeds, machine_log/Knn.txt and the restart checks), pushed. The calibration
    record also carries machine_log/Knn.txt as it stands then.
A record commit already made locally but not yet pushed is pushed again, never made twice. Pushes are plain (no
force). Commits are authored and committed as the repository owner, with the name and address found in the history
of origin/main. Every step is logged to machine_log/Knn.txt (committed with the run record).
"""
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REL = "research/order-campaign"


def sh(cmd, check=True, **kw):
    return subprocess.run(cmd, cwd=REPO, check=check, capture_output=True, text=True, **kw)


def branch_name(label, publish, part):
    """research/order-campaign-<label>-<first 8 hex of the publishing commit>-<part> (part: Knn, cutoff, regen-Knn):
    each draw has its own branches, so a superseded rehearsal's branches never meet the next one's."""
    return f"research/order-campaign-{label}-{publish[:8]}-{part}"


def fetch_main():
    """A fresh session's clone can be shallow and detached, with no origin/main: fetch it (deepened enough to hold the
    owner's commits when the clone is shallow; a full clone is not made shallow)."""
    shallow = sh(["git", "rev-parse", "--is-shallow-repository"]).stdout.strip() == "true"
    sh(["git", "fetch", "-q"] + (["--depth=500"] if shallow else []) + ["origin", "+refs/heads/main:refs/remotes/origin/main"])


def identity():
    fetch_main()
    log = sh(["git", "log", "--format=%an|%ae", "origin/main"]).stdout.splitlines()
    hit = next(l for l in log if l.startswith("Nicolas Breuillaud|") and "users.noreply.github.com" in l)
    name, email = hit.split("|", 1)
    return {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email}


class Machine:
    def __init__(self, machine, draw, logf=None, part=None):
        self.machine, self.draw = machine, draw
        self.branch = branch_name(draw["label"], draw["commit"], part or machine)
        self.logf = logf or HERE / "machine_log" / f"{machine}.txt"

    def log(self, msg):
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {self.machine} {msg}"
        print(line, flush=True)
        self.logf.parent.mkdir(parents=True, exist_ok=True)
        with open(self.logf, "a") as f:
            f.write(line + "\n")

    def fetch(self):
        """True if the branch exists on origin (and is fetched), False if it does not exist; any other failure (for
        instance the network) stops the machine, so that a failed fetch is never taken for a missing branch."""
        for i in range(5):
            p = sh(["git", "ls-remote", "--exit-code", "origin", f"refs/heads/{self.branch}"], check=False)
            if p.returncode == 2:
                return False
            if p.returncode == 0 and sh(["git", "fetch", "-q", "origin", f"+refs/heads/{self.branch}:refs/remotes/origin/{self.branch}"],
                                                  check=False).returncode == 0:
                return True
            time.sleep(2 ** (i + 1))
        raise SystemExit(f"cannot reach origin for {self.branch}: run the same command again later")

    def remote_subjects(self):
        if not self.fetch():
            return []
        return sh(["git", "log", "--format=%s", f"origin/{self.branch}"]).stdout.splitlines()

    def sync(self):
        if not self.fetch():
            return
        head = sh(["git", "rev-parse", "HEAD"]).stdout.strip()
        remote = sh(["git", "rev-parse", f"origin/{self.branch}"]).stdout.strip()
        if head == remote or sh(["git", "merge-base", "--is-ancestor", remote, "HEAD"], check=False).returncode == 0:
            return
        if sh(["git", "merge-base", "--is-ancestor", "HEAD", remote], check=False).returncode == 0:
            sh(["git", "merge", "-q", "--ff-only", f"origin/{self.branch}"])
            self.log(f"synced to origin/{self.branch} {remote[:12]}")
            return
        raise SystemExit(f"local HEAD and origin/{self.branch} have diverged: stop and report")

    def push(self, subject):
        for i in range(5):
            if sh(["git", "push", "-q", "origin", f"HEAD:refs/heads/{self.branch}"], check=False).returncode == 0:
                self.log(f"pushed: {subject}")
                return
            time.sleep(2 ** (i + 1))
        raise SystemExit(f"push to {self.branch} failed (the commit is kept; run the same command again)")

    def record(self, paths, subject, body=""):
        """Make the record commit once and push it; a commit made but not pushed is only pushed."""
        if subject in self.remote_subjects():
            return
        if sh(["git", "log", "-1", "--format=%s"]).stdout.strip() != subject:
            sh(["git", "add", "--"] + paths)
            env = dict(os.environ, **identity())
            subprocess.run(["git", "commit", "-q", "-m", subject + ("\n\n" + body if body else "")], cwd=REPO,
                           check=True, env=env)
        self.push(subject)


def main(machine, draw_path, cores):
    draw = json.loads(Path(draw_path).read_text())
    seeds = draw["machines"][machine]
    (HERE / "machine_log").mkdir(exist_ok=True)
    lock = open(HERE / "machine_log" / f"{machine}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(f"another copy of run_machine.py {machine} is running: this one exits")
    m = Machine(machine, draw)
    calib_subject = f"Race-order campaign ({draw['label']}): {machine} calibration record"
    runs_subject = f"Race-order campaign ({draw['label']}): {machine} run record"

    # 0. sync with the published branch, before writing anything (the published records carry the machine log)
    m.sync()
    m.log(f"start: draw {draw['label']} {draw['commit']}, seeds {seeds}, branch {m.branch}")

    # 1. machine check; on a start where it was already done (a resume, possibly on another host), the reference
    #    replay is run again into machine_log/ and must pass, so that every host that computes anything is checked
    mc = HERE / "machine_check" / f"{machine}.json"
    if not mc.exists():
        p = subprocess.run([sys.executable, str(HERE / "machine_check.py"), machine], cwd=HERE)
        m.log(f"machine check exit {p.returncode}")
        if not json.loads(mc.read_text())["passed"]:
            m.record([f"{REL}/machine_check/{machine}.json", f"{REL}/machine_log/{machine}.txt"], calib_subject,
                     "Machine check FAILED.")
            raise SystemExit("machine check failed: nothing runs")
    elif not json.loads(mc.read_text())["passed"]:
        raise SystemExit("machine check failed: nothing runs")
    else:
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        out = HERE / "machine_log" / f"{machine}.check_{stamp}.json"
        p = subprocess.run([sys.executable, str(HERE / "machine_check.py"), machine, f"out={out}"], cwd=HERE)
        m.log(f"machine check at restart ({out.name}) exit {p.returncode}")
        if p.returncode != 0:
            raise SystemExit("machine check at restart failed: this host runs nothing; report")

    # 2. stage D
    for s in seeds:
        if not (HERE / "calib" / str(s) / "CALIB.json").exists():
            m.log(f"stage D {s} start")
            p = subprocess.run([sys.executable, str(HERE / "calib_order.py"), str(s), f"cores={cores}"], cwd=HERE)
            if p.returncode != 0:
                m.log(f"stage D {s} stopped the machine (exit {p.returncode})")
                raise SystemExit(f"stage D of {s} stopped the machine: report")
        c = json.loads((HERE / "calib" / str(s) / "CALIB.json").read_text())
        m.log(f"stage D {s}: eligible={c['eligible']} cause={c['cause']}")

    # 3. calibration record
    checks = [f"{REL}/machine_log/{f.name}" for f in sorted((HERE / "machine_log").glob(f"{machine}.check_*.json"))]
    m.record([f"{REL}/machine_check/{machine}.json", f"{REL}/machine_log/{machine}.txt"] + checks
             + [f"{REL}/calib/{s}" for s in seeds], calib_subject)

    # 4. noisy runs
    eligible = [s for s in seeds if json.loads((HERE / "calib" / str(s) / "CALIB.json").read_text())["eligible"] is True]
    if runs_subject not in m.remote_subjects():
        for s in eligible:
            m.log(f"runs {s} start")
            p = subprocess.Popen([sys.executable, str(HERE / "run_instance.py"), str(s), f"record=origin/{m.branch}",
                                  f"cores={cores}"], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True)
            for line in p.stdout:     # DONE / FAILED lines and any barrier restoration go to the machine log
                m.log("  " + line.rstrip())
            if p.wait() != 0:
                raise SystemExit(f"runs of {s} stopped (exit {p.returncode}): run the same command again")
            m.log(f"runs {s} done")
            stale = sorted((HERE / "runs" / str(s)).glob("*.tmp"))
            for f in stale:
                f.unlink()
            if stale:
                m.log(f"runs {s}: removed {len(stale)} interrupted writes: {[f.name for f in stale]}")

    # 5. run record
    logs = [f"{REL}/machine_log/{f.name}" for f in sorted((HERE / "machine_log").iterdir())
            if f.name.startswith(f"{machine}.") and f.suffix in (".txt", ".json")]
    m.record([f"{REL}/runs/{s}" for s in eligible] + logs, runs_subject)
    m.log("finished")


if __name__ == "__main__":
    a = dict(x.split("=", 1) for x in sys.argv[3:])
    main(sys.argv[1], sys.argv[2], int(a.get("cores", 4)))
