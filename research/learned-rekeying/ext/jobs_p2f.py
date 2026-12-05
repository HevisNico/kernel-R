"""Coordinator side: the supplementary run with the corrected start (declared apart, see PLAN_EXT.md section 7).
Development only, not preregistered.

  python3 -I jobs_p2f.py RESULTS.json DEST JOBS_P2F.json [W<nn>:N ...]

RESULTS.json is compare_ext.py's output and DEST the ingest folder. Every phase-2 group whose chain failed in step D
becomes group <id>_F1: the same jobs (chain, predict, ref, mask_or_g1, mask_out), renamed with the suffix, each with
"wrap": "fix" (runner.py then runs the chain through fixchain.py and the runs through diag_solver/optranwrap.py).
Groups whose chain failed at another step (e.g. the inverters, under overload) are left out: they are not the start
problem. Each group records the original group and its step-D status. A _F1 group has its own stage D and its own
predictions; it is never judged against the original group's results.

Controls (<id>_C1, same jobs, same "wrap": "fix"): for each condition (temperature, corner) with at least one such
failure, the group of that condition whose chain was done in phase 2, with the smallest instance number. The fix must
not change them: their records must equal phase 2's in every simulated value.

Selection (owner's choice, 2026-12-04 about 18:30 UTC, option 2): of the step-D failures, the run takes every group at
-40 °C (both corners), and for each other condition one group: the failed group with the smallest instance number
among the failures known when that condition first enters the file (later failures at that condition are not added).
The other failures are listed under "not_selected". Controls are unchanged. Dealing order: controls, then -40 °C
groups, then the others.

Waves. The run is dealt in waves, as workers end phase 2. JOBS_P2F.json is cumulative: if it exists, its groups and
their workers are kept unchanged; each call adds the step-D failures seen since (and a control for any new condition),
then deals N unassigned groups to each listed worker (controls first, so that the check that the fix
changes nothing arrives early; then fix groups, oldest first). A worker's list only grows.
Groups not yet dealt stay in the file with no worker. Every step-D failure is taken, none is chosen by hand.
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


def group_copy(g, suffix, **extra):
    gid, r = g["id"], g["id"] + suffix
    jobs = [dict(j, id=j["id"].replace(gid, r, 1), group=r, wrap="fix",
                 after=[a.replace(gid, r, 1) for a in j.get("after", [])]) for j in g["jobs"]]
    return dict(g, id=r, jobs=jobs, **extra)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    res, dest, out = json.loads(Path(argv[0]).read_text()), Path(argv[1]), Path(argv[2])
    asks = [a.split(":") for a in argv[3:]]
    base = {g["id"]: g for g in json.loads((HERE / "JOBS_P2C2.json").read_text())["phase2"]}
    plan = json.loads(out.read_text()) if out.exists() else dict(
        format="learned-rekeying-ext-jobs/1",
        phase="2, supplementary run with the corrected start (PLAN_EXT.md section 7)",
        phase1=[], phase2=[], skipped_not_step_D=[], workers={})
    plan.setdefault("not_selected", [])
    plan.setdefault("one_per_condition", {})
    have = {g.get("fix_of") or g.get("control_of") for g in plan["phase2"]} | set(plan["not_selected"])
    added = []
    rows = sorted(res["phase2"], key=lambda row: (row["instance"], row["group"]))
    for row in rows:
        gid = row["group"]
        if gid in have or row["jobs"].get(f"{gid}_chain") != "failed":
            continue
        why = failed_in_d(dest, gid)
        if why is None:
            if gid not in plan["skipped_not_step_D"]:
                plan["skipped_not_step_D"].append(gid)
            continue
        have.add(gid)
        cond = f"{base[gid]['temp']}_{base[gid]['corner']}"
        if base[gid]["temp"] != -40:
            if cond in plan["one_per_condition"]:
                plan["not_selected"].append(gid)
                continue
            plan["one_per_condition"][cond] = gid
        plan["phase2"].append(group_copy(base[gid], "_F1", fix_of=gid, original_D_status=why))
        added.append(gid + "_F1")
    covered = {(base[g["control_of"]]["temp"], base[g["control_of"]]["corner"]) for g in plan["phase2"] if "control_of" in g}
    conds = sorted({(base[g["fix_of"]]["temp"], base[g["fix_of"]]["corner"]) for g in plan["phase2"] if "fix_of" in g})
    for temp, corner in conds:
        if (temp, corner) in covered:
            continue
        done = sorted((row["instance"], row["group"]) for row in res["phase2"]
                      if row["temp"] == temp and row["corner"] == corner
                      and row["jobs"].get(f"{row['group']}_chain") == "done")
        if done:
            plan["phase2"].append(group_copy(base[done[0][1]], "_C1", control_of=done[0][1]))
            added.append(done[0][1] + "_C1")
    dealt = {i for w in plan["workers"].values() for i in w["p2"]}
    free = [g["id"] for g in plan["phase2"] if g["id"] not in dealt]
    temp_of = {g["id"]: g["temp"] for g in plan["phase2"]}
    order = [g["id"] for g in plan["phase2"]]
    free.sort(key=lambda i: (not i.endswith("_C1"), temp_of[i] != -40, order.index(i)))   # controls, -40 °C, others
    for w, n in asks:
        mine = plan["workers"].setdefault(w, dict(p2=[]))
        for _ in range(int(n)):
            if free:
                mine["p2"].append(free.pop(0))
    plan["unassigned"] = free
    out.write_text(json.dumps(plan, indent=1) + "\n")
    print(f"added {len(added)}: {added}")
    print(f"{sum('fix_of' in g for g in plan['phase2'])} fix groups, {sum('control_of' in g for g in plan['phase2'])} "
          f"controls, {len(free)} not dealt; not selected {len(plan['not_selected'])}; "
          f"skipped (not step D): {plan['skipped_not_step_D']}")
    print({w: v["p2"] for w, v in plan["workers"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
