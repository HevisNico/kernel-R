"""Scratch analysis (published with the rehearsal evidence): eps_noise (P-1e) for seed 75839: s* per read group (steps) under the rehearsal's
calibration noise seed and 4 others; spread (max - min) per group and each run's deviation from the rehearsal.
Paths are neutral: set REPO (the repository checkout), OUTROOT (the rehearsal OUTROOT), SCRATCH (the folder of the scratch OUTROOTs), NOISE_TREE (the noise tree at the plan's noise_commit) and, for the shell scripts, PY (the pinned interpreter).
"""
import os
import json, sys, statistics as st
from pathlib import Path
reh = json.loads(Path(os.environ["OUTROOT"] + "/XOR3_75839/calib/PLAN.json").read_text())["groups"]
runs = {p.parts[-3]: json.loads(p.read_text())["groups"] for p in sorted(Path(os.environ["SCRATCH"] + "/scratch-eps-noise").glob("ns*/calib/PLAN.json"))}
spread, dev = [], []
for g, r in reh.items():
    vals = [r["s_star"]] + [runs[k][g]["s_star"] for k in runs if g in runs[k]]
    spread.append(max(vals) - min(vals))
    d = [abs(runs[k][g]["s_star"] - r["s_star"]) for k in runs if g in runs[k]]
    dev += d
    print(f"{g:8s} rehearsal s*={r['s_star']:.4f} n={r['n']} others " + " ".join(f"{runs[k][g]['s_star']:.4f}/n{runs[k][g]['n']}" for k in runs if g in runs[k]) + f"  spread {spread[-1]:.4f}  maxdev {max(d):.4f}")
print(json.dumps(dict(runs=list(runs), spread_max=max(spread), spread_median=st.median(spread), dev_max=max(dev), dev_median=st.median(dev))))
