"""XOR step 1: one figure, the common margin vrefmn - vq of the four cells over T+25..T+40 us, the five grid runs each.
grid_fig.py GRID_DIR OUT.png"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent))
G, OUT = Path(sys.argv[1]), sys.argv[2]
def raw(path):
    f = open(path, "rb"); h = b""
    while True:
        line = f.readline(); h += line
        if line.startswith(b"Binary:"):
            break
    t = h.decode(errors="replace")
    names = [x.split("\t")[2] for x in t.split("Variables:\n")[1].split("\n") if x.count("\t") >= 3]
    npts = int([x for x in t.split("\n") if x.startswith("No. Points:")][0].split(":")[1])
    return names, np.memmap(path, dtype="<f8", mode="r", offset=len(h), shape=(npts, len(names)))
cells = [("27735", "c1_0", "refuted"), ("27735", "c1_1", "witness"), ("88529", "c1_1", "refuted"), ("88529", "c1_0", "witness")]
runs = [("p1first", "0.0", "k", "-"), ("p1first", "0.8", "tab:blue", "-"), ("p2first", "0.8", "tab:blue", "--"),
        ("p1first", "1.6", "tab:red", "-"), ("p2first", "1.6", "tab:red", "--")]
tab = json.loads((G / "GRID_TABLE.json").read_text())
fig, ax = plt.subplots(4, 1, figsize=(11, 12), sharex=True)
for a, (i, c, role) in zip(ax, cells):
    for o, s, col, ls in runs:
        d = G / f"g_{i}_{o}_{s}"
        rj = json.loads((d / "replay.json").read_text()); n, x = raw(d / "replay.raw")
        t = np.asarray(x[:, n.index("time")]); T = rj["slots"][2]["T"] * 1e-9
        k0, k1 = np.searchsorted(t, T + 25e-6), np.searchsorted(t, T + 40e-6)
        m = (np.asarray(x[k0:k1, n.index(f"v(x{c}.vrefmn)")]) - np.asarray(x[k0:k1, n.index(f"v(x{c}.vq)")])) * 1e3
        sym = tab[f"XOR3_{i} {c} g_{i}_{o}_{s}"]["symbol"]
        a.plot((t[k0:k1] - T) * 1e6, m, color=col, ls=ls, lw=1, label=f"{o} sep {s} us: {sym}")
    a.axhline(0, color="k", lw=0.6); a.set_ylim(-60, 60); a.grid(alpha=0.3); a.legend(fontsize=7, loc="upper left")
    a.set_ylabel("vrefmn - vq [mV]"); a.set_title(f"XOR3_{i} {c} ({role})", fontsize=9)
ax[-1].set_xlabel("time from slot 2's T [us] (mean arrival 12.0 us); y clipped to +/-60 mV, the fired cases jump to ~+390 mV")
fig.tight_layout(); fig.savefig(OUT, dpi=110)
