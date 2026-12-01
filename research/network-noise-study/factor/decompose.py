"""Descriptive, no claim: why the injected noise model gives about 4 times the device model's rms on the stored voltage.

  decompose.py transfer WORK OUT.json NGSPICE PDK          AC transfers to v(xa.vmem1) at the hold point
  decompose.py tran     WORK OUT.json CONFIG NGSPICE PDK   4 transients of 40 ms; CONFIG = base | device | a subset of FWLS
  decompose.py summary  FACTOR_DIR OUT.json                the table of PLAN.md section 4

The deck, the output and the measures are those of phase 0 (../phase0/pilot.py: hold_deck, the 40 us read, the
lags, the first 50 us dropped). Only the injected sources are changed, by these four corrections (PLAN.md 3):

  F  flicker amplitude : NAMP = sqrt(B / c(alpha)) (calibration of ../phase0/GENERATOR.json) instead of the rms of
                         B / f^alpha between 100 Hz and 1.25 MHz (the rule of ../../circuit/noise.py)
  W  folding           : white NA = the block's in-band white density x sqrt(1 / (2 NT)) instead of the block's
                         whole integrated rms
  L  allocation        : the op-amp flicker at nzo = the device model's flicker referred to nzo (two parts, alpha
                         0.84 for the NMOS loads and 0.88 for the PMOS inputs) instead of noise.py's k / f
  S  shot              : the mirror's shot-noise source off (its transconductance 1 -> 0)

Every configuration has the same sources in the same order, with flicker on, and draw n runs with FAKEPID n (the
shim of ../../circuit/repetition/fakepid.c), so the configurations share their random numbers (common draws).
Nothing here changes a campaign, a verdict, a frozen file or ../../circuit/noise.py.
"""
import hashlib, itertools, json, math, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
PHASE0 = HERE.parent / "phase0"
sys.path.insert(0, str(PHASE0))
import pilot                                     # noqa: E402  (phase 0, unchanged)

CIRCUIT = pilot.CIRCUIT
NT, READ, LAGS, OUT = pilot.NT, pilot.READ, pilot.LAGS, pilot.OUT_NODE
FHI = 1 / (2 * NT)                               # 1.25 MHz
FLO = 100.0                                      # noise.py's lowest flicker frequency
TSTOP, DRAWS, PIDS = 40e-3, 4, (101, 102, 103, 104)
NOISE = json.loads((CIRCUIT / "noise.json").read_text())
BLOCK = {"nzo": "integrator_opamp", "nzc": "window_comparator", "nzm": "fire_comparator"}
ORDER = "FWLS"                                   # the stated order (PLAN.md 3)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def shim():
    so = HERE / "build" / "fakepid.so"
    if not so.exists():
        so.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["gcc", "-shared", "-fPIC", "-O2", "-o", str(so), str(CIRCUIT / "repetition" / "fakepid.c")], check=True)
    return so


def run_spice(work, text, ngspice, pdk, pid=None):
    work.mkdir(parents=True, exist_ok=False)
    (work / "pdk").symlink_to(Path(pdk).resolve(), target_is_directory=True)
    (work / ".spiceinit").write_text((CIRCUIT / "spiceinit.txt").read_text())
    (work / "deck.spice").write_text(text)
    env = dict(os.environ, SPICE_SCRIPTS=str(pilot.sim.SPINIT.parent))
    if pid is not None:
        env.update(LD_PRELOAD=str(shim()), FAKEPID=str(pid))
    p = subprocess.run([ngspice, "-b", "deck.spice"], cwd=work, env=env, capture_output=True, text=True)
    (work / "log.txt").write_text(p.stdout + p.stderr)
    return p.stdout


# ---------------------------------------------------------------- transfers
SOURCES = [f"v.xa.x{p}.vnz{k}" for p in "12" for k in "oci"] + ["v.xa.vnzm"]


