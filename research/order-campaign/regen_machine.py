"""Regeneration check of one machine's records (PREDICTION.md §10), run on a fresh session after every machine ended.

  regen_machine.py Knn DRAW.json [cores=N]

The session starts from the draw commit; the machine's record branch research/order-campaign-<label>-Knn is fetched
and its files are read from it (never from a local copy). Writes regen/Knn.json and pushes it, once, as the commit
"Race-order campaign (<label>): Knn regeneration" on research/order-campaign-<label>-regen-Knn.
 1. Stage D: the machine's first eligible instance in draw order (or, if none is eligible, its first drawn instance)
    is calibrated again into regen/calib/ with the frozen code; its CALIB.json must equal the published one except
    for the field "seconds", and its race.json (if any) must be byte-identical.
 2. Runs: on that machine's eligible instances, the counted tie with the lowest (seed order, n) and the counted late
    loser with the lowest (seed order, n), read from the published TRUTH files, are run again with their published
    configuration and FAKEPID; the VERIFY and TRUTH lines must be byte-identical to the published n.verify and
    n.truth.
 3. Diagnosis only: every run of the machine that is not completed (no n.truth) is run again, and the outcome is
    recorded; it changes no verdict by itself.
Only one copy runs at a time; resumable (each result is kept in regen/Knn.partial.json).
"""
import fcntl
import json
import subprocess
import sys
from pathlib import Path

from run_machine import Machine, REL

HERE = Path(__file__).resolve().parent
ALL_RUNS = range(1, 10)


def show(ref, rel):
    p = subprocess.run(["git", "show", f"{ref}:{REL}/{rel}"], cwd=HERE, capture_output=True)
    return p.stdout if p.returncode == 0 else None


def replay(ref, seed, n):
    cfg = show(ref, f"runs/{seed}/cfg_{n}.json")
    d = HERE / "regen" / "cfg"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{seed}_{n}.json").write_bytes(cfg)
    p = subprocess.run([sys.executable, str(HERE / "ordrive.py"), "run", f"o{seed}_{n}", str(d / f"{seed}_{n}.json"),
                        f"fakepid={100 * seed + 60 + n}"], cwd=HERE, capture_output=True, text=True, timeout=3600)
    v = [l for l in p.stdout.splitlines() if l.startswith("VERIFY ")]
    t = [l for l in p.stdout.splitlines() if l.startswith("TRUTH ")]
    return (v[0] if len(v) == 1 else None), (t[0] if len(t) == 1 else None)


def main(machine, draw_path, cores):
    draw = json.loads(Path(draw_path).read_text())
    seeds = draw["machines"][machine]
    (HERE / "regen").mkdir(exist_ok=True)
    lock = open(HERE / "regen" / f"{machine}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("another copy is running: this one exits")
    src = Machine(machine, draw, logf=HERE / "regen" / f"{machine}.txt")
    if not src.fetch():
        raise SystemExit(f"no branch {src.branch}: the machine is lost; nothing to regenerate")
    ref = f"origin/{src.branch}"
    part = HERE / "regen" / f"{machine}.partial.json"
    res = json.loads(part.read_text()) if part.exists() else dict(machine=machine, record=ref)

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
            same_race = (not rj.exists() and show(ref, f"calib/{s}/race.json") is None) or \
                        (rj.exists() and rj.read_bytes() == show(ref, f"calib/{s}/race.json"))
            res["stage_d"] = dict(seed=s, ok=same and same_race, calib_equal=same, race_equal=same_race)
        save()
    # 2. runs
    if "runs" not in res:
        picks, done = {}, set()
        for s in elig:
            for n in ALL_RUNS:
                t = show(ref, f"runs/{s}/{n}.truth")
                if t is None or n == 9:
                    continue
                story = json.loads(t.decode().strip().split(" ", 2)[2])["story"]
                kind = "tie" if story == "tie" else ("late" if story.endswith("_wins_late_loser") else None)
                if kind and kind not in picks:
                    picks[kind] = (s, n)
        res["runs"] = {}
        for kind, (s, n) in sorted(picks.items()):
            v, t = replay(ref, s, n)
            ok = v is not None and t is not None and (v + "\n").encode() == show(ref, f"runs/{s}/{n}.verify") \
                and (t + "\n").encode() == show(ref, f"runs/{s}/{n}.truth")
            res["runs"][kind] = dict(seed=s, n=n, ok=ok)
            save()
    # 3. diagnosis: not-completed runs
    if "not_completed_replays" not in res:
        res["not_completed_replays"] = {}
        for s in elig:
            for n in ALL_RUNS:
                if show(ref, f"runs/{s}/{n}.truth") is None:
                    v, t = replay(ref, s, n)
                    res["not_completed_replays"][f"o{s}_{n}"] = dict(completed=v is not None and t is not None,
                                                                     verify=v)
                    save()
    res["passed"] = bool(res["stage_d"]["ok"]) and all(r["ok"] for r in res["runs"].values())
    out = HERE / "regen" / f"{machine}.json"
    out.write_text(json.dumps(res, indent=1))
    dst = Machine(machine, dict(draw, label=f"{draw['label']}-regen"), logf=HERE / "regen" / f"{machine}.txt")
    dst.record([f"{REL}/regen/{machine}.json"], f"Race-order campaign ({draw['label']}): {machine} regeneration")
    print("REGENERATION", machine, "passed" if res["passed"] else "FAILED", flush=True)


if __name__ == "__main__":
    a = dict(x.split("=", 1) for x in sys.argv[3:])
    main(sys.argv[1], sys.argv[2], int(a.get("cores", 4)))
