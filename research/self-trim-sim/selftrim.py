"""Self-trim in simulation: the trim of research/margin-trim realised through the cell's own write path. Development
only, not preregistered. No existing file is changed: the frozen modules (research/layered-networks; for the network
runs the noise worktree at the template's noise_commit) are imported unchanged; the session's sources are altered with
`alter dc`, as the frozen code alters them.

  selftrim.py calib   SPEC SEED RECORD.json OUTDIR             two-point in-circuit calibration of each used port
  selftrim.py trims   SPEC SEAL.json RECORD.json CALIB.json OUT.json
  selftrim.py stage_d SPEC OUT SEED SELFTRIM.json [stage_d6 flags]
  selftrim.py stagen  NOISE_TREE SPEC OUT SEED ROUND SELFTRIM.json [controls4 flags]

THE TRIM RULE is copied from research/margin-trim-sim/trimsim.py (the pilot, branch research/margin-trim-sim,
fa64ce72; not on main, so copied rather than imported): per used group, from the sealed K3 lean_cell, step = dose (copy,
either) or 2 dose (both); target ceil(step/2) when testError <= trainError, else trainError + 1;
t = (threshold - s0 - target) mod step; copy: port 1; either: each port by its group; both: the equal split when it keeps
both caps, else bothGreedy. A cell without a sealed lean_cell (not measured) uses its scan anchors (scores.anchors: d,
g) and the centre target.

THE WRITE. A score trim tau_p on port p is a move of dw_p = tau_p / d doses, i.e. du_p = dw_p D_p volts (D_p: the
port's nominal dose, the record's scans.D). One write at dose levels vhi' = vlo + k (vhi - vlo) moves the port by
a_p k + b_p (doseprobe.py: linear for k >= 1/16). CALIBRATION: a_p, b_p from two points measured on the port itself:
k = 1 is D_p (stage D's training writes) and k = 1/4 is one write at the preset (calib, a preset-only session of the same
deck and mismatch seed: the same cell, preset again). Then k_p = (du_p - b_p) / a_p; a move above one dose is one
nominal write plus the remainder. A both cell takes two single-port writes (its split), so nothing is rounded.

THE TRIM SLOTS, after the preset and before training: one slot per write, the levels changed while the simulator is
stopped, only that port's write gate open (idis), a single-port pulse at the gate's amplitude, the run continued to the
end of the slot, the levels restored. The slots are NOT in the record's slots, so u0 (instrument.training_path: the
first slot) is the post-trim state and stage D, the fit and the kernel check are unchanged; they are recorded in
OUT/selftrim_writes.json with u before and after.
"""
from fractions import Fraction as F
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
THETA = 100000
K_CAL = 0.25
K_MIN = 1 / 16


def ln_path(first=None):
    p = str(first or LN)
    if p not in sys.path:
        sys.path.insert(0, p)


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, default=str) + "\n"


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------ the pilot's trim rule (copied)

def groups(gate):
    return {"copy": [(0, (1,))], "both": [(0, (1, 2))], "either": [(0, (1,)), (1, (2,))]}[gate]


def lean(lc):
    p = dict(lc)
    p["gain"] = {int(k): int(v) for k, v in lc["gain"].items()}
    return p


def phases(p):
    ln_path()
    import fit
    out = {}
    for g, m in groups(p["gate"]):
        step = p["dose"] * len(m)
        st = fit.stop(p, g)
        s_prev = p["help"] + sum(p["gain"][q] + p["dose"] * (st - 1) for q in m)
        out[str(g)] = dict(stop=st, step=step, phi=(THETA - s_prev) if 0 < st <= p["maxWrites"] else None)
    return out


