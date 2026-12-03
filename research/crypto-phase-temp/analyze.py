"""Scratchpad analysis (exploratory, measurements only): phi per run and group from each CALIB_TERMINAL.json, with the
frozen plan arithmetic of termtrim.cmd_plan (geometric mid of each bracket; s* = (n-1) + ln(X_{n-1}/A)/ln(X_{n-1}/X_n);
phi = s* - (n-1)); the dose per group = ln(X_{n-1}/X_n) (log amplitude); Q = n (the nominal writes to the stop).
Run dirs: RUNS/i<SEED>_T<temp>_<off|nNOISESEED>. No trim, no key, no bit count. Circular differences wrap at 1 step.
The mismatch check: vth0, u0, toxe of three mismatch-drawn transistors in each noiseless deck, compared across T.

  analyze.py RUNS [LABEL=DIR ...]   (LABEL = inst:T:noise|off, extra CALIB dirs)  -> RUNS/../results/TABLE.{json,md}
"""
import json, math, re, statistics as st, sys
from pathlib import Path


def plan_rows(cal):
    rows = {}
    for key, r in cal["groups"].items():
        X = [math.sqrt(x["lo"] * x["hi"]) for x in r["X"]]
        n = len([w for w in r["writes"] if w["k"] == 1.0])
        row = dict(n=n, A_train=r["A_train"], X=X, fired_write=any(w["fired"] for w in r["writes"]))
        if n == 0 or X[n] > r["A_train"]:
            row["refused"] = "n=0" if n == 0 else "above A_train"
        else:
            step = math.log(X[n - 1] / X[n])
            row.update(dose=step, s_star=(n - 1) + math.log(X[n - 1] / r["A_train"]) / step)
            row["phi"] = row["s_star"] - (n - 1)
            row["half_bracket_steps"] = max(math.log(x["hi"] / x["lo"]) / 2 for x in r["X"][:n + 1]) / step
        rows[key] = row
    return rows


def cdiff(a, b):
    return (a - b + 0.5) % 1.0 - 0.5


