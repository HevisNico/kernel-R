"""Campaign v7: the two arms of a pair, each step a command (campaign_v7.py runs them as subprocesses).

  arms.py calib  SPEC SEED OUTDIR overlay=FILE tau_min=1/64 single_port=0|1
                                                                 the calibration session and the sealed plan
  arms.py stage_d ARM PLAN.json SPEC OUT SEED eta_k3=STEPS [d4=BOUND] [stage_d6 flags]
                                                                 stage D of ARM's network (the trim session's writes,
                                                                 then stage_d6 unchanged, its K3 budget with the
                                                                 trim write's noise term eta_k3, eta.py), with D4 =
                                                                 BOUND (P-11, C.7) in place of v6's assumed 0.005 when
                                                                 given (D4_BOUND.json records which): the arm's seal;
                                                                 with solo=1, the D4 audit (v6 A.9) into D4/
  arms.py predict ARM PLAN.json SPEC OUT eta_k3=STEPS [d4=BOUND] [stage_d6 flags]
                                                                 the seal's regeneration: stage_d6 predict on OUT's
                                                                 record, with the same eta_K3 and D4 bound
  arms.py stagen  ARM PLAN.json NOISE_TREE SPEC OUT SEED ROUND [controls4 flags]
                                                                 one network run of ARM (N0, N1-N3): the trim session's
                                                                 writes, then controls4 stagen unchanged
  arms.py untrained ARM PLAN.json NOISE_TREE SPEC OUT SEED [controls4 flags]
                                                                 control U of ARM (v6 A.10): the trim session's writes,
                                                                 then controls4 untrained unchanged

THE CALIBRATION (one per seed, shared by the two arms, D-7): the stage-D deck of the instance (its mismatch seed), with
the injected noise model at noise seed 10 S + 4 (noise2.noise_seed(S, CALIB_ROUND)), from a preset; controller.calibrate
through a NetTerminal; then controller.plan. Written to OUTDIR: CELLS.json (the cells, their gates and A_train),
CALIB_ACTIONS.json (the action log), CALIB_VERIFY.json (u: verification only), CALIB.json (the terminal measures),
PLAN.json (the sealed plan: its sha256 is in the file and is checked at every use).

THE TRIM SESSION (D-2): in stage D, N0 and each of N1-N3, the network the frozen code builds (its preset) receives the
plan's sealed commands at once (controller.trim), before anything else; the commands are never recomputed in a noisy
round. SELFTRIM: the gates are applied. SHAM: the same commands, the gates closed (no write happens). Written to OUT:
TRIM_ACTIONS.json (the action log, arm and plan sha256 in its header) and TRIM_VERIFY.json (u: verification only).

The frozen modules are imported unchanged. Their network class is replaced, for this process only, by a subclass whose
constructor ends with the trim session (as research/self-trim-sim selftrim.py stage_d and stagen do).
"""
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(HERE))
import controller as C  # noqa: E402
import sim_terminal as T  # noqa: E402

CALIB_ROUND = 4                                            # D-7: noise seed 10 S + 4
FORMAT_LOG = "campaign-v7-actions/1"


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


