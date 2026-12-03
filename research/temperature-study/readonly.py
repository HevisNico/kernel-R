"""Arm B: the test reads of a network from a memory preset, every write gate closed, no lesson. Development only.

  readonly.py NOISE_LN SPEC OUT SEED [passes=1]       (run through krwrap.py with temp= and preset=)

NOISE_LN is the noise tree's research/layered-networks (the tree controls4.py, the v6 stage-N entry point, runs from).
The network is built exactly as controls4.stagen builds it for round 0 (noise3.Net3, windows off, config at the C5
overlay, the deck of instrument.deck_text, seed SEED). Then, `passes` times, every input pattern in code order is
presented as a test slot of noise2.train_and_test: all cells read-only (ungated = empty: idis 0 on every port),
routed through every layer. No lesson slot runs, so no write gate ever opens. The trace is written as controls4 writes
it. OUT/readonly_record.json has the same fields as noisy_record.json (lessons and words empty).
The frozen modules are imported unchanged; the test-slot loop is noise2.train_and_test's, restated without lessons.
"""
import hashlib
import json
from pathlib import Path
import sys
import time


CF = 30e-12                                           # cell.spice .param cf0=30p: the storage capacitor on (sum, vmem)


def node_charges(net):
    """At the run's last time point, per port: v(sum), v(vmem), and the charges on the floating node `sum` other than
    the storage capacitor's: the op-amp input gate (xop.xm1, pfet_01v8_lvt w=16 l=1: qg) and the steering switch's
    source (xmsi, nfet_01v8 w=1 l=0.15: qs). Q_total = CF * (v(sum) - v(vmem)) + qg + qs is the node's charge (the
    other elements on `sum` carry none: srst is an ideal switch, bleak a zero current at gl = 0)."""
    out = {}
    try:
        for c in net.cells:
            out[c] = []
            for p in (1, 2):
                q = {}
                for k, expr in (("sum", f"v(x{c}.x{p}.sum)[length(time)-1]"),
                                ("vmem", f"v(x{c}.vmem{p})[length(time)-1]"),
                                ("qg_xm1", f"@m.x{c}.x{p}.xop.xm1.msky130_fd_pr__pfet_01v8_lvt[qg]"),
                                ("qs_xmsi", f"@m.x{c}.x{p}.xmsi.msky130_fd_pr__nfet_01v8[qs]")):
                    q[k] = float(net.ses.cmd(f"print {expr}").strip().split("=")[-1])
                q["u"] = q["vmem"] - q["sum"]
                q["Q_total"] = CF * (q["sum"] - q["vmem"]) + q["qg_xm1"] + q["qs_xmsi"]
                out[c].append(q)
    except Exception as e:                                  # reported, the run's record is kept
        out["error"] = str(e)
    return out


def main(noise_ln, spec_path, out, seed, *opts):
    kw = dict(o.split("=", 1) for o in opts)
    passes = int(kw.get("passes", 1))
    sys.path.insert(0, str(Path(noise_ln).resolve()))
    import controls2
    import noise3
    import run as runmod
    import spec as specmod
    s, cfg, out = specmod.load(spec_path), noise3._cfg("config_inverter_c5.json"), Path(out)
    t0 = time.time()
    net = noise3.Net3(s, cfg, out, int(seed), windows=False)
    status, tests = "done", []
    try:
        for k in range(passes):
            for x in specmod.patterns(s["m"]):
                r_ = net.slot("test", specmod.rails(s, x), len(s["layers"]), {}, set(),
                              dict(pattern=[int(b) for b in x], readonly_pass=k))
                tests.append(len(net.slots) - 1)
                top = r_["reads"][-1]
                print(f"pass {k} test {''.join(str(int(b)) for b in x)}: out "
                      f"{'FIRE' if top['emission'] is not None else 'silent'}", flush=True)
    except Exception as e:                                  # reported, never retried
        status = f"failed: {e}"
        print(status, flush=True)
    finally:
        charges = node_charges(net)
        controls2.write_trace(net)
        cpu = runmod.cpu_of(net.ses.p.pid)
        net.ses.close()
    text = (out / "input.spice").read_text()
    rec = dict(tag=s["tag"], seed=int(seed), round=0, noise_seed=None, noise_scale=0.0, arm="B (read-only)",
               passes=passes, status=status, input_spice_sha256=hashlib.sha256(text.encode()).hexdigest(),
               cost=dict(wall_s=time.time() - t0, cpu_s=cpu), words={}, lessons=[], tests=tests, skews=[],
               slots=net.slots, inverter_x=net.inverter_x, charges=charges)
    (out / "readonly_record.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
    print(json.dumps(dict(status=status, cost=rec["cost"])))
    return 0 if status == "done" else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
