"""Plan v5, LAUNCHER_DESIGN.md §3.3: campaign.py run vs launch_v5.py run on the same test template, and the diff.
Development only. Needs ngspice, Lean 4.35.0, the PDK and the pinned environment (the environment test session).

  identity_diff.py WORKDIR [PLAN_KEY=K02]

It builds, with tests/test_campaign.py's own Work helpers (a fresh clone of this branch with its kit and noise
worktrees, a local bare seal remote per driver, a test template, plan_split3's plans on NOT1 6212/6213, m = 8), two
roots of the same plan (K02 = NOT1_6213 by default): A by `campaign.py run test`, B by `launch_v5.py run test`, each
against its own seal remote (one instance cannot be sealed twice on one branch). Then every file of A and B is
compared and classified:
- identical;
- expected difference, with its reason (the table of §3.3 and §9.9): times, pids, ENV.json's campaign block, the v5
  step and V5/, the seal of V5 (its prediction carries v5 fields), the files that list or hash those, launch_v5's own
  files;
- UNEXPECTED: anything else. The run fails (exit 1) if there is any.
Writes WORKDIR/IDENTITY_DIFF.json.
"""
import filecmp
import fnmatch
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))
import test_campaign as TC  # noqa: E402

PY = sys.executable
EXPECTED = [  # (glob on the relative path, reason)
    ("ENV.json", "the campaign block: driver launch_v5, its sha256 and steps_provider_sha256 (§3.2)"),
    ("TEMPLATE_CHECK.json", "the same three driver fields, recorded with the check (§3.2)"),
    ("INVENTORY_START", "uptime_s and the time"), ("INVENTORY_END", "uptime_s and the time"),
    ("DRIVER_PID", "another pid"), ("DRIVER_PIDS.log", "another pid, time and log name"),
    ("DISK_AT_LAUNCH.json", "free GB, and launch_v5's estimate"),
    ("driver*.log", "another driver's output"),
    ("RESULT.json", "times, cpu, the v5 fields (designated_noisy, eligible_v5, noisy_not_run, lost)"),
    ("RESULT_INSTANCES.json", "same as RESULT.json"),
    ("SHA256SUMS", "lists files that differ for the reasons above"), ("SHA256SUMS.instances", "same"),
    ("INSTANCES_DONE", "the time"), ("DONE", "the time"),
    ("*/status.json", "times, cpu_s, wall_s, and launch_v5's extra step v5"),
    ("*/SHA256SUMS", "lists the seal and V5 files"),
    ("*/V5/*", "launch_v5's v5 step only (§9.9)"), ("*/v5.log", "the v5 step's log"),
    ("*/seal/*", "the seal of V5: its prediction carries the v5 fields"),
    ("*/seal_push.json", "another remote, commit and time"), ("*/N*/SEAL_LOG.json", "another seal commit"),
    ("*/N*/comparison.json", "the seal's sha256 and commit inside the comparison"),
    ("*/N*/noisy_record.json", "the seal_log commit recorded by controls4"),
    ("*/N*/extract/*", "the extract of a record whose seal_log differs"),
    ("*/N*/trace.digest.json", "the raw's Date line"), ("*/*.log", "times and pids in the step logs"),
    ("*/N*/session.log", "times"), ("*/D/session.log", "times"), ("*/N*/input.spice", "the seal_log comment line"),
    ("RUNS_TABLE.tsv", "launch_v5 only"), ("JOURNAL.jsonl", "launch_v5 only"), ("CHECKS.json", "launch_v5 only"),
    ("OPS_NOTE.txt", "launch_v5 only"), ("CONTAINER_START.json", "launch_v5 only"), ("GUARD_EXEMPT.json", "only when a guard event happened"),
    ("kernel_build/*", "build products, times"), (".seal_log_work/*", "the other seal remote's working copy"),
    ("U_*/*", "times and the seal commit"),
]


