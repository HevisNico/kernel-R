"""Stage D of the race-order campaign: the noiseless calibration of one A-B-R instance, fully automatic.

  calib_order.py SEED [cores=N] [out=DIR]   writes DIR/SEED/CALIB.json and, if the instance is eligible,
                                            DIR/SEED/race.json (DIR defaults to calib/; regeneration uses another)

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
 3b. R's coincidence window: R at its placement, gate open, its two ports pulsed at AMP_AND with each arrival gap of
    GAPS (tu; port 2 later, negative: port 1 later). Each read must be one of two outcomes: R fires and neither port
    writes (each change of vstore within WRITE_TOL dose of zero), or R stays silent and each port writes one dose
    (within WRITE_TOL of R's dose). Any other outcome (for instance R firing and a port writing) makes the instance
    ineligible, and so does a firing gap outside the run of firing gaps around 0. The window (the widest firing gap
    of the grid on each side) is recorded.
 4. R's read amplitudes: for each port, the smallest amplitude at which a read of that port alone fires at R's
    placement, sealed, at dvf1 (a blank port sits on its boundary at level 1, +0.25 dose at dvf = 0).
 1b. Race boundaries: A and B are read together, as in a race read (both pulsed in slot 0, gate open, no routing),
    because reading them together moves each one's boundary (by tens of uV on some circuits). B's boundary with A at
    its single-read boundary + PLACE; then, in rounds, A's with B at B's latest boundary + PLACE and B's with A at
    that new boundary + PLACE, until B's boundary moves by less than CONV from one round to the next (at most
    MAX_ROUNDS rounds; otherwise the instance is ineligible). A and B read together at their race boundaries + PLACE
    must both be silent.
5. Race configuration: A and B each PLACE above their race boundary (silent side), R as in 3, amplitudes and levels
    as above. Three noiseless end-to-end runs: a tie (expected TIE), A wins with no owner (B placed PLACE below its
    race boundary; expected WIN_A) and the same with a late loser (expected LATE_A). Each must give its expected class
    with the frozen verifier, and the verify reads must change no stored voltage by more than VERIFY_DRIFT.
Every boundary is found by bisection to VTOL (vinit) or ATOL (amplitude), starting in a fixed narrow interval and
falling back to a fixed wide one when the narrow interval's ends do not bracket it (bisect). The intervals and the
number of probes per round (K_CELL, K_JOINT, K_AMP, fixed: not the machine's core count) are rules: with them, the
result is reproducible; other intervals would change it only within the bisection resolution. Every probe is logged. A non-monotonic transition zone, bounded by its outer probes,
is allowed up to ZONE_AB (A and B scans: 10 uV) and ZONE_R (R's coincidence boundary: 20 uV), and the boundary is
the zone's midpoint. For R's read amplitudes, any observed non-monotonicity makes the instance ineligible; a
monotonic bracket is accepted at the existing amplitude resolution (ATOL). A wider zone makes the instance ineligible. A and B
are placed at their race boundary + PLACE (step 1b), and a noiseless read of both together there must be silent.
The instance is eligible if every step succeeds within these rules; otherwise CALIB.json records the step and cause.
"""
import json
import os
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
K_CELL, K_JOINT, K_AMP = 2, 4, 2   # probes per bisection round (A/B scans, R coincidence, R amplitudes): fixed rules
K_PAIR = 4                         # probes per round of the race-boundary scans (A and B read together)
CONV, MAX_ROUNDS = 10e-6, 4         # race boundaries (step 1b): convergence (V; twice VTOL) and most rounds
GAPS = (-1.5, -1.0, -0.6, -0.4, -0.36, -0.3, -0.26, -0.2, -0.1, 0.0, 0.1, 0.2, 0.26, 0.3, 0.36, 0.4, 0.6, 1.0, 1.5)
                                   # tu; all on the 0.02 tu time grid (snap), so each is the gap actually applied
WRITE_TOL = 0.25                   # dose: R's window reads (step 3b)
ZONE_AB, ZONE_R, ZONE_AMP = 10e-6, 20e-6, None   # widest transition zone allowed: A and B scans, R coincidence, R
                                                  # read amplitudes (None: any non-monotonicity is ineligible); see bisect
