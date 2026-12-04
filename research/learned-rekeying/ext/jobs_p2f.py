"""Coordinator side: the supplementary run with the corrected start (declared apart, see PLAN_EXT.md section 7).
Development only, not preregistered.

  python3 -I jobs_p2f.py RESULTS.json DEST OUT.json [WORKERS=W01,...,W16]

RESULTS.json is compare_ext.py's output and DEST the ingest folder. Every phase-2 group whose chain failed in step D
becomes group <id>_F1: the same jobs (chain, predict, ref, mask_or_g1, mask_out), renamed with the suffix, each with
"wrap": "fix" (runner.py then runs the chain through fixchain.py and the runs through diag_solver/optranwrap.py).
Groups whose chain failed at another step (e.g. the inverters, under overload) are left out: they are not the start
problem. Each group records the original group and its step-D status. A _F1 group has its own stage D and its own
predictions; it is never judged against the original group's results.

Controls (<id>_C1, same jobs, same "wrap": "fix"): for each condition (temperature, corner) with at least one such
failure, the group of that condition whose chain was done in phase 2, with the smallest instance number. The fix must
not change them: their records must equal phase 2's in every simulated value.

Groups are dealt to the workers in turn, the least loaded first.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def failed_in_d(dest, gid):
    """The step-D record status of a failed chain, or None if the chain did not fail in step D."""
    for steps in sorted(Path(dest).glob(f"W*/{gid}/chain/steps.json")):
        s = json.loads(steps.read_text())
        if s.get("D", {}).get("status") == "failed":
            rec = steps.parent / "D" / "record.json"
            st = json.loads(rec.read_text()).get("status", "") if rec.exists() else "no record"
            return st.split("\n")[0][:120]
    return None


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    res, dest, out = json.loads(Path(argv[0]).read_text()), Path(argv[1]), Path(argv[2])
    workers = argv[3].split(",") if len(argv) > 3 else [f"W{i:02d}" for i in range(1, 17)]
    base = {g["id"]: g for g in json.loads((HERE / "JOBS_P2C2.json").read_text())["phase2"]}
    groups, skipped = [], []
    for row in res["phase2"]:
        gid = row["group"]
        if row["jobs"].get(f"{gid}_chain") != "failed":
            continue
        why = failed_in_d(dest, gid)
        if why is None:
            skipped.append(gid)
            continue
        g, r = base[gid], gid + "_F1"
        jobs = [dict(j, id=j["id"].replace(gid, r, 1), group=r, wrap="fix",
                     after=[a.replace(gid, r, 1) for a in j.get("after", [])]) for j in g["jobs"]]
        groups.append(dict(g, id=r, jobs=jobs, fix_of=gid, original_D_status=why))
    conds = sorted({(base[g["fix_of"]]["temp"], base[g["fix_of"]]["corner"]) for g in groups})
    for temp, corner in conds:
        done = sorted((row["instance"], row["group"]) for row in res["phase2"]
                      if row["temp"] == temp and row["corner"] == corner
                      and row["jobs"].get(f"{row['group']}_chain") == "done")
        if not done:
            continue
        gid = done[0][1]
        g, r = base[gid], gid + "_C1"
        jobs = [dict(j, id=j["id"].replace(gid, r, 1), group=r, wrap="fix",
                     after=[a.replace(gid, r, 1) for a in j.get("after", [])]) for j in g["jobs"]]
        groups.append(dict(g, id=r, jobs=jobs, control_of=gid))
    load = {w: 0.0 for w in workers}
    assign = {w: [] for w in workers}
    for g in groups:
        w = min(workers, key=lambda x: (load[x], workers.index(x)))
        assign[w].append(g["id"])
        load[w] += sum(j["est_h"] for j in g["jobs"])
    plan = dict(format="learned-rekeying-ext-jobs/1",
                phase="2, supplementary run with the corrected start (PLAN_EXT.md section 7)",
                phase1=[], phase2=groups, skipped_not_step_D=skipped,
                workers={w: dict(p2=ids) for w, ids in assign.items() if ids})
    out.write_text(json.dumps(plan, indent=1) + "\n")
    print(f"{sum('fix_of' in g for g in groups)} fix groups, {sum('control_of' in g for g in groups)} controls "
          f"({len(skipped)} skipped: {skipped}); per worker: "
          + ", ".join(f"{w}:{len(ids)}" for w, ids in assign.items() if ids))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