def files(root):
    return {str(p.relative_to(root)) for p in Path(root).rglob("*") if p.is_file()}


def reason(rel):
    for g, why in EXPECTED:
        if fnmatch.fnmatch(rel, g):
            return why
    return None


def h(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(wd, key="K02"):
    w = TC.Work(wd)
    tr = w.tree("v5")["tree"]
    lv = Path(tr) / "research" / "layered-networks"
    rows, rc = {}, {}
    for drv, script in (("A_campaign", "campaign.py"), ("B_launch_v5", "launch_v5.py")):
        rem = w.remote(f"identity_{drv}")
        tt = w.template(f"identity_{drv}", rem)
        pl = w.plans(f"identity_{drv}", tr, tt)
        out = Path(wd) / f"root_{drv}"
        p = subprocess.run([PY, "-B", lv / script, "run", "test", tt, pl[key], out], capture_output=True, text=True,
                           cwd=lv)
        rc[drv] = dict(rc=p.returncode, tail=(p.stdout + p.stderr)[-2000:])
        rows[drv] = out
    A, B = rows["A_campaign"], rows["B_launch_v5"]
    fa, fb = files(A), files(B)
    res = dict(runs=rc, identical=[], expected=[], unexpected=[])
    for rel in sorted(fa | fb):
        if rel in fa and rel in fb and filecmp.cmp(A / rel, B / rel, shallow=False):
            res["identical"].append(rel)
            continue
        why = reason(rel)
        row = dict(file=rel, in_A=rel in fa, in_B=rel in fb,
                   sha_A=h(A / rel) if rel in fa else None, sha_B=h(B / rel) if rel in fb else None)
        (res["expected"] if why else res["unexpected"]).append(dict(row, reason=why))
    # second level: an "expected" difference must be ONLY its reason. Step statuses and outputs, and the records
    # without their seal_log, must agree; the comparisons' verdicts and differences must agree.
    sem = []
    for rel in sorted(fa & fb):
        a, b = A / rel, B / rel
        if fnmatch.fnmatch(rel, "*/status.json"):
            sa, sb = json.loads(a.read_text())["steps"], json.loads(b.read_text())["steps"]
            key = lambda st: {k: (v["status"], v.get("outputs")) for k, v in st.items() if k not in ("v5", "seal", "sealpush")}
            if key(sa) != key(sb):
                sem.append(dict(file=rel, what="step statuses or outputs differ", A=key(sa), B=key(sb)))
        elif fnmatch.fnmatch(rel, "*/N*/noisy_record.json"):
            ra, rb = (json.loads(x.read_text()) for x in (a, b))
            for r in (ra, rb):
                r.pop("seal_log", None)
                r.pop("cost", None)
            if ra != rb:
                sem.append(dict(file=rel, what="the record differs beyond seal_log and cost"))
        elif fnmatch.fnmatch(rel, "*/N*/comparison.json"):
            ca, cb = (json.loads(x.read_text()) for x in (a, b))
            if (ca.get("verdict"), ca.get("differences"), ca.get("compared")) != (cb.get("verdict"), cb.get("differences"),
                                                                                  cb.get("compared")):
                sem.append(dict(file=rel, what="verdict, differences or compared letters differ"))
    res["semantic_differences"] = sem
    res["summary"] = dict(identical=len(res["identical"]), expected=len(res["expected"]),
                          unexpected=len(res["unexpected"]), semantic=len(sem),
                          runs_ok=all(v["rc"] == 0 for v in rc.values()))
    (Path(wd) / "IDENTITY_DIFF.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res["summary"], indent=1))
    for x in res["unexpected"]:
        print("UNEXPECTED", x["file"], x["in_A"], x["in_B"])
    for x in sem:
        print("SEMANTIC", x["file"], x["what"])
    return res["summary"]["runs_ok"] and not res["unexpected"] and not sem


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    sys.exit(0 if main(*sys.argv[1:]) else 1)
