"""Regeneration check of one machine's records (PREDICTION.md §10), run on a fresh session after the cutoff.

  regen_machine.py Knn LABEL CUTOFFCOMMIT [cores=N]

CUTOFF_<LABEL>.json is read at CUTOFFCOMMIT (cutoff.py); the machine's records are read at the commit it gives for
research/order-campaign-<label>-<P8>-Knn (never from a local copy, never from a later push). Writes regen/Knn.json and
pushes it, once, as "Race-order campaign (<label>): Knn regeneration" on research/order-campaign-<label>-<P8>-regen-Knn.
 1. Stage D: the machine's first eligible instance in draw order (or, if none is eligible, its first drawn instance
    with a published calibration) is calibrated again into regen/calib/ with the frozen code; its CALIB.json must
    equal the published one except for the field "seconds", and its race.json (if any) must be byte-identical.
 2. Runs: among the machine's counted owner runs (story tie or X_wins_late_loser, noise seed checked), the tie and
    the late loser with the lowest (draw order, n) are run again with their published configuration and FAKEPID;
    the VERIFY and TRUTH lines must be byte-identical to the published n.verify and n.truth. A machine with no such
    run (for instance no run record) has nothing to compare here.
 3. Every run of an eligible instance that is not completed at the cutoff (no n.truth) and has a published
    configuration is run again. The outcome is recorded; if the replay completes with a story that would be counted
    and a class that would refute (PREDICTION.md §7), it is listed under "exposed": the analysis then does not allow
    CONFIRMED. A run with no published configuration is recorded as "not started".
Before anything, the regeneration host runs the machine check (reference replay); if it fails, nothing is regenerated
(the session reports, and the regeneration is run again on another host). Passed = step 1 matches and every
comparison of step 2 matches. Only one copy runs at a time; resumable (each result
is kept in regen/Knn.partial.json).
"""
import fcntl
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys
from pathlib import Path

import verify_blind
from analyze_campaign import expected, wrong_winner
from run_machine import Machine, REL, branch_name

HERE = Path(__file__).resolve().parent
ALL_RUNS = range(1, 10)


def git(*a, check=True):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, check=check)


def show(ref, rel):
    p = git("show", f"{ref}:{REL}/{rel}", check=False)
    return p.stdout if p.returncode == 0 else None


def seed_ok(ref, s, n):
    b = show(ref, f"runs/{s}/{n}.seedcheck")
    if b is None:
        return False
    sc = json.loads(b)
    return type(sc.get("fakepid_seen")) is int and sc["fakepid_seen"] == 100 * s + 60 + n and not sc.get("shim_warning")


def replay(ref, s, n):
    """Returns (status, verify line, truth line); status is ok, not started, time limit or failed."""
    cfg = show(ref, f"runs/{s}/cfg_{n}.json")
    if cfg is None:
        return "not started", None, None
    d = HERE / "regen" / "cfg"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{s}_{n}.json").write_bytes(cfg)
    try:
        p = subprocess.run([sys.executable, str(HERE / "ordrive.py"), "run", f"o{s}_{n}", str(d / f"{s}_{n}.json"),
                            f"fakepid={100 * s + 60 + n}"], cwd=HERE, capture_output=True, text=True, timeout=3600)
    except subprocess.TimeoutExpired:
        return "time limit", None, None
    v = [l for l in p.stdout.splitlines() if l.startswith("VERIFY ")]
    t = [l for l in p.stdout.splitlines() if l.startswith("TRUTH ")]
    if p.returncode != 0 or len(v) != 1 or len(t) != 1:
        return "failed", None, None
    return "ok", v[0], t[0]