def trim_cell(p):
    """The pilot's trim of one cell (p: a lean_cell with ints; errors may be 0 when unknown)."""
    E, Et = p["trainError"], p["testError"]
    tau, rows = {1: 0, 2: 0}, []
    for g, m in groups(p["gate"]):
        step = p["dose"] * len(m)
        s0 = p["help"] + sum(p["gain"][q] for q in m)
        target = (step + 1) // 2 if Et <= E else E + 1
        if s0 + target > THETA:
            raise SystemExit(f"refused: s0 + target > threshold ({s0} + {target})")
        t = (THETA - s0 - target) % step
        n = (THETA - s0 - target) // step + 1
        row = dict(group=g, ports=list(m), step=step, s0=s0, target=target, t=t, new_stop=n)
        if p["gate"] == "both":
            cap = {}
            for a in (1, 2):
                silent = THETA - (p["help"] + p["gain"][a] + p["dose"] * n + Et)
                rail = p.get("rail", 10 * THETA) - (p["gain"][a] + p["dose"] * n)
                cap[a] = min(silent, rail)
            eq = (t // 2, t - t // 2)
            if eq[0] <= cap[1] - 1 and eq[1] <= cap[2] - 1:
                split, used = eq, "equal"
            else:
                t1 = max(0, min(t, cap[1] - 1))
                split, used = (t1, t - t1), "bothGreedy"
            row.update(caps={str(a): cap[a] for a in cap}, split=list(split), split_rule=used)
            tau[1] += split[0]
            tau[2] += split[1]
        else:
            tau[m[0]] += t
        rows.append(row)
    return tau, rows


# ------------------------------------------------------------------------------------------------ the trim slots

def levels(text):
    vhi = float(re.search(r"(?m)^\.param .*\bvhi=(\S+)", text).group(1))
    vlo = float(re.search(r"(?m)^\.param .*\bvlo=(\S+)", text).group(1))
    return vhi, vlo


def write_slot(net, ports, k, vhi0, vlo0, amp=None):
    """One write slot on PORTS (only those gates open, a pulse on each at AMP, else the gate's amplitude) at levels
    vlo + k (vhi - vlo). Not appended to net.slots. Returns u before and after (V)."""
    cal = net.cfg["calendar"]
    T = net.next_T
    net.next_T = net.snap(T + net.slot_ns)
    net.ses.alter_dc("vhi", vlo0 + k * (vhi0 - vlo0))
    net.ses.alter_dc("vlo", vlo0)
    net.ses.run((T - net.ns(cal["gate_lead_tu"])) * 1e-9)
    u0 = net.measure_u()
    net.gate_ports(set(ports))
    date = net.snap(T + net.delta)
    for c, p in ports:
        net.pulse(c, p, date, amp if amp is not None else net.cfg["stimulus"]["amp"][net.gate_of(c)])
    net.ses.run((net.next_T - net.ns(cal["gate_lead_tu"]) - net.tu_ns) * 1e-9)
    net.ses.alter_dc("vhi", vhi0)
    net.ses.alter_dc("vlo", vlo0)
    u1 = net.measure_u()
    net.gate_ports(set())
    return u0, u1


def apply_writes(net, plan, out):
    """The self-trim writes of PLAN (SELFTRIM.json 'writes'), one slot each, before anything else."""
    vhi0, vlo0 = levels(net.text)
    done = []
    for w in plan["writes"]:
        if "ports" in w:                                   # a group write (terminal plan): several ports, one k
            ports = [(x.split("/")[0], int(x.split("/")[1])) for x in w["ports"]]
            u0, u1 = write_slot(net, ports, w["k"], vhi0, vlo0, amp=w.get("amp"))
            done.append(dict(w, moved_V={f"{c}/{p}": u0[c][p - 1] - u1[c][p - 1] for c, p in ports},
                             others_max_change_V=max(abs(u0[x][i] - u1[x][i]) for x in u0 for i in (0, 1)
                                                     if (x, i + 1) not in ports)))
            continue
        c, p = w["port"].split("/")
        u0, u1 = write_slot(net, [(c, int(p))], w["k"], vhi0, vlo0)
        moved = u0[c][int(p) - 1] - u1[c][int(p) - 1]
        others = max(abs(u0[x][i] - u1[x][i]) for x in u0 for i in (0, 1) if (x, i + 1) != (c, int(p)))
        done.append(dict(w, u_before=u0[c][int(p) - 1], u_after=u1[c][int(p) - 1], moved_V=moved,
                         error_V=moved - w["slice_V"], others_max_change_V=others))
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "selftrim_writes.json").write_text(dump(dict(levels=dict(vhi=vhi0, vlo=vlo0), writes=done,
                                                              selftrim_sha256=plan.get("sha256"))))
    return done


