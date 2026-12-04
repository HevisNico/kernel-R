"""Phase 3 (adversary test 2, ADV_PLAN.md) and the declared phase-2 rerun (PLAN_EXT.md section 7). Development only.

  python3 -I jobs_p3.py p3 OUT.json [WORKERS=16]     JOBS_P3.json: the 17 phase-1 instances x adv_replay, adv_off_a,
                                                     adv_off_b, and x mask_or_g0 (the re-keying test, REKEY_TEST.md),
                                                     without noise, split over the workers
  python3 -I jobs_p3.py p2r OUT.json WORKER          JOBS_P2R.json: the rerun group of P2_XOR3_14328_Tm40_tt, as
                                                     group P2_XOR3_14328_Tm40_tt_R1, on WORKER
  python3 -I jobs_p3.py pool OUT.json                the same 68 phase-3 jobs, dealt to no worker yet
  python3 -I jobs_p3.py deal JOBS_P3.json W<nn>:N ... deal N more unassigned jobs to each listed worker (longest
                                                     first); a worker's earlier jobs are kept, never moved

Phase 3 is dealt in waves: a worker gets its jobs when its phase 2 has ended (p2end.py), so that early workers take
more. A worker's list only grows; the coordinator commits JOBS_P3.json after each deal and the worker fetches it.

A phase-3 job is a phase-1-like run (runner.py phase 3, unwrapped, 27 °C, tt): the campaign's training, then the
adversary's slots with every write gate open, then the tests (variant_run.py). Measured on the pilot: 1.5 to 1.6 h.
The rerun group has the same jobs as the original group (chain at 2 cores, predict, runs ref, mask_or_g1, mask_out),
renamed with the suffix _R1 so that both attempts are kept.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ADV = ("adv_replay", "adv_off_a", "adv_off_b")
ADV_EST_H = {"adv_replay": 1.45, "adv_off_a": 1.6, "adv_off_b": 1.6}     # pilot: 5707 s, 5707 s, 5623 s (one host)
REKEY = ("mask_or_g0",)
REKEY_EST_H = {"mask_or_g0": 0.74}      # as mask_or_g1 in phase 1 (JOBS.json)
RERUN = ["P2_XOR3_14328_Tm40_tt"]


def p3(n_workers):
    base = json.loads((HERE / "JOBS.json").read_text())
    est = dict(ADV_EST_H, **REKEY_EST_H)
    jobs = [dict(id=f"P3_{inst}_{v}", phase=3, kind="run", instance=inst, variant=v, round=0, ns=None, temp=27,
                 corner="tt", est_h=est[v], cores=1) for inst in base["instances"] for v in ADV + REKEY]
    workers = {f"W{i + 1:02d}": dict(p3=[], p3_core_h=0.0) for i in range(n_workers)}
    for j in sorted(jobs, key=lambda j: -j["est_h"]):
        w = min(workers, key=lambda k: (workers[k]["p3_core_h"], k))
        workers[w]["p3"].append(j["id"])
        workers[w]["p3_core_h"] = round(workers[w]["p3_core_h"] + j["est_h"], 3)
    return dict(format="learned-rekeying-ext-jobs/1", phase="3: adversary test 2 (ADV_PLAN.md) and the re-keying test (REKEY_TEST.md)",
                instances=base["instances"], phase1=[], phase2=[], phase3=jobs, workers=workers,
                totals=dict(p3_jobs=len(jobs), p3_core_h=round(sum(j["est_h"] for j in jobs), 1)))


def p2r(worker):
    base = json.loads((HERE / "JOBS_P2C2.json").read_text())
    groups = []
    for g in base["phase2"]:
        if g["id"] in RERUN:
            r = g["id"] + "_R1"
            jobs = []
            for j in g["jobs"]:
                k = dict(j, id=j["id"].replace(g["id"], r, 1), group=r,
                         after=[a.replace(g["id"], r, 1) for a in j.get("after", [])])
                jobs.append(k)
            groups.append(dict(g, id=r, jobs=jobs, rerun_of=g["id"]))
    return dict(format="learned-rekeying-ext-jobs/1", phase="2, declared rerun (PLAN_EXT.md section 7)",
                phase1=[], phase2=groups, workers={worker: dict(p2=[g["id"] for g in groups])})


def deal(plan, asks):
    taken = {i for w in plan["workers"].values() for i in w.get("p3", [])}
    free = sorted((j for j in plan["phase3"] if j["id"] not in taken), key=lambda j: (-j["est_h"], j["id"]))
    for ask in asks:
        w, n = ask.split(":")
        mine = plan["workers"].setdefault(w, dict(p3=[], p3_core_h=0.0))
        for _ in range(int(n)):
            if not free:
                break
            j = free.pop(0)
            mine["p3"].append(j["id"])
            mine["p3_core_h"] = round(mine["p3_core_h"] + j["est_h"], 3)
    plan["totals"]["unassigned"] = len(free)
    return plan


def main(argv):
    if len(argv) < 2 or argv[0] not in ("p3", "p2r", "pool", "deal"):
        print(__doc__)
        return 2
    if argv[0] == "deal":
        res = deal(json.loads(Path(argv[1]).read_text()), argv[2:])
        Path(argv[1]).write_text(json.dumps(res, indent=1) + "\n")
        print({w: v["p3"] for w, v in res["workers"].items()}, "unassigned", res["totals"]["unassigned"])
        return 0
    if argv[0] == "pool":
        res = p3(16)
        res["workers"] = {}
        res["totals"]["unassigned"] = len(res["phase3"])
        Path(argv[1]).write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps(res["totals"]))
        return 0
    res = p3(int(argv[2]) if len(argv) > 2 else 16) if argv[0] == "p3" else p2r(argv[2])
    Path(argv[1]).write_text(json.dumps(res, indent=1) + "\n")
    if argv[0] == "p3":
        loads = sorted(w["p3_core_h"] for w in res["workers"].values())
        print(json.dumps(res["totals"]), f"per worker {loads[0]}-{loads[-1]} core-h")
    else:
        print(json.dumps([dict(id=g["id"], jobs=[j["id"] for j in g["jobs"]]) for g in res["phase2"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
