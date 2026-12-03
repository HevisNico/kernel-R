"""The learned memories of a finished run, as a memory preset for a new run (arms B and C). Development only.

  transfer.py preset RUN_DIR OUT.json [mode=u|vmem]       from RUN_DIR/trace.raw (+ RUN_DIR/noisy_record.json)
  transfer.py correct PRESET.json PROBE_DIR OUT.json      one correction step from a probe run's first u
  transfer.py ends RUN_DIR                                 prints vmem, sum and u = vmem - sum at the trace's end

THE MEMORY. Each R-cell port stores its state on the integrator capacitor cf, between `sum` and `vmem` (cell.spice):
the recorded state is u = vmem - sum (instrument.CalNetwork.measure_u). A port is preset once, during the first
2.1 us: the switch srst ties `sum` to drv = vcm + 10 (vmem - vinit) while the op-amp holds `sum` at its virtual
ground; at equilibrium vmem = vinit + off/10 and sum = vcm + off (off: the op-amp's offset at that temperature,
mismatch included), and the charge is frozen at release: u0 = vinit - vcm - 0.9 off.

THE TRANSFER (mode=u, the default). vinit = vmem_end - 0.1 (sum_end - vcm), so that u0 = u_end exactly when the new
run's offset equals the trained run's (same temperature, same mismatch draw). At another temperature the offset moves
and u0 - u_end = 0.9 (off_27 - off_T): this is a property of the preset mechanism, not of the stored charge, so
`correct` removes it with one step measured at T: vinit' = vinit + (u_end - u_probe), where u_probe is the u the probe
run measured at its first slot (u0 is linear in vinit with slope 1). mode=vmem (vinit = vmem_end) is kept for
comparison only.

The ends are taken at the trace's last time point. In the v6 calendar the last slots are test slots, every write gate
closed (idis 0) and no imposed leak (gl 0), so the end state is the state after training.
"""
import json
from pathlib import Path
import re
import sys

import numpy as np

VCM = 0.4                                             # cell.spice .param vcm (noiseless: vcmn = vcm)


def read_raw(path):
    """ngspice binary raw file (Flags: real): (names, data[points, vars])."""
    b = Path(path).read_bytes()
    k = b.index(b"Binary:\n")
    head = b[:k].decode(errors="replace")
    nv = int(re.search(r"No\. Variables:\s*(\d+)", head).group(1))
    npts = int(re.search(r"No\. Points:\s*(\d+)", head).group(1))
    assert re.search(r"Flags:\s*real", head), "raw file: only real data is supported"
    var_block = head.split("\nVariables:\n", 1)[1].strip().splitlines()
    names = [l.split()[1] for l in var_block[:nv]]
    data = np.frombuffer(b[k + len(b"Binary:\n"):], dtype="<f8")
    assert data.size >= nv * npts, (data.size, nv, npts)
    return names, data[: nv * npts].reshape(npts, nv)


def ends(run_dir):
    names, d = read_raw(Path(run_dir) / "trace.raw")
    col = {n.lower(): i for i, n in enumerate(names)}
    out = {}
    for n in names:
        m = re.fullmatch(r"v\(x(c\d+_\d+)\.vmem([12])\)", n.lower())
        if m:
            c, p = m.group(1), int(m.group(2))
            s = col.get(f"v(x{c}.x{p}.sum)")
            assert s is not None, f"no sum vector for {c} port {p}"
            vm, sm = float(d[-1, col[n.lower()]]), float(d[-1, s])
            out.setdefault(c, {})[p] = dict(vmem=vm, sum=sm, u=vm - sm)
    return dict(t_end=float(d[-1, 0]), points=int(d.shape[0]), ports=out)


