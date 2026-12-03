"""The two per-cell gaps that the s/F words leave aside, in campaign v6's own records (no new simulation).

  python3 -I campaign_gaps.py [OUT.json]          (default CAMPAIGN_GAPS.json; fetches the evidence branches)

For each cell, with u = v(vmem) - v(sum) the memory of a port (port 1 = index 0, port 2 = index 1):
  gap_u0   = u0[port 1] - u0[port 2], before any write;
  gap_dose = D[port 1]  - D[port 2], the dose of one write (cells whose two ports write);
  gap_end  = u[port 1]  - u[port 2], at the end of training.
Calibration: stage D (D/record.json: scans.u0, scans.D, u_end; D/fit_d.json: the gates). Network runs: the slots of
N0 (no noise) and N1, N2, N3 (noise) in N*/noisy_record.json; a run's dose is the drop of u at one write.
Sections: A sign of gap_u0 and gap_dose across calibration, N0, N1-N3; B link between the two gaps; C does a port's
dose depend on its memory; D what training does to the sign (by gate), its reproduction from calibration (trained
alone, all cells in parallel) to the network (trained in sequence, in closed loop), its bias; E the linear model
gap_end = gap_u0 - n1*D1 + n2*D2 against the calibration's own end gap.
"""
from collections import defaultdict
import json
from pathlib import Path
import re
import statistics as st
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MACHINES = [f"K{i:02d}" for i in range(1, 16)]
RUNS = ("N0", "N1", "N2", "N3")
WRITE_MIN_V = 1.0e-3      # a write drops u by about 2.7 mV; settling drift is below 0.01 mV
MARGIN_V = 0.5e-3


def git(*a, **kw):
    return subprocess.run(["git", "-C", str(REPO), *a], check=True, capture_output=True, **kw).stdout


def load():
    """Every instance's D/record.json, D/fit_d.json and N*/noisy_record.json, from the 15 result branches."""
    want = []
    for k in MACHINES:
        ref = f"refs/remotes/origin/evidence/campaign-v6-{k}"
        if subprocess.run(["git", "-C", str(REPO), "rev-parse", "-q", "--verify", ref], capture_output=True).returncode:
            git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", f"evidence/campaign-v6-{k}:{ref}")
        names = git("ls-tree", "-r", "--name-only", ref, "--", f"research/layered-networks/campaign-v6/results/{k}",
                    text=True).split()
        want += [f"{ref}:{n}" for n in names if re.search(r"/(D/record|D/fit_d|N[0-3]/noisy_record)\.json$", n)]
    raw = git("cat-file", "--batch", input="\n".join(want).encode() + b"\n")
    data, pos = defaultdict(dict), 0
    for p in want:
        nl = raw.index(b"\n", pos)
        head = raw[pos:nl].decode().split()
        if head[-1] == "missing":
            pos = nl + 1
            continue
        size = int(head[2])
        m = re.search(r"results/K\d\d/([A-Z0-9]+_\d+)/(D/record|D/fit_d|N\d/noisy_record)\.json$", p)
        key = {"D/record": "D", "D/fit_d": "fit"}.get(m.group(2), m.group(2).split("/")[0])
        data[m.group(1)][key] = json.loads(raw[nl + 1: nl + 1 + size])
        pos = nl + 1 + size + 1
    return {i: d for i, d in data.items() if d.get("D", {}).get("status") == "done"}


def doses(slots):
    out = defaultdict(list)
    for a, b in zip(slots, slots[1:]):
        for c, ua in a["u"].items():
            for i in (0, 1):
                d = ua[i] - b["u"][c][i]
                if d > WRITE_MIN_V:
                    out[(c, i)].append((ua[i], d))
    return out


def done(d, run):
    r = d.get(run)
    return r if r and r.get("status") == "done" and r.get("slots") else None


def pearson(x, y):
    mx, my = st.mean(x), st.mean(y)
    sx = sum((a - mx) ** 2 for a in x) ** .5
    sy = sum((b - my) ** 2 for b in y) ** .5
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0] * len(v)
    for k, i in enumerate(order):
        r[i] = k
    return r


def sign_table(rows, label):
    """Same sign as calibration, per run; all five agree; magnitudes."""
    out = dict(cells=len(rows))
    for run in RUNS:
        have = [r for r in rows if run in r]
        out[f"cal_vs_{run}"] = [sum((r[run] > 0) == (r["cal"] > 0) for r in have), len(have)]
    full = [r for r in rows if all(x in r for x in RUNS)]
    out["all_five_agree"] = [sum(len({r["cal"] > 0} | {r[x] > 0 for x in RUNS}) == 1 for r in full), len(full)]
    mags = sorted(abs(r["cal"]) * 1e3 for r in rows)
    out["abs_gap_mV"] = dict(min=mags[0], median=st.median(mags), max=mags[-1])
    out["N0_equal_to_calibration_bit_for_bit"] = [sum(r["N0"] == r["cal"] for r in rows if "N0" in r),
                                                  sum("N0" in r for r in rows)]
    dev = [abs(r[x] - r["N0"]) * 1e3 for r in rows for x in RUNS[1:] if x in r and "N0" in r]
    out["abs_noisy_minus_N0_mV"] = dict(median=st.median(dev), max=max(dev))
    out["positive_at_calibration"] = [sum(r["cal"] > 0 for r in rows), len(rows)]
    noisy = [(r, x) for r in rows for x in RUNS[1:] if x in r]
    out["noisy_flips_by_mask_mV"] = {
        str(t): dict(cells_kept=sum(abs(r["cal"]) > t * 1e-3 for r in rows),
                     flips=sum((r[x] > 0) != (r["cal"] > 0) for r, x in noisy if abs(r["cal"]) > t * 1e-3),
                     comparisons=sum(abs(r["cal"]) > t * 1e-3 for r, _ in noisy))
        for t in ((0, 0.1, 0.25, 0.5, 1.0) if label == "u0" else (0, 0.005, 0.01, 0.02))}
    return out


