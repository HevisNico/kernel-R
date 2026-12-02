"""An ideal trim of the R cells' initial gains, tested in transistor-level simulation. Development only, not
preregistered. No existing file is changed: the frozen modules of research/layered-networks (and, for the noisy runs,
of the noise worktree at the template's noise_commit) are imported unchanged; the only intervention is a wrapper of
instrument.deck_text that changes the DC value of chosen per-port preset sources `vinit<cell><port>`.

  trimsim.py trims   SPEC D_DIR PRED.json OUT/TRIMS.json      the trims from the cell's own measures (record + prediction)
  trimsim.py probe   SPEC SEED TRIMS.json RECORD.json OUTDIR   preset-only sessions: G_p = du0/dvinit, achieved du0,
                                                              one correction when a port is more than 1 % off
  trimsim.py deck    SPEC TRIMS.json|zero OUT.spice            the stage D / stage N deck with the trim applied
  trimsim.py stage_d SPEC OUT SEED TRIMS.json [stage_d6 flags]  stage_d6.py run, in process, on the trimmed deck
  trimsim.py stagen  NOISE_TREE SPEC OUT SEED ROUND TRIMS.json [controls4 flags]
                                                              controls4.py stagen, in process, on the trimmed deck
  trimsim.py after   RUN_DIR                                   extract, verify, then drop the raw trace (campaign rule)
  trimsim.py phases  PRED.json [OUT.json]                      per cell and group: stop, phase phi, step, errors
  trimsim.py ndeck   NOISE_TREE SPEC ROUND TRIMS.json|zero OUT.spice
                                                              controls4's deck text for ROUND, no session (its sha256)
  trimsim.py step2   prepare|stage_d|gate|runs|control|summary ...   step 2's worker procedure (step2/worker.py)

THE TRIM (research/margin-trim, Lean, MarginCellTrim / MarginStrong). Per used group of every cell, from its sealed K3
lean_cell: step = dose (copy, either) or 2 dose (both); s0 = help + the group's initial gains; target = ceil(step / 2)
when testError <= trainError, else trainError + 1; t = (threshold - s0 - target) mod step (0 <= t < step), new stop
(threshold - s0 - target) div step + 1. copy: port 1 takes t; either: port g takes its group's t; both: the equal split
(t div 2, t - t div 2) when it keeps both caps (bothCap: the smaller of the single-port silent slack and the rail
slack at the new stop), else bothGreedy (port 1 up to just below its cap, the rest on port 2).

THE VOLTAGE. The score of a read is Z = sum_p (g_p + d w_p) with w_p = (u_p(0) - u_p) / D_p (scores.py), so a score
trim tau_p on port p is a preset shift du0_p = -(tau_p / d) D_p (d: the cell's anchor dose; D_p: the port's measured
dose voltage, record scans.D). vinit sets the preset (cell.spice: the preset servo drives vmem to vinit until 2.1 us),
so the offset is dvinit_p = du0_p / G_p, with G_p = du0_p / dvinit_p measured by `probe` on this instance.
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
CORRECT_REL = F(1, 100)          # a port more than 1 % off its wanted du0 is corrected once
G_MIN_V = 1e-4                   # G_p is measured only on ports moved by at least 0.1 mV


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, default=str) + "\n"


# ------------------------------------------------------------------------------------------------ the deck wrapper

def apply_offsets(text, offsets):
    """Each `vinit<cell><port> vinit<cell><port> 0 <v>` line of a trimmed port gets v + offset; exactly one line per
    port. A zero offset leaves the line untouched (bytes unchanged)."""
    for key, dv in sorted(offsets.items()):
        c, p = key.split("/")
        pat = re.compile(rf"(?m)^(vinit{c}{p} vinit{c}{p} 0 )(\S+)$")
        found = pat.findall(text)
        assert len(found) == 1, f"vinit{c}{p}: {len(found)} lines, not 1"
        if dv == 0:
            continue
        text = pat.sub(lambda m: m.group(1) + f"{float(m.group(2)) + float(dv):.12g}", text)
    return text


def install(instrument, offsets):
    """instrument.deck_text replaced by the trimmed version; returns the original."""
    orig = instrument.deck_text
    instrument.deck_text = lambda s_, c_: apply_offsets(orig(s_, c_), offsets)
    return orig


def offsets_of(trims_path):
    if trims_path == "zero":
        return {}
    t = json.loads(Path(trims_path).read_text())
    return {k: v for k, v in t["vinit_offset_V"].items()}


def ln_path():
    if str(LN) not in sys.path:
        sys.path.insert(0, str(LN))


# ------------------------------------------------------------------------------------------------ the Lean-side trim

def groups(gate):
    return {"copy": [(0, (1,))], "both": [(0, (1, 2))], "either": [(0, (1,)), (1, (2,))]}[gate]


def lean(lc):
    p = dict(lc)
    p["gain"] = {int(k): int(v) for k, v in lc["gain"].items()}
    return p


def phases(p):
    """Per group: stop, phase phi = threshold - score(stop - 1) (None outside 0 < stop <= maxWrites), step."""
    ln_path()
    import fit
    out = {}
    for g, m in groups(p["gate"]):
        step = p["dose"] * len(m)
        st = fit.stop(p, g)
        s_prev = p["help"] + sum(p["gain"][q] + p["dose"] * (st - 1) for q in m)
        out[str(g)] = dict(stop=st, step=step, phi=(THETA - s_prev) if 0 < st <= p["maxWrites"] else None,
                           window=dict(trainError=p["trainError"], testError=p["testError"]))
    return out


def trim_cell(lc):
    """The trims of one cell from its K3 lean_cell (the target uses its K3 errors)."""
    ln_path()
    import fit
    p = lean(lc)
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
        row = dict(group=g, ports=list(m), step=step, s0=s0, target=target, target_rule="centre" if Et <= E else
                   "trainError + 1", t=t, new_stop=n, phi_before=phases(p)[str(g)]["phi"])
        if p["gate"] == "both":
            cap = {}
            for a in (1, 2):
                silent = THETA - (p["help"] + p["gain"][a] + p["dose"] * n + Et)
                rail = p["rail"] - (p["gain"][a] + p["dose"] * n)
                cap[a] = min(silent, rail)
            eq = (t // 2, t - t // 2)
            if eq[0] <= cap[1] - 1 and eq[1] <= cap[2] - 1:
                split, used = eq, "equal"
            else:
                t1 = max(0, min(t, cap[1] - 1))
                split, used = (t1, t - t1), "bothGreedy"
            row.update(caps={str(a): cap[a] for a in cap}, split=list(split), split_rule=used,
                       split_ok=split[0] <= cap[1] - 1 and split[1] <= cap[2] - 1)
            tau[1] += split[0]
            tau[2] += split[1]
        else:
            tau[m[0]] += t
        rows.append(row)
    q = dict(p, gain={a: p["gain"][a] + tau[a] for a in (1, 2)})
    return p, q, tau, rows


def cmd_trims(spec_path, d_dir, pred_path, out):
    """TRIMS.json from the instance's own stage-D record (anchors d, scans.D) and its sealed prediction (lean_cell)."""
    ln_path()
    import fit
    import spec as specmod
    s = specmod.load(spec_path)
    rec = json.loads((Path(d_dir) / "record.json").read_text())
    pred = json.loads(Path(pred_path).read_text())
    cells, offsets = {}, {}
    for c in pred["cells"]:
        if not c["measured"]:
            raise SystemExit(f"refused: {c['cell']} not measured")
        p3, q3, tau, rows = trim_cell(c["lean_cell"]["K3"])
        d = int(c["anchors"]["d"])
        ports = {}
        for a in fit.PORTS_USED[c["gate"]]:
            Dp = F(str(rec["scans"]["D"][f"{c['cell']}/{a}"]))
            dw = F(tau[a], d)
            du0 = -dw * Dp
            ports[str(a)] = dict(tau=tau[a], dw=str(dw), D_V=str(Dp), du0_V=float(du0))
            offsets[f"{c['cell']}/{a}"] = float(du0)              # G = 1 first; `probe` measures G and corrects
        pred_valid = {}
        for K in ("K0", "K3"):
            qk = dict(lean(c["lean_cell"][K]), gain=q3["gain"])
            ok, cl = fit.cell_valid(qk)
            pred_valid[K] = dict(valid=ok, failing=[f"{nm} (slack {sl})" for nm, sl in cl if sl <= 0],
                                 phases=phases(qk))
        cells[c["cell"]] = dict(gate=c["gate"], anchor_d=d, groups=rows, tau={str(a): tau[a] for a in tau},
                                ports=ports, trimmed_gain_model={str(a): q3["gain"][a] for a in (1, 2)},
                                lean_prediction=pred_valid)
    t = dict(format="margin-trim-sim-trims/1", tag=s["tag"], seed=pred["seed"],
             source=dict(prediction_sha256=sha_file(pred_path), record_sha256=sha_file(Path(d_dir) / "record.json")),
             rule="research/margin-trim: target ceil(step/2) (testError <= trainError) else trainError + 1; "
                  "t = (threshold - s0 - target) mod step; both: equal split if both caps hold, else bothGreedy",
             cells=cells, vinit_offset_V=offsets, G_assumed=1, probe=None,
             trimsim_sha256=sha_file(__file__))
    Path(out).write_text(dump(t))
    print(dump({c: dict(t=[r["t"] for r in v["groups"]], tau=v["tau"], du0_mV={a: round(x["du0_V"] * 1e3, 4)
                                                                            for a, x in v["ports"].items()},
                        lean_K3=v["lean_prediction"]["K3"]["valid"]) for c, v in cells.items()}))