# ------------------------------------------------------------------------------------------------ commands

def cmd_calib(spec_path, seed, record_path, outdir):
    """Preset, then one write at k = 1/4 on every used port 1 (one slot), then on every used port 2 (one slot):
    single-port reads, silent at the preset. a_p, b_p from (1, D_p) and (1/4, measured)."""
    ln_path()
    import fit
    import spec as specmod
    import stage_d
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config("config_inverter_c5.json")
    rec = json.loads(Path(record_path).read_text())
    net = stage_d.StageDNetwork(s, cfg, Path(outdir) / "session", int(seed))
    vhi0, vlo0 = levels(net.text)
    used = [(c, q) for c, k, i, g in stage_d.cell_names(s) for q in fit.PORTS_USED[g]]
    res, fired = {}, {}
    for q in (1, 2):
        ports = [(c, p) for c, p in used if p == q]
        u0, u1 = write_slot(net, ports, K_CAL, vhi0, vlo0)
        for c, p in ports:
            res[f"{c}/{p}"] = u0[c][p - 1] - u1[c][p - 1]
    net.ses.close()
    cal = {}
    for k, d14 in res.items():
        D = float(rec["scans"]["D"][k])
        b = (d14 - K_CAL * D) / (1 - K_CAL)
        cal[k] = dict(D_V=D, dose_quarter_V=d14, a_V=D - b, b_V=b)
    out = dict(spec=s["tag"], seed=int(seed), k_cal=K_CAL, ports=cal)
    (Path(outdir) / "CALIB.json").write_text(dump(out))
    print(dump(out))


def cmd_trims(spec_path, seal_path, record_path, calib_path, out):
    ln_path()
    import fit
    import scores
    import spec as specmod
    s = specmod.load(spec_path)
    pred = json.loads(Path(seal_path).read_text())
    rec = json.loads(Path(record_path).read_text())
    cal = json.loads(Path(calib_path).read_text())["ports"]
    ro = scores.readout(s, rec)
    cells, writes = {}, []
    for c in pred["cells"]:
        name, gate = c["cell"], c["gate"]
        if c.get("measured"):
            p = lean(c["lean_cell"]["K3"])
            d = int(c["anchors"]["d"])
            source = "sealed K3 lean_cell"
        else:
            an = ro["cells"][name]["anchors"]
            if an is None:
                cells[name] = dict(gate=gate, skipped="no anchors in the scan")
                continue
            d = int(an["d"])
            maxw = min(sum(1 for x in rec["lessons"] if f"c{x['layer']}_{x['cell']}" == name and x["group"] == g)
                       for g, _ in groups(gate)) - 1
            p = dict(gate=gate, help=0, gain={1: int(an["g"]["1"]) if "1" in an["g"] else int(an["g"][1]),
                                              2: int(an["g"].get("2", an["g"].get(2, 0)))},
                     dose=d, trainError=0, testError=0, maxWrites=maxw, rail=10 * THETA)
            source = "scan anchors (not measured: centre target, errors 0)"
        tau, rows = trim_cell(p)
        ports = {}
        for a in fit.PORTS_USED[gate]:
            k = f"{name}/{a}"
            D = float(rec["scans"]["D"][k])
            dw = tau[a] / d
            want = dw * D
            ca = cal[k]
            ports[str(a)] = dict(tau=tau[a], dw=dw, du_want_V=want)
            rest = want
            n = 0
            while rest > 0 and n < 3:
                slice_ = min(rest, ca["a_V"] + ca["b_V"])
                kk = 1.0 if slice_ >= ca["a_V"] + ca["b_V"] else (slice_ - ca["b_V"]) / ca["a_V"]
                if kk < K_MIN:
                    ports[str(a)]["skipped_V"] = slice_
                    break
                writes.append(dict(port=k, k=kk, slice_V=slice_))
                rest -= slice_
                n += 1
        cells[name] = dict(gate=gate, source=source, anchor_d=d, groups=rows, tau={str(x): tau[x] for x in tau},
                           ports=ports, phases_before=phases(p) if c.get("measured") else None)
    plan = dict(format="self-trim-sim-plan/1", tag=s["tag"], seed=pred["seed"], cells=cells, writes=writes,
                k_min=K_MIN, source=dict(seal_sha256=sha_file(seal_path), record_sha256=sha_file(record_path),
                                         calib_sha256=sha_file(calib_path)), selftrim_py_sha256=sha_file(__file__))
    plan["sha256"] = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    Path(out).write_text(dump(plan))
    print(dump(dict(writes=writes, skipped={k: v["ports"] for k, v in cells.items()
                                             if any("skipped_V" in x for x in v.get("ports", {}).values())})))


