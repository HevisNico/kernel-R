"""The end of the machines' phase (PREDICTION.md §9): the tip of every record branch, fixed in a commit.

  cutoff.py LABEL DRAWCOMMIT [push]

Run by the coordinator when the machines' phase ends (every machine finished or stopped after the same error twice,
or 6 hours after the first machine session started), after the machine sessions have been stopped. Reads
DRAW_<LABEL>.json at DRAWCOMMIT; for every machine, records the commit at the tip of
research/order-campaign-<label>-<P8>-Knn on origin, or null if the branch does not exist. Writes
CUTOFF_<LABEL>.json in a commit whose parent is DRAWCOMMIT and which adds only that file, on the branch
research/order-campaign-<label>-<P8>-cutoff (pushed with the argument "push"; it is run once, with push, as soon
as the machines' phase ends: the owner's go for the rehearsal or campaign covers this push, given in advance,
PREDICTION.md §9). The
regeneration and the checks read the record branches at these commits only; later pushes are ignored.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REL = "research/order-campaign"


def git(*a, cwd=REPO, check=True, env=None):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=check, env=env)


def branch(label, publish, part):
    return f"research/order-campaign-{label}-{publish[:8]}-{part}"     # as run_machine.branch_name


def identity():
    shallow = git("rev-parse", "--is-shallow-repository").stdout.strip() == "true"
    git("fetch", "-q", *(["--depth=500"] if shallow else []), "origin", "+refs/heads/main:refs/remotes/origin/main")
    log = git("log", "--format=%an|%ae", "origin/main").stdout.splitlines()
    hit = next(l for l in log if l.startswith("Nicolas Breuillaud|") and "users.noreply.github.com" in l)
    name, email = hit.split("|", 1)
    return {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email}


def main(label, draw_commit, push):
    draw = json.loads(git("show", f"{draw_commit}:{REL}/DRAW_{label.upper()}.json").stdout)
    tips = {}
    for k in draw["machines"]:
        p = git("ls-remote", "--exit-code", "origin", f"refs/heads/{branch(label, draw['commit'], k)}", check=False)
        if p.returncode == 2:
            tips[k] = None
        elif p.returncode == 0:
            tips[k] = p.stdout.split()[0]
        else:
            raise SystemExit(f"cannot reach origin for {k}: run again")
    cut = dict(format="order-campaign-cutoff/1", label=label, draw_commit=draw_commit,
               time_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), tips=tips)
    cut_branch = branch(label, draw["commit"], "cutoff")
    with tempfile.TemporaryDirectory() as wt:
        git("worktree", "add", "-q", "--detach", wt, draw_commit)
        try:
            f = Path(wt) / REL / f"CUTOFF_{label.upper()}.json"
            f.write_text(json.dumps(cut, indent=1) + "\n")
            git("add", str(f), cwd=wt)
            git("commit", "-q", "-m", f"Race-order campaign ({label}): end of the machines' phase", cwd=wt,
                env=dict(os.environ, **identity()))
            sha = git("rev-parse", "HEAD", cwd=wt).stdout.strip()
            if push:
                git("push", "-q", "origin", f"{sha}:refs/heads/{cut_branch}")
        finally:
            git("worktree", "remove", "--force", wt)
    print("CUTOFF", label, sha, "pushed" if push else "not pushed", json.dumps(tips), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "push")