def transfer(work, out, ngspice, pdk):
    """|H(f)| from each injected source (1 V AC on its node; nzi drives the mirror's VCCS, 1 A/V) and from a unit
    current between the channel terminals of each device of the phase 0 model, to v(xa.vmem1)."""
    text = pilot.hold_deck("tt", injected=False).replace("\n.end\n", "\n")
    model = json.loads((PHASE0 / "MODEL_nominal.json").read_text())
    inj = [f"iinj{k} {m['nodes'][0]} {m['nodes'][1]} dc 0 ac 0" for k, m in enumerate(model["model"])]
    names = [s for s in SOURCES] + [f"iinj{k}" for k in range(len(inj))]
    ctl = [".control", "set numdgt=16", "set filetype=ascii", "alter @vcm[acmag]=0", "op"]   # hold_deck puts ac 1 on vcm
    for k, s in enumerate(names):
        ctl += [f"alter @{s}[acmag]=1", "ac dec 20 1 1e8", f"let h{k} = mag({OUT})", f"write h{k}.raw h{k}",
                f"alter @{s}[acmag]=0"]
    ctl += ["quit", ".endc", ".end"]
    run_spice(work, text + "\n".join(inj + ctl) + "\n", ngspice, pdk)
    res = {}
    for k, s in enumerate(names):
        r = pilot.raw_ascii(work / f"h{k}.raw")
        f, h = list(r.values())
        res[s] = h.tolist()
    res = dict(f=f.tolist(), H=res, devices=[m["device"] for m in model["model"]])
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    band = (f >= 10) & (f <= FHI)
    for s in names:
        h = np.array(res["H"][s])
        print(f"{s:20s} |H| at 1 kHz {np.interp(1e3, f, h):.4g}  band min {h[band].min():.4g} max {h[band].max():.4g}")


def referred(tr):
    """The device model's white and flicker referred to the source nzo of port 1: per device S_k |H_k|^2 / |H_nzo|^2,
    its median over 10 Hz - 1.25 MHz, and the spread (p95/p5) of that ratio over the band."""
    model = json.loads((PHASE0 / "MODEL_nominal.json").read_text())
    f = np.array(tr["f"]); band = (f >= 10) & (f <= FHI)
    hz = np.array(tr["H"]["v.xa.x1.vnzo"])[band]
    B, A, spread = {}, 0.0, []
    for k, m in enumerate(model["model"]):
        g = (np.array(tr["H"][f"iinj{k}"])[band] / hz) ** 2
        spread.append(float(np.percentile(g, 95) / np.percentile(g, 5)))
        B[m["alpha"]] = B.get(m["alpha"], 0.0) + m["flicker_B"] * float(np.median(g))
        A += m["white_A2_Hz"] * float(np.median(g))
    return dict(B_V2=B, A_V2_Hz=A, ratio_spread_p95_p5=spread)


# ---------------------------------------------------------------- the corrected sources
def namp(B, alpha, F, c):
    """NAMP of a flicker part of density B / f^alpha: noise.py's rule (rms over FLO..FHI) or the calibrated one."""
    if F:
        return math.sqrt(B / c[alpha])
    integ = math.log(FHI / FLO) if alpha == 1 else (FHI ** (1 - alpha) - FLO ** (1 - alpha)) / (1 - alpha)
    return math.sqrt(B * integ)


def sources(config, ref):
    """name -> (NA, alpha, NAMP) of every trnoise source, and the gains of the mirror VCCS and of the second nzo."""
    c = pilot.calibration()
    F, W, L, S = (x in config for x in "FWLS")
    src = {}
    for key, blk in BLOCK.items():
        b = NOISE[blk]
        na = b["white_density_nV"] * 1e-9 * math.sqrt(FHI) if W else b["white_input_uV"] * 1e-6
        Bk = (b["flicker_input_uV"] * 1e-6) ** 2 / math.log(FHI / FLO)     # the k / f that noise.py meant
        main = (na, 1.0, namp(Bk, 1.0, F, c))
        if key == "nzo" and L:
            main = (na, 0.84, namp(ref["B_V2"][0.84], 0.84, F, c))
        src[key] = main
    # the second source on nzo carries the 0.88 part of L; present in every configuration (common draws), gated
    b088 = ref["B_V2"][0.88]
    src["nzo2"] = (0.0, 0.88, namp(b088, 0.88, F, c))
    return src, dict(gnm=0.0 if S else 1.0, g2=1.0 if L else 0.0)


