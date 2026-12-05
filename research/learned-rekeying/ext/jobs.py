"""The job list of the extension and its split over the workers. Development only, not preregistered.

  python3 -I jobs.py OUT.json [WORKERS=16]

Phase 1 (27 °C, corner tt): the 17 XOR3 instances held at K0 in campaign v6 for which a mask predicts a flip
(predict.py on the v6 calibration), x 4 variants (mask_or_g1, mask_out, rr, xnor), x (no noise + 3 noise seeds).
Noise seed (FAKEPID) of noisy round j (j = 1, 2, 3) of instance S: 100*S + 49 + j, that is 100*S + 50, 51, 52.
This range is disjoint from v6 (10*S + 1..3), from the self-trim EPSILON study (10*S + 4..8; 9-digit trim seeds) and
from the first 25 runs of this folder (10*S + 4): for a 5-digit S, 100*S + 50..52 is a 7-digit number that no
10*S' + n with a 5-digit S' can equal.
Phase 2 (no noise): the same 17 instances x 10 conditions; per (instance, condition) a group of jobs on one worker:
the stage-D chain at the condition, the predictions from it, then the runs ref, mask_or_g1 and mask_out at it.
Each job is one subprocess of at most about 1 h (the platform stops background commands at 2 h).
Split: longest-first onto the least-loaded worker, by estimated core-hours (from the measured durations).
"""
import json
from pathlib import Path
import sys

INSTANCES = ["XOR3_14328", "XOR3_15273", "XOR3_15785", "XOR3_32449", "XOR3_36320", "XOR3_37912", "XOR3_39913",
             "XOR3_42193", "XOR3_44147", "XOR3_57347", "XOR3_58940", "XOR3_63563", "XOR3_68226", "XOR3_77665",
             "XOR3_80993", "XOR3_87342", "XOR3_94875"]
VARIANTS_P1 = ("mask_or_g1", "mask_out", "rr", "xnor")
CONDITIONS = [(-40, "tt"), (0, "tt"), (60, "tt"), (85, "tt"), (27, "ss"), (27, "ff"), (27, "sf"), (27, "fs"),
              (-40, "ss"), (85, "ff")]
RUNS_P2 = ("ref", "mask_or_g1", "mask_out")
# measured wall hours of one run, 27 °C, no noise (this folder's 25 runs); noise adds about 30 %
EST_H = {"ref": 0.70, "rev": 0.69, "rr": 0.69, "xnor": 0.63, "mask_or_g1": 0.57, "mask_out": 0.56}
NOISE_FACTOR, COND_FACTOR, CHAIN_H, CHAIN_CORES = 1.3, 1.2, 1.0, 1   # pilot: inverter gate 6 min on 2 cores, stage D 52-57 min


def noise_seed(inst, j):
    return 100 * int(inst.split("_")[1]) + 49 + j


def cond_name(t, c):
    return f"T{t}_{c}".replace("-", "m")


def plan(n_workers):
    p1 = []
    for inst in INSTANCES:
        for v in VARIANTS_P1:
            for j in range(4):
                p1.append(dict(id=f"P1_{inst}_{v}_N{j}", phase=1, kind="run", instance=inst, variant=v, round=j,
                               ns=noise_seed(inst, j) if j else None, temp=27, corner="tt",
                               est_h=round(EST_H[v] * (NOISE_FACTOR if j else 1), 3), cores=1))
    groups = []
    for inst in INSTANCES:
        for t, c in CONDITIONS:
            g = f"P2_{inst}_{cond_name(t, c)}"
            jobs = [dict(id=f"{g}_chain", group=g, phase=2, kind="chain", instance=inst, temp=t, corner=c, est_h=CHAIN_H,
                         cores=CHAIN_CORES, after=[]),
                    dict(id=f"{g}_predict", group=g, phase=2, kind="predict", instance=inst, temp=t, corner=c, est_h=0.01,
                         cores=1, after=[f"{g}_chain"])]
            jobs += [dict(id=f"{g}_{v}", group=g, phase=2, kind="run", instance=inst, variant=v, round=0, ns=None, temp=t,
                          corner=c, est_h=round(EST_H[v] * COND_FACTOR, 3), cores=1, after=[f"{g}_predict"])
                     for v in RUNS_P2]
            groups.append(dict(id=g, instance=inst, temp=t, corner=c, jobs=jobs,
                               core_h=round(sum(j["est_h"] * j["cores"] for j in jobs), 3)))
    workers = {f"W{i + 1:02d}": dict(p1=[], p2=[], p1_core_h=0.0, p2_core_h=0.0) for i in range(n_workers)}
    for j in sorted(p1, key=lambda j: -j["est_h"]):
        w = min(workers, key=lambda k: (workers[k]["p1_core_h"], k))
        workers[w]["p1"].append(j["id"])
        workers[w]["p1_core_h"] = round(workers[w]["p1_core_h"] + j["est_h"], 3)
    for g in sorted(groups, key=lambda g: -g["core_h"]):
        w = min(workers, key=lambda k: (workers[k]["p2_core_h"], k))
        workers[w]["p2"].append(g["id"])
        workers[w]["p2_core_h"] = round(workers[w]["p2_core_h"] + g["core_h"], 3)
    return dict(format="learned-rekeying-ext-jobs/1", instances=INSTANCES, conditions=CONDITIONS,
                noise_seed_rule="100*S + 49 + j for noisy round j = 1, 2, 3", phase1=p1, phase2=groups,
                workers=workers,
                totals=dict(p1_jobs=len(p1), p1_core_h=round(sum(j["est_h"] for j in p1), 1),
                            p2_groups=len(groups), p2_jobs=sum(len(g["jobs"]) for g in groups),
                            p2_core_h=round(sum(g["core_h"] for g in groups), 1)))


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    n = int(argv[1]) if len(argv) > 1 else 16
    res = plan(n)
    Path(argv[0]).write_text(json.dumps(res, indent=1) + "\n")
    t = res["totals"]
    loads1 = [w["p1_core_h"] for w in res["workers"].values()]
    loads2 = [w["p2_core_h"] for w in res["workers"].values()]
    print(json.dumps(t))
    print(f"phase 1 per worker: {min(loads1):.1f}-{max(loads1):.1f} core-h, i.e. {max(loads1) / 4:.1f} h on 4 cores")
    print(f"phase 2 per worker: {min(loads2):.1f}-{max(loads2):.1f} core-h, i.e. {max(loads2) / 4:.1f} h on 4 cores")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
