"""Noisy runs of one eligible instance of the race-order campaign.

  run_instance.py SEED record=REF [cores=N]

Barrier: REF is the remote ref of this machine's calibration record (e.g. origin/research/order-campaign-<label>-<P8>-K01). The
ref is fetched, and calib/SEED/CALIB.json and calib/SEED/race.json must be byte-identical to the files in it; a local
copy that differs is restored from the record (and the restoration printed), so the runs always use the published
calibration. A run is never rerun: a run with any file already written (verify, seedcheck, truth or failed) is
left as it is; only runs with no file at all are run (after an interruption, such a run gives the same result, the
simulation being deterministic for its FAKEPID).

Reads calib/SEED/race.json (frozen by calib_order.py). Runs n = 1..8 with the owner story ("late": a single winner's
loser gets the owner's learning reads) and n = 9 without owner (story "none"), each with noise seeded by
FAKEPID = 100 * SEED + 60 + n, each in its own ordrive.py process with a time limit of TIME_LIMIT_S. Writes, under
runs/SEED/, one file per run and kind, each written atomically (temporary name per process), in this order:
  n.verify      the VERIFY line (what the verifier may read);
  n.seedcheck   the FAKEPID expected and the one the simulator received, and any preload warning (JSON);
  n.truth       the TRUTH line (the reference trace, opened by the analysis only after classification);
A run is completed when its three files are there.
  n.failed      for a run that did not complete: its cause ("time limit", or the return code), and its output's end.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER_RUNS, CONTROL_RUN = range(1, 9), 9
TIME_LIMIT_S = 3600


def fakepid(seed, n):
    return 100 * seed + 60 + n


def write_atomic(path, text):
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def barrier(seed, ref):
    """The calibration files must be those of the published record. A local file that differs (for instance written
    late by an orphaned process) is restored from the record, and the restoration is printed (machine log)."""
    remote, _, branch = ref.partition("/")
    subprocess.run(["git", "fetch", "-q", remote, f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}"], cwd=HERE,
                   check=True)    # explicit refspec: a fresh clone's fetch refspec may not cover this branch
    for f in ("CALIB.json", "race.json"):
        rel = f"research/order-campaign/calib/{seed}/{f}"
        pub = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=HERE, capture_output=True, check=True).stdout
        local = HERE / "calib" / str(seed) / f
        if not local.exists() or pub != local.read_bytes():
            write_atomic(local, pub.decode())
            print(f"BARRIER {seed}: {f} restored from {ref}", flush=True)


def run_one(seed, n, cfg_path, d):
    name = f"o{seed}_{n}"
    cmd = [sys.executable, str(HERE / "ordrive.py"), "run", name, str(cfg_path), f"fakepid={fakepid(seed, n)}"]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE, timeout=TIME_LIMIT_S)
    except subprocess.TimeoutExpired as e:
        write_atomic(d / f"{n}.failed", f"time limit\n{(e.stdout or b'')[-3000:]!r}")
        return n, "FAILED"
    v = [l for l in p.stdout.splitlines() if l.startswith("VERIFY ")]
    t = [l for l in p.stdout.splitlines() if l.startswith("TRUTH ")]
    if p.returncode != 0 or len(v) != 1 or len(t) != 1:
        write_atomic(d / f"{n}.failed", f"return code {p.returncode}\n{(p.stdout + p.stderr)[-3000:]}")
        return n, "FAILED"
    tr = json.loads(t[0].split(" ", 2)[2])
    write_atomic(d / f"{n}.verify", v[0] + "\n")
    write_atomic(d / f"{n}.seedcheck", json.dumps(dict(name=name, fakepid_expected=fakepid(seed, n),
                                                        fakepid_seen=tr.get("fakepid_seen"),
                                                        shim_warning=tr.get("shim_warning"))) + "\n")
    write_atomic(d / f"{n}.truth", t[0] + "\n")
    return n, "DONE"


def main(seed, ref, cores):
    barrier(seed, ref)
    d = HERE / "runs" / str(seed)
    d.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((HERE / "calib" / str(seed) / "race.json").read_text())
    assert cfg["seed"] == seed
    for n, story in [(n, "late") for n in OWNER_RUNS] + [(CONTROL_RUN, "none")]:
        text = json.dumps(dict(cfg, story=story), indent=1)
        c = d / f"cfg_{n}.json"
        if c.exists():
            assert c.read_text() == text, f"{c} differs from the frozen configuration"
        else:
            write_atomic(c, text)
    todo = [n for n in list(OWNER_RUNS) + [CONTROL_RUN]
            if not any((d / f"{n}.{k}").exists() for k in ("verify", "seedcheck", "truth", "failed"))]
    with ThreadPoolExecutor(cores) as ex:
        for n, state in ex.map(lambda n: run_one(seed, n, d / f"cfg_{n}.json", d), todo):
            print(state, seed, n, flush=True)


if __name__ == "__main__":
    args = dict(a.split("=", 1) for a in sys.argv[2:])
    main(int(sys.argv[1]), args["record"], int(args.get("cores", 4)))
