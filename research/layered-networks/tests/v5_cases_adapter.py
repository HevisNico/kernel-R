"""The adapter for the independent v5 cases (tests/v5_cases, ADAPTER.md), and the generic matcher. Development only.

  python3 -B tests/v5_cases_adapter.py CASES_DIR [OUT.json]

For each case file it takes `input`, calls the implementation, and compares the returned object with `expected` by
ADAPTER.md §2 and §11. It never changes a case. Each suite calls the implementation's own functions:
- instance: eligibility_v5.xor3_eligibility, arrival_bound (latches, ranges), stage_d.observed_table / compose and
  stage_d7.fields (the announced words), v5_rules.compare_round (bound (b), then the words);
- grid: arrival_bound.arrival_rel; letter: eligibility_v5.letters_over_seps;
- noise: v5_rules.noise_table; launch: launch_v5.decide (v5_rules.start_decision, as the running loop calls it);
  disk: launch_v5.disk_gate (v5_rules.disk_decision, as the running loop calls it);
- seed_move: dev/campaign_v5/move_plan_dev.move_plan (not used in v5, not frozen); duplicate: v5_rules.duplicate_check;
- measures: report_v5.measures; verdict: v5_rules.verdict_table; probe: launch_v5.probe_core.
Prints one line per case (PASS / FAIL with the first differences) and a summary; exit 1 if any case fails.
"""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import arrival_bound as A  # noqa: E402
import eligibility_v5 as E  # noqa: E402
import launch_v5  # noqa: E402
import report_v5  # noqa: E402
import spec as specmod  # noqa: E402
import stage_d  # noqa: E402
import stage_d7  # noqa: E402
import v5_rules as V  # noqa: E402
sys.path.insert(0, str(HERE / "dev" / "campaign_v5"))
import move_plan_dev as MOVES  # noqa: E402  (not used in v5, not frozen)

SETS = {"reasons", "must_start", "must_not_start", "start", "deferred", "triggered", "mismatch",
        "publish_before_first_run"}
XOR3 = specmod.load(HERE / "specs" / "xor3.json")


# ================================================================================================ the matcher

def is_set_key(path):
    k = path[-1] if path else ""
    return k in SETS or (len(path) >= 2 and path[-2] in ("designated", "range"))


def num_eq(e, a):
    if isinstance(e, bool) or isinstance(a, bool):
        return e is a
    if isinstance(e, float) or isinstance(a, float):
        return abs(float(e) - float(a)) <= 1e-6
    return e == a


def match(exp, got, path=(), diffs=None):
    diffs = [] if diffs is None else diffs
    if isinstance(exp, dict):
        if not isinstance(got, dict):
            diffs.append(f"{'.'.join(path)}: expected a dict, got {got!r}")
            return diffs
        for k, v in exp.items():
            if k == "reasons_include":
                miss = [x for x in v if x not in (got.get("reasons") or [])]
                if miss:
                    diffs.append(f"{'.'.join(path + ('reasons',))}: missing {miss} in {got.get('reasons')}")
            elif k == "flags_include":
                miss = [x for x in v if x not in (got.get("flags") or [])]
                if miss:
                    diffs.append(f"{'.'.join(path + ('flags',))}: missing {miss} in {got.get('flags')}")
            elif k == "mismatch_include":
                miss = [x for x in v if x not in (got.get("mismatch") or [])]
                if miss:
                    diffs.append(f"{'.'.join(path + ('mismatch',))}: missing {miss}")
            elif k == "cause_nonempty":
                if v and not (isinstance(got.get("cause"), str) and got["cause"].strip()):
                    diffs.append(f"{'.'.join(path + ('cause',))}: empty")
            elif k == "excluded_include":
                for want in v:
                    if not any(not match(want, g, ()) for g in got.get("excluded") or []):
                        diffs.append(f"{'.'.join(path + ('excluded',))}: no entry matches {want}")
            elif k == "max_written_gb_at_most":
                if not (got.get("max_written_gb") is not None and got["max_written_gb"] <= v + 1e-9):
                    diffs.append(f"{'.'.join(path + ('max_written_gb',))}: {got.get('max_written_gb')} > {v}")
            elif k == "observed_letters_present":
                if v and got.get("observed_letters") is None:
                    diffs.append(f"{'.'.join(path + ('observed_letters',))}: absent")
            elif k not in got:
                diffs.append(f"{'.'.join(path + (k,))}: absent")
            else:
                match(v, got[k], path + (k,), diffs)
    elif isinstance(exp, list):
        if not isinstance(got, list):
            diffs.append(f"{'.'.join(path)}: expected a list, got {got!r}")
        elif is_set_key(path):
            if path[-2:-1] == ("range",) and got != sorted(got):
                diffs.append(f"{'.'.join(path)}: range not sorted ascending: {got}")
            key = lambda x: json.dumps(x, sort_keys=True)
            if sorted(map(key, exp)) != sorted(map(key, got)) or len(set(map(key, got))) != len(got):
                diffs.append(f"{'.'.join(path)}: expected the set {exp}, got {got}")
        elif len(exp) != len(got):
            diffs.append(f"{'.'.join(path)}: expected {len(exp)} items {exp}, got {len(got)} {got}")
        else:
            for k, (e, g) in enumerate(zip(exp, got)):
                match(e, g, path + (str(k),), diffs)
    elif exp is None:
        if got is not None:
            diffs.append(f"{'.'.join(path)}: expected null, got {got!r}")
    elif isinstance(exp, (int, float)) and not isinstance(exp, bool):
        if not isinstance(got, (int, float)) or isinstance(got, bool) or not num_eq(exp, got):
            diffs.append(f"{'.'.join(path)}: expected {exp!r}, got {got!r}")
    elif exp != got:
        diffs.append(f"{'.'.join(path)}: expected {exp!r}, got {got!r}")
    return diffs