# Search intervals, the same for every instance (narrow first, wide on fallback; see bisect). The narrow intervals of
# the later scans are placed around the value the earlier ones predict: s0 at the open boundary +- 50 uV, the probe
# 0.7-1.3 mV below s0, the levels at 0.25 and 0.75 dose below s0 +- 0.06 dose.
N_VINIT, W_VINIT = (0.3825, 0.3865), (0.375, 0.395)   # V: A and B open boundaries, R coincidence boundary
N_AMP, W_AMP = (0.90, 1.05), (0.80, 1.20)             # R port read amplitudes
RULES = dict(DVF_PROBE=DVF_PROBE, TOL=TOL, R_RESERVE=R_RESERVE, PLACE=PLACE, AMP_AND=AMP_AND, AMP_OWNER=AMP_OWNER,
             AMP_RACE=AMP_RACE, AMP_VERIFY=AMP_VERIFY, VERIFY_DRIFT=VERIFY_DRIFT, VTOL=VTOL, ATOL=ATOL, K_PAIR=K_PAIR, CONV=CONV, MAX_ROUNDS=MAX_ROUNDS, GAPS=GAPS, WRITE_TOL=WRITE_TOL, K_CELL=K_CELL, K_JOINT=K_JOINT, K_AMP=K_AMP, ZONE_AB=ZONE_AB, ZONE_R=ZONE_R, ZONE_AMP=ZONE_AMP,
             N_VINIT=N_VINIT, W_VINIT=W_VINIT, N_AMP=N_AMP, W_AMP=W_AMP)


class Ineligible(Exception):
    pass


# --- single reads (top-level, so that they run in worker processes) ---
def fire_cell(seed, cell, v, dvf, opened, tag):
    lat, _, _ = ordrive.calib_read(f"d{seed}_{tag}", seed, cell, 1, AMP_RACE, v, dvf, 0, opened)
    return lat is not None


def fire_pair(seed, cell, v, other_v, tag):
    va, vb = (v, other_v) if cell == "a" else (other_v, v)
    return ordrive.pair_read(f"d{seed}_{tag}", seed, va, vb)[cell] is not None


def pair_latencies(seed, va, vb, tag):
    return ordrive.pair_read(f"d{seed}_{tag}", seed, va, vb)


def window_read(seed, vr, gap, tag):
    return ordrive.gap_read(f"d{seed}_{tag}", seed, vr, AMP_AND, gap)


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
def bisect(pool, fn, args, narrow, wide, tol, k, tag, log, zmax, fires_low=True):
    """Boundary between firing and silence of fn(*args(x, tag)), with k probes per round.
    fires_low: fires at the low end and is silent at the high end (a vinit scan); otherwise the reverse (amplitude).
    The search starts in the fixed `narrow` interval: its two ends are read together with the first round's probes,
    and if they do not bracket the boundary the search starts again in the fixed `wide` interval (logged as a
    fallback). Only the wide interval's ends failing to bracket makes the instance ineligible.
    Every probe is logged. If the probes are monotonic, the boundary is bracketed by the highest probe on the low-end
    side and the lowest probe on the high-end side, and the search ends when that bracket is at most `tol`.
    If they are not (a transition zone: a probe on the high-end side below one on the low-end side), the zone is
    bounded by its two outer probes that behave as expected: the highest low-end-side probe below every high-end-side
    probe, and the lowest high-end-side probe above every low-end-side probe; its width is the distance between them.
    The search goes on narrowing these outer probes until they are within `tol` or a round leaves them unchanged.
    A zone wider than `zmax` (or any zone, if zmax is None) makes the instance ineligible.
    Returns dict(lo, hi, mid, zone): the outer bracket, its midpoint, and the zone's width (0 if monotonic)."""
    want = fires_low
    for phase, (lo, hi) in (("n", narrow), ("w", wide)):
        xs = [lo, hi] + [lo + (hi - lo) * (i + 1) / (k + 1) for i in range(k)]
        res = [f.result() for f in [pool.submit(fn, *args(x, f"{tag}_{phase}0_{i}")) for i, x in enumerate(xs)]]
        for x, f in zip(xs, res):
            log.append(["probe", tag, x, f])
        if res[0] == want and res[1] != want:
            break
        log.append([tag, "fallback" if phase == "n" else "failed", lo, hi, res[0], res[1]])
        if phase == "w":
            raise Ineligible(f"{tag}: the wide interval [{lo:.7g}, {hi:.7g}] does not bracket the boundary")
    probes, r, prev = list(zip(xs, res)), 0, None
    while True:
        low = [x for x, f in probes if f == want]
        high = [x for x, f in probes if f != want]
        if max(low) < min(high):
            lo, hi, zone = max(low), min(high), 0.0
        else:
            lo = max(x for x in low if x < min(high))
            hi = min(x for x in high if x > max(low))
            zone = hi - lo
            if zmax is None or zone > zmax:
                lim = "no transition zone is allowed" if zmax is None else f"limit {zmax:.3g}"
                raise Ineligible(f"{tag}: transition zone of width {zone:.4g} between {lo:.8g} and {hi:.8g} ({lim})")
        log.append([tag, r, lo, hi, zone])
        if hi - lo <= tol or (zone > 0 and (lo, hi) == prev) or r >= 40:
            end = "resolution" if hi - lo <= tol else ("zone unchanged" if r < 40 else "round cap")
            log.append([tag, "end", end])
            return dict(lo=lo, hi=hi, mid=(lo + hi) / 2, zone=zone, end=end)
        prev, r = (lo, hi), r + 1
        xs = [lo + (hi - lo) * (i + 1) / (k + 1) for i in range(k)]
        res = [f.result() for f in [pool.submit(fn, *args(x, f"{tag}_{phase}{r}_{i}")) for i, x in enumerate(xs)]]
        for x, f in zip(xs, res):
            log.append(["probe", tag, x, f])
        probes += list(zip(xs, res))