def cmd_preset(run_dir, out, *opts):
    mode = dict(o.split("=", 1) for o in opts).get("mode", "u")
    e = ends(run_dir)
    vinit = {}
    for c, ps in sorted(e["ports"].items()):
        vinit[c] = [ps[p]["vmem"] - (0.1 * (ps[p]["sum"] - VCM) if mode == "u" else 0.0) for p in (1, 2)]
    rec = dict(format="kr-preset/1", mode=mode, source=str(Path(run_dir).resolve()), t_end=e["t_end"],
               u_end={c: [ps[p]["u"] for p in (1, 2)] for c, ps in e["ports"].items()},
               ends=e["ports"], vinit=vinit)
    Path(out).write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(dict(vinit=vinit, u_end=rec["u_end"])))


def first_u(probe_dir):
    p = Path(probe_dir)
    f = p / "readonly_record.json" if (p / "readonly_record.json").exists() else p / "noisy_record.json"
    return json.loads(f.read_text())["slots"][0]["u"]


CF = 30e-12


def charges(run_dir):
    return json.loads((Path(run_dir) / "readonly_record.json").read_text())["charges"]


def q_par(q):
    return q["qg_xm1"] + q["qs_xmsi"]


def cmd_correct(preset, probe_dir, out, *opts):
    """target=u (variant ii): u at T = u_end. target=charge (variant i, the study's main transfer): the total charge
    on the floating node `sum` is conserved, Q = -CF u + q_par (q_par: op-amp input gate + switch source), so
    u_T = u_end + (q_par_T - q_par_27) / CF, with q_par_27 from ref=<a read-only run at 27 C that reproduced the
    trained state> and q_par_T from the probe at T (q_par depends on v(sum), which the op-amp holds at its virtual
    ground whatever u, so the probe's value stands for the target's; the residual is checked on the final run)."""
    kw = dict(o.split("=", 1) for o in opts)
    target = kw.get("target", "u")
    pr = json.loads(Path(preset).read_text())
    u0 = first_u(probe_dir)
    goal = {c: list(v) for c, v in pr["u_end"].items()}
    extra = {}
    if target == "charge":
        q27, qT = charges(kw["ref"]), charges(probe_dir)
        for c in goal:
            for i in range(2):
                goal[c][i] = pr["u_end"][c][i] + (q_par(qT[c][i]) - q_par(q27[c][i])) / CF
        extra = dict(ref=str(Path(kw["ref"]).resolve()), q_par_27={c: [q_par(x) for x in q27[c]] for c in goal},
                     q_par_T={c: [q_par(x) for x in qT[c]] for c in goal}, Q_total_27={c: [x["Q_total"] for x in q27[c]]
                                                                                         for c in goal})
    vinit = {c: [v + (goal[c][i] - u0[c][i]) for i, v in enumerate(vs)] for c, vs in pr["vinit"].items()}
    rec = dict(pr, vinit=vinit, target=target, u_target=goal,
               corrected_from=dict(probe=str(Path(probe_dir).resolve()), u_probe=u0, vinit_before=pr["vinit"], **extra))
    Path(out).write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(dict(target=target, vinit=vinit, u_probe=u0, u_end=pr["u_end"], u_target=goal)))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    if cmd == "preset":
        cmd_preset(*a)
    elif cmd == "correct":
        cmd_correct(*a)
    elif cmd == "qcheck":                         # Q_total of a final run against the reference at 27 C
        q, r = charges(a[0]), charges(a[1])
        print(json.dumps({c: [dict(Q_total=q[c][i]["Q_total"], Q_ref=r[c][i]["Q_total"],
                                   dQ_over_CF_mV=(q[c][i]["Q_total"] - r[c][i]["Q_total"]) / CF * 1e3,
                                   u=q[c][i]["u"], u_ref=r[c][i]["u"],
                                   dqpar_over_CF_mV=(q_par(q[c][i]) - q_par(r[c][i])) / CF * 1e3) for i in range(2)]
                          for c in q if c != "error"}, indent=1))
    elif cmd == "ends":
        print(json.dumps(ends(a[0]), indent=1))
    else:
        print(__doc__)