# ================================================================================================ the suites

def suite_instance(i):
    rec, gate = i["record"], i["inverter_gate"]
    tables = {c: stage_d.observed_table(rec, c) for c in ("c1_0", "c1_1", "c2_0", "c3_0")}
    cells_bits, _ = stage_d.compose(XOR3, tables)
    pred = dict(eligible_K0=bool(gate["K0"]), prediction=dict(words=rec["words"], cells=cells_bits))
    el = E.xor3_eligibility(rec, pred, gate)
    L = el["latches"]
    rg = A.first_layer_ranges(XOR3, L)
    rng = {c: rg[c][1 if c == "c1_0" else 0] for c in ("c1_0", "c1_1")}            # the inverter port of each cell
    bound_ok = all(not r["over"] for r in el["bound_a"])
    out = dict(eligible=el["eligible"], reasons=list(el["codes"]),
               flags=["ABNORMAL_WORD"] if el["anomaly"] else [],
               cells={c: dict(measurable=v["measurable"], clause=v["ok"], reasons=list(v["codes"]),
                              flags=["ABNORMAL_WORD"] if v["anomaly"] else [], first_F_margin=v["first_F_margin_ns"],
                              lesson_min=v["lesson_min_ns"], overall_min=v["min_ns"])
                      for c, v in el["cells"].items()},
               timing=dict(L={n: float(v) for n, v in L.items()}, bound_ok=bound_ok, range=rng,
                           sep_us={c: [abs(x - V.DIRECT_NS) / 1000 for x in rng[c]] for c in rng}))
    if el["eligible"]:
        f = stage_d7.fields(XOR3, rec, pred, gate)
        out["announced"] = {k: w for c in ("c1_0", "c1_1") for k, w in f["announced"][c].items() if "/" in k}
    if i.get("observed_N0") is not None:
        sealed = dict(rec["words"], **(out.get("announced") or {}))
        status, v = V.compare_round(sealed, rng, dict(i["observed_N0"], status="finished"))
        o = dict(status=status, counted=el["eligible"] and status in ("held", "refuted"),
                 held=el["eligible"] and status == "held",
                 observed_words={k: i["observed_N0"]["words"].get(k) for k in ("1/0/0", "1/1/0")},
                 announced_words={k: (out.get("announced") or {}).get(k) for k in ("1/0/0", "1/1/0")})
        if v is not None:
            o["violation"] = v
        out["outcome"] = o
        # equivalence with the analysis's own path (arrival_bound.check_record on a noisy record built from the same
        # arrivals, with the sealed ranges as stage_d7 seals them): the premise must be judged the same way
        slots = []
        for c, idx in (("c1_0", 0), ("c1_1", 1)):
            for a in i["observed_N0"].get("arrivals", {}).get(c) or []:
                d_, v_ = a.get("direct"), a.get("inverter")
                ports = [d_, v_] if c == "c1_0" else [v_, d_]
                slots.append(dict(kind="lesson", T=0, reads=[dict(layer=1, index=idx, arrivals=ports)]))
        real = A.check_record(dict(slots=slots), rg)["premise_violated"] if slots else False
        if real != (status == "premise_violated_not_counted"):
            out["_equivalence_error"] = (f"arrival_bound.check_record says premise_violated={real}, "
                                         f"v5_rules.compare_round says {status}")
    return out


