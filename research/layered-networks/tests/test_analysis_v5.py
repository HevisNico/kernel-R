"""Tests of analysis_v5.py's two layers (no root, no simulation). Run: python3 -B tests/test_analysis_v5.py"""
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import analysis_v5 as V  # noqa: E402


class FakeRoot:
    def __init__(self, path):
        self.path = Path(path)

    def exists(self, rel):
        return (self.path / rel).is_file()

    def json(self, rel):
        return json.loads((self.path / rel).read_text()) if self.exists(rel) else None

    def file(self, rel):
        return self.path / rel


def inst(root, name, eligible, outside=False):
    d = Path(root) / name
    (d / "seal").mkdir(parents=True)
    (d / "N0").mkdir()
    tag, seed = name.split("_")
    rg = {"c1_0": [[11200], [12800]], "c1_1": [[12800], [11200]]}
    pred = dict(tag=tag, seed=int(seed), prediction=dict(words={"1/0/0": "sF"}),
                v5=dict(eligibility=dict(eligible=eligible, why=[] if eligible else ["c1_0: minimum F margin 9 ns < 1580"]),
                        designated_noisy=eligible, arrival_ranges=dict(cells=rg),
                        announced={"c1_0": {"1/0/0": "sF"}} if eligible else None))
    (d / "seal" / f"{name}.json").write_text(json.dumps(pred))
    T = 100
    rec = dict(lessons=[dict(layer=1, cell=0, group=0, round=0, slot=0)],
               slots=[dict(kind="lesson", T=T, reads=[dict(layer=1, index=0, arrivals=[T + 11200, T + (13200 if outside else 12800)],
                                                            emission=None)])])
    (d / "N0" / "noisy_record.json").write_text(json.dumps(rec))
    (d / "status.json").write_text(json.dumps(dict(steps={"N0": dict(status="done"), "C0": dict(status="done")})))


def test_layer_v5_and_counts():
    with tempfile.TemporaryDirectory() as t:
        for n, e, o in (("XOR3_1", True, False), ("XOR3_2", True, True), ("XOR3_3", False, False)):
            inst(t, n, e, o)
        rows = [dict(machine="K01", instance=n, group="XOR3", seed=int(n[-1]), K0=dict(counted=True, refuted=False),
                     K3=dict(counted=True, refuted=False)) for n in ("XOR3_1", "XOR3_2", "XOR3_3")]
        res = dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[])
        res = V.layer_v5(res, {"K01": dict(R=FakeRoot(t))})
        res = V.layer_counts_v5(res, None)
        c = res["counts"]["XOR3"]["K0"]
        assert c["held"]["list"] == ["XOR3_1"]
        assert c["premise_violated"]["list"][0]["instance"] == "XOR3_2"
        assert c["not_eligible_v5"]["list"][0]["instance"] == "XOR3_3"
        assert res["counts"]["XOR3"]["K3"]["counted"] == 0 and "not counted in v5" in res["groups"]["XOR3"]["K3"]["verdict"]
        assert res["groups"]["XOR3"]["K0"]["verdict"] == "held on one instance"
        assert res["noise_v5"]["N1"]["designated"] == 2
        assert not res.get("machines_attention")          # XOR3_2's word agrees: no top-level flag


def test_premise_violated_with_a_differing_word_is_flagged_at_the_top():
    with tempfile.TemporaryDirectory() as t:
        inst(t, "XOR3_7", True, outside=True)
        rec = json.loads((Path(t) / "XOR3_7" / "N0" / "noisy_record.json").read_text())
        rec["slots"][0]["reads"][0]["emission"] = 5           # observed F where the seal says s
        (Path(t) / "XOR3_7" / "N0" / "noisy_record.json").write_text(json.dumps(rec))
        rows = [dict(machine="K02", instance="XOR3_7", group="XOR3", seed=7, K0=dict(counted=True, refuted=True))]
        res = V.layer_v5(dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[]),
                         {"K02": dict(R=FakeRoot(t))})
        assert res["instances"][0]["K0"] == dict(counted=False, premise_violated=True)
        assert any(m.startswith("PREMISE VIOLATED WITH A DIFFERING WORD: XOR3_7") for m in res["machines_attention"])


def test_thresholds_and_driver():
    assert V.THRESHOLDS_V5 == dict(NOT1=30, ANDOR3=20, XOR3=20) and V.DRAW_SIZES_V5 == dict(NOT1=60, ANDOR3=32, XOR3=53)
    d = V.V5_DRIVER()
    assert d["driver"] == "launch_v5" and d["driver_sha256"] != d["steps_provider_sha256"]



def test_check_draw_uses_the_v5_sizes():
    seen = {}

    def fake(kw, mode, outdir, tree_commit=None, **k):
        seen[mode] = dict(V.A.DRAW_SIZES if mode == "campaign" else V.A.DRAW_SIZES_REHEARSAL)
        return "ok"
    real = V.A.check_draw
    V.A.check_draw = fake
    try:
        assert V.check_draw({}, "campaign", None) == "ok" and V.check_draw({}, "rehearsal", None) == "ok"
    finally:
        V.A.check_draw = real
    assert seen == dict(campaign=dict(NOT1=60, ANDOR3=32, XOR3=53), rehearsal=dict(NOT1=6, ANDOR3=6, XOR3=32)), seen
    assert V.A.DRAW_SIZES == dict(NOT1=60, ANDOR3=32, XOR3=37), "analysis.py's own pins are restored"


def test_rehearsal_plans_main_20_and_wave_12():
    import random
    r = random.Random(7)
    s = r.sample(range(10000, 100000), 44)
    draw = dict(groups=dict(NOT1=s[:6], ANDOR3=s[6:12], XOR3=s[12:44]))
    main, wave, _ = V.expected_plans_v5(draw, "rehearsal")
    x3 = lambda ps: sorted(x for p in ps.values() for x in (p["groups"].get("XOR3") or {}).get("seeds", []))
    assert sorted(main) == [f"K{k:02d}" for k in range(1, 13)] and sorted(wave) == [f"W{k:02d}" for k in range(1, 13)]
    assert x3(main) == sorted(s[12:32]) and x3(wave) == sorted(s[32:44])
    assert sum(len(g["seeds"]) for p in main.values() for k, g in p["groups"].items() if k != "XOR3") == 12
    e, w, _ = V.expected_plans_v5(dict(groups=dict(NOT1=s[:6], ANDOR3=s[6:12], XOR3=s[12:44])), "campaign")
    assert w == {} and len(e) == 12

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
