"""XOR step 1 (exploratory): the reading of the grid runs. Per run folder (replay.json + replay.raw of grid_replay.py or
replay.py) and per studied cell, in slot 2's window [T, T+240 us]:
  symbol, latch (us from T), u per port before the read and u1 - u2,
  port margins vs - vrefsn (max, time),
  common margin m = vrefmn - vq: max, time of max, first upward crossing of 0 after T (the comp subckt has no defined
  offset, so 0 is the only threshold used), and m just before the first arrival.
Raw parsing and margins as analyze_replay.py of 9618a665.

  grid_analyze.py OUT.json RUNDIR [RUNDIR ...]
"""
import json
import sys
from pathlib import Path

import numpy as np

WATCH_US = 240.0
CELLS = {"XOR3_27735": ("c1_0", "c1_1"), "XOR3_88529": ("c1_1", "c1_0")}


def raw(path):
    f = open(path, "rb")
    h = b""
    while True:
        line = f.readline()
        h += line
        if line.startswith(b"Binary:"):
            break
    t = h.decode(errors="replace")
    names = [x.split("\t")[2] for x in t.split("Variables:\n")[1].split("\n") if x.count("\t") >= 3]
    npts = int([x for x in t.split("\n") if x.startswith("No. Points:")][0].split(":")[1])
    return names, np.memmap(path, dtype="<f8", mode="r", offset=len(h), shape=(npts, len(names)))


def col(names, data, v):
    for k in (v, f"v({v})", v.lower(), f"v({v.lower()})"):
        if k in names:
            return np.asarray(data[:, names.index(k)])
    raise KeyError(v)


def read_of(slot, c):
    return [r for r in slot["reads"] if f"c{r['layer']}_{r['index']}" == c][0]


out = {}
for d in map(Path, sys.argv[2:]):
    rj = json.loads((d / "replay.json").read_text())
    names, data = raw(d / "replay.raw")
    t = col(names, data, "time")
    s2 = rj["slots"][2]
    T = s2["T"] * 1e-9
    i0, i1 = np.searchsorted(t, T), np.searchsorted(t, T + WATCH_US * 1e-6)
    tw = t[i0:i1]
    for c in CELLS[rj["instance"]]:
        r = read_of(s2, c)
        arr = [(a - s2["T"]) / 1000 for a in r["arrivals"]]
        u = s2["u"][c]
        row = dict(instance=rj["instance"], cell=c, role="refuted" if c == CELLS[rj["instance"]][0] else "witness",
                   run=d.name, case=rj["case"], order=rj.get("order"), sep_us=rj.get("sep_us"), arrivals_from_T_us=arr,
                   symbol="F" if r["emission"] is not None else "s",
                   latch_from_T_us=None if r["latch"] is None else (r["latch"] - s2["T"]) / 1000,
                   u_before_read_mV=[x * 1e3 for x in u], du_mV=(u[0] - u[1]) * 1e3, status=rj["status"],
                   deck_identical=rj["deck_identical"])
        for p in (1, 2):
            m = (col(names, data, f"x{c}.x{p}.vs")[i0:i1] - col(names, data, f"x{c}.x{p}.vrefsn")[i0:i1]) * 1e3
            k = int(np.argmax(m))
            row[f"port{p}_max_mV"] = float(m[k])
            row[f"port{p}_max_at_us"] = float((tw[k] - T) * 1e6)
        m = (col(names, data, f"x{c}.vrefmn")[i0:i1] - col(names, data, f"x{c}.vq")[i0:i1]) * 1e3
        k = int(np.argmax(m))
        row["common_max_mV"] = float(m[k])
        row["common_max_at_us"] = float((tw[k] - T) * 1e6)
        up = np.nonzero((m[1:] >= 0) & (m[:-1] < 0))[0]
        row["common_first_up_cross0_us"] = None if len(up) == 0 else float((tw[up[0] + 1] - T) * 1e6)
        row["common_at_T_mV"] = float(m[0])
        ka = max(int(np.searchsorted(tw - T, min(arr) * 1e-6)) - 1, 0)
        row["common_before_first_arrival_mV"] = float(m[ka])
        out[f"{rj['instance']} {c} {d.name}"] = row
Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")
for k, r in out.items():
    print(f"{k}: {r['arrivals_from_T_us']} {r['symbol']} latch={r['latch_from_T_us']} u={[round(x, 4) for x in r['u_before_read_mV']]} "
          f"du={r['du_mV']:+.4f} p1={r['port1_max_mV']:+.1f} p2={r['port2_max_mV']:+.1f} "
          f"cm={r['common_max_mV']:+.3f}@{r['common_max_at_us']:.2f} x0={r['common_first_up_cross0_us']}")