def suite_grid(i):
    return dict(arrival_rel_ns=A.arrival_rel(F(str(i["x_ns"]))))


def suite_letter(i):
    return E.letters_over_seps(i["m_ns"], i["seps_us"])


def suite_noise(i):
    out = V.noise_table(i["instances"], i["rounds"])
    # equivalence with the analysis's own path: the designation as stage_d7.fields seals it, the arrivals as
    # arrival_bound.check_record judges them, and the report counts as report_v5.noise_counts makes them
    errs, reports = [], []
    for x in i["instances"]:
        spec = specmod.load(HERE / "specs" / f"{x['tag'].lower()}.json")
        des = bool(x.get("eligible")) if x["tag"] == "XOR3" else \
            stage_d7.fields(spec, {}, dict(eligible_K0=bool(x.get("eligible_K0")), room_K3=False), None)["designated_noisy"]
        if des != (x["id"] in out["designated"]["N1"]):
            errs.append(f"{x['id']}: designation {des} by stage_d7, {x['id'] in out['designated']['N1']} by noise_table")
        sr = x.get("sealed_ranges") or {}
        rg = {"c1_0": [[V.DIRECT_NS], sr.get("c1_0")], "c1_1": [sr.get("c1_1"), [V.DIRECT_NS]]} if sr else None
        rounds = {}
        for n in ("N0", "N1", "N2", "N3"):
            o = (i["rounds"].get(n) or {}).get(x["id"])
            fin = bool(o and o.get("status") == "finished")
            inr = None
            if fin and rg:
                slots = [dict(kind="lesson", T=0, reads=[dict(layer=1, index=idx, arrivals=([a_.get("direct"), a_.get("inverter")]
                                                                                       if c == "c1_0" else [a_.get("inverter"), a_.get("direct")]))])
                         for c, idx in (("c1_0", 0), ("c1_1", 1)) for a_ in (o.get("arrivals") or {}).get(c) or []]
                inr = not A.check_record(dict(slots=slots), rg)["premise_violated"] if slots else None
                c_ = out["comparisons"][n].get(x["id"]) if des or n == "N0" else None
                if c_ is not None and (c_ == "premise_violated_not_counted") != (inr is False):
                    errs.append(f"{x['id']} {n}: check_record in_range={inr}, noise_table {c_}")
            rounds[n] = dict(finished=fin, compared=fin, arrivals_in_range=inr)
        reports.append(dict(instance=x["id"], seed=x["seed"], designated_noisy=des, rounds=rounds))
    nc = report_v5.noise_counts(reports)
    for n in ("N1", "N2", "N3"):
        a_, b_ = nc[n], out["report"][n]
        if (a_["designated"], a_["finished"], a_["compared"]) != (b_["designated"], b_["finished"], b_["compared"]):
            errs.append(f"{n}: report_v5.noise_counts {a_['designated'], a_['finished'], a_['compared']}, "
                        f"noise_table {b_['designated'], b_['finished'], b_['compared']}")
    if errs:
        out["_equivalence_error"] = "; ".join(errs)
    return out


def suite_launch(i):
    start = launch_v5.decide(i["machine"], i["free_cores"], i["jobs"])
    kind = {j["id"]: j["kind"] for j in i["jobs"]}
    tag = {j["id"]: j["tag"] for j in i["jobs"]}
    ck, ct = {}, {}
    for s in start:
        k = "noisy" if kind[s] in V.NOISY else kind[s]
        ck[k] = ck.get(k, 0) + 1
        ct[tag[s]] = ct.get(tag[s], 0) + 1
    return dict(start=start, start_count=len(start), start_count_kind=ck, start_count_tag=ct)


