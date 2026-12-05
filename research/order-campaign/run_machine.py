"""One machine's whole share of the race-order campaign (or of its rehearsal), resumable.

  run_machine.py Knn DRAW.json [cores=N]

Steps (PREDICTION.md §9), each skipped if its result is already there, so that the same command resumes after an
interruption (the simulations are deterministic: a step interrupted before writing its result gives the same result
when started again; a result once written is never recomputed):
 1. machine_check.py Knn (blocking). On failure: machine_check/Knn.json is committed and pushed, and nothing else runs.
 2. calib_order.py SEED for each of the machine's seeds (DRAW.json "machines"), in draw order, if calib/SEED/CALIB.json
    is not there yet.
 3. One calibration record commit (machine_check/Knn.json, calib/SEED/ of its seeds) on branch
    research/order-campaign-Knn, pushed once.
 4. run_instance.py SEED record=origin/research/order-campaign-Knn for each eligible seed (barrier, then the 9 runs;
    a run with any file already written is not run again).
 5. One run record commit (runs/SEED/ of its eligible seeds), pushed once.
Commits are authored and committed as the repository owner, with the identity found in the history of origin/main.
Every step is logged to machine_log/Knn.txt (committed with the run record).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REL = "research/order-campaign"


def sh(cmd, check=True, **kw):
    return subprocess.run(cmd, cwd=REPO, check=check, capture_output=True, text=True, **kw)


def identity():
    log = sh(["git", "log", "-60", "--format=%an|%ae", "origin/main"]).stdout.splitlines()
    hit = next(l for l in log if l.startswith("Nicolas Breuillaud|") and "users.noreply.github.com" in l)
    name, email = hit.split("|", 1)
    return {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email}


def commit_push(machine, paths, message, log):
    import os
    env = dict(os.environ, **identity())
    sh(["git", "add", "--"] + paths)
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=REPO, check=True, env=env)
    branch = f"research/order-campaign-{machine}"
    for i in range(5):
        if sh(["git", "push", "-q", "origin", f"HEAD:refs/heads/{branch}"], check=False).returncode == 0:
            log(f"pushed: {message.splitlines()[0]}")
            return
        time.sleep(2 ** (i + 1))
    raise SystemExit(f"push to {branch} failed")


def remote_has(machine, subject):
    branch = f"research/order-campaign-{machine}"
    if sh(["git", "fetch", "-q", "origin", branch], check=False).returncode != 0:
        return False
    subjects = sh(["git", "log", "--format=%s", f"origin/{branch}"]).stdout.splitlines()
    return subject in subjects


def main(machine, draw_path, cores):
    draw = json.loads(Path(draw_path).read_text())
    seeds = draw["machines"][machine]
    (HERE / "machine_log").mkdir(exist_ok=True)
    logf = HERE / "machine_log" / f"{machine}.txt"

    def log(msg):
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {machine} {msg}"
        print(line, flush=True)
        with open(logf, "a") as f:
            f.write(line + "\n")
    log(f"start: draw {draw['label']} {draw['commit']}, seeds {seeds}")
    calib_subject = f"Race-order campaign ({draw['label']}): {machine} calibration record"
    runs_subject = f"Race-order campaign ({draw['label']}): {machine} run record"

    # 1. machine check
    mc = HERE / "machine_check" / f"{machine}.json"
    if not mc.exists():
        p = subprocess.run([sys.executable, str(HERE / "machine_check.py"), machine], cwd=HERE)
        log(f"machine check exit {p.returncode}")
    if not json.loads(mc.read_text())["passed"]:
        if not remote_has(machine, calib_subject):
            commit_push(machine, [f"{REL}/machine_check/{machine}.json"], calib_subject + "\n\nMachine check FAILED.", log)
        raise SystemExit("machine check failed: nothing runs")

    # 2. stage D
    for s in seeds:
        if not (HERE / "calib" / str(s) / "CALIB.json").exists():
            log(f"stage D {s} start")
            subprocess.run([sys.executable, str(HERE / "calib_order.py"), str(s), f"cores={cores}"], cwd=HERE, check=True)
        c = json.loads((HERE / "calib" / str(s) / "CALIB.json").read_text())
        log(f"stage D {s}: eligible={c['eligible']} cause={c['cause']}")

    # 3. calibration record
    if not remote_has(machine, calib_subject):
        commit_push(machine, [f"{REL}/machine_check/{machine}.json"] + [f"{REL}/calib/{s}" for s in seeds],
                    calib_subject, log)

    # 4. noisy runs
    eligible = [s for s in seeds if json.loads((HERE / "calib" / str(s) / "CALIB.json").read_text())["eligible"] is True]
    for s in eligible:
        log(f"runs {s} start")
        subprocess.run([sys.executable, str(HERE / "run_instance.py"), str(s),
                        f"record=origin/research/order-campaign-{machine}", f"cores={cores}"], cwd=HERE, check=True)
        log(f"runs {s} done")

    # 5. run record
    if not remote_has(machine, runs_subject):
        log("run record")
        commit_push(machine, [f"{REL}/runs/{s}" for s in eligible] + [f"{REL}/machine_log/{machine}.txt"],
                    runs_subject, log)
    log("finished")


if __name__ == "__main__":
    a = dict(x.split("=", 1) for x in sys.argv[3:])
    main(sys.argv[1], sys.argv[2], int(a.get("cores", 4)))
