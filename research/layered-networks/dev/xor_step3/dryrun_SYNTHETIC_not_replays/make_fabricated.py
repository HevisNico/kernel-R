"""XOR step 3 DRY RUN: FABRICATED observations, not simulation results. Development only.

  make_fabricated.py PREDICTION_STEP3.json OUT_DIR SCENARIO

Writes OUT_DIR/FABRICATED_OBSERVATIONS.json (one entry per reading and control) and
OUT_DIR/FABRICATED_replays/FABRICATED_<seed>_<sep>_<mean>_<case>.json in the replay.json format of grid_replay3.py.
Rule: observed = the frozen variant's call everywhere; an abstention is observed F (arbitrary, recorded); the
"no prediction" cells are observed s (arbitrary); a predicted control is observed F with latch delay exactly
20 us - m_cal; a no-prediction control is observed F with delay 19 us (arbitrary). The signed margin of an F reading is
the variant's expected margin rounded to 1 ns (+60 ns for a planted s->F, whatever its sign). Plants:
  P1 F->s error in the zone:    88401 c1_1, 1.6 us, p1 ahead (called F, observed s)
  P2 s->F error, widened range: 58325 c1_0, 6.4 us, p2 ahead (called s, observed F)
  P3 failed zero control:       86904 c1_1 (observed s)
  P4 missing zone reading:      58325 c1_1, 0.8 us, p1 ahead (left out of its replay)
  P5 error on 43683 c1_1:       2.0 us complement, p1 ahead (called s, observed F)
  P6 missing widened reading:   58325 c1_1, 4.0 us, p1 ahead (called F, left out of its replay)
  P7 (a rule, not one reading): every zone reading (main 0.8 and 1.6 us, complement 2.0 us) with a variant s call is
     observed F
Scenarios: S1_planted = P1-P5; S2_widened_error_only = P2; S3_zone_error_43683_only = P5;
S4_unverified_outside_zone = P6; S5_missing_zone_reading_only = P4; S6_all_zone_s_observed_F = P7.
"""
import json
import sys
from pathlib import Path

T = 1040100
ALL = {"P1": ((88401, "c1_1", "main", 16, "p1 ahead"), "s"),
       "P2": ((58325, "c1_0", "main", 64, "p2 ahead"), "F"),
       "P3": ((86904, "c1_1", "control", 0, "simultaneous"), "s"),
       "P4": ((58325, "c1_1", "main", 8, "p1 ahead"), "missing"),
       "P5": ((43683, "c1_1", "complement", 20, "p1 ahead"), "F"),
       "P6": ((58325, "c1_1", "main", 40, "p1 ahead"), "missing")}
SCEN = {"S1_planted": ("P1", "P2", "P3", "P4", "P5"), "S2_widened_error_only": ("P2",),
        "S3_zone_error_43683_only": ("P5",), "S4_unverified_outside_zone": ("P6",),
        "S5_missing_zone_reading_only": ("P4",), "S6_all_zone_s_observed_F": ()}

P = json.load(open(sys.argv[1]))
out = Path(sys.argv[2])
scen = sys.argv[3]
PLANTS = {ALL[i][0]: (i, ALL[i][1]) for i in SCEN[scen]}
RULE_P7 = scen == "S6_all_zone_s_observed_F"
n_p7 = 0
obs, used = {}, set()
for r in P["control"] + P["readings"] + P["complement"]:
    k = (r["seed"], r["cell"], r["part"], round(10 * r["sep_us"]), r["order"])
    first = round(min(r["dates_p1_p2_us"]) * 1000)
    if r["part"] == "control":
        sym, delay = "F", (19000 if r["m_cal_ns"] is None else 20000 - r["m_cal_ns"])
        marg = None
    else:
        call = "s" if "decision" in r else r["variant"]["call"]
        sym = "F" if call == "abstain" else call
        marg = None if "decision" in r else round(r["variant"]["expected_margin_ns"])
    plant = None
    zone = (r["part"] == "main" and k[3] in (8, 16)) or r["part"] == "complement"
    if RULE_P7 and zone and "variant" in r and r["variant"]["call"] == "s":
        plant, sym = "P7", "F"
        marg += 60
        n_p7 += 1
    if k in PLANTS:
        plant, sym = PLANTS[k]
        used.add(k)
        if plant in ("P2", "P5"):
            marg += 60
    if sym == "F":
        latch = first + delay if r["part"] == "control" else first + 20000 - marg
    else:
        latch = None
    obs[k] = dict(seed=r["seed"], cell=r["cell"], part=r["part"], sep_us=r["sep_us"], mean_us=r["mean_us"], order=r["order"],
                  dates_p1_p2_us=r["dates_p1_p2_us"], called=None if r["part"] == "control" or "decision" in r else r["variant"]["call"],
                  observed=sym, latch_from_T_ns=latch, plant=plant)
assert used == set(PLANTS)
assert n_p7 == (32 if RULE_P7 else 0), n_p7

def runs():
    yield 0.0, 12.0, "ctrl", {"c1_0": "simultaneous", "c1_1": "simultaneous"}
    for i in range(1, 13):
        sep = round(0.8 * i, 1)
        yield sep, 12.0, "net", {"c1_0": "p1 ahead", "c1_1": "p2 ahead"}
        yield sep, 12.0, "swap", {"c1_0": "p2 ahead", "c1_1": "p1 ahead"}
    yield 2.0, 12.2, "net", {"c1_0": "p1 ahead", "c1_1": "p2 ahead"}
    yield 2.0, 12.2, "swap", {"c1_0": "p2 ahead", "c1_1": "p1 ahead"}

rd = out / "FABRICATED_replays"
rd.mkdir(parents=True)
n = 0
for seed in sorted({r["seed"] for r in P["calibration"]}):
    for sep, mean, case, orders in runs():
        times, reads = {}, []
        for c, o in orders.items():
            part = "control" if case == "ctrl" else ("complement" if mean == 12.2 else "main")
            x = obs[(seed, c, part, round(10 * sep), o)]
            if x["observed"] == "missing":
                continue
            d = x["dates_p1_p2_us"]
            times[c] = d
            lat = None if x["latch_from_T_ns"] is None else T + x["latch_from_T_ns"]
            reads.append(dict(layer=1, index=int(c[-1]), arrivals=[T + round(d[0] * 1000), T + round(d[1] * 1000)],
                              latch=lat, emission=None if lat is None else lat + 300))
        j = dict(FABRICATED=True, instance=f"XOR3_{seed}", case=f"{sep}_{mean}_{case}", status="done", deck_identical=True,
                 times_us=times, slots=[{}, {}, dict(T=T, reads=reads)])
        (rd / f"FABRICATED_{seed}_{sep}_{mean}_{case}.json").write_text(json.dumps(j, sort_keys=True) + "\n")
        n += 1
(out / "FABRICATED_OBSERVATIONS.json").write_text(json.dumps(dict(
    format="xor-step3-dryrun-fabricated/1", FABRICATED=True, scenario=scen, rule=__doc__.split("\n\n", 1)[1].strip(),
    plants=[dict(seed=k[0], cell=k[1], part=k[2], sep_us=k[3] / 10, order=k[4], id=v[0], observed=v[1]) for k, v in PLANTS.items()],
    observations=list(obs.values())), sort_keys=True, separators=(",", ":")) + "\n")
print(n, "fabricated replays,", len(obs), "observations")
