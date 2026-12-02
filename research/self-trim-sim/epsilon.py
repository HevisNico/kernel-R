"""The self-trim's phase error across noise draws (development only). Verification side: internal values.

  epsilon.py RECORD.json SEAL.json OUT.json  SEEDDIR [SEEDDIR ...]

Each SEEDDIR holds a noisy terminal-only calibration (CALIB_TERMINAL.json), its plan (PLAN_TERMINAL.json, the frozen
algorithm) and the noisy trim session's writes (trim/selftrim_writes.json, with u_preset). The reference is the
noiseless stage D of the same instance (RECORD.json: u0, D_p; SEAL.json: the K3 lean_cell's phase per group).

Per group and seed:
  phi_terminal   the plan's terminal estimate of the untrimmed phase (fraction of a step);
  phi_ref        the noiseless internal phase (the seal's K3 lean_cell);   estimate error = phi_terminal - phi_ref;
  ds             the trim the plan commanded (fraction of a step);
  dw             the achieved move, sum over the group's ports of moved_V / D_p / ports (verification);
  write error    dw - ds;
  reset          the trim session's preset u against the record's u0, in doses (mean over the group's ports);
  phi_after      phi_ref - dw, wrapped into (0, 1]: the phase the trimmed cell has (verification).
"""
import json
import math
from pathlib import Path
import statistics as st
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import selftrim  # noqa: E402


def wrap(x):
    while x <= 0:
        x += 1
    while x > 1:
        x -= 1
    return x


def main(record_path, seal_path, out, *seed_dirs):
    rec = json.loads(Path(record_path).read_text())
    seal = json.loads(Path(seal_path).read_text())
    D = {k: float(v) for k, v in rec["scans"]["D"].items()}
    u0 = rec["scans"]["u0"]
    ref = {}
    for c in seal["cells"]:
        if c["measured"]:
            for g, v in selftrim.phases(selftrim.lean(c["lean_cell"]["K3"])).items():
                ref[f"{c['cell']}/g{g}"] = v["phi"] / v["step"] if v["phi"] is not None else None
    rows = {}
    for sd in seed_dirs:
        sd = Path(sd)
        cal = json.loads((sd / "CALIB_TERMINAL.json").read_text())
        plan = json.loads((sd / "PLAN_TERMINAL.json").read_text())
        tw = json.loads((sd / "trim" / "selftrim_writes.json").read_text())
        moved = {}
        for w in tw["writes"]:
            for p, m in w["moved_V"].items():
                moved[p] = m
        for key, g in plan["groups"].items():
            r = cal["groups"][key]
            ports = [f"{r['cell']}/{p}" for p in r["ports"]]
            row = dict(seed=cal["noise_seed"], trim_seed=tw.get("noise_seed"), phi_ref=ref.get(key),
                       phi_terminal=g.get("phi_over_step"), ds=g.get("ds"), k=g.get("k"),
                       half_bracket_dose=max(math.log(x["hi"] / x["lo"]) / 2 for x in r["X"]) /
                       math.log(math.sqrt(r["X"][g["n"] - 1]["lo"] * r["X"][g["n"] - 1]["hi"]) /
                                math.sqrt(r["X"][g["n"]]["lo"] * r["X"][g["n"]]["hi"])) if g.get("n") else None,
                       refused=g.get("refused"), skipped=g.get("skipped"))
            if g.get("ds") is not None and all(p in moved for p in ports):
                dw = sum(moved[p] / D[p] for p in ports) / len(ports)
                c = ports[0].split("/")[0]
                reset = sum((u0[c][int(p.split("/")[1]) - 1] - tw["u_preset"][c][int(p.split("/")[1]) - 1]) / D[p]
                            for p in ports) / len(ports)
                row.update(dw=dw, write_error=dw - g["ds"], reset_dose=reset,
                           estimate_error=g["phi_over_step"] - ref[key],
                           phi_after=wrap(ref[key] - dw - reset))
            rows.setdefault(key, []).append(row)
    summary = {}
    for key, rs in rows.items():
        ok = [x for x in rs if "phi_after" in x]
        if not ok:
            summary[key] = dict(n=0)
            continue
        f = lambda k: [x[k] for x in ok]  # noqa: E731
        summary[key] = dict(n=len(ok), phi_ref=ok[0]["phi_ref"],
                            phi_after=dict(mean=st.mean(f("phi_after")), sd=st.pstdev(f("phi_after")),
                                           min=min(f("phi_after")), max=max(f("phi_after"))),
                            estimate_error=dict(mean=st.mean(f("estimate_error")), sd=st.pstdev(f("estimate_error")),
                                                max_abs=max(abs(v) for v in f("estimate_error"))),
                            write_error=dict(mean=st.mean(f("write_error")), sd=st.pstdev(f("write_error")),
                                             max_abs=max(abs(v) for v in f("write_error"))),
                            reset_dose=dict(max_abs=max(abs(v) for v in f("reset_dose"))),
                            half_bracket_dose=dict(max=max(f("half_bracket_dose"))))
    allp = [x["phi_after"] for rs in rows.values() for x in rs if "phi_after" in x]
    res = dict(rows=rows, summary=summary,
               overall=dict(n=len(allp), max_abs_phi_after_minus_half=max(abs(v - 0.5) for v in allp) if allp else None))
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(dict(summary=summary, overall=res["overall"]), indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