def launch_assertions(exp, got):
    """The launch suite's own assertion keys (ADAPTER.md §7)."""
    d, st = [], got["start"]
    for x in exp.get("must_start", []):
        if x not in st:
            d.append(f"must_start: {x} not in {st}")
    for x in exp.get("must_not_start", []):
        if x in st:
            d.append(f"must_not_start: {x} in {st}")
    if "start_count" in exp and exp["start_count"] != got["start_count"]:
        d.append(f"start_count: expected {exp['start_count']}, got {got['start_count']} ({st})")
    for a, b in exp.get("before", []):
        # before(a, b): if b starts in this decision, a starts too, no later than b (core priority)
        if b in st and (a not in st or st.index(a) > st.index(b)):
            d.append(f"before: {a} before {b}, got {st}")
    for key in ("start_count_kind", "start_count_tag"):
        for k, n in (exp.get(key) or {}).items():
            if got[key].get(k, 0) != n:
                d.append(f"{key}.{k}: expected {n}, got {got[key].get(k, 0)} ({st})")
    return d


def suite_disk(i):
    return launch_v5.disk_gate(i["allowance_gb"], i["estimated_peak_gb"], i["free_gb"], i["largest_noisy_raw_gb"],
                               i["candidates"], 20.0)


def suite_seed_move(i):
    return MOVES.move_plan(i["now_min"], i["check_interval_min"], i["machine_order"], i["machines"], i["seeds"])


def suite_duplicate(i):
    out = V.duplicate_check(i["seal_path"], i["origin_log"], i["history"], i["fetch_tip"], i["fetched_seal_sha256"])
    # equivalence with the campaign's own path: the case's history replayed as a real git branch (SEALS.txt, one line
    # "<instance> <seal sha256>" per seal), and campaign.probe's introducing commit mapped back to the case's ids
    import subprocess
    import tempfile
    import campaign as CP
    inst = Path(i["seal_path"]).parent.name
    with tempfile.TemporaryDirectory() as g:
        run = lambda *a, **k: subprocess.run(["git", "-C", g, *a], capture_output=True, text=True, check=True, **k)
        run("init", "-q", "-b", "seals")
        env = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t.invalid", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t.invalid")
        import os
        env = dict(os.environ, **env)
        seals, real = {}, {}
        for h in i["history"]:
            for path, sha in h["changes"].items():
                seals[Path(path).parent.name] = sha
            (Path(g) / "SEALS.txt").write_text("".join(f"{k} {v}\n" for k, v in seals.items()))
            run("add", "SEALS.txt")
            run("commit", "-q", "-m", h["commit"][:8], env=env)
            real[run("rev-parse", "HEAD").stdout.strip()] = h["commit"]
            if h["commit"] == i["fetch_tip"]:
                break
        tip, line, intro = CP.probe(g, "seals", inst)
        if line is not None and line.split()[1] == i["fetched_seal_sha256"] and real.get(intro) != out["introduced_commit"]:
            out["_equivalence_error"] = (f"campaign.probe gives introducing commit {real.get(intro)}, "
                                         f"v5_rules.introducing_commit {out['introduced_commit']}")
    return out