# ------------------------------------------------------------------------------------------------ the preset probe

def preset_u(s, cfg, seed, offsets, out):
    ln_path()
    import instrument
    import stage_d
    orig = install(instrument, offsets)
    try:
        net = stage_d.StageDNetwork(s, cfg, out, seed)
    finally:
        instrument.deck_text = orig
    try:
        T = net.next_T
        net.ses.run((T - net.ns(cfg["calendar"]["gate_lead_tu"])) * 1e-9)
        return net.measure_u()
    finally:
        net.ses.close()


def cmd_probe(spec_path, seed, trims_path, record_path, outdir):
    """Untrimmed and trimmed preset u(0) of every port (the same mismatch seed); G_p; one correction if needed.
    The untrimmed u(0) must equal the record's scans.u0."""
    ln_path()
    import spec as specmod
    import stage_d
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config("config_inverter_c5.json")
    seed = int(seed)
    outdir = Path(outdir)
    t = json.loads(Path(trims_path).read_text())
    rec = json.loads(Path(record_path).read_text())
    want = {f"{c}/{a}": x["du0_V"] for c, v in t["cells"].items() for a, x in v["ports"].items()}
    base = preset_u(s, cfg, seed, {}, outdir / "base")
    u0_rec = rec["scans"]["u0"]
    base_eq = all(abs(base[c][i] - u0_rec[c][i]) < 1e-9 for c in base for i in (0, 1))
    rounds, offs = [], dict(t["vinit_offset_V"])
    for r in range(2):
        u = preset_u(s, cfg, seed, offs, outdir / f"trim{r}")
        got = {k: u[k.split("/")[0]][int(k.split("/")[1]) - 1] - base[k.split("/")[0]][int(k.split("/")[1]) - 1]
               for k in want}
        G = {k: got[k] / offs[k] for k in want if abs(offs[k]) >= G_MIN_V}
        other = {f"{c}/{i + 1}": u[c][i] - base[c][i] for c in u for i in (0, 1) if f"{c}/{i + 1}" not in want}
        off_rel = {k: (abs(got[k] - want[k]) / abs(want[k]) if want[k] else abs(got[k])) for k in want}
        rounds.append(dict(vinit_offset_V=dict(offs), du0_achieved_V=got, du0_wanted_V=want, G=G,
                           rel_error=off_rel, untrimmed_ports_moved_V=other))
        bad = [k for k in want if want[k] and off_rel[k] > float(CORRECT_REL)]
        if not bad or r == 1:
            break
        g_mean = sum(G.values()) / len(G)
        offs = {k: (want[k] / G.get(k, g_mean) if k in bad else offs[k]) for k in offs}
    t["probe"] = dict(base_u0_equals_record=base_eq, base_u0_V=base, rounds=rounds, corrected=len(rounds) > 1)
    t["vinit_offset_V"] = rounds[-1]["vinit_offset_V"]
    Path(trims_path).write_text(dump(t))
    print(dump(dict(base_u0_equals_record=base_eq, rounds=[dict(G=x["G"], rel_error=x["rel_error"],
                                                                 untrimmed_ports_moved_V=x["untrimmed_ports_moved_V"])
                                                            for x in rounds])))
    return base_eq


