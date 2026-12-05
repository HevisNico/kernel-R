"""Noisy runs of one eligible instance of the race-order campaign.

  run_instance.py SEED [cores=N]

Reads calib/SEED/race.json (frozen by calib_order.py). Runs n = 1..8 with the owner story ("late": a single winner's
loser gets the owner's learning reads) and n = 9 without owner (story "none"), each with noise seeded by
FAKEPID = 100 * SEED + 60 + n, each in its own ordrive.py process. Writes, under runs/SEED/:
  verify.txt   the VERIFY lines only (what the verifier may read), in run order;
  truth.txt    the TRUTH lines (the reference trace, opened by the analysis only after classification);
  n.failed     for a run that did not complete: its return code and the end of its output.
A run already present in both files is not run again.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER_RUNS, CONTROL_RUN = range(1, 9), 9


def fakepid(seed, n):
    return 100 * seed + 60 + n


def run_one(seed, n, cfg_path):
    name = f"o{seed}_{n}"
    cmd = [sys.executable, str(HERE / "ordrive.py"), "run", name, str(cfg_path), f"fakepid={fakepid(seed, n)}"]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
    v = [l for l in p.stdout.splitlines() if l.startswith("VERIFY ")]
    t = [l for l in p.stdout.splitlines() if l.startswith("TRUTH ")]
    if p.returncode != 0 or len(v) != 1 or len(t) != 1:
        return n, None, None, f"return code {p.returncode}\n{(p.stdout + p.stderr)[-3000:]}"
    return n, v[0], t[0], None


def main(seed, cores):
    d = HERE / "runs" / str(seed)
    d.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((HERE / "calib" / str(seed) / "race.json").read_text())
    assert cfg["seed"] == seed
    for n, story in [(n, "late") for n in OWNER_RUNS] + [(CONTROL_RUN, "none")]:
        (d / f"cfg_{n}.json").write_text(json.dumps(dict(cfg, story=story), indent=1))
    done = set()
    for f in ("verify.txt", "truth.txt"):
        names = {l.split()[1] for l in (d / f).read_text().splitlines()} if (d / f).exists() else set()
        done = names if f == "verify.txt" else done & names
    todo = [n for n in list(OWNER_RUNS) + [CONTROL_RUN] if f"o{seed}_{n}" not in done]
    with ThreadPoolExecutor(cores) as ex:
        for n, v, t, err in ex.map(lambda n: run_one(seed, n, d / f"cfg_{n}.json"), todo):
            if err:
                (d / f"{n}.failed").write_text(err)
                print("FAILED", seed, n, flush=True)
                continue
            with open(d / "verify.txt", "a") as fv:
                fv.write(v + "\n")
            with open(d / "truth.txt", "a") as ft:
                ft.write(t + "\n")
            print("DONE", seed, n, flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), next((int(a.split("=")[1]) for a in sys.argv[2:] if a.startswith("cores=")), 4))
