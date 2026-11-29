"""The K3 level of plan v5 (decision of 2026-11-29): R1 per noisy round, R2 for rehearsal 2, the K3 group verdict to the
object RESULTS.json is written from, and the declared K3 sizes. No root, no simulation.
Run: python3 -B tests/test_k3_v5.py"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))
import analysis_v5 as V  # noqa: E402
import v5_rules as R  # noqa: E402
import test_analysis_v5 as T  # noqa: E402

FIN = lambda c="held", out=False: dict(status="finished", out_of_range=out, comparison=c)


def test_r1_every_branch_of_one_round_and_of_an_instance():
    assert R.k3_round(None) == "not_completed"
    assert R.k3_round(FIN()) == "held" and R.k3_round(FIN("refuted")) == "refuted"
    assert R.k3_round(FIN("refuted", out=True)) == "out_of_range"                  # letters not judged
    assert R.k3_round(dict(status="stopped_by_check", out_of_range=False)) == "refuted"
    assert R.k3_round(dict(status="stopped_by_check", out_of_range=True)) == "out_of_range"
    assert R.k3_round(dict(status="failed_to_finish")) == "not_completed"
    w = lambda **rs: R.k3_instance(rs)[0]
    assert w(N1=FIN(), N2=FIN(), N3=FIN()) == "held"
    assert w(N1=FIN(), N2=FIN("refuted"), N3=FIN(out=True)) == "refuted"            # refuted in one, out in another
    assert w(N1=FIN(out=True), N2=FIN("refuted"), N3=None) == "refuted"
    assert w(N1=FIN(), N2=dict(status="stopped_by_check"), N3=FIN(out=True)) == "refuted"
    assert w(N1=FIN("refuted", out=True), N2=FIN(), N3=FIN()) == "premise_violated"
    assert w(N1=FIN(out=True), N2=FIN(), N3=None) == "premise_violated"               # out of range before missing
    assert w(N1=FIN(), N2=FIN(), N3=None) == "not_completed"


def test_r1_table_threshold_and_publication_order():
    held = lambda i: dict(id=f"XOR3_{i}", tag="XOR3", room_K3=True, eligible_before_N=True,
                          rounds=dict(N1=FIN(), N2=FIN(), N3=FIN()))
    vt = R.verdict_table_k3([held(i) for i in range(5)])
    assert vt["per_tag"]["XOR3"] == dict(counted=5, held=5, refuted=0, verdict="held"), vt
    vt = R.verdict_table_k3([held(i) for i in range(4)])
    assert vt["per_tag"]["XOR3"]["verdict"] == "below_threshold"
    pv = dict(held(9), rounds=dict(N1=FIN(out=True), N2=FIN(), N3=FIN()))
    noroom = dict(held(8), room_K3=False)
    inel = dict(held(7), eligible_before_N=False)
    vt = R.verdict_table_k3([held(0), noroom, inel, pv])
    assert vt["published"][0] == "XOR3_9" and vt["per_tag"]["XOR3"]["counted"] == 1
    assert {x["id"]: x["cause"] for x in vt["excluded"]} == dict(XOR3_8="no_room", XOR3_7="not_eligible",
                                                               XOR3_9="premise_violated")
    vt = R.verdict_table_k3([held(i) for i in range(6)] + [dict(held(6), rounds=dict(N1=FIN(), N2=FIN("refuted"), N3=FIN()))])
    assert vt["per_tag"]["XOR3"]["verdict"] == "refuted"


def test_r2_the_wave_trigger_and_not_conclusive():
    s = lambda i, e=True, r=True: dict(index=i, eligible=e, room_K3=r)
    two = [s(1), s(2), s(3, r=False), s(4, e=False)] + [s(i, r=False) for i in range(5, 21)]
    x = R.rehearsal2_k3(two, wave_ran=False)
    assert x["first_20"] == 2 and x["wave_required_by_K3"] and not x["conclusive_K3"]
    assert x["verdict"] == "not conclusive for XOR3 under noise"
    x = R.rehearsal2_k3(two + [s(21), s(22, r=False)] + [s(i, r=False) for i in range(23, 33)], wave_ran=True)
    assert x["first_20"] == 2 and x["wave_required_by_K3"] and x["total"] == 3 and x["conclusive_K3"] and x["verdict"] is None
    three = [s(1), s(2), s(20)] + [s(i, r=False) for i in range(3, 20)] + [s(25)]
    x = R.rehearsal2_k3(three, wave_ran=False)
    assert x["first_20"] == 3 and not x["wave_required_by_K3"] and x["total"] == 3   # index 25 is not read without a wave


def k3_inst(t, name, rounds, eligible=True):
    """A sealed instance with its N0..N3 records. ROUNDS: {n: "in" | "out" | None}: a round's one targeted arrival in
    or out of its sealed range, or no record at all."""
    T.inst(t, name, eligible)
    d = Path(t) / name
    rec = json.loads((d / "N0" / "noisy_record.json").read_text())
    steps = {"N0": dict(status="done"), "C0": dict(status="done")}
    for n, where in rounds.items():
        if where is None:
            steps[f"N{n}"] = dict(status="timeout", why="time limit")
            continue
        (d / f"N{n}").mkdir()
        r = json.loads(json.dumps(rec))
        r["slots"][0]["reads"][0]["arrivals"][1] = 100 + (13200 if where == "out" else 12800)
        (d / f"N{n}" / "noisy_record.json").write_text(json.dumps(r))
        steps[f"N{n}"], steps[f"C{n}"] = dict(status="done"), dict(status="done")
    (d / "status.json").write_text(json.dumps(dict(steps=steps)))


def k3_row(name, verdicts, room=True, machine="K01"):
    """analysis.py's row: comparisons C0..C3 ("agrees", "refuted", "stop" or None) and its K3 count (room_K3 from
    the seal: refuted if a round refutes or stopped, held if every round completed, else not counted)."""
    comps = dict(C0=dict(verdict="agrees"))
    for n, v in verdicts.items():
        comps[f"C{n}"] = (None if v is None else dict(run_kind="noisy", verdict=None, stopped_by_own_check=True,
                                                     why="stopped") if v == "stop" else dict(run_kind="noisy", verdict=v))
    if not room:
        k3 = dict(counted=False)
    elif any(v in ("refuted", "stop") for v in verdicts.values()):
        k3 = dict(counted=True, refuted=True, **({} if "refuted" in verdicts.values() else dict(stopped_by_own_check=True)))
    elif all(v is not None for v in verdicts.values()):
        k3 = dict(counted=True, refuted=False)
    else:
        k3 = dict(counted=False)
    return dict(machine=machine, instance=name, group="XOR3", seed=int(name.split("_")[1]),
                K0=dict(counted=True, refuted=False), K3=k3, stage_d=dict(room_K3=room), comparisons=comps)


def run(t, rows):
    res = V.layer_v5(dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[], thresholds=T.TH),
                     {"K01": dict(R=T.FakeRoot(t))})
    res = V.layer_counts_v5(res, None)
    return json.loads(V.canon(res))                     # the object main writes as RESULTS.json (canon, then read)


def test_r1_in_the_analysis_every_branch_to_the_counts_and_the_group():
    cases = [  # name, dates per round, analysis.py's comparisons, expected K3 row
        ("XOR3_1", {1: "in", 2: "in", 3: "in"}, {1: "agrees", 2: "agrees", 3: "agrees"}, dict(counted=True, refuted=False)),
        ("XOR3_2", {1: "in", 2: "in", 3: "out"}, {1: "agrees", 2: "refuted", 3: "agrees"},
         dict(counted=True, refuted=True, rounds_out_of_range=["N3"])),
        ("XOR3_3", {1: "out", 2: "in", 3: "in"}, {1: "agrees", 2: "agrees", 3: "agrees"},
         dict(counted=False, premise_violated=True, rounds_out_of_range=["N1"])),
        ("XOR3_4", {1: "out", 2: "in", 3: "in"}, {1: "refuted", 2: "agrees", 3: "agrees"},
         dict(counted=False, premise_violated=True, rounds_out_of_range=["N1"])),       # its letters not judged
        ("XOR3_5", {1: "in", 2: "in", 3: None}, {1: "agrees", 2: "agrees", 3: None}, dict(counted=False)),
        ("XOR3_6", {1: "in", 2: "in", 3: "in"}, {1: "agrees", 2: "stop", 3: "agrees"},
         dict(counted=True, refuted=True, stopped_by_own_check=True)),
    ]
    with tempfile.TemporaryDirectory() as t:
        for n, dates, _, _ in cases:
            k3_inst(t, n, dates)
        k3_inst(t, "XOR3_7", {1: "in", 2: "in", 3: "in"})                              # no room: observed only
        k3_inst(t, "XOR3_8", {1: "in", 2: "in", 3: "in"}, eligible=False)              # room, but v5 ineligible
        rows = [k3_row(n, v) for n, _, v, _ in cases] + [k3_row("XOR3_7", {1: "agrees", 2: "agrees", 3: "agrees"}, room=False),
                                                          k3_row("XOR3_8", {1: "agrees", 2: "agrees", 3: "agrees"})]
        res = run(t, rows)
        got = {r["instance"]: r["K3"] for r in res["instances"]}
        for n, _, _, want in cases:
            assert got[n] == want, (n, got[n], want)
        assert got["XOR3_7"] == dict(counted=False) and got["XOR3_8"] == dict(counted=False, not_eligible_v5=True)
        c = res["counts"]["XOR3"]["K3"]
        assert c["held"]["list"] == ["XOR3_1"] and c["refuted"]["list"] == ["XOR3_2"], c
        assert [x["instance"] for x in c["refuted_stopped_by_own_check"]["list"]] == ["XOR3_6"]
        assert [x["instance"] for x in c["premise_violated"]["list"]] == ["XOR3_3", "XOR3_4"]
        assert c["premise_violated"]["list"][0]["rounds_out_of_range"] == ["N1"] and c["premise_violated"]["list"][0]["outside"]["N1"]
        assert c["not_eligible_v5"]["list"][0]["instance"] == "XOR3_8" and c["counted"] == 3
        g = res["groups"]["XOR3"]["K3"]
        assert g["verdict"] == "refuted" and g["refuted_instances"] == ["XOR3_2", "XOR3_6"] and g["threshold"] == 5, g
        assert res["family"]["K3"] == "refuted"
        top = res["machines_attention"]
        assert any(m.startswith("REFUTED AT K3 WITH A ROUND OUT OF RANGE: XOR3_2") for m in top), top
        assert sum(m.startswith("PREMISE VIOLATED AT K3: XOR3_") for m in top) == 2, top
        vt = res["verdict_v5_K3"]
        assert vt["per_tag"]["XOR3"] == dict(counted=3, held=1, refuted=2, verdict="refuted"), vt
        assert vt["published"][:2] == ["XOR3_3", "XOR3_4"]
        assert res["instances"][1]["v5"]["enters_refutation_count_K3"] is True
        assert res["instances"][2]["v5"]["enters_refutation_count_K3"] is False
        assert res["groups"]["XOR3"]["K0"]["counted"] == 8 - 1                          # K0 counted apart: XOR3_8 not


def test_a_k3_group_established_at_five_and_not_at_four():
    with tempfile.TemporaryDirectory() as t:
        names = [f"XOR3_{i}" for i in range(11, 16)]
        for n in names:
            k3_inst(t, n, {1: "in", 2: "in", 3: "in"})
        ok = {1: "agrees", 2: "agrees", 3: "agrees"}
        res = run(t, [k3_row(n, ok) for n in names])
        assert res["groups"]["XOR3"]["K3"]["verdict"] == "established", res["groups"]["XOR3"]["K3"]
        assert res["counts"]["XOR3"]["K3"]["counted"] == 5 and res["verdict_v5_K3"]["per_tag"]["XOR3"]["verdict"] == "held"
    with tempfile.TemporaryDirectory() as t:
        for n in names[:4]:
            k3_inst(t, n, {1: "in", 2: "in", 3: "in"})
        res = run(t, [k3_row(n, ok) for n in names[:4]])
        assert res["groups"]["XOR3"]["K3"]["verdict"] == "held on 4 instances, not established"


def test_a_row_that_disagrees_with_the_rule_is_refused():
    with tempfile.TemporaryDirectory() as t:
        k3_inst(t, "XOR3_21", {1: "in", 2: "in", 3: None})
        row = k3_row("XOR3_21", {1: "agrees", 2: "agrees", 3: None})
        row["K3"] = dict(counted=True, refuted=False)          # held although N3 never ran: not analysis.py's row
        try:
            run(t, [row])
            raise AssertionError("expected a refusal")
        except SystemExit as e:
            assert "verdict_table_k3" in str(e), str(e)


def test_the_k3_thresholds_are_read_and_checked():
    with tempfile.TemporaryDirectory() as t:
        k3_inst(t, "XOR3_31", {1: "in", 2: "in", 3: "in"})
        rows = [k3_row("XOR3_31", {1: "agrees", 2: "agrees", 3: "agrees"})]
        bad = dict(T.TH, K3=dict(NOT1=5, ANDOR3=5, XOR3=4))
        try:
            V.layer_v5(dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[], thresholds=bad),
                       {"K01": dict(R=T.FakeRoot(t))})
            raise AssertionError("expected a refusal")
        except SystemExit as e:
            assert "thresholds.json K3 XOR3 is 4" in str(e), str(e)


def test_the_declared_k3_sizes():
    """k3_sizes_v5.py on a listing with the lot's counts (NOT1 5/8, ANDOR3 3/24, XOR3 6/24 with room, all six
    v5-eligible): the declared figures of the draft."""
    rows, seed = [], 1000
    for tag, n, k in (("NOT1", 8, 5), ("ANDOR3", 24, 3), ("XOR3", 24, 6)):
        for i in range(n):
            seed += 1
            rows.append(f"K01 {tag}_{seed} True {'True' if i < k else 'False'}")
    xor = [r.split()[1].split("_")[1] for r in rows if r.split()[1].startswith("XOR3") and r.split()[3] == "True"]
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "LIST.txt"
        f.write_text("\n".join(rows) + "\n")
        p = subprocess.run([sys.executable, "-B", str(HERE / "dev" / "campaign_v5" / "k3_sizes_v5.py"), str(f),
                            ",".join(xor)], capture_output=True, text=True, check=True)
    d = json.loads(p.stdout)
    assert d["ANDOR3"]["N3"] == 98 and d["ANDOR3"]["K3_expected_established"] is False
    assert d["XOR3"]["expected_counted"] == [13.2, 7.2] and d["XOR3"]["P_fewer_than_5"] == [0.0011, 0.1394], d["XOR3"]
    assert d["XOR3"]["rehearsal2"]["P_wave_runs_fewer_than_3_of_20"] == [0.0913, 0.4801]
    assert d["NOT1"]["expected_counted"] == [37.5, 20.9]


def test_the_three_arrival_counters_sum_to_the_rounds_designated():
    """The noise report, now official: a partial noisy round whose recorded arrivals are all in range ("not verified")
    is counted as not verified, so in range + outside + not verified = the XOR3 rounds designated."""
    import report_v5 as RV
    rep = lambda n, v: dict(instance=f"XOR3_{n}", tag="XOR3", seed=n, designated_noisy=True,
                            rounds={k: dict(finished=v is True, compared=v is True, arrivals_in_range=v)
                                    for k in ("N1", "N2", "N3")})
    c = RV.noise_counts([rep(1, True), rep(2, RV.NOT_VERIFIED), rep(3, None), rep(4, False)])["N1"]
    assert (c["arrivals_in_range"], c["arrivals_outside"], c["arrivals_not_verified"]) == (1, 1, 2), c
    assert c["arrivals_in_range"] + c["arrivals_outside"] + c["arrivals_not_verified"] == c["designated"] == 4


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