def suite_measures(i):
    reports = []
    for x in i["instances"]:
        targeted = [r for r in x["protocol_reads"] if r["layer"] == 1 and r["cell"] in ("c1_0", "c1_1")
                    and r["ports"] == 2 and r["slot_kind"] in ("lesson", "test")]
        sealed = x.get("sealed_letters")
        failed = x["stage"] == "failed_before_seal"
        tg = []
        for r in targeted:
            if failed:
                ann, cause = None, report_v5.FAILURE
            elif not x.get("eligible") or sealed is None:
                ann, cause = None, report_v5.ABSTAIN
            else:
                ann, cause = sealed.get(r["read"]), None
            tg.append(dict(kind="read", cell=r["cell"], pattern=r["read"], sealed=(sealed or {}).get(r["read"]),
                           announced=ann, cause=cause))
        obs = x.get("observed_letters")
        n0 = dict(finished=obs is not None)
        if obs is not None:
            n0["announced"] = [dict(kind="read", cell=t["cell"], pattern=t["pattern"], observed=obs[t["pattern"]],
                                    announced=t["announced"]) for t in tg if t["pattern"] in obs]
        reports.append(dict(instance=x["id"], tag=x["tag"], seed=None, eligible=x.get("eligible"), targeted=tg,
                            rounds=dict(N0=n0), premise=x.get("premise_violation"), observed_letters=obs))
    m = report_v5.measures(reports)
    h, Fo, So = m["headline"], m["F_letters_only"], m["s_letters_only"]
    pn = h["per_network"]
    cat = {iid: c for c in ("agreeing", "disagreeing", "incompletely_verified") for iid in pn["lists"][c]}
    no_pred = [r for r in reports if r["instance"] in pn["lists"]["entirely_in_abstention"]
               + pn["lists"]["no_prediction_because_of_a_failure"]]
    return dict(
        targeted_reads=h["coverage"]["den"], issued=dict(all=h["coverage"]["num"], F=Fo["coverage"]["num"],
                                                         s=So["coverage"]["num"]),
        coverage=dict(numerator=h["coverage"]["num"], denominator=h["coverage"]["den"]),
        no_prediction_causes=dict(abstention_by_rule=h["coverage_detail"]["abstention_by_the_rule"],
                                  failure=h["coverage_detail"]["no_prediction_produced_because_of_a_failure"]),
        accuracy={k: dict(correct=v["accuracy"]["num"], verified=v["accuracy"]["den"]) for k, v in
                  (("all", h), ("F", Fo), ("s", So))},
        issued_unverified=dict(all=h["issued_not_verified"], F=Fo["issued_not_verified"], s=So["issued_not_verified"]),
        networks=dict(with_prediction=pn["denominator_networks_with_a_prediction"],
                      # ADAPTER.md: all_abstention counts the networks without any prediction, whatever the cause
                      all_abstention=h["networks_entirely_in_abstention"]
                      + h["networks_with_no_prediction_because_of_a_failure"], agreeing=pn["agreeing"]["num"],
                      disagreeing=pn["disagreeing"]["num"], incompletely_verified=pn["incompletely_verified"]["num"]),
        network_category=cat,
        networks_without_prediction_by_cause=dict(
            abstention_by_rule=sum(1 for r in no_pred if any(t["cause"] == report_v5.ABSTAIN for t in r["targeted"])),
            failure=sum(1 for r in no_pred if all(t["cause"] == report_v5.FAILURE for t in r["targeted"]))),
        premise_violated=[dict(r["premise"], id=r["instance"], observed_letters=r["observed_letters"])
                          for r in reports if r.get("premise")])


def suite_verdict(i):
    return V.verdict_table(i["instances"])


def suite_probe(i):
    free = i.get("simulated_free_gb")

    def write(k):
        if free is not None and k + 1 > free:
            raise OSError(28, "No space left on device (simulated)")
    r = launch_v5.probe_core(i.get("cap_gb"), i.get("test_session_flag"), write)
    return dict(refused=r["refused"], reason=r["reason"], max_written_gb=r["max_written_gb"])


SUITES = dict(instance=suite_instance, grid=suite_grid, letter=suite_letter, noise=suite_noise, launch=suite_launch,
              disk=suite_disk, seed_move=suite_seed_move, duplicate=suite_duplicate, measures=suite_measures,
              verdict=suite_verdict, probe=suite_probe)
LAUNCH_KEYS = ("must_start", "must_not_start", "start_count", "before", "start_count_kind", "start_count_tag")


def run_case(case):
    got = SUITES[case["suite"]](case["input"])
    exp = dict(case["expected"])
    diffs = []
    if case["suite"] == "launch":
        diffs += launch_assertions({k: exp.pop(k) for k in LAUNCH_KEYS if k in exp}, got)
    if "published_first" in exp:                      # ADAPTER.md K: `published` starts with exactly these ids
        want = exp.pop("published_first")
        if got.get("published", [])[:len(want)] != want:
            diffs.append(f"published_first: expected {want} first, got {got.get('published')}")
    diffs += match(exp, got)
    if isinstance(got, dict) and got.get("_equivalence_error"):
        diffs.append("equivalence: " + got["_equivalence_error"])
    return diffs, got


def main(d, out=None):
    rows = []
    for f in sorted(Path(d).glob("*.json")):
        case = json.loads(f.read_text())
        assert case["id"] == f.stem, f
        try:
            diffs, got = run_case(case)
        except Exception as e:                      # an implementation error is a failing case, reported as such
            diffs, got = [f"ERROR {type(e).__name__}: {e}"], None
        rows.append(dict(id=case["id"], suite=case["suite"], interpretation=case.get("interpretation") is not None,
                         ok=not diffs, diffs=diffs))
        print(("PASS " if not diffs else "FAIL ") + case["id"] + ("" if not diffs else "  " + " | ".join(diffs)[:400]))
    n = sum(r["ok"] for r in rows)
    print(f"{n} of {len(rows)} cases pass")
    if out:
        Path(out).write_text(json.dumps(dict(passed=n, total=len(rows), cases=rows), indent=1) + "\n")
    return n == len(rows)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    sys.exit(0 if main(*sys.argv[1:]) else 1)
