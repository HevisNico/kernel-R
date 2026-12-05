"""Stage D of the race-order campaign: the noiseless calibration of one A-B-R instance, fully automatic.

  calib_order.py SEED [cores=N]     writes calib/SEED/CALIB.json and, if the instance is eligible, calib/SEED/race.json

Every read is noiseless and uses the instance's mismatch seed (ordrive.calib_read / joint_read / Run). Steps:
 1. A and B, port 1, amplitude 1.0, slot 0: the fire boundary (highest vinit that fires) under the race read's
    conditions (gate open), and under the verify read's conditions (gate sealed) at dvf = 0 and at the probe step
    DVF_PROBE; each cell's dose (the change of its stored voltage in one silent read, gate open).
 2. Read levels: for each cell, the vfire step that would shift its sealed boundary by 0.25 and by 0.75 dose, by
    linear interpolation from the probe; dvf1 and dvf2 are the means over A and B. With that pair applied, each
    cell's sealed boundary is measured again and must have moved by 0.25 and 0.75 dose within +-TOL dose.
 3. R: the coincidence boundary (highest vinit at which a joint read of both ports at amplitude AMP_AND fires,
    sealed, dvf = 0); R's dose (one AMP_AND pulse on port 1, gate open, silent, near R's placement); R placed
    R_RESERVE dose below its coincidence boundary.
 4. R's read amplitudes: for each port, the smallest amplitude at which a read of that port alone fires at R's
    placement, sealed, at dvf1 (a blank port sits on its boundary at level 1, +0.25 dose at dvf = 0).
 5. Race configuration: A and B each PLACE above their open boundary (silent side), R as in 3, amplitudes and levels
    as above. Three noiseless end-to-end runs: a tie (expected TIE), A wins with no owner (B placed PLACE below its
    boundary; expected WIN_A) and the same with a late loser (expected LATE_A). Each must give its expected class
    with the frozen verifier, and the verify reads must change no stored voltage by more than VERIFY_DRIFT.
Every boundary is found by bisection to VTOL (vinit) or ATOL (amplitude), starting in a fixed narrow interval and
falling back to a fixed wide one when the narrow interval's ends do not bracket it (bisect): the intervals change
the time taken, not the result.
The instance is eligible if every step succeeds within these rules; otherwise CALIB.json records the step and cause.
"""
import json
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import ordrive
import verify_blind

HERE = Path(__file__).resolve().parent
DVF_PROBE = -0.0146          # V: probe step of vfire (about -0.75 dose in the exploration)
TOL = 0.05                   # dose: tolerance on each cell's realized level shift
R_RESERVE = 1.25             # dose: R below its coincidence boundary
PLACE = 30e-6                # V: A and B on the silent side of their open boundary
AMP_AND, AMP_OWNER, AMP_RACE, AMP_VERIFY = 0.49, 0.95, 1.0, 1.0
VERIFY_DRIFT = 2e-6          # V
VTOL, ATOL = 5e-6, 0.0005    # bisection resolution: vinit (V), amplitude
# Search intervals, the same for every instance (narrow first, wide on fallback; see bisect). The narrow intervals of
# the later scans are placed around the value the earlier ones predict: s0 at the open boundary +- 50 uV, the probe
# 0.7-1.3 mV below s0, the levels at 0.25 and 0.75 dose below s0 +- 0.06 dose.
N_VINIT, W_VINIT = (0.3825, 0.3865), (0.375, 0.395)   # V: A and B open boundaries, R coincidence boundary
N_AMP, W_AMP = (0.90, 1.05), (0.80, 1.20)             # R port read amplitudes
RULES = dict(DVF_PROBE=DVF_PROBE, TOL=TOL, R_RESERVE=R_RESERVE, PLACE=PLACE, AMP_AND=AMP_AND, AMP_OWNER=AMP_OWNER,
             AMP_RACE=AMP_RACE, AMP_VERIFY=AMP_VERIFY, VERIFY_DRIFT=VERIFY_DRIFT, VTOL=VTOL, ATOL=ATOL,
             N_VINIT=N_VINIT, W_VINIT=W_VINIT, N_AMP=N_AMP, W_AMP=W_AMP)


class Ineligible(Exception):
    pass


# --- single reads (top-level, so that they run in worker processes) ---
def fire_cell(seed, cell, v, dvf, opened, tag):
    lat, _, _ = ordrive.calib_read(f"d{seed}_{tag}", seed, cell, 1, AMP_RACE, v, dvf, 0, opened)
    return lat is not None


def fire_joint(seed, v, tag):
    return ordrive.joint_read(f"d{seed}_{tag}", seed, v, AMP_AND, 0.0) is not None


def fire_port(seed, port, vr, dvf, amp, tag):
    lat, _, _ = ordrive.calib_read(f"d{seed}_{tag}", seed, "r", port, amp, vr, dvf, 1, False)
    return lat is not None


