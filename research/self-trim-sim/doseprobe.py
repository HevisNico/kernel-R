"""Dose of one write against the dose levels (vhi - vlo), on single ports of a v6 instance's cells. Development only,
not preregistered. The frozen modules of research/layered-networks are imported unchanged (stage_d.StageDNetwork on
the stage-D deck, the instance's mismatch seed); only the session's sources are altered, as the frozen code alters
them (alter dc).

  doseprobe.py SPEC SEED OUTDIR NAME KIND=VALUE PORTS
      KIND = hi: vhi' = vlo + VALUE (vhi - vlo), vlo unchanged; lo: vlo' = vhi - VALUE (vhi - vlo), vhi unchanged
      PORTS = c1_0/1,c2_0/1,... the ports written (each alone on its cell's write gate)

One session, three slots after the preset:
  A: one write on PORTS, the levels changed just before the slot and restored once the write is over;
  B: one write on PORTS at the nominal levels (recovery);
  C: read-only (drift).
u of every port is measured at each slot's setting and after C (u_end). OUTDIR/NAME.json:
  dose_A, dose_B (V, = u before - u after, per written port), drift_C, and the change of every other port.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))
import spec as specmod  # noqa: E402
import stage_d  # noqa: E402


def main(spec_path, seed, outdir, name, level, ports):
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config("config_inverter_c5.json")
    kind, val = level.split("=")
    val = float(val)
    ports = [(p.split("/")[0], int(p.split("/")[1])) for p in ports.split(",")]
    out = Path(outdir)
    net = stage_d.StageDNetwork(s, cfg, out / name, int(seed))
    import re
    txt = net.text
    vhi0 = float(re.search(r"(?m)^\.param .*\bvhi=(\S+)", txt).group(1))
    vlo0 = float(re.search(r"(?m)^\.param .*\bvlo=(\S+)", txt).group(1))
    allowed = set(ports)
    orig_gate = net.gate_ports
    net.gate_ports = lambda writing: orig_gate({cp for cp in writing if cp in allowed})
    todo = {}
    for c, p in ports:
        todo.setdefault(c, []).append(p)
    todo = {c: tuple(v) for c, v in todo.items()}
    cal = cfg["calendar"]
    tu = net.tu_ns

    def finish_slot():
        net.ses.run((net.next_T - net.ns(cal["gate_lead_tu"]) - tu) * 1e-9)

    if kind == "hi":
        vhi, vlo = vlo0 + val * (vhi0 - vlo0), vlo0
    else:
        vhi, vlo = vhi0, vhi0 - val * (vhi0 - vlo0)
    net.ses.alter_dc("vhi", vhi)
    net.ses.alter_dc("vlo", vlo)
    A = net.drive("lesson", todo, set(todo), dict(probe="A", vhi=vhi, vlo=vlo))
    finish_slot()
    net.ses.alter_dc("vhi", vhi0)
    net.ses.alter_dc("vlo", vlo0)
    B = net.drive("lesson", todo, set(todo), dict(probe="B"))
    finish_slot()
    C = net.drive("test", todo, set(), dict(probe="C"))
    net.ses.run((net.next_T - net.ns(cal["gate_lead_tu"])) * 1e-9)
    u_end = net.measure_u()
    net.ses.close()
    uA, uB, uC = A["u"], B["u"], C["u"]
    res = dict(spec=s["tag"], seed=int(seed), level=dict(kind=kind, value=val, vhi=vhi, vlo=vlo, vhi0=vhi0, vlo0=vlo0),
               written=[f"{c}/{p}" for c, p in ports], ports={},
               fired={sl: {f"c{r['layer']}_{r['index']}": r["emission"] is not None for r in rec["reads"]}
                      for sl, rec in (("A", A), ("B", B), ("C", C))})
    for c in uA:
        for i in (0, 1):
            k = f"{c}/{i + 1}"
            res["ports"][k] = dict(written=k in res["written"], u_A=uA[c][i], dose_A=uA[c][i] - uB[c][i],
                                   dose_B=uB[c][i] - uC[c][i], drift_C=uC[c][i] - u_end[c][i])
    (out / f"{name}.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: {x: round(v * 1e3, 5) if isinstance(v, float) else v for x, v in d.items()}
                      for k, d in res["ports"].items()}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
