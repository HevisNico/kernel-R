"""Driver of the race-order test: one run = race, owner phase, sealed verify reads, in one ngspice session
(research/layered-networks/session.py, unchanged; the repository's router method: a FIRE launches its pulse at the
first noise-grid date at or after latch + delta).

  ordrive.py run NAME CONFIG.json [fakepid=F]     one run; prints the VERIFY line and the TRUTH line. F is the
                                                  absolute FAKEPID (noise on); without it the run is noiseless.
                                                  CONFIG must carry "seed" (the instance's mismatch seed).
  ordrive.py calib NAME SEED CELL PORT AMP VINIT DVF [SLOT] [open]   one noiseless read of one port in slot SLOT
                                                  (default 1); gate sealed and vfire stepped from t = 0, unless
                                                  "open" (gate open, vfire unchanged: the race read's conditions)
  ordrive.py joint NAME SEED VINIT_R AMP DVF      one noiseless joint read of R's two ports (coincidence), slot 1

Calendar (slots 22 tu apart, dates snapped to the 0.4 us noise grid + 0.1 us, first slot at 4 tu):
  race slots 0 .. NR-1: joint read of A and B (port 1, amplitude amp_race). Each FIRE of A (B) sends one pulse of
      amplitude amp_and to R port 1 (2). The race goes on to the next slot only if R fired; it stops at the first
      slot where R is silent (a landing), or after NR slots (incomplete). R's write gate (idis) is set to 0 three
      tu before the slot after the stop. Unused race slots stay empty.
  owner slots NR .. NR+K-1: if exactly one of A, B fired on the last race read (the loser, still in air) and the
      config's story is "late", the loser alone gets one learning read per slot (amplitude amp_owner, its gate open,
      no routing), until it is silent once. Otherwise the slots stay empty.
  verify slots (4): tsw1 = T(V1) - 2 tu seals the write gate of every port and steps vfire by dvf1;
      V1: A, B, R port 1 at amp_verify / amp_r1;  V2: R port 2 at amp_r2;
      tsw2 = T(V3) - 2 tu steps vfire by dvf2 instead;  V3: as V1;  V4: as V2.
The calendar is the same whatever the story, so the timing does not reveal it.
Race-order campaign version: copied from research/noise-decided-key/order/ordrive.py (worker 1) with these
changes: the mismatch seed is mandatory everywhere (no default); FAKEPID is passed as an absolute value and the shim
(shim.c) logs the value the simulator received; owner-less wins are named A_wins_loser_air / B_wins_loser_air;
calib prints the stored voltage of every port before the read and can read with the gate open; a joint read of R.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
import ordeck  # noqa: E402
sys.path.insert(0, str(ordeck.KREPO / "research/layered-networks"))
import session as sess  # noqa: E402

TU = 20e-6
GRID, GOFF = 0.4e-6, 0.1e-6
DELTA = 0.12 * TU
SLOT = 22 * TU
FIRST = 4 * TU
CYC, LEAD = 6 * TU, 1e-6
IDIS = 8.2e-9


def snap(t):
    k = -(-round((t - GOFF) * 1e10) // round(GRID * 1e10))
    return k * GRID + GOFF


def shim():
    """The getpid shim (shim.c), compiled once into work/shim_<first 12 hex of shim.c's SHA-256>.so, so that a
    changed shim.c is always compiled again."""
    import hashlib
    h = hashlib.sha256((HERE / "shim.c").read_bytes()).hexdigest()[:12]
    so = HERE / "work" / f"shim_{h}.so"
    if not so.exists():
        so.parent.mkdir(exist_ok=True)
        tmp = so.with_suffix(f".{os.getpid()}.tmp")
        subprocess.run(["gcc", "-shared", "-fPIC", "-O2", "-o", str(tmp), str(HERE / "shim.c")], check=True)
        os.replace(tmp, so)
    return so


class Run:
    def __init__(self, name, c, fakepid=None, horizon=None):
        self.c = c
        if fakepid is not None:
            os.environ["LD_PRELOAD"] = str(shim())
            os.environ["FAKEPID"] = str(int(fakepid))
        self.nr, self.k = c["NR"], c["K"]
        self.T = [snap(FIRST + s * SLOT) for s in range(self.nr + self.k + 4)]
        v1, v3 = self.T[self.nr + self.k], self.T[self.nr + self.k + 2]
        self.tsw1, self.tsw2 = v1 - 2 * TU, v3 - 2 * TU
        params = dict(tsw1=self.tsw1, tsw2=self.tsw2, dvf1=c["dvf1"], dvf2=c["dvf2"])
        if horizon is not None:
            params.update(horizon[1])
        vin = {(x, p): c["vinit"][x] for x in "abr" for p in (1, 2)}
        text = ordeck.build(vin, noise=fakepid is not None, params=params)
        self.stop = horizon[0] if horizon else self.T[-1] + 8 * TU
        assert "seed" in c, "the configuration must carry the instance's mismatch seed"
        self.ses = sess.Session(HERE / "work" / name, text, ordeck.config(), seed=int(c["seed"]), stop_s=self.stop)
        self.ses.saved = ([f"x{x}.p" for x in "abr"] + [f"x{x}.vmem{p}" for x in "abr" for p in (1, 2)]
                          + [f"x{x}.x{p}.sum" for x in "abr" for p in (1, 2)])
        if fakepid is not None:
            os.environ.pop("LD_PRELOAD")

    def pulse(self, x, p, d, amp):
        assert d - LEAD >= self.ses.now + 200e-9, (x, p, d, self.ses.now)
        s = self.ses
        s.alter_pulse(f"vks{x}{p}", [0, 1, d, "1n", "1n", TU - 1e-9, 2])
        s.alter_pulse(f"vkr{x}{p}", [1, 0, d - LEAD, "1n", "1n", CYC + LEAD, 2])
        s.alter_pulse(f"vkp{x}{p}", [0, 1, d, "1n", "1n", CYC, 2])
        s.alter_dc(f"vts{x}{p}", d)
        s.alter_dc(f"vamp{x}{p}", amp)

    def gate(self, x, open_):
        for p in (1, 2):
            self.ses.alter_dc(f"i.x{x}.x{p}.idis", IDIS if open_ else 0.0)

    def vmem(self):
        return {f"{x}{p}": self.ses.last(f"v(x{x}.vmem{p})") for x in "abr" for p in (1, 2)}

    def vstore(self):
        """The voltage across each port's integrating capacitor (vmem minus the integrator's summing node): the stored
        quantity without the noise that the amplifier's reference adds to vmem itself."""
        return {f"{x}{p}": self.ses.last(f"v(x{x}.vmem{p})") - self.ses.last(f"v(x{x}.x{p}.sum)")
                for x in "abr" for p in (1, 2)}

    def watch(self, cells, since, until, on_fire=None):
        """Run to `until`; record the first latch rise of each watched cell after `since` (tu after `since`)."""
        got, live = {}, list(cells)
        while live:
            t = self.ses.run(until, [f"x{x}.p" for x in live])
            if t >= until - 1e-12:
                break
            for x in list(live):
                if self.ses.last(f"v(x{x}.p)") > 0.9:
                    lt = self.ses.rise(f"x{x}.p", since - 1e-6)
                    got[x] = (lt - since) / TU
                    live.remove(x)
                    if on_fire:
                        on_fire(x, lt)
        if self.ses.now < until - 1e-12:
            self.ses.run(until)
        return got

    def go(self):
        c, truth = self.c, dict(race=[], owner=[], vmem={})
        for x in "abr":
            self.ses.run(self.T[0] - 3 * TU) if x == "a" else None
            self.gate(x, True)
        truth["vmem"]["start"] = self.vmem()
        truth.setdefault("vstore", {})["start"] = self.vstore()
        stopped, last = None, None
        for s in range(self.nr):
            T = self.T[s]
            if stopped is not None:
                break
            self.ses.run(T - 3 * TU)
            self.pulse("a", 1, T, c["amp_race"])
            self.pulse("b", 1, T, c["amp_race"])
            sent = {}

            def route(x, lt):
                d = snap(lt + DELTA)
                sent[x] = (d - T) / TU
                self.pulse("r", 1 if x == "a" else 2, d, c["amp_and"])
            ab = self.watch("ab", T, T + 1.2 * TU, route)
            r = self.watch("r", T, T + 2.6 * TU)
            last = dict(slot=s, A=ab.get("a"), B=ab.get("b"), R=r.get("r"), r_arrivals=sent)
            truth["race"].append(last)
            if "r" not in r:
                stopped = s
        truth["stop_slot"] = stopped
        self.ses.run(self.T[(stopped if stopped is not None else self.nr - 1) + 1] - 3 * TU)
        self.gate("r", False)
        truth["vmem"]["after_race"] = self.vmem()
        truth.setdefault("vstore", {})["after_race"] = self.vstore()
        loser = None
        if stopped is not None and (last["A"] is None) != (last["B"] is None):
            loser = "a" if last["A"] is not None else "b"
        truth["loser"] = loser
        if loser and c["story"] == "late":
            for s in range(self.nr, self.nr + self.k):
                T = self.T[s]
                self.ses.run(T - 3 * TU)
                self.pulse(loser, 1, T, c["amp_owner"])
                f = self.watch(loser, T, T + 1.2 * TU)
                truth["owner"].append(dict(slot=s, fired=f.get(loser)))
                if loser not in f:
                    break
        v = self.nr + self.k
        self.ses.run(self.tsw1 - 1 * TU)
        truth["vmem"]["before_verify"] = self.vmem()
        truth.setdefault("vstore", {})["before_verify"] = self.vstore()
        reads = {}
        plan = [((("a", 1), ("b", 1), ("r", 1)), 1), ((("r", 2),), 1),
                ((("a", 1), ("b", 1), ("r", 1)), 2), ((("r", 2),), 2)]
        for i, (cells, lvl) in enumerate(plan):
            T = self.T[v + i]
            self.ses.run(T - 3 * TU)
            for x, p in cells:
                amp = c["amp_verify"] if x != "r" else c[f"amp_r{p}"]
                self.pulse(x, p, T, amp)
            f = self.watch([x for x, p in cells], T, T + 1.5 * TU)
            for x, p in cells:
                key = {"a": "A", "b": "B"}.get(x, f"R{'ab'[p - 1]}")
                reads[(key, lvl)] = f.get(x)
        self.ses.run(self.stop)
        truth["vmem"]["end"] = self.vmem()
        truth.setdefault("vstore", {})["end"] = self.vstore()
        self.ses.close()
        return reads, truth


