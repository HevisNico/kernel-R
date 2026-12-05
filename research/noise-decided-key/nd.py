"""Driver of the single-cell test of PLAN.md. Runs ../circuit/run.py in refresh mode, keeps each result CSV.

  nd.py run NAME VINIT N [fakepid=J] [rlk=R] [tper=T]   one run (J: noise on with FAKEPID = 560470000 + J; none:
                                                 noiseless; T: pulse period in s, through run_tper.py)
  nd.py batch FILE [cores=4]                     runs every line "NAME VINIT N [opts]" of FILE not yet done
  nd.py count NAME                               the count of a run: silent pulses before the first two fires in a row

Results go to runs/NAME.csv (or runs/NAME.failed). Section tt_mm, mismatch seed 56047, 27 C.
"""
import os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CIRCUIT = HERE.parent / "circuit"
RUNS = HERE / "runs"
SEED, BASE = 56047, 560470000


def shim():
    so = CIRCUIT / "work" / "fakepid.so"
    if not so.exists():
        (CIRCUIT / "work").mkdir(exist_ok=True)
        tmp = so.with_suffix(f".{os.getpid()}.tmp")      # compile to a temporary file, then rename: parallel runs
        subprocess.run(["gcc", "-shared", "-fPIC", "-O2", "-o", str(tmp), str(CIRCUIT / "repetition" / "fakepid.c")], check=True)
        os.replace(tmp, so)                                 # never see a half-written shim (fix after T4)
    return so


def run(name, vinit, n, fakepid=None, rlk=None, tper=None):
    RUNS.mkdir(exist_ok=True)
    (CIRCUIT / "ndk").mkdir(exist_ok=True)
    if not (CIRCUIT / ".spiceinit").exists():
        shutil.copy(CIRCUIT / "spiceinit.txt", CIRCUIT / ".spiceinit")
    script = "run.py" if tper is None else str(HERE / "run_tper.py")
    args = [sys.executable, "-I", script, "refresh", name, "tt_mm", str(n), f"seed={SEED}", "dir=ndk", f"vinit={vinit}"]
    env = dict(os.environ)
    if tper is not None:
        env["ND_TPER"] = str(tper)
    if fakepid is not None:
        args.append("nz=1")
        env.update(LD_PRELOAD=str(shim()), FAKEPID=str(BASE + int(fakepid)))
    if rlk is not None:
        args.append(f"rlk={rlk}")
    p = subprocess.run(args, cwd=CIRCUIT, env=env, capture_output=True, text=True)
    for ext in ("csv", "failed", "restfire"):
        src = CIRCUIT / "ndk" / f"{name}.{ext}"
        if src.exists():
            shutil.move(src, RUNS / f"{name}.{ext}")
    return name, p.returncode, p.stdout.strip()[-200:]


def rows(name):
    lines = (RUNS / f"{name}.csv").read_text().splitlines()
    head = lines[0].split(",")
    return [dict(zip(head, l.split(","))) for l in lines[1:]]


def count(name):
    """Silent pulses before the first pair of consecutive fires; None if undecided."""
    f = [int(r["fired"]) for r in rows(name)]
    for i in range(len(f) - 1):
        if f[i] and f[i + 1]:
            return sum(1 for x in f[:i] if not x)
    return None


def parse(line):
    parts = line.split()
    kw = dict(p.split("=") for p in parts[3:])
    return parts[0], parts[1], int(parts[2]), kw.get("fakepid"), kw.get("rlk"), kw.get("tper")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        print(run(*parse(" ".join(sys.argv[2:]))))
    elif cmd == "batch":
        cores = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 else 4
        jobs = [parse(l) for l in Path(sys.argv[2]).read_text().splitlines() if l.strip()]
        todo = [j for j in jobs if not (RUNS / f"{j[0]}.csv").exists()]
        with ThreadPoolExecutor(cores) as ex:
            for r in ex.map(lambda j: run(*j), todo):
                print(*r, flush=True)
    elif cmd == "count":
        print(count(sys.argv[2]))