def write(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(dump(obj))


def load_plan(path):
    p = json.loads(Path(path).read_text())
    ok, why = C.check_plan(p)
    if not ok:
        raise SystemExit(f"refused: {path}: {why}")
    return p


def kw_of(args):
    return dict(x.split("=", 1) for x in args if "=" in x), [x for x in args if "=" not in x]


def cells_of(s, cfg):
    import stage_d
    cells = [(c, gate) for c, k, i, gate in stage_d.cell_names(s)]
    return dict(cells=[list(x) for x in cells], a_train={g: float(cfg["stimulus"]["amp"][g]) for _, g in cells})


def log_doc(session, arm, term, plan=None, **kw):
    return dict(format=FORMAT_LOG, session=session, arm=arm, plan_sha256=plan["sha256"] if plan else None,
                actions=term.actions, **kw)


# ================================================================================================ the calibration

def seal_calib(term, cal, tau_min, **labels):
    """The calibration session's sealed documents. CALIB.json is the controller's calibration exactly, unlabelled, so
    that the boundary check's replay reproduces it and the plan's calib_sha256 to the bit; the labels (spec, seed,
    noise seed) go to the action log."""
    return {"CALIB_ACTIONS.json": log_doc("calib", "calib", term, **labels),
            "CALIB_VERIFY.json": dict(note="verification only: never read by the controller",
                                      records=getattr(term, "verification", [])),
            "CALIB.json": cal, "PLAN.json": C.plan(cal, tau_min=tau_min)}


def cmd_calib(spec_path, seed, outdir, *rest):
    sys.path.insert(0, str(LN))
    import deck as deckmod
    import instrument
    import noise2
    import noise3
    import spec as specmod
    import stage_d
    kw, _ = kw_of(rest)
    missing = sorted({"overlay", "tau_min", "single_port"} - set(kw))
    if missing or kw.get("single_port") not in ("0", "1"):
        raise SystemExit(f"refused: calib needs overlay=, tau_min=, single_port=0|1 (missing {missing})")
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config(kw["overlay"])
    out = Path(outdir)
    ns = noise2.noise_seed(seed, CALIB_ROUND)
    cells, invs = deckmod.names(s)
    build = out / "build"

    def factory():
        orig = instrument.deck_text
        saved = {k: os.environ.get(k) for k in ("LD_PRELOAD", "FAKEPID")}
        instrument.deck_text = lambda s_, c_: noise3.inverter_lines(noise2.noisy_text(orig(s_, c_), cells, 1.0), invs, 1.0)
        os.environ.update(LD_PRELOAD=str(noise2.shim(build)), FAKEPID=str(ns))
        try:
            return stage_d.StageDNetwork(s, cfg, out / "session", int(seed))
        finally:
            instrument.deck_text = orig
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    cj = cells_of(s, cfg)
    term = T.NetTerminal("selftrim", factory=factory)
    try:
        cal = C.calibrate(C.ControllerView(term), [tuple(x) for x in cj["cells"]], cj["a_train"],
                          single_port=kw["single_port"] == "1")
    finally:
        term.close()
    docs = seal_calib(term, cal, float(Fraction(kw["tau_min"])), spec=s["tag"], seed=int(seed), noise_seed=ns)
    p = docs["PLAN.json"]
    write(out / "CELLS.json", cj)
    for name, doc in docs.items():
        write(out / name, doc)
    print(json.dumps(dict(plan_sha256=p["sha256"], writes=len(p["writes"]),
                          refused={k: r["refused"] for k, r in p["groups"].items() if "refused" in r}), indent=1))
    return 0


# ================================================================================================ the trim session

def trim_session(net, arm, plan, out):
    term = T.NetTerminal(arm, net=net)
    reads = C.trim(C.ControllerView(term), C.commands(plan))
    write(Path(out) / "TRIM_ACTIONS.json", log_doc("trim", arm, term, plan))
    write(Path(out) / "TRIM_VERIFY.json", dict(note="verification only: never read by the controller", arm=arm,
                                                records=term.verification))
    return reads


def cmd_stage_d(arm, plan_path, spec_path, out, seed, *flags):
    return _stage_d("run", arm, plan_path, spec_path, out, [seed], flags)


def cmd_predict(arm, plan_path, spec_path, out, *flags):
    """The seal's regeneration (C.10, v6's regenerate): stage_d6 predict on OUT/record.json and OUT/overlay_d.json,
    with the same eta_K3 and D4 bound as the arm's stage D; no simulation, no trim session."""
    return _stage_d("predict", arm, plan_path, spec_path, out, [], flags)


def _stage_d(cmd, arm, plan_path, spec_path, out, pos, flags):
    sys.path.insert(0, str(LN))
    import eta
    import stage_d
    import stage_d6
    plan = load_plan(plan_path)
    eta_k3 = [x.split("=", 1)[1] for x in flags if x.startswith("eta_k3=")]
    d4 = [x.split("=", 1)[1] for x in flags if x.startswith("d4=")]
    flags = [x for x in flags if not x.startswith(("eta_k3=", "d4="))]
    if len(eta_k3) != 1 or len(d4) > 1:
        raise SystemExit("refused: stage_d needs exactly one eta_k3= and at most one d4=")
    if arm not in T.ARMS:
        raise SystemExit(f"refused: arm {arm!r}")
    base = stage_d.StageDNetwork

    class TrimmedNetwork(base):
        def __init__(self, s, cfg, out_, seed_):
            super().__init__(s, cfg, out_, seed_)
            trim_session(self, arm, plan, out_)
    if cmd == "run":
        stage_d.StageDNetwork = TrimmedNetwork
    import fit
    v6_d4 = fit.CAL.get("d4_stage")
    if d4:                                                  # C.7: seal with P-11 in place of v6's assumed 0.005
        fit.CAL["d4_stage"] = str(Fraction(d4[0]))
    try:
        cells = eta.trimmed_cells(plan) if arm == "selftrim" else []
        with eta.k3(eta_k3[0], cells) as audit:
            ok = stage_d6.main([cmd, spec_path, out, *pos, *flags])
        write(Path(out) / "ETA_K3.json", dict(eta_k3_steps=eta_k3[0], arm=arm, trimmed_cells=cells,
                                              rule="K3 term = ceil(sum_q eta_steps * D_mV[q] * sens[q])", cells=audit))
        write(Path(out) / "D4_BOUND.json", dict(d4_stage=str(fit.CAL.get("d4_stage")), v6_d4_stage=str(v6_d4),
                                                source="P-11 (plan d4_bound)" if d4 else "v6 calibration.json",
                                                solo_scans="solo=1" in flags))
        return 0 if ok else 1
    finally:
        stage_d.StageDNetwork = base
        fit.CAL["d4_stage"] = v6_d4


def cmd_stagen(arm, plan_path, noise_tree, spec_path, out, seed, rnd, *flags):
    nz = Path(noise_tree).resolve() / "research" / "layered-networks"
    spec_path, out, plan_path = (str(Path(x).resolve()) for x in (spec_path, out, plan_path))
    plan = load_plan(plan_path)
    if arm not in T.ARMS:
        raise SystemExit(f"refused: arm {arm!r}")
    os.chdir(nz)
    sys.path.insert(0, str(nz))
    import instrument
    if Path(instrument.__file__).resolve().parent != nz:
        raise SystemExit(f"refused: instrument from {instrument.__file__}, not the noise tree")
    import controls4
    import noise3
    base = noise3.Net3

    class TrimmedNet3(base):
        def __init__(self, s, cfg, out_, seed_, windows=True):
            super().__init__(s, cfg, out_, seed_, windows=windows)
            trim_session(self, arm, plan, out_)
    noise3.Net3 = TrimmedNet3
    try:
        return controls4.main(["stagen", spec_path, out, seed, rnd, *flags])
    finally:
        noise3.Net3 = base


def cmd_untrained(arm, plan_path, noise_tree, spec_path, out, seed, *flags):
    """Control U (B.1, v6 A.10) on ARM's network: the sealed commands replayed at the preset (A.7: every network run
    starts with them; the sham arm's with every trim write gate closed), then controls4 untrained unchanged (the test
    slots only, no lesson, every R cell gated): OUT/untrained_record.json."""
    nz = Path(noise_tree).resolve() / "research" / "layered-networks"
    spec_path, out, plan_path = (str(Path(x).resolve()) for x in (spec_path, out, plan_path))
    plan = load_plan(plan_path)
    if arm not in T.ARMS:
        raise SystemExit(f"refused: arm {arm!r}")
    os.chdir(nz)
    sys.path.insert(0, str(nz))
    import instrument
    if Path(instrument.__file__).resolve().parent != nz:
        raise SystemExit(f"refused: instrument from {instrument.__file__}, not the noise tree")
    import controls4
    base = instrument.CalNetwork

    class TrimmedCal(base):
        def __init__(self, s, cfg, out_, seed_):
            super().__init__(s, cfg, out_, seed_)
            trim_session(self, arm, plan, out_)
    instrument.CalNetwork = TrimmedCal
    try:
        return controls4.main(["untrained", spec_path, out, seed, *flags])
    finally:
        instrument.CalNetwork = base


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    fn = dict(calib=cmd_calib, stage_d=cmd_stage_d, predict=cmd_predict, stagen=cmd_stagen,
              untrained=cmd_untrained).get(cmd)
    if fn is None:
        sys.exit(__doc__)
    sys.exit(fn(*a) or 0)