def fmt(name, reads):
    out = [name]
    for key in ("A", "B", "Ra", "Rb"):
        l1, l2 = reads[(key, 1)], reads[(key, 2)]
        f = lambda v: "-" if v is None else f"{v:.4f}"
        out.append(f"{key}:{int(l1 is not None)},{int(l2 is not None)},{f(l1)},{f(l2)}")
    return " ".join(out)


def story_of(truth, c):
    race = truth["race"]
    if truth["stop_slot"] is None:
        return "incomplete"
    last = race[-1]
    if last["A"] is None and last["B"] is None:
        return "tie"
    if last["A"] is not None and last["B"] is not None:
        return "and_miss"
    w = "A" if last["A"] is None else "B"
    if c["story"] == "late":
        landed = truth["owner"] and truth["owner"][-1]["fired"] is None
        return f"{w}_wins_late_loser" if landed else f"{w}_wins_loser_air"
    return f"{w}_wins_loser_air"



def calib_read(name, seed, x, p, amp, vin, dvf, slot=1, opened=False):
    """One noiseless read of port p of cell x (vinit `vin` on every port), in slot `slot`. Sealed: write gate closed
    and vfire stepped by dvf from t = 0. Open: the race read's conditions (gate open, vfire unchanged).
    Returns (latency in tu or None, change of that port's stored voltage in mV, stored voltages before the read)."""
    c = dict(NR=0, K=0, dvf1=dvf, dvf2=dvf, seed=seed, vinit={"a": vin, "b": vin, "r": vin})
    T = snap(FIRST + slot * SLOT)
    sw = dict(tsw1=1.0, tsw2=1.0) if opened else dict(tsw1=0.0, tsw2=0.0)
    r = Run(name, c, horizon=(T + 8 * TU, sw))
    r.ses.run(T - 3 * TU)
    if opened:
        for y in "abr":
            r.gate(y, True)
    v0 = r.vmem()
    r.pulse(x, p, T, amp)
    f = r.watch(x, T, T + 1.5 * TU)
    r.ses.run(r.stop)
    dmv = 1e3 * (r.vmem()[f"{x}{p}"] - v0[f"{x}{p}"])
    r.ses.close()
    return f.get(x), dmv, v0


