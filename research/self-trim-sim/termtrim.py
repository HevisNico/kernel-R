"""Self-trim with a TERMINAL-ONLY decision path (the owner's controller boundary). Development only.

The controller may only (1) send pulses on a cell's declared inputs (each port's pulse, at an amplitude it chooses),
(2) read the cell's FIRE at its terminal, (3) compute the fractional dose with this one frozen algorithm, identical for
every cell, (4) command the two dose levels and the write gates. Internal voltages (u) are recorded for VERIFICATION
only and are never read by a decision.

  termtrim.py calib SPEC SEED OUTDIR      the calibration session (preset, then measures; the cell is preset again for
                                          the trim session, i.e. a new session of the same deck and mismatch seed)
  termtrim.py plan  SPEC CALIB.json OUT.json   the trim writes, from CALIB.json's terminal measures only
  then: selftrim.py stage_d SPEC OUT SEED OUT.json [flags]   (the writes, then the unchanged stage D: verification)

THE FROZEN ALGORITHM, per group (both: both ports read together; copy: port 1; either: each port alone; an either
cell's two groups one after the other):
  X0 = the crossing: the probe amplitude at which the group fires (bisection in log amplitude over [0.1, 8], 14
       read-only probes, gates closed);
  then nominal writes (levels nominal, the group's gates open, the pulse at half the current crossing, so silent),
       each followed by the crossing X_j, until X_n <= A_train (the gate's training amplitude), at most 6;
  then one write at k = 1/4 (levels vlo + (vhi - vlo)/4), then X_q.
  s* = (n - 1) + ln(X_{n-1} / A_train) / ln(X_{n-1} / X_n);  phi = s* - (n - 1);
  trim ds = phi - 1/2 when phi >= 1/2, else phi + 1/2 (the centre);
  normalised dose(k) = A k + B with dose(1) = 1, from r = ln(X_n / X_q) / ln(X_{n-1} / X_n): B = (r - 1/4) / (3/4),
  A = 1 - B;  k = (ds - B) / A, skipped when below 1/16.
  The trim write: one slot per group at k, the group's gates open, the pulse at half X0 (both: one group write on both
  ports: the equal split).

DECLARED SIGNALS (the full set the controller drives or reads; everything else is verification only):
  driven:  each cell port's input pulse, at an amplitude the controller chooses (amp is a declared input);
           the two global dose levels vhi and vlo (nominal, or vlo + k (vhi - vlo) during a trim write);
           each port's write gate (open or closed for one slot);
           the reset / preset of the network (a calibration session and the trim session each start from a preset).
  read:    each cell's FIRE at its terminal (one bit per slot).
  ASSUMPTION: these are reachable through a test-access path (a bench test mux) that selects one cell's ports and
  terminal; the mux itself is not modelled. Internal voltages (u) are never read by a decision.
  The both cell's split between its two ports cannot be observed at the terminal: the equal split is used, and the
  single-port silent clauses (each port alone stays silent) are checked afterwards as verification.
"""
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))
sys.path.insert(0, str(HERE))
import termprobe as TP  # noqa: E402

MAX_WRITES = 6
K_Q = 0.25
K_MIN = 1 / 16


def groups_of(s):
    import stage_d
    out = []                                               # (phase, cell, group, ports)
    for c, k, i, gate in stage_d.cell_names(s):
        if gate == "both":
            out.append((0, c, 0, (1, 2)))
        elif gate == "copy":
            out.append((0, c, 0, (1,)))
        else:
            out.append((0, c, 0, (1,)))
            out.append((1, c, 1, (2,)))
    return out


