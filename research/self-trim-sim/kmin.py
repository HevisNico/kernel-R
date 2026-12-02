"""The smallest usable fractional write, measured terminal-only (u beside each step for verification). Development only.

  kmin.py SPEC SEED OUTDIR NAME GROUPS KS
      GROUPS = c3_0:1,c2_0:1,c1_0:1+2 (one group per cell, read together); KS = 1,0.03125,0.015625,...

One session: X0 (the frozen full-range bisection: [0.1, 8], 14 reads), then for each k of KS: one write at k (levels
vlo + k (vhi - vlo), the group's gates open, the pulse at half the current crossing) and the crossing again by the
NARROWED bisection: a bracket of ln-width W around the previous crossing (from -W + 0.002 to +0.002 in ln amplitude), its
two ends read first (the low end must be silent, the high end must fire; if not, the bracket is widened by W and read
again), then STEPS_N halvings. The write's terminal size is ln(X_before / X_after) / ln(X_0 / X_1) (KS[0] = 1 gives the
nominal shift), its u move (verification) is beside it.
"""
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import termprobe as TP  # noqa: E402

W = 0.12
STEPS_N = 14


def narrow(net, groups, centre, levels):
    """centre: {cell: ln X_prev}. Returns ({cell: dict(lo, hi)}, reads)."""
    lo = {c: centre[c] - W + 0.002 for c in groups}
    hi = {c: centre[c] + 0.002 for c in groups}
    reads = 0
    for _ in range(4):                                      # check the ends; widen where wrong
        f_lo, _ = TP.read_slot(net, {(c, p): math.exp(lo[c]) for c, ps in groups.items() for p in ps}, levels=levels)
        f_hi, _ = TP.read_slot(net, {(c, p): math.exp(hi[c]) for c, ps in groups.items() for p in ps}, levels=levels)
        reads += 2
        bad = False
        for c in groups:
            if f_lo[c]:
                lo[c] -= W
                bad = True
            if not f_hi[c]:
                hi[c] += W
                bad = True
        if not bad:
            break
    for _ in range(STEPS_N):
        amps, mids = {}, {}
        for c, ps in groups.items():
            mids[c] = (lo[c] + hi[c]) / 2
            for p in ps:
                amps[(c, p)] = math.exp(mids[c])
        fired, _ = TP.read_slot(net, amps, levels=levels)
        reads += 1
        for c in groups:
            if fired[c]:
                hi[c] = mids[c]
            else:
                lo[c] = mids[c]
    return {c: dict(lo=math.exp(lo[c]), hi=math.exp(hi[c])) for c in groups}, reads


def main(spec_path, seed, outdir, name, groups_arg, ks):
    import spec as specmod
    import stage_d
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config("config_inverter_c5.json")
    groups = {}
    for g in groups_arg.split(","):
        c, ps = g.split(":")
        groups[c] = tuple(int(x) for x in ps.split("+"))
    ks = [float(x) for x in ks.split(",")]
    net = stage_d.StageDNetwork(s, cfg, Path(outdir) / name, int(seed))
    vhi0 = float(re.search(r"(?m)^\.param .*\bvhi=(\S+)", net.text).group(1))
    vlo0 = float(re.search(r"(?m)^\.param .*\bvlo=(\S+)", net.text).group(1))
    lv = (vhi0, vlo0)
    x0, n0, u0 = TP.crossing(net, groups, lv, lambda m: print("X0", m, flush=True))
    X = {c: [x0[c]] for c in groups}
    U = {c: [[u0[c][p - 1] for p in groups[c]]] for c in groups}
    reads, steps = n0, []
    for k in ks:
        amps = {(c, p): 0.5 * X[c][-1]["lo"] for c, ps in groups.items() for p in ps}
        fired, _ = TP.read_slot(net, amps, writing={(c, p) for c, ps in groups.items() for p in ps}, k=k, levels=lv)
        x, n = narrow(net, groups, {c: math.log(math.sqrt(X[c][-1]["lo"] * X[c][-1]["hi"])) for c in groups}, lv)
        reads += n + 1
        net.ses.run((net.next_T - net.ns(cfg["calendar"]["gate_lead_tu"])) * 1e-9)
        u = net.measure_u()
        for c in groups:
            X[c].append(x[c])
            U[c].append([u[c][p - 1] for p in groups[c]])
        steps.append(dict(k=k, write_fired=fired, narrowed_reads=n))
        print("k", k, "reads", n, " ".join(f"{c} [{x[c]['lo']:.6f},{x[c]['hi']:.6f}]" for c in groups), flush=True)
    net.ses.close()
    res = dict(spec=s["tag"], seed=int(seed), groups={c: list(p) for c, p in groups.items()}, ks=ks, steps=steps,
               reads_total=reads, X=X, u=U, narrow=dict(W=W, steps=STEPS_N), full=dict(lo=TP.LO, hi=TP.HI, steps=TP.STEPS),
               note="u is verification only")
    rows = {}
    for c in groups:
        lx = [math.log(math.sqrt(x["lo"] * x["hi"])) for x in X[c]]
        hb = [math.log(x["hi"] / x["lo"]) / 2 for x in X[c]]
        nom = lx[0] - lx[1]
        um = [sum(v) / len(v) for v in U[c]]
        unom = um[0] - um[1]
        rows[c] = [dict(k=k, terminal=(lx[i] - lx[i + 1]) / nom, terminal_half_bracket=max(hb[i], hb[i + 1]) / nom,
                        u_verification=(um[i] - um[i + 1]) / unom) for i, k in enumerate(ks)]
    res["rows"] = rows
    Path(outdir, f"{name}.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    for c, r in rows.items():
        for x in r:
            print(c, "k %.6f terminal %.5f (+-%.5f) u %.5f" % (x["k"], x["terminal"], x["terminal_half_bracket"], x["u_verification"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