# ------------------------------------------------------------------------------------------------ the runs

def cmd_deck(spec_path, trims_path, out):
    ln_path()
    import instrument
    import stage_d
    orig = install(instrument, offsets_of(trims_path))
    try:
        stage_d.cmd_deck(spec_path, out, "overlay=config_inverter_c5.json")
    finally:
        instrument.deck_text = orig


def cmd_stage_d(spec_path, out, seed, trims_path, *flags):
    ln_path()
    import instrument
    import stage_d6
    orig = install(instrument, offsets_of(trims_path))
    try:
        return stage_d6.main(["run", spec_path, out, seed, *flags])
    finally:
        instrument.deck_text = orig


def cmd_stagen(noise_tree, spec_path, out, seed, rnd, trims_path, *flags):
    """controls4.py stagen of the noise worktree, in process, with the trim installed under its noise wrapper."""
    nz = Path(noise_tree).resolve() / "research" / "layered-networks"
    spec_path, out = str(Path(spec_path).resolve()), str(Path(out).resolve())
    offs = offsets_of(trims_path)
    os.chdir(nz)
    sys.path.insert(0, str(nz))
    import instrument
    assert Path(instrument.__file__).resolve().parent == nz, instrument.__file__
    import controls4
    orig = install(instrument, offs)
    try:
        return controls4.main(["stagen", spec_path, out, seed, rnd, *flags])
    finally:
        instrument.deck_text = orig


