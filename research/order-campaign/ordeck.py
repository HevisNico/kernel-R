"""Deck of the race-order test: three R cells A, B, R (research/circuit/cell.spice through
research/layered-networks/deck.py, unchanged) with
- the post-freeze readout of worker 2: from tsw1 the write gate is sealed closed (gate nodes of xmsi/xmsd forced:
  si -> 0, sd -> 1.8, so no sensor charge reaches any integrator) and the global vfire is stepped by dvf1;
  from tsw2 it is stepped by dvf2 instead (dvf < 0: harder to fire);
- optional noise sources (levels of research/circuit/noise.json, as research/circuit/run.py);
- every port with its own pulse sources (ks, kr, kp, ts, amp), set by the driver while the run is stopped.
Development only, not preregistered. Written by worker 1 of the noise-decided-key exploration."""
import json
import os
import sys
from pathlib import Path


def _repo():
    """The kernel-R checkout: the first parent holding research/circuit/cell.spice, else $KREPO."""
    for p in Path(__file__).resolve().parents:
        if (p / "research/circuit/cell.spice").exists():
            return p
    return Path(os.environ["KREPO"])


KREPO = _repo()
sys.path.insert(0, str(KREPO / "research/layered-networks"))
import deck  # noqa: E402

CELLS = ("a", "b", "r")
NEVER = 1.0
TU, CYC, LEAD = 20e-6, 6 * 20e-6, 1e-6


def config():
    cfg = json.loads((KREPO / "research/layered-networks/config.json").read_text())
    cfg["circuit"]["cell_spice"] = str(KREPO / "research/circuit/cell.spice")
    return cfg


def build(vinit, noise=False, params=None):
    """vinit: {(cell, port): V}. params: tsw1, tsw2, dvf1, dvf2 (s, V)."""
    cfg = config()
    pr = dict(tsw1=NEVER, tsw2=NEVER, dvf1=0.0, dvf2=0.0, gcl=1)
    pr.update(params or {})
    head, port, body, core, model, supplies = deck.cell_parts(cfg)
    # worker 2's write gate, sealed from tsw1
    port = deck.swap(port, "xmsi x si sum 0 sky130_fd_pr__nfet_01v8 w=1 l=0.15", "xmsi x sig sum 0 sky130_fd_pr__nfet_01v8 w=1 l=0.15")
    port = deck.swap(port, "xmsd x sd vcm 0 sky130_fd_pr__nfet_01v8 w=1 l=0.15", "xmsd x sdg vcm 0 sky130_fd_pr__nfet_01v8 w=1 l=0.15")
    port = deck.swap(port, "xisd si sd vdd 0 inv", "xisd si sd vdd 0 inv\n"
                     "bsig sig 0 v = ((time >= {tsw1}) && ({gcl} > 0.5)) ? 0 : v(si)\n"
                     "bsdg sdg 0 v = ((time >= {tsw1}) && ({gcl} > 0.5)) ? 1.8 : v(sd)")
    old = [l for l in supplies if l.startswith("vfire ")]
    assert old == ["vfire vfire 0 {vfire}"], old
    supplies = [l if l != old[0] else
                "bvf vfire 0 v = {vfire} + ((time >= {tsw2}) ? {dvf2} : ((time >= {tsw1}) ? {dvf1} : 0))" for l in supplies]
    if noise:
        z = json.loads((KREPO / "research/circuit/noise.json").read_text())["params"]
        tn = z["tnz"]
        for node, white, fl in (("nzc", z["vncw"], z["vncf"]), ("nzo", z["vnow"], z["vnof"]), ("nzi", z["inmw"], 0.0)):
            o = f"vnz{node[2]} {node} 0 dc 0"
            port = deck.swap(port, o, f"{o} trnoise({white:.6g} {tn:.6g} {1 if fl else 0} {fl:.6g})")
        o = "vnzm nzm 0 dc 0"
        assert body.count(o) == 1
        body = [l if l != o else f"{o} trnoise({z['vnmw']:.6g} {tn:.6g} 1 {z['vnmf']:.6g})" for l in body]
    top = []
    for x in CELLS:
        nodes = []
        for p in (1, 2):
            top += [f"vinit{x}{p} vinit{x}{p} 0 {vinit.get((x, p), 0.3895):.12g}",
                    f"vks{x}{p} ks{x}{p} 0 pulse(0 1 {NEVER} 1n 1n {TU - 1e-9:.12g} 2)",
                    f"vkr{x}{p} kr{x}{p} 0 pulse(1 0 {NEVER} 1n 1n {CYC + LEAD:.12g} 2)",
                    f"vkp{x}{p} kp{x}{p} 0 pulse(0 1 {NEVER} 1n 1n {CYC:.12g} 2)",
                    f"vts{x}{p} ts{x}{p} 0 dc {NEVER}", f"vamp{x}{p} amp{x}{p} 0 dc 1"]
            nodes.append(f"vinit{x}{p} ks{x}{p} kr{x}{p} kp{x}{p} ts{x}{p} amp{x}{p}")
        top.append(f"x{x} vdd vr0 vfire vreopen vcm vhi vlo vpre gl {' '.join(nodes)} rcell")
    out = ["* race-order test: cells A, B, R (development, not preregistered)",
           f'.lib "pdk/models/sky130.lib.spice" {cfg["circuit"]["section"]}']
    out += head + [".param " + " ".join(f"{k}={v:.12g}" for k, v in pr.items())]
    out += [port, deck.rcell(port, body)] + model + supplies + top
    out += [f".option temp={cfg['circuit']['temperature']}", "vgl gl 0 dc 0", ".end"]
    return "\n".join(out) + "\n"