def pair_read(name, seed, va, vb, slot=0, amp=1.0):
    """One noiseless read of A and B together (port 1, amplitude amp, gate open, vfire unchanged, no routing), as in
    a race read: A at vinit va, B at vb, R out of the way. Returns the latencies {"a": tu or None, "b": tu or None}."""
    c = dict(NR=0, K=0, dvf1=0.0, dvf2=0.0, seed=seed, vinit={"a": va, "b": vb, "r": 0.3895})
    T = snap(FIRST + slot * SLOT)
    r = Run(name, c, horizon=(T + 8 * TU, dict(tsw1=1.0, tsw2=1.0)))
    r.ses.run(T - 3 * TU)
    for y in "abr":
        r.gate(y, True)
    r.pulse("a", 1, T, amp)
    r.pulse("b", 1, T, amp)
    f = r.watch("ab", T, T + 1.5 * TU)
    r.ses.run(r.stop)
    r.ses.close()
    return {"a": f.get("a"), "b": f.get("b")}


def gap_read(name, seed, vin_r, amp, gap):
    """One noiseless read of R's coincidence window: R's two ports pulsed at amplitude amp, port 2 later than port 1
    by `gap` tu (negative: port 1 later), R at vinit vin_r, gate open as in a race, slot 1. Returns (R's latency in tu
    after the first pulse or None, the change of vstore on port 1 and on port 2 in V)."""
    c = dict(NR=0, K=0, dvf1=0.0, dvf2=0.0, seed=seed, vinit={"a": 0.3895, "b": 0.3895, "r": vin_r})
    T = snap(FIRST + SLOT)
    t1, t2 = (T, snap(T + gap * TU)) if gap >= 0 else (snap(T - gap * TU), T)
    r = Run(name, c, horizon=(T + 10 * TU, dict(tsw1=1.0, tsw2=1.0)))
    r.ses.run(T - 3 * TU)
    for y in "abr":
        r.gate(y, True)
    v0 = r.vstore()
    r.pulse("r", 1, t1, amp)
    r.pulse("r", 2, t2, amp)
    f = r.watch("r", T, max(t1, t2) + 2.6 * TU)
    r.ses.run(r.stop)
    v1 = r.vstore()
    r.ses.close()
    return f.get("r"), v1["r1"] - v0["r1"], v1["r2"] - v0["r2"]


