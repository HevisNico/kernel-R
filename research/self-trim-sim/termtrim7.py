"""The terminal-only trim plan under the v7 rules (development only). termtrim.py is unchanged; its calibration
(termtrim.py calib) and its frozen estimator are reused as they are.

  termtrim7.py plan SPEC CALIB.json OUT.json

v7 rules (the owner's decision for campaign v7):
  target  t = 63/128 of a step: the trim moves each group's phase to t,
          ds = phi - t when phi >= t, else phi - t + 1 (fractions of a step);
  skip    no write when ds < 1/64 of a step;
  no maxWrites variant (D-4 (a)).
The estimator (phi, the quarter-write ratio, A and B, k = (ds - B) / A) is termtrim.py's, unchanged. Decisions use the
terminal measures of CALIB.json only.
"""
import json
import math
from pathlib import Path
import sys

TARGET = 63 / 128
DS_MIN = 1 / 64
K_Q = 0.25


def cmd_plan(spec_path, calib_path, out):
    cal = json.loads(Path(calib_path).read_text())
    writes, rows = [], {}
    for key, r in cal["groups"].items():
        X = [math.sqrt(x["lo"] * x["hi"]) for x in r["X"]]
        n = len([w for w in r["writes"] if w["k"] == 1.0])
        row = dict(n=n, crossings=X, A_train=r["A_train"])
        if any(w["fired"] for w in r["writes"]):
            row["refused"] = "a write pulse fired (no write happened)"
        if n == 0:
            row["refused"] = "fires at the preset (n = 0)"
        elif X[n] > r["A_train"]:
            row["refused"] = f"still above the training amplitude after {n} writes"
        rows[key] = row
        if "refused" in row:
            continue
        step = math.log(X[n - 1] / X[n])
        s_star = (n - 1) + math.log(X[n - 1] / r["A_train"]) / step
        phi = s_star - (n - 1)
        ds = phi - TARGET if phi >= TARGET else phi - TARGET + 1
        ratio = math.log(X[n] / X[n + 1]) / step
        B = (ratio - K_Q) / (1 - K_Q)
        A = 1 - B
        k = (ds - B) / A
        row.update(s_star=s_star, phi_over_step=phi, ds=ds, quarter_ratio=ratio, A=A, B=B, k=k,
                   write_amp=0.5 * r["X"][0]["lo"], expected_phi_after=phi - ds + (1 if phi < TARGET else 0))
        if ds < DS_MIN:
            row["skipped"] = f"ds {ds:.4f} below 1/64 step"
            continue
        writes.append(dict(ports=[f"{r['cell']}/{p}" for p in r["ports"]], k=k, amp=0.5 * r["X"][0]["lo"], group=key,
                           ds=ds))
    plan = dict(format="term-trim-plan/1", spec=cal["spec"], seed=cal["seed"], decision="terminal only", groups=rows,
                writes=writes, rules=dict(target_step=TARGET, ds_min_step=DS_MIN, maxwrites_variant=False),
                variant="v7 rules (target 63/128, skip ds < 1/64)")
    Path(out).write_text(json.dumps(plan, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: {x: (round(v, 4) if isinstance(v, float) else v) for x, v in r.items() if x != "crossings"}
                      for k, r in rows.items()}, indent=1))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    if cmd != "plan":
        sys.exit(__doc__)
    cmd_plan(*a)