def cmd_calib(spec_path, seed, outdir, *opts):
    """opts: phases=0 (only the first phase of groups), noise_seed=N build=DIR (the injected noise model)."""
    import spec as specmod
    import stage_d
    kw = dict(o.split("=", 1) for o in opts)
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config("config_inverter_c5.json")
    restore = None
    if "noise_seed" in kw:
        import noiseenv
        restore = noiseenv.install(s, int(kw["noise_seed"]), kw["build"])
    try:
        net = stage_d.StageDNetwork(s, cfg, Path(outdir) / "session", int(seed))
    finally:
        if restore:
            restore()
    phases = [int(x) for x in kw.get("phases", "0,1").split(",")]
    vhi0 = float(re.search(r"(?m)^\.param .*\bvhi=(\S+)", net.text).group(1))
    vlo0 = float(re.search(r"(?m)^\.param .*\bvlo=(\S+)", net.text).group(1))
    lv = (vhi0, vlo0)
    res, slots = {}, 0
    for phase in phases:
        G = {c: (g, ports) for ph, c, g, ports in groups_of(s) if ph == phase}
        if not G:
            continue
        a_train = {c: cfg["stimulus"]["amp"][net.gate_of(c)] for c in G}
        rec = {c: dict(cell=c, group=g, ports=list(ports), A_train=a_train[c], X=[], writes=[], u=[]) for c, (g, ports) in G.items()}

        def cross(active):
            nonlocal slots
            x, n, u = TP.crossing(net, {c: G[c][1] for c in active}, lv, lambda m: print(f"phase {phase}", m, flush=True))
            slots += n
            for c in active:
                rec[c]["X"].append(x[c])
                rec[c]["u"].append([u[c][p - 1] for p in G[c][1]])
            return x

        def write(active, k):
            nonlocal slots
            amps = {(c, p): 0.5 * rec[c]["X"][-1]["lo"] for c in active for p in G[c][1]}
            fired, u = TP.read_slot(net, amps, writing={(c, p) for c in active for p in G[c][1]}, k=k, levels=lv)
            slots += 1
            for c in active:
                rec[c]["writes"].append(dict(k=k if k is not None else 1.0, amp=amps[(c, G[c][1][0])], fired=fired[c]))
        cross(list(G))
        for _ in range(MAX_WRITES):
            todo = [c for c in G if rec[c]["X"][-1]["hi"] > rec[c]["A_train"] and len(rec[c]["writes"]) < MAX_WRITES]
            if not todo:
                break
            write(todo, None)
            cross(todo)
        write(list(G), K_Q)
        cross(list(G))
        for c in G:
            res[f"{c}/g{G[c][0]}"] = rec[c]
    net.ses.run((net.next_T - net.ns(cfg["calendar"]["gate_lead_tu"])) * 1e-9)
    u_end = net.measure_u()
    net.ses.close()
    out = dict(format="term-trim-calib/1", spec=s["tag"], seed=int(seed), levels=dict(vhi=vhi0, vlo=vlo0),
               noise_seed=int(kw["noise_seed"]) if "noise_seed" in kw else None, phases=phases,
               bisection=dict(lo=TP.LO, hi=TP.HI, steps=TP.STEPS), slots=slots, groups=res, u_end=u_end,
               note="u fields are verification only")
    (Path(outdir) / "CALIB_TERMINAL.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(dict(slots=slots), indent=1))


HOLD = 2                                                   # config.json calendar.hold (FIREs in a row that end a group)


def cmd_plan(spec_path, calib_path, out, *opts):
    """The trim writes from the terminal measures only (no u read).
    opts: variant=maxwrites  TUNING ON DEVELOPMENT INSTANCES, a rule change (not the pilot rule): when a cell's trimmed
    stops differ by more than HOLD - 1 (maxWrites = the smallest group's rounds - 1 = min stop + HOLD - 1), the group
    with the larger stop takes one more whole write (ds + 1: one nominal write plus the fraction), so its stop drops
    by one at the same centred phase."""
    kw = dict(o.split("=", 1) for o in opts)
    cal = json.loads(Path(calib_path).read_text())
    writes, rows = [], {}
    for key, r in cal["groups"].items():
        X = [math.sqrt(x["lo"] * x["hi"]) for x in r["X"]]        # geometric mid of each bracket
        nom = [w for w in r["writes"] if w["k"] == 1.0]
        n = len(nom)
        row = dict(n=n, crossings=X, A_train=r["A_train"])
        if any(w["fired"] for w in r["writes"]):
            row["refused"] = "a write pulse fired (no write happened)"
        if n == 0:
            row["refused"] = "fires at the preset (n = 0)"
        elif X[n] > r["A_train"]:
            row["refused"] = f"still above the training amplitude after {n} writes"
        if "refused" in row:
            rows[key] = row
            continue
        step = math.log(X[n - 1] / X[n])
        s_star = (n - 1) + math.log(X[n - 1] / r["A_train"]) / step
        phi = s_star - (n - 1)
        ds = phi - 0.5 if phi >= 0.5 else phi + 0.5
        ratio = math.log(X[n] / X[n + 1]) / step
        B = (ratio - K_Q) / (1 - K_Q)
        A = 1 - B
        k = (ds - B) / A
        row.update(s_star=s_star, phi_over_step=phi, ds=ds, quarter_ratio=ratio, A=A, B=B, k=k,
                   write_amp=0.5 * r["X"][0]["lo"])
        rows[key] = row
        if k < K_MIN:
            row["skipped"] = f"k {k:.4f} below 1/16"
            continue
        writes.append(dict(ports=[f"{r['cell']}/{p}" for p in r["ports"]], k=k, amp=0.5 * r["X"][0]["lo"], group=key,
                           ds=ds))
    if kw.get("variant") == "maxwrites":
        stops = {}
        for key, row in rows.items():
            if "ds" in row:
                row["new_stop"] = math.ceil(row["s_star"] - row["ds"] - 1e-12)
                stops.setdefault(key.split("/")[0], {})[key] = row["new_stop"]
        for cell, st in stops.items():
            if len(st) > 1 and max(st.values()) - min(st.values()) > HOLD - 1:
                key = max(st, key=st.get)
                row = rows[key]
                r = cal["groups"][key]
                row.update(variant="maxwrites: one more whole write", new_stop=row["new_stop"] - 1)
                writes.insert(0, dict(ports=[f"{r['cell']}/{p}" for p in r["ports"]], k=1.0, amp=0.5 * r["X"][0]["lo"],
                                      group=key, ds=1.0, variant="maxwrites"))
                if "skipped" in row:                       # the fraction itself was below k_min: now kept as skipped
                    row["skipped"] += " (the whole write is still made)"
    plan = dict(format="term-trim-plan/1", spec=cal["spec"], seed=cal["seed"], decision="terminal only", groups=rows,
                writes=writes, k_min=K_MIN, variant=kw.get("variant", "pilot rule (centre)"),
                variant_status="TUNING on development instances, a rule change" if kw.get("variant") else None)
    Path(out).write_text(json.dumps(plan, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: {x: (round(v, 4) if isinstance(v, float) else v) for x, v in r.items() if x != "crossings"}
                      for k, r in rows.items()}, indent=1))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    fn = dict(calib=cmd_calib, plan=cmd_plan).get(cmd)
    if fn is None:
        sys.exit(__doc__)
    fn(*a)