def cmd_ndeck(noise_tree, spec_path, rnd, trims_path, out):
    """The deck text controls4.stagen writes to input.spice for ROUND (0: noiseless; else noise2's R-cell noise and
    noise3's inverter noise at scale 1), with the trim, without a session. Prints its sha256 (last line)."""
    nz = Path(noise_tree).resolve() / "research" / "layered-networks"
    spec_path, out = str(Path(spec_path).resolve()), Path(out).resolve()
    offs = offsets_of(trims_path)
    os.chdir(nz)
    sys.path.insert(0, str(nz))
    import instrument
    assert Path(instrument.__file__).resolve().parent == nz, instrument.__file__
    import noise2
    import noise3
    import spec as specmod
    s, cfg = specmod.load(spec_path), noise3._cfg("config_inverter_c5.json")
    cells, invs = instrument.deckmod.names(s)
    text = apply_offsets(instrument.deck_text(s, cfg), offs)
    if int(rnd) > 0:
        text = noise3.inverter_lines(noise2.noisy_text(text, cells, 1.0), invs, 1.0)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(hashlib.sha256(text.encode()).hexdigest())


def cmd_step2(*a):
    sys.path.insert(0, str(HERE / "step2"))
    import worker
    return worker.main(list(a))


def cmd_after(run_dir):
    """campaign.after_run's rule: extract, verify, then drop the raw trace; a failure keeps the raw trace."""
    ln_path()
    import trace_extract
    import campaign
    folder = Path(run_dir)
    if not (folder / "extract" / "extract.json").exists():
        trace_extract.extract(folder)
    ok, why = campaign.verify_extract(folder)
    print(json.dumps(dict(extract_ok=ok, why=why)))
    if ok:
        campaign.drop(folder)
    return ok


def cmd_phases(pred_path, out=None):
    pred = json.loads(Path(pred_path).read_text())
    r = {}
    for c in pred["cells"]:
        if c["measured"]:
            r[c["cell"]] = {K: dict(phases=phases(lean(c["lean_cell"][K])), ok=c[K]["ok"], failing=c[K]["failing"])
                            for K in ("K0", "K3")}
    if out:
        Path(out).write_text(dump(r))
    print(dump(r))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    fn = {"trims": cmd_trims, "probe": cmd_probe, "deck": cmd_deck, "stage_d": cmd_stage_d, "stagen": cmd_stagen,
          "after": cmd_after, "phases": cmd_phases, "ndeck": cmd_ndeck, "step2": cmd_step2}.get(cmd)
    if fn is None:
        sys.exit(__doc__)
    r = fn(*a)
    sys.exit(0 if r is None or r is True or (type(r) is int and r == 0) else 1)