def deck(config, ref):
    text = pilot.hold_deck("tt", injected=True)
    if config == "device":
        model = json.loads((PHASE0 / "MODEL_nominal.json").read_text())
        text = pilot.hold_deck("tt", injected=False)
        return text.replace("\n.end\n", "\n" + "\n".join(pilot.device_sources(model)) + "\n.end\n")
    src, g = sources("" if config == "base" else config, ref)
    lines, n = [], 0
    for l in text.splitlines():
        m = re.match(r"(v\.xa\.(?:x\d\.)?vnz([ocm]) (\S+) 0 dc 0) trnoise\(.*\)$", l)
        if m:
            na, a, am = src["nz" + m.group(2)]
            l = f"{m.group(1)} trnoise({na:.10g} {NT:g} {a:g} {am:.10g})"; n += 1
            if m.group(2) == "o":                    # the second nzo source of this port
                node2 = m.group(3) + "2"
                na2, a2, am2 = src["nzo2"]
                l += f"\n{m.group(1).split()[0]}2 {node2} 0 dc 0 trnoise({na2:.10g} {NT:g} {a2:g} {am2:.10g})\nr{node2} {node2} 0 1k noisy=0"
        m2 = re.match(r"(b\.xa\.x\d\.bvcmn \S+ 0 v = v\(vcm\) \+ v\((\S+)\))$", l)
        if m2:
            l = f"{m2.group(1)} + {g['g2']:g}*v({m2.group(2)}2)"; n += 1
        m3 = re.match(r"(g\.xa\.x\d\.gnm \S+ \S+ \S+ 0) 1$", l)
        if m3:
            l = f"{m3.group(1)} {g['gnm']:g}"; n += 1
        lines.append(l)
    assert n == 5 + 2 * 2, f"expected 5 trnoise, 2 bvcmn and 2 gnm lines, found {n}"
    return "\n".join(lines) + "\n"


def one(work, text, ngspice, pdk, pid):
    ctl = [".control", "set numdgt=16"] + pilot.op_lines() + [
        f"save {OUT}", f"tran {NT:g} {TSTOP:g} 0 200n", f"linearize {OUT}", f"wrdata out.txt {OUT}", "quit", ".endc", ".end"]
    run_spice(work, text.replace("\n.end\n", "\n") + "\n".join(ctl) + "\n", ngspice, pdk, pid)
    return np.loadtxt(work / "out.txt")[:, 1]


def measures(xs):
    """rms of the stored voltage and drift of a 40 us read over the lags, as in pilot.tran."""
    skip = int(50e-6 / NT)
    xs = [x[skip:] for x in xs]
    n = min(len(x) for x in xs)
    xs = np.array([x[:n] for x in xs])
    k = int(READ / NT)
    reads = np.array([np.convolve(x, np.ones(k) / k, mode="valid") for x in xs])
    drift = {}
    for lag in LAGS:
        L = int(round(lag / NT))
        d = reads[:, L:] - reads[:, :-L]
        drift[f"{lag:g}"] = float(np.mean(d ** 2))
    return dict(var_V2_per_draw=xs.var(1).tolist(), drift_V2=drift)


def tran(work, out, config, ngspice, pdk):
    ref = referred(json.loads((HERE / "TRANSFER.json").read_text()))
    text = deck(config, ref)
    with ThreadPoolExecutor(4) as ex:
        xs = list(ex.map(lambda i: one(work / f"{config}_{i}", text, ngspice, pdk, PIDS[i]), range(DRAWS)))
    res = dict(config=config, tstop_s=TSTOP, pids=PIDS, deck_sha256=hashlib.sha256(text.encode()).hexdigest(),
               trnoise_lines=[l for l in text.splitlines() if "trnoise" in l or " gnm " in l or "bvcmn" in l],
               **measures(xs))
    res["rms_V"] = math.sqrt(np.mean(res["var_V2_per_draw"]))
    print(config, "rms uV", round(res["rms_V"] * 1e6, 2), "drift 10 ms uV", round(math.sqrt(res["drift_V2"]["0.01"]) * 1e6, 2))
    Path(out).write_text(json.dumps(res, indent=1) + "\n")