def dose_read(seed, cell, amp, v, slot, tag):
    lat, dmv, _ = ordrive.calib_read(f"d{seed}_{tag}", seed, cell, 1, amp, v, 0.0, slot, True)
    return lat, dmv


def e2e(seed, name, cfg):
    reads, truth = ordrive.Run(f"d{seed}_{name}", cfg).go()
    truth["story"] = ordrive.story_of(truth, cfg)
    line = "VERIFY " + ordrive.fmt(name, reads)
    cls = verify_blind.classify(verify_blind.parse(line)[1])
    drift = max(abs(truth["vmem"]["end"][k] - truth["vmem"]["before_verify"][k]) for k in truth["vmem"]["end"])
    return dict(verify=line, cls=cls, story=truth["story"], verify_drift_uV=round(drift * 1e6, 3))


# --- bisection ---
def bisect(pool, fn, args, narrow, wide, tol, k, tag, log, fires_low=True):
    """Boundary between firing and silence of fn(*args(x, tag)), to `tol`, with k probes per round.
    fires_low: fires at the low end and is silent at the high end (a vinit scan); otherwise the reverse (amplitude).
    The search starts in the fixed `narrow` interval: its two ends are read together with the first round's probes,
    and if they do not bracket the boundary the search starts again in the fixed `wide` interval (logged as a
    fallback). Only the wide interval's ends failing to bracket makes the instance ineligible. Returns (lo, hi)."""
    want = fires_low
    for phase, (lo, hi) in (("n", narrow), ("w", wide)):
        xs = [lo, hi] + [lo + (hi - lo) * (i + 1) / (k + 1) for i in range(k)]
        res = [f.result() for f in [pool.submit(fn, *args(x, f"{tag}_{phase}0_{i}")) for i, x in enumerate(xs)]]
        if res[0] == want and res[1] != want:
            break
        log.append([tag, "fallback" if phase == "n" else "failed", lo, hi, res[0], res[1]])
        if phase == "w":
            raise Ineligible(f"{tag}: the wide interval [{lo:.7g}, {hi:.7g}] does not bracket the boundary")
    xs, res, r = xs[2:], res[2:], 0
    while True:
        side_lo = [x for x, f in zip(xs, res) if f == want]
        side_hi = [x for x, f in zip(xs, res) if f != want]
        lo, hi = max(side_lo + [lo]), min(side_hi + [hi])
        if lo > hi:
            raise Ineligible(f"{tag}: non-monotonic response near {lo:.7g}")
        log.append([tag, r, lo, hi])
        if hi - lo <= tol:
            return lo, hi
        r += 1
        xs = [lo + (hi - lo) * (i + 1) / (k + 1) for i in range(k)]
        res = [f.result() for f in [pool.submit(fn, *args(x, f"{tag}_{phase}{r}_{i}")) for i, x in enumerate(xs)]]