def calibrate(seed, cores=4):
    t0 = time.time()
    out = dict(seed=seed, rules=RULES, step=None, log=[])
    log, k = out["log"], K_CELL
    with ProcessPoolExecutor(cores) as pool, ThreadPoolExecutor(2) as th:
        def cellscan(cell, dvf, opened, narrow, wide, tag):
            b = bisect(pool, fire_cell, lambda x, t: (seed, cell, x, dvf, opened, t), narrow, wide, VTOL, k,
                       f"{cell}_{tag}", log, ZONE_AB)
            return b["mid"]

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

            out["step"] = "1b race boundaries of A and B (read together, as in the race)"

            def pairscan(cell, other_v, center, tag):
                b = bisect(pool, fire_pair, lambda x, t: (seed, cell, x, other_v, t),
                           (center - 300e-6, center + 100e-6), (center - 0.002, center + 0.001), VTOL, K_PAIR,
                           f"{cell}_{tag}", log, ZONE_AB)
                return b["mid"]
            rb1 = pairscan("b", bo["a"] + PLACE, bo["b"], "pair1")      # B, with A read at its single-read placement
            hist, ra, rb = [{"b": rb1}], bo["a"], rb1
            out.update(boundary_race_b_first=rb1, boundary_race_rounds=hist)    # kept even if a round stops
            for i in range(MAX_ROUNDS):
                ra = pairscan("a", rb + PLACE, ra, f"pair{2 * i + 2}")      # A, with B at B's latest placement
                hist.append({"a": ra})
                rb_new = pairscan("b", ra + PLACE, rb, f"pair{2 * i + 3}")  # B, with A at that new placement
                hist[-1]["b"] = rb_new
                moved, rb = abs(rb_new - rb), rb_new
                if moved < CONV:
                    break
            race = {"a": ra, "b": rb}
            out.update(boundary_race=race)
            if moved >= CONV:
                raise Ineligible(f"race boundaries: B still moves by {moved * 1e6:.1f} uV after {MAX_ROUNDS} rounds")
            lat = pool.submit(pair_latencies, seed, race["a"] + PLACE, race["b"] + PLACE, "pair_place").result()
            if lat["a"] is not None or lat["b"] is not None:
                raise Ineligible(f"a fire at the placement (race boundary + {PLACE:.3g} V, read together): {lat}")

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
            rb = bisect(pool, fire_joint, lambda x, t: (seed, x, t), N_VINIT, W_VINIT, VTOL, K_JOINT, "r_joint", log,
                        ZONE_R)["mid"]
            lat, dmv = pool.submit(dose_read, seed, "r", AMP_AND, rb - R_RESERVE * 1.344e-3, 1, "r_dose").result()
            if lat is not None or dmv > -0.5:
                raise Ineligible(f"R: the single-pulse dose read fired or did not write (latency {lat}, {dmv:.4f} mV)")
            dose_r = -dmv * 1e-3
            vr = rb - R_RESERVE * dose_r
            out.update(r_coincidence_boundary=rb, r_dose_mV=dose_r * 1e3, r_vinit=vr)

            out["step"] = "3b R coincidence window"
            reads = list(pool.map(window_read, [seed] * len(GAPS), [vr] * len(GAPS), GAPS,
                                  [f"r_gap{g:+.2f}" for g in GAPS]))
            win = []
            for g, (lat, w1, w2) in zip(GAPS, reads):
                d1, d2 = w1 / -dose_r, w2 / -dose_r
                win.append(dict(gap_tu=g, fired=lat, doses_port1=round(d1, 4), doses_port2=round(d2, 4)))
                fire_ok = lat is not None and abs(d1) <= WRITE_TOL and abs(d2) <= WRITE_TOL
                silent_ok = lat is None and abs(d1 - 1) <= WRITE_TOL and abs(d2 - 1) <= WRITE_TOL
                if not (fire_ok or silent_ok):
                    out["r_window_reads"] = win
                    raise Ineligible(f"R: gap {g} tu gives neither a fire without writes nor two writes without a fire "
                                     f"(latency {lat}, {d1:.3f} and {d2:.3f} dose)")
            fired = [w["gap_tu"] for w in win if w["fired"] is not None]
            run = [g for g in GAPS if min(fired, default=0) <= g <= max(fired, default=0)]
            if 0.0 not in fired or fired != run:
                out["r_window_reads"] = win
                raise Ineligible(f"R: the firing gaps {fired} are not one run around 0")
            out.update(r_window_reads=win, r_window_tu=[min(fired), max(fired)])

            out["step"] = "4 R read amplitudes"
            fs = {p: th.submit(bisect, pool, fire_port, lambda x, t, p=p: (seed, p, vr, dvf1, x, t), N_AMP, W_AMP, ATOL,
                               K_AMP, f"r{p}_amp", log, ZONE_AMP, False) for p in (1, 2)}
            amp = {p: fs[p].result()["mid"] for p in (1, 2)}
            out.update(amp_r1=amp[1], amp_r2=amp[2])

            out["step"] = "5 end-to-end checks"
            cfg = dict(seed=seed, story="late", NR=3, K=3, vinit={"a": race["a"] + PLACE, "b": race["b"] + PLACE, "r": vr},
                       amp_race=AMP_RACE, amp_and=AMP_AND, amp_owner=AMP_OWNER, amp_verify=AMP_VERIFY,
                       amp_r1=amp[1], amp_r2=amp[2], dvf1=dvf1, dvf2=dvf2)
            win = dict(cfg, vinit={"a": race["a"] + PLACE, "b": race["b"] - PLACE, "r": vr})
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
        except AssertionError as e:
            if "pinned" in str(e):   # session.prepare: not the pinned simulator or models; the machine stops
                raise SystemExit(f"MACHINE CHECK FAILED during stage D of {seed}: {e}")
            out["eligible"], out["cause"], out["software_failure"] = None, f"AssertionError: {e}", True
        except Exception as e:     # a software failure is not a property of the circuit: recorded apart
            out["eligible"], out["cause"], out["software_failure"] = None, f"{type(e).__name__}: {e}", True
    out["seconds"] = round(time.time() - t0)
    # A and B are searched in parallel threads, so their entries interleave in a varying order: sort the log by
    # search (stable, so each search keeps its own order), which makes CALIB.json reproducible except "seconds".
    out["log"] = log = sorted(log, key=lambda e: e[1] if e[0] == "probe" else e[0])
    out["fallbacks"] = [e[0] for e in log if e[1] == "fallback"]     # scans that left their narrow interval
    out["zones"] = {e[0]: e[4] for e in log if e[0] != "probe" and isinstance(e[1], int) and e[4] > 0}  # final width
    for d in (HERE / "work").glob(f"d{seed}_*"):
        if not d.name.startswith(f"d{seed}_e2e_"):
            shutil.rmtree(d, ignore_errors=True)
    return out


if __name__ == "__main__":
    seed = int(sys.argv[1])
    args = dict(a.split("=", 1) for a in sys.argv[2:])
    cores = int(args.get("cores", 4))
    res = calibrate(seed, cores)
    d = Path(args.get("out", HERE / "calib")) / str(seed)
    d.mkdir(parents=True, exist_ok=True)
    def write_atomic(path, text):
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        tmp.write_text(text)
        os.replace(tmp, path)
    if res["eligible"]:     # race.json first, CALIB.json last: CALIB.json present means stage D is complete
        write_atomic(d / "race.json", json.dumps(res["config"], indent=1))
    write_atomic(d / "CALIB.json", json.dumps(res, indent=1))
    state = {True: "eligible", False: "not eligible", None: "software failure"}[res["eligible"]]
    print("CALIBRATED", seed, state, res["cause"] or "", f"{res['seconds']} s", flush=True)
