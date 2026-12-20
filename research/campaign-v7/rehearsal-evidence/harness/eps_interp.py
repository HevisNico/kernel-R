"""Scratch analysis (published with the rehearsal evidence): model bound on the s* interpolation error (A.3 step 3) from the deck's
curvature. s* interpolates ln X linearly in the dose between states n-1 and n. With local doses
d_m = ln(X_{m-1}/X_m) (X = geometric mid of the final bracket), the curvature of ln X against the step count is
c ~ |d_n - d_{n-1}| per step^2; a linear interpolant over one step errs by at most c/8 in ln X, i.e. c/(8 d_n) steps.
Groups with fewer than 3 crossings (n = 1) use the next available pair. Prints max and median over all groups.
Paths are neutral: set REPO (the repository checkout), OUTROOT (the rehearsal OUTROOT), SCRATCH (the folder of the scratch OUTROOTs), NOISE_TREE (the noise tree at the plan's noise_commit) and, for the shell scripts, PY (the pinned interpreter).
"""
import json, math, sys, statistics as st
from pathlib import Path
vals = []
for cal in sys.argv[1:]:
    c = json.loads(Path(cal).read_text())
    for gk, g in c["groups"].items():
        fulls = [i for i, w in enumerate(g["writes"]) if w["k"] == 1.0]
        X = [math.sqrt(x["hi"] * x["lo"]) for x in g["X"]][:len(fulls) + 1]   # X_0..X_n (full writes only)
        d = [math.log(X[m - 1] / X[m]) for m in range(1, len(X))]
        if len(d) < 2:
            continue
        n = len(d)
        curv = abs(d[n - 1] - d[n - 2])
        vals.append((curv / (8 * d[n - 1]), f"{Path(cal).parts[-3]}:{gk}"))
v = sorted(x for x, _ in vals)
print(json.dumps(dict(n=len(v), max=max(v), median=st.median(v), worst=max(vals)[1])))