# ---------------------------------------------------------------- the analytic check and the shares
def analytic(config, ref, tr):
    """Var = sum over sources of int S |H|^2 df, 25 Hz to 1.25 MHz, generator as calibrated (white 2 NT NA^2, flicker
    c(alpha) NAMP^2 / f^alpha). A check of the transients, not a result."""
    c = pilot.calibration()
    f = np.array(tr["f"]); m = (f >= 1 / TSTOP) & (f <= FHI); f = f[m]
    src, g = sources("" if config == "base" else config, ref)
    var = 0.0
    for p in "12":
        for key in ("nzo", "nzc"):
            na, a, am = src[key]
            h2 = np.array(tr["H"][f"v.xa.x{p}.v{key}"])[m] ** 2
            var += np.trapezoid((2 * NT * na ** 2 + c[a] * am ** 2 / f ** a) * h2, f)
            if key == "nzo":
                _, a2, am2 = src["nzo2"]
                var += g["g2"] ** 2 * np.trapezoid(c[a2] * am2 ** 2 / f ** a2 * h2, f)
        na_i = NOISE["params"]["inmw"]
        var += g["gnm"] ** 2 * np.trapezoid(2 * NT * na_i ** 2 * np.array(tr["H"][f"v.xa.x{p}.vnzi"])[m] ** 2, f)
    na, a, am = src["nzm"]
    var += np.trapezoid((2 * NT * na ** 2 + c[a] * am ** 2 / f ** a) * np.array(tr["H"]["v.xa.vnzm"])[m] ** 2, f)
    return float(var)


def configs():
    return ["base"] + ["".join(s) for r in range(1, 5) for s in itertools.combinations(ORDER, r)]


def summary(folder, out):
    folder = Path(folder)
    tr = json.loads((folder / "TRANSFER.json").read_text())
    ref = referred(tr)
    R = {c: json.loads((folder / f"TRAN_{c}.json").read_text()) for c in configs() + ["device"]}
    key = lambda s: "base" if not s else "".join(x for x in ORDER if x in s)
    V = {c: float(np.mean(R[c]["var_V2_per_draw"])) for c in R}
    D = {c: R[c]["drift_V2"]["0.01"] for c in R}
    res = dict(referred=ref, rms_uV={c: math.sqrt(V[c]) * 1e6 for c in R},
               drift_10ms_uV={c: math.sqrt(D[c]) * 1e6 for c in R},
               drift_uV={c: {k: math.sqrt(v) * 1e6 for k, v in R[c]["drift_V2"].items()} for c in R},
               analytic_rms_uV={c: math.sqrt(analytic(c, ref, tr)) * 1e6 for c in configs()},
               rms_per_draw_uV={c: [math.sqrt(v) * 1e6 for v in R[c]["var_V2_per_draw"]] for c in R})
    for name, M in (("variance", V), ("drift_10ms", D)):
        gap = M["base"] - M["device"]
        alone = {x: (M["base"] - M[key(x)]) / gap for x in ORDER}
        cum, have = {}, ""
        for x in ORDER:
            cum[x] = (M[key(have)] - M[key(have + x)]) / gap; have += x
        orders = {}
        for perm in itertools.permutations(ORDER):
            have = ""
            for x in perm:
                orders.setdefault(x, []).append((M[key(have)] - M[key(have + x)]) / gap); have += x
        res[name] = dict(gap=gap, alone=alone, cumulative_in_order=cum,
                         shapley={x: float(np.mean(v)) for x, v in orders.items()},
                         over_24_orders_min={x: min(v) for x, v in orders.items()},
                         over_24_orders_max={x: max(v) for x, v in orders.items()},
                         unexplained=(M[key(ORDER)] - M["device"]) / gap)
    res["sha256"] = {f"TRAN_{c}.json": sha(folder / f"TRAN_{c}.json") for c in R} | {"TRANSFER.json": sha(folder / "TRANSFER.json")}
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("rms_uV", "analytic_rms_uV", "variance", "drift_10ms")}, indent=1))


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "transfer":
        transfer(Path(a[0]), Path(a[1]), a[2], a[3])
    elif cmd == "tran":
        tran(Path(a[0]), Path(a[1]), a[2], a[3], a[4])
    elif cmd == "summary":
        summary(Path(a[0]), Path(a[1]))