def cmd_stage_d(spec_path, out, seed, plan_path, *flags):
    ln_path()
    import stage_d
    import stage_d6
    plan = json.loads(Path(plan_path).read_text())
    base = stage_d.StageDNetwork

    class SelfTrimNetwork(base):
        def __init__(self, s, cfg, out_, seed_):
            super().__init__(s, cfg, out_, seed_)
            apply_writes(self, plan, out_)
    stage_d.StageDNetwork = SelfTrimNetwork
    try:
        return stage_d6.main(["run", spec_path, out, seed, *flags])
    finally:
        stage_d.StageDNetwork = base


def cmd_stagen(noise_tree, spec_path, out, seed, rnd, plan_path, *flags):
    nz = Path(noise_tree).resolve() / "research" / "layered-networks"
    spec_path, out = str(Path(spec_path).resolve()), str(Path(out).resolve())
    plan = json.loads(Path(plan_path).read_text())
    os.chdir(nz)
    sys.path.insert(0, str(nz))
    import instrument
    assert Path(instrument.__file__).resolve().parent == nz, instrument.__file__
    import noise3
    import controls4
    base = noise3.Net3

    class SelfTrimNet3(base):
        def __init__(self, s, cfg, out_, seed_, windows=True):
            super().__init__(s, cfg, out_, seed_, windows=windows)
            apply_writes(self, plan, out_)
    noise3.Net3 = SelfTrimNet3
    try:
        return controls4.main(["stagen", spec_path, out, seed, rnd, *flags])
    finally:
        noise3.Net3 = base


def cmd_trimonly(spec_path, seed, plan_path, out, *opts):
    """A preset and the trim writes only (no stage D): the writes' moves (u, verification). opts: noise_seed=N
    build=DIR (the injected noise model)."""
    ln_path()
    import spec as specmod
    import stage_d
    kw = dict(o.split("=", 1) for o in opts)
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config("config_inverter_c5.json")
    plan = json.loads(Path(plan_path).read_text())
    restore = None
    if "noise_seed" in kw:
        sys.path.insert(0, str(HERE))
        import noiseenv
        restore = noiseenv.install(s, int(kw["noise_seed"]), kw["build"])
    try:
        net = stage_d.StageDNetwork(s, cfg, Path(out), int(seed))
    finally:
        if restore:
            restore()
    u_preset = None
    cal = net.cfg["calendar"]
    net.ses.run((net.next_T - net.ns(cal["gate_lead_tu"])) * 1e-9)
    u_preset = net.measure_u()
    apply_writes(net, plan, out)
    net.ses.close()
    w = json.loads((Path(out) / "selftrim_writes.json").read_text())
    w["u_preset"] = u_preset
    w["noise_seed"] = int(kw["noise_seed"]) if "noise_seed" in kw else None
    (Path(out) / "selftrim_writes.json").write_text(dump(w))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    fn = dict(calib=cmd_calib, trims=cmd_trims, stage_d=cmd_stage_d, stagen=cmd_stagen, trimonly=cmd_trimonly).get(cmd)
    if fn is None:
        sys.exit(__doc__)
    r = fn(*a)
    sys.exit(0 if r is None or r is True or (type(r) is int and r == 0) else 1)