def calibrate(seed, cores=4):
    t0 = time.time()
    out = dict(seed=seed, rules=RULES, step=None, log=[])
    log, k = out["log"], max(1, cores // 2)
    with ProcessPoolExecutor(cores) as pool, ThreadPoolExecutor(2) as th:
        def cellscan(cell, dvf, opened, narrow, wide, tag):
            lo, hi = bisect(pool, fire_cell, lambda x, t: (seed, cell, x, dvf, opened, t), narrow, wide, VTOL, k,
                            f"{cell}_{tag}", log)
            return (lo + hi) / 2

        def both(dvf, opened, rng, tag):
            fs = {c: th.submit(cellscan, c, dvf, opened, *rng(c), tag) for c in "ab"}
            return {c: fs[c].result() for c in "ab"}
        try:
            out["step"] = "1 boundaries of A and B"
            bo = both(0.0, True, lambda c: (N_VINIT, W_VINIT), "open")
            s0 = both(0.0, False, lambda c: ((bo[c] - 50e-6, bo[c] + 50e-6), (bo[c] - 0.001, bo[c] + 0.001)), "s0")
            sp = both(DVF_PROBE, False, lambda c: ((s0[c] - 0.0013, s0[c] - 0.0007), (s0[c] - 0.003, s0[c])), "sp")
            fs = {c: pool.submit(dose_read, seed, c, AMP_RACE, bo[c] + 0.0005, 0, f"{c}_dose") for c in "ab"}
            dose = {}
            for c in "ab":
                lat, dmv = fs[c].result()
                if lat is not None or dmv > -0.5:
                    raise Ineligible(f"{c}: the dose read fired or did not write (latency {lat}, {dmv:.4f} mV)")
                dose[c] = -dmv * 1e-3
            out.update(boundary_open=bo, boundary_sealed0=s0, boundary_probe=sp, dose_mV={c: dose[c] * 1e3 for c in "ab"})

            out["step"] = "2 read levels"
            ideal = {c: {str(t): DVF_PROBE * t * dose[c] / (s0[c] - sp[c]) for t in (0.25, 0.75)} for c in "ab"}
            dvf1 = (ideal["a"]["0.25"] + ideal["b"]["0.25"]) / 2
            dvf2 = (ideal["a"]["0.75"] + ideal["b"]["0.75"]) / 2
            out.update(dvf_ideal=ideal, dvf1=dvf1, dvf2=dvf2)
            l1 = both(dvf1, False, lambda c: ((s0[c] - 0.31 * dose[c], s0[c] - 0.19 * dose[c]), (s0[c] - 0.0012, s0[c])), "l1")
            l2 = both(dvf2, False, lambda c: ((s0[c] - 0.81 * dose[c], s0[c] - 0.69 * dose[c]),
                                              (s0[c] - 0.0022, s0[c] - 0.0003)), "l2")
            shift = {c: {"0.25": (s0[c] - l1[c]) / dose[c], "0.75": (s0[c] - l2[c]) / dose[c]} for c in "ab"}
            out["level_shift_dose"] = shift
            for c in "ab":
                for t in ("0.25", "0.75"):
                    if abs(shift[c][t] - float(t)) > TOL:
                        raise Ineligible(f"cell {c} moves by {shift[c][t]:.3f} dose at the {t} level (tolerance {TOL})")

            out["step"] = "3 R placement"
            lo, hi = bisect(pool, fire_joint, lambda x, t: (seed, x, t), N_VINIT, W_VINIT, VTOL, cores, "r_joint", log)
            rb = (lo + hi) / 2
            lat, dmv = pool.submit(dose_read, seed, "r", AMP_AND, rb - R_RESERVE * 1.344e-3, 1, "r_dose").result()
            if lat is not None or dmv > -0.5:
                raise Ineligible(f"R: the single-pulse dose read fired or did not write (latency {lat}, {dmv:.4f} mV)")
            dose_r = -dmv * 1e-3
            vr = rb - R_RESERVE * dose_r
            out.update(r_coincidence_boundary=rb, r_dose_mV=dose_r * 1e3, r_vinit=vr)

            out["step"] = "4 R read amplitudes"
            fs = {p: th.submit(bisect, pool, fire_port, lambda x, t, p=p: (seed, p, vr, dvf1, x, t), N_AMP, W_AMP, ATOL,
                               k, f"r{p}_amp", log, False) for p in (1, 2)}
            amp = {p: sum(fs[p].result()) / 2 for p in (1, 2)}
            out.update(amp_r1=amp[1], amp_r2=amp[2])

            out["step"] = "5 end-to-end checks"
            cfg = dict(seed=seed, story="late", NR=3, K=3, vinit={"a": bo["a"] + PLACE, "b": bo["b"] + PLACE, "r": vr},
                       amp_race=AMP_RACE, amp_and=AMP_AND, amp_owner=AMP_OWNER, amp_verify=AMP_VERIFY,
                       amp_r1=amp[1], amp_r2=amp[2], dvf1=dvf1, dvf2=dvf2)
            win = dict(cfg, vinit={"a": bo["a"] + PLACE, "b": bo["b"] - PLACE, "r": vr})
            checks = {"tie": (cfg, "TIE"), "win_no_owner": (dict(win, story="none"), "WIN_A"), "late": (win, "LATE_A")}
            fs = {n: pool.submit(e2e, seed, f"e2e_{n}", c) for n, (c, _) in checks.items()}
            out["checks"] = {}
            for n, (c, want) in checks.items():
                r = fs[n].result()
                r.update(expected=want, ok=r["cls"] == want and r["verify_drift_uV"] <= VERIFY_DRIFT * 1e6)
                out["checks"][n] = r
            bad = [n for n, r in out["checks"].items() if not r["ok"]]
            if bad:
                raise Ineligible("end-to-end checks failed: " + ", ".join(bad))
            out["config"] = cfg
            out["eligible"], out["cause"] = True, None
        except Ineligible as e:
            out["eligible"], out["cause"] = False, str(e)
        except Exception as e:     # a software failure is not a property of the circuit: recorded apart
            out["eligible"], out["cause"], out["software_failure"] = None, f"{type(e).__name__}: {e}", True
    out["seconds"] = round(time.time() - t0)
    out["fallbacks"] = [e[0] for e in log if e[1] == "fallback"]     # scans that left their narrow interval
    for d in (HERE / "work").glob(f"d{seed}_*"):
        if not d.name.startswith(f"d{seed}_e2e_"):
            shutil.rmtree(d, ignore_errors=True)
    return out


if __name__ == "__main__":
    seed = int(sys.argv[1])
    cores = next((int(a.split("=")[1]) for a in sys.argv[2:] if a.startswith("cores=")), 4)
    res = calibrate(seed, cores)
    d = HERE / "calib" / str(seed)
    d.mkdir(parents=True, exist_ok=True)
    (d / "CALIB.json").write_text(json.dumps(res, indent=1))
    if res["eligible"]:
        (d / "race.json").write_text(json.dumps(res["config"], indent=1))
    state = {True: "eligible", False: "not eligible", None: "software failure"}[res["eligible"]]
    print("CALIBRATED", seed, state, res["cause"] or "", f"{res['seconds']} s", flush=True)