def main(runs_dir, *extra):
    RUNS = Path(runs_dir).resolve()
    runs = []
    for d in sorted(RUNS.glob("i*_T*_*")):
        m = re.match(r"i(\d+)_T(-?\d+)_(off|n\d+)$", d.name)
        f = d / "CALIB_TERMINAL.json"
        if m and f.exists():
            runs.append(dict(inst=int(m[1]), T=int(m[2]), noise=None if m[3] == "off" else int(m[3][1:]),
                             src=str(d), rows=plan_rows(json.loads(f.read_text()))))
    for e in extra:                                   # label inst:T:noise=DIR (e.g. committed runs)
        lab, d = e.split("=", 1)
        i, T, nz = lab.split(":")
        runs.append(dict(inst=int(i), T=int(T), noise=None if nz == "off" else int(nz), src=d, committed=True,
                         rows=plan_rows(json.loads(Path(d, "CALIB_TERMINAL.json").read_text()))))
    out, mm = {}, {}
    for d in sorted(RUNS.glob("i*_T*_off")):             # the mismatch check of each noiseless deck
        f = d / "MISMATCH_CHECK.json"
        if f.exists():
            c = json.loads(f.read_text())
            mm.setdefault(c["seed"], {})[c["T"]] = {dev: {k: v.split()[-1] for k, v in p.items() if k in ("vth0", "u0", "toxe")}
                                                   for dev, p in c["params"].items()}
    mismatch = {f"XOR3_{s}": dict(temps=sorted(v), identical=all(x == next(iter(v.values())) for x in v.values()),
                                  params=v) for s, v in mm.items()}
    for inst in sorted({r["inst"] for r in runs}):
        R = [r for r in runs if r["inst"] == inst]
        keys = sorted({k for r in R for k in r["rows"]})
        for k in keys:
            def get(T, noisy, committed=False):
                return [r["rows"][k] | dict(noise=r["noise"], src=r["src"]) for r in R if r["T"] == T and
                        (r["noise"] is not None) == noisy and bool(r.get("committed")) == committed and k in r["rows"]]
            ref = get(27, False)
            g = dict(inst=f"XOR3_{inst}", group=k)
            if ref and "phi" in ref[0]:
                g.update(phi_ref=ref[0]["phi"], Q27=ref[0]["n"], dose27=ref[0]["dose"], s27=ref[0]["s_star"])
                noisy = [x for x in get(27, True) if "phi" in x]
                if noisy:
                    d = [cdiff(x["phi"], g["phi_ref"]) for x in noisy]
                    g["noise27"] = dict(K=len(noisy), max_abs=max(map(abs, d)), rms=math.sqrt(sum(v * v for v in d) / len(d)),
                                        mean=st.mean(d), phis=[x["phi"] for x in noisy], Qs=[x["n"] for x in noisy],
                                        s_star=[x["s_star"] for x in noisy], seeds=[x["noise"] for x in noisy])
                comm = [x for x in get(27, True, True) if "phi" in x]
                if comm:
                    g["noise27_committed"] = dict(K=len(comm), max_abs=max(abs(cdiff(x["phi"], g["phi_ref"])) for x in comm),
                                                  seeds=[x["noise"] for x in comm])
                for T in (0, 60):
                    t = [x for x in get(T, False) if "phi" in x]
                    if t:
                        sh = cdiff(t[0]["phi"], g["phi_ref"])
                        ds = t[0]["s_star"] - g["s27"]
                        g[f"T{T}"] = dict(phi=t[0]["phi"], shift=sh, shift_per_C=sh / (T - 27), Q=t[0]["n"],
                                          dose=t[0]["dose"], s_star=t[0]["s_star"], s_shift=ds, s_shift_per_C=ds / (T - 27))
                    tn = [x for x in get(T, True) if "phi" in x]
                    if tn:
                        g[f"T{T}_noisy"] = dict(K=len(tn), phis=[x["phi"] for x in tn], Qs=[x["n"] for x in tn],
                                                shift_vs_ref27=[cdiff(x["phi"], g["phi_ref"]) for x in tn],
                                                seeds=[x["noise"] for x in tn])
            else:
                g["note"] = "no noiseless 27 C reference phi" + (f" ({ref[0].get('refused')})" if ref else "")
            out[f"{inst}/{k}"] = g
    res = RUNS.parent / "results"; res.mkdir(exist_ok=True)
    (res / "TABLE.json").write_text(json.dumps(dict(groups=out, mismatch_check=mismatch, runs=[{k: v for k, v in r.items() if k != "rows"} for r in runs]),
                                               indent=1, default=str) + "\n")
    f = lambda v, p=3: "-" if v is None else f"{v:+.{p}f}" if isinstance(v, float) else str(v)  # noqa: E731
    L = ["| instance | group | phi_ref 27C | K | spread max | spread rms | shift 0C | shift 60C | Q 0/27/60 | dose 0/27/60 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for g in out.values():
        n27 = g.get("noise27", {})
        L.append(f"| {g['inst']} | {g['group']} | {f(g.get('phi_ref'))} | {n27.get('K', 0)} | {f(n27.get('max_abs'))} | "
                 f"{f(n27.get('rms'))} | {f(g.get('T0', {}).get('shift'))} | {f(g.get('T60', {}).get('shift'))} | "
                 f"{g.get('T0', {}).get('Q', '-')}/{g.get('Q27', '-')}/{g.get('T60', {}).get('Q', '-')} | "
                 f"{f(g.get('T0', {}).get('dose'), 4)}/{f(g.get('dose27'), 4)}/{f(g.get('T60', {}).get('dose'), 4)} |")
    L += ["", "Mismatch check (vth0, u0, toxe of 3 transistors, per noiseless deck): " +
          ", ".join(f"{k}: identical at {v['temps']} C = {v['identical']}" for k, v in mismatch.items())]
    (res / "TABLE.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:])