def main(argv):
    data = load()
    res = dict(instances=len(data))
    u0_rows, dose_rows = [], []
    for inst, d in sorted(data.items()):
        sc = d["D"]["scans"]
        for c, (a, b) in sc["u0"].items():
            r = dict(inst=inst, cell=c, cal=a - b)
            for run in RUNS:
                if (rec := done(d, run)):
                    u = rec["slots"][0]["u"][c]
                    r[run] = u[0] - u[1]
            u0_rows.append(r)
            p1, p2 = sc["D"].get(f"{c}/1"), sc["D"].get(f"{c}/2")
            if p1 is None or p2 is None:
                continue
            r = dict(inst=inst, cell=c, cal=p1 - p2)
            for run in RUNS:
                if (rec := done(d, run)):
                    ds = doses(rec["slots"])
                    if ds.get((c, 0)) and ds.get((c, 1)):
                        r[run] = st.mean(x[1] for x in ds[(c, 0)]) - st.mean(x[1] for x in ds[(c, 1)])
            dose_rows.append(r)
    res["A_sign_gap_u0"] = sign_table(u0_rows, "u0")
    res["A_sign_gap_dose"] = sign_table(dose_rows, "dose")
    # B: the two gaps on the same cell
    u = {(r["inst"], r["cell"]): r["cal"] for r in u0_rows}
    pairs = [(u[(r["inst"], r["cell"])], r["cal"]) for r in dose_rows]
    x, y = [p[0] for p in pairs], [p[1] for p in pairs]
    res["B_link"] = dict(cells=len(pairs), pearson=pearson(x, y), spearman=pearson(ranks(x), ranks(y)),
                         same_sign=[sum((a > 0) == (b > 0) for a, b in pairs), len(pairs)])
    # C: dose of successive writes on the same port, noiseless network
    steps = []
    for d in data.values():
        if (rec := done(d, "N0")):
            for v in doses(rec["slots"]).values():
                steps += [(d2 - d1) * 1e6 for (_, d1), (_, d2) in zip(v, v[1:])]
    res["C_dose_next_minus_dose_uV"] = dict(pairs=len(steps), mean=st.mean(steps), median=st.median(steps),
                                            sd=st.pstdev(steps))
    # D: training
    by_gate = defaultdict(lambda: dict(cells=0, positive_before=0, positive_after=0, flipped_by_training=0,
                                       abs_end_gap_above_margin=0, abs_change_mV=[]))
    repro = {run: dict(same_sign=0, n=0, abs_diff_uV=[], bit_equal=0) for run in RUNS}
    model_err, model_sign_bad = [], 0
    for inst, d in data.items():
        gates = {c["cell"]: c["gate"] for c in d["fit"]["cells"]}
        sc, ue = d["D"]["scans"], d["D"]["u_end"]
        n = defaultdict(int)
        for key, w in d["D"]["words"].items():
            k, i, g = map(int, key.split("/"))
            c, s = f"c{k}_{i}", w.count("s")
            if gates[c] == "both":
                n[(c, 1)] += s
                n[(c, 2)] += s
            else:
                n[(c, g + 1 if gates[c] == "either" else 1)] += s
        for c, (a, b) in sc["u0"].items():
            g0, ge = a - b, ue[c][0] - ue[c][1]
            s = by_gate[gates[c]]
            s["cells"] += 1
            s["positive_before"] += g0 > 0
            s["positive_after"] += ge > 0
            s["flipped_by_training"] += (g0 > 0) != (ge > 0)
            s["abs_end_gap_above_margin"] += abs(ge) > MARGIN_V
            s["abs_change_mV"].append(abs(ge - g0) * 1e3)
            for run in RUNS:
                if (rec := done(d, run)):
                    uu = rec["slots"][-1]["u"][c]
                    gr = uu[0] - uu[1]
                    q = repro[run]
                    q["n"] += 1
                    q["same_sign"] += (gr > 0) == (ge > 0)
                    q["abs_diff_uV"].append(abs(gr - ge) * 1e6)
                    q["bit_equal"] += gr == ge
            pred = g0 - n[(c, 1)] * sc["D"].get(f"{c}/1", 0.0) + n[(c, 2)] * sc["D"].get(f"{c}/2", 0.0)
            model_err.append(abs(pred - ge) * 1e6)
            model_sign_bad += (pred > 0) != (ge > 0)
    for s in by_gate.values():
        v = s.pop("abs_change_mV")
        s["abs_change_by_training_mV"] = dict(median=st.median(v), max=max(v))
    res["D_training_by_gate"] = dict(by_gate)
    res["D_end_gap_network_vs_calibration"] = {
        run: dict(same_sign=[q["same_sign"], q["n"]], bit_equal=[q["bit_equal"], q["n"]],
                  abs_diff_uV=dict(median=st.median(q["abs_diff_uV"]), max=max(q["abs_diff_uV"])))
        for run, q in repro.items()}
    res["E_linear_model"] = dict(cells=len(model_err), abs_err_uV=dict(median=st.median(model_err),
                                 max=max(model_err)), sign_mismatches=model_sign_bad)
    out = Path(argv[0]) if argv else HERE / "CAMPAIGN_GAPS.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