def joint_read(name, seed, vin_r, amp, dvf=0.0):
    """One noiseless joint read of R's two ports (the coincidence of the race), R at vinit vin_r, slot 1, sealed."""
    c = dict(NR=0, K=0, dvf1=dvf, dvf2=dvf, seed=seed, vinit={"a": 0.3895, "b": 0.3895, "r": vin_r})
    T = snap(FIRST + SLOT)
    r = Run(name, c, horizon=(T + 8 * TU, dict(tsw1=0.0, tsw2=0.0)))
    r.ses.run(T - 3 * TU)
    r.pulse("r", 1, T, amp)
    r.pulse("r", 2, T, amp)
    f = r.watch("r", T, T + 2.6 * TU)
    r.ses.run(r.stop)
    r.ses.close()
    return f.get("r")

if __name__ == "__main__":
    if sys.argv[1] == "run":
        name, c = sys.argv[2], json.loads(Path(sys.argv[3]).read_text())
        fp = next((a.split("=")[1] for a in sys.argv[4:] if a.startswith("fakepid=")), None)
        reads, truth = Run(name, c, fp).go()
        truth["story"] = story_of(truth, c)
        truth["fakepid"] = None if fp is None else int(fp)
        log = (HERE / "work" / name / "session.log").read_text()
        got = [l.split("=")[1].strip() for l in log.splitlines() if l.startswith("SHIM getpid FAKEPID=")]
        truth["fakepid_seen"] = int(got[0]) if got else None
        truth["shim_warning"] = "cannot be preloaded" in log
        print("VERIFY", fmt(name, reads), flush=True)
        print("TRUTH", name, json.dumps(truth), flush=True)
    elif sys.argv[1] == "calib":
        name, seed, x, p, amp, vin, dvf = sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7]), float(sys.argv[8])
        slot = int(sys.argv[9]) if len(sys.argv) > 9 else 1
        opened = len(sys.argv) > 10 and sys.argv[10] == "open"
        lat, dmv, v0 = calib_read(name, seed, x, p, amp, vin, dvf, slot, opened)
        print("CALIB", name, seed, x, p, amp, vin, dvf, slot, "open" if opened else "sealed", lat, f"{dmv:.4f}",
              json.dumps(v0), flush=True)
    elif sys.argv[1] == "joint":
        name, seed, vin, amp, dvf = sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
        print("JOINT", name, seed, vin, amp, dvf, joint_read(name, seed, vin, amp, dvf), flush=True)
