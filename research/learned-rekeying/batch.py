"""Run the experiment's jobs, at most 4 at a time, resumably (a job whose record says done is skipped).

  python3 -I batch.py RUNS_DIR
Writes RUNS_DIR/<job>/ (the run folder), RUNS_DIR/<job>.log, RUNS_DIR/STATUS.json, RUNS_DIR/DONE at the end.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
A, B, C, CTRL = "XOR3_63563", "XOR3_87342", "XOR3_15785", "XOR3_10738"
JOBS = [  # (variant, instance, round): the key tests first, then order, wiring, the remaining masks, then noise
    ("mask_out", A, 0), ("mask_or_g1", B, 0), ("mask_or_g1", C, 0), ("ref", CTRL, 0),
    ("mask_out", B, 0), ("rr", A, 0), ("rr", B, 0), ("xnor", CTRL, 0),
    ("rev", A, 0), ("rev", B, 0), ("rr", C, 0), ("rr", CTRL, 0),
    ("xnor", A, 0), ("xnor", B, 0), ("xnor", C, 0), ("rev", C, 0),
    ("rev", CTRL, 0), ("mask_out", C, 0), ("mask_out", CTRL, 0), ("mask_or_g1", A, 0), ("mask_or_g1", CTRL, 0),
    ("rr", A, 4), ("mask_out", A, 4), ("rr", CTRL, 4), ("xnor", CTRL, 4),
]
lock = threading.Lock()


def name(j):
    v, i, r = j
    return f"{i}_{v}_N{r}"


def done(runs, j):
    f = runs / name(j) / "noisy_record.json"
    return f.exists() and json.loads(f.read_text()).get("status") == "done"


def save(runs, status):
    with lock:
        (runs / "STATUS.json").write_text(json.dumps(status, indent=1) + "\n")


def run(runs, j, status):
    n = name(j)
    if done(runs, j):
        status[n] = dict(status="done", note="already done")
        save(runs, status)
        return
    status[n] = dict(status="running", started=time.strftime("%FT%TZ", time.gmtime()))
    save(runs, status)
    t0 = time.time()
    with (runs / f"{n}.log").open("w") as log:
        rc = subprocess.run([sys.executable, "-B", str(HERE / "variant_run.py"), j[0], j[1], str(runs / n), str(j[2])],
                            stdout=log, stderr=subprocess.STDOUT).returncode
    status[n] = dict(status="done" if rc == 0 and done(runs, j) else f"failed (exit {rc})",
                     wall_s=round(time.time() - t0), ended=time.strftime("%FT%TZ", time.gmtime()))
    save(runs, status)


def main(argv):
    runs = Path(argv[0])
    runs.mkdir(parents=True, exist_ok=True)
    status = {name(j): dict(status="queued") for j in JOBS}
    save(runs, status)
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(lambda j: run(runs, j, status), JOBS))
    (runs / "DONE").write_text(time.strftime("%FT%TZ\n", time.gmtime()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