def main(machine, label, cutoff_commit, cores):
    draw = json.loads(show("HEAD", f"DRAW_{label.upper()}.json"))     # the session starts from the draw commit
    cb = branch_name(label, draw["commit"], "cutoff")
    git("fetch", "-q", "origin", f"+refs/heads/{cb}:refs/remotes/origin/{cb}")
    if git("rev-parse", f"origin/{cb}").stdout.decode().strip() != cutoff_commit:
        raise SystemExit(f"origin/{cb} is not the cutoff commit {cutoff_commit}: stop and report")
    cut = json.loads(show(cutoff_commit, f"CUTOFF_{label.upper()}.json"))
    # HEAD is the draw commit, or (on a rerun after a refused push) the regeneration commit kept on top of it
    if git("merge-base", "--is-ancestor", cut["draw_commit"], "HEAD", check=False).returncode != 0 or \
            git("diff", "--name-only", cut["draw_commit"], "HEAD", "--", f"{REL}/DRAW_{label.upper()}.json").stdout.strip():
        raise SystemExit("this session does not start from the cutoff's draw commit: stop and report")
    seeds = draw["machines"][machine]
    (HERE / "regen").mkdir(exist_ok=True)
    lock = open(HERE / "regen" / f"{machine}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("another copy is running: this one exits")
    p = subprocess.run([sys.executable, str(HERE / "machine_check.py"), f"R{machine}",   # at every start: a resume
                        f"out={HERE / 'regen' / f'{machine}.host_check.json'}"], cwd=HERE)   # may be on a new host
    if p.returncode != 0:
        raise SystemExit("the machine check of this regeneration host failed: it regenerates nothing; report")
    ref = cut["tips"].get(machine)
    if ref is None:
        raise SystemExit(f"{machine} had no record branch at the cutoff: the machine is lost; nothing to regenerate")
    b = branch_name(label, draw["commit"], machine)
    git("fetch", "-q", "origin", f"+refs/heads/{b}:refs/remotes/origin/{b}")
    part = HERE / "regen" / f"{machine}.partial.json"
    res = json.loads(part.read_text()) if part.exists() else dict(machine=machine, record=ref, host_check="passed")

    def save():
        part.write_text(json.dumps(res, indent=1))

    calib = {s: json.loads(b) for s in seeds if (b := show(ref, f"calib/{s}/CALIB.json")) is not None}
    elig = [s for s in seeds if s in calib and calib[s]["eligible"] is True]
    # 1. stage D
    if "stage_d" not in res:
        s = elig[0] if elig else next((x for x in seeds if x in calib), None)
        if s is None:
            res["stage_d"] = dict(seed=None, ok=False, reason="no published calibration")
        else:
            subprocess.run([sys.executable, str(HERE / "calib_order.py"), str(s), f"cores={cores}",
                            f"out={HERE / 'regen' / 'calib'}"], cwd=HERE, check=True)
            new = json.loads((HERE / "regen" / "calib" / str(s) / "CALIB.json").read_text())
            same = {k: v for k, v in new.items() if k != "seconds"} == {k: v for k, v in calib[s].items() if k != "seconds"}
            rj = HERE / "regen" / "calib" / str(s) / "race.json"
            pub = show(ref, f"calib/{s}/race.json")
            same_race = (not rj.exists() and pub is None) or (rj.exists() and rj.read_bytes() == pub)
            res["stage_d"] = dict(seed=s, ok=same and same_race, calib_equal=same, race_equal=same_race)
        save()
    # 2. counted runs
    if "runs" not in res:
        picks = {}
        for s in elig:
            for n in range(1, 9):
                t = show(ref, f"runs/{s}/{n}.truth")
                if t is None or show(ref, f"runs/{s}/{n}.verify") is None or not seed_ok(ref, s, n):
                    continue
                story = json.loads(t.decode().strip().split(" ", 2)[2])["story"]
                kind = "tie" if story == "tie" else ("late" if story.endswith("_wins_late_loser") else None)
                if kind and kind not in picks:
                    picks[kind] = (s, n)
        res["runs"] = {}
        for kind, (s, n) in sorted(picks.items()):
            st, v, t = replay(ref, s, n)
            ok = st == "ok" and (v + "\n").encode() == show(ref, f"runs/{s}/{n}.verify") \
                and (t + "\n").encode() == show(ref, f"runs/{s}/{n}.truth")
            res["runs"][kind] = dict(seed=s, n=n, status=st, ok=ok)
            save()
    # 3. runs not completed at the cutoff
    if "not_completed_replays" not in res:
        res["not_completed_replays"], res["exposed"] = {}, []
        todo = [(s, n) for s in elig for n in ALL_RUNS if show(ref, f"runs/{s}/{n}.truth") is None]
        with ThreadPoolExecutor(cores) as tp:      # in parallel, so that time-limit runs fit in the regeneration window
            done = list(tp.map(lambda sn: replay(ref, *sn), todo))
        for (s, n), (st, v, t) in zip(todo, done):
            rec = dict(status=st)
            if st == "ok":
                story = json.loads(t.split(" ", 2)[2])["story"]
                cls = verify_blind.classify(verify_blind.parse(v)[1])
                kind = "owner" if n != 9 else "control"
                exp = expected(kind, story)
                refutes = (exp is not None and cls != exp) or (kind == "owner" and wrong_winner(story, cls)) \
                    or (kind == "control" and cls in ("LATE_A", "LATE_B"))
                rec.update(story=story, cls=cls, would_refute=refutes)
                if refutes:
                    res["exposed"].append(f"o{s}_{n}")
            res["not_completed_replays"][f"o{s}_{n}"] = rec
            save()
    res["passed"] = bool(res["stage_d"]["ok"]) and all(r["ok"] for r in res["runs"].values())
    (HERE / "regen" / f"{machine}.json").write_text(json.dumps(res, indent=1))
    dst = Machine(machine, draw, logf=HERE / "regen" / f"{machine}.txt", part=f"regen-{machine}")
    dst.record([f"{REL}/regen/{machine}.json", f"{REL}/regen/{machine}.host_check.json"],
               f"Race-order campaign ({label}): {machine} regeneration")
    print("REGENERATION", machine, "passed" if res["passed"] else "FAILED", "exposed:", res["exposed"], flush=True)


if __name__ == "__main__":
    a = dict(x.split("=", 1) for x in sys.argv[4:])
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(a.get("cores", 4)))
