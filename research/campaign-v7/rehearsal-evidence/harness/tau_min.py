"""Scratch analysis (published with the rehearsal evidence): realised against commanded trim dose in stage D (D.1's tau_min: the smallest
fractional dose the write path realises within eps_write). Per trimmed port: commanded shift u = plan 'ds' (steps),
realised r = delta of the stored voltage at the trim slot (TRIM_VERIFY, stage D) / the port's first nominal-write
delta in the calibration (CALIB_VERIFY). Prints (k, u, r, |r-u|) per port, sorted by k.
Paths are neutral: set REPO (the repository checkout), OUTROOT (the rehearsal OUTROOT), SCRATCH (the folder of the scratch OUTROOTs), NOISE_TREE (the noise tree at the plan's noise_commit) and, for the shell scripts, PY (the pinned interpreter).
"""
import json, sys
from pathlib import Path
rows = []
for pd in map(Path, sys.argv[1:]):
    plan = json.loads((pd / "calib/PLAN.json").read_text())
    V = [r for r in json.loads((pd / "calib/CALIB_VERIFY.json").read_text())["records"] if r["event"] == "slot"]
    step, prev = {}, None
    for r in V:
        if prev is not None:
            for gate in r["gates_applied"]:
                cell, port = gate.split("/"); i = int(port) - 1
                if r["k"] == 1.0 and gate not in step:
                    step[gate] = r["u_after"][cell][i] - prev[cell][i]
        prev = r["u_after"]
    T = [r for r in json.loads((pd / "selftrim/D/TRIM_VERIFY.json").read_text())["records"] if r["event"] == "slot"]
    prev = None
    pre = [r for r in json.loads((pd / "selftrim/D/TRIM_VERIFY.json").read_text())["records"]]
    for idx, r in enumerate(T):
        before = T[idx - 1]["u_after"] if idx else None
        for gate in r["gates_applied"]:
            cell, port = gate.split("/"); i = int(port) - 1
            w = next(w for w in plan["writes"] if gate in w["ports"])
            if before is None or not step.get(gate):
                continue
            real = (r["u_after"][cell][i] - before[cell][i]) / step[gate]
            rows.append((w["k"], w["ds"], real, abs(real - w["ds"]), f"{pd.name}:{gate}"))
for x in sorted(rows):
    print("k %.4f  u %.4f  realised %.4f  |r-u| %.4f  %s" % x)
