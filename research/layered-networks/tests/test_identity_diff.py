"""The closed criterion of dev/campaign_v5/identity_diff.py, on two small synthetic roots (no simulation).
Run: python3 -B tests/test_identity_diff.py"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "dev" / "campaign_v5"))
import identity_diff as I  # noqa: E402
import stage_d  # noqa: E402

N = "NOT1_6213"


def w(root, rel, obj):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(root, label, t, b_side):
    """One root as a driver leaves it, reduced to the files the criterion names."""
    r = Path(root)
    w(r, f"{N}/deck.spice", "* deck\nX1 a b c\n")
    rec = dict(status="done", slots=[1, 2], cost=dict(cpu_s=t), scans=dict(wall_s=t, n=3))
    w(r, f"{N}/D/record.json", rec)
    pred = dict(tag="NOT1", seed=6213, words={"1/0/0": "sF"}, env_sha256=hashlib.sha256(label.encode()).hexdigest(),
                inverter_gate=dict(source=dict(sha256=hashlib.sha256((label + "g").encode()).hexdigest())),
                record_core_sha256=hashlib.sha256(stage_d.canon(stage_d.record_core(rec))).hexdigest(),
                code={"stage_d6.py": "x"})
    w(r, f"{N}/D/prediction.json", pred)
    w(r, f"{N}/inv/n0/runs/6213/R1_absent/trace.txt", "0 1\n1 2\n")
    w(r, f"{N}/inv/n0/runs/6213/R1_absent/ngspice.log",
      f"Circuit: x\nReference value :  1.0{t}e-09\nwarning: none\n")
    log = r / f"{N}/inv/n0/runs/6213/R1_absent/ngspice.log"
    w(r, f"{N}/inv/n0/runs/6213/MEASURE.json", dict(latch_ns=[812, 900], machine_s=t, ngspice_log_sha256=sha(log)))
    w(r, f"{N}/inv/inverter_gate.json", dict(ok=True, latch_ns=[812], deck=f"{root}/{N}/deck.spice", started=f"2026-11-29T1{t}:00:00Z",
                                            measure_sha256=sha(r / f"{N}/inv/n0/runs/6213/MEASURE.json")))
    w(r, f"{N}/N0/input.spice", "* N0\nV1 a 0 1\n")
    w(r, f"{N}/N0/noisy_record.json", dict(slots=[1], seal_log=dict(commit=label * 4), cost=dict(cpu_s=t)))
    w(r, f"{N}/N0/comparison.json", dict(verdict="agrees", differences=[], compared=4, seal_commit=label * 4))
    w(r, f"{N}/N0/trace.digest.json", dict(date_line=f"Date: {t}", rows=5))
    outs = {"deck.spice": sha(r / f"{N}/deck.spice"), "D/prediction.json": sha(r / f"{N}/D/prediction.json")}
    steps = {"deck": dict(status="done", started=f"t{t}", argv=[f"{root}/x"], outputs={"deck.spice": outs["deck.spice"]}),
             "D": dict(status="done", started=f"t{t}", outputs={"D/prediction.json": outs["D/prediction.json"]}),
             "N0": dict(status="done", wall_s=t), "C0": dict(status="done", cpu_s=t)}
    if b_side:
        steps["v5"] = dict(status="done")
        v5 = dict(pred, v5=dict(eligibility=dict(eligible=True)), code=dict(pred["code"], **{"stage_d7.py": "y",
                                                                                         "arrival_bound.py": "z",
                                                                                         "eligibility_v5.py": "e"}))
        w(r, f"{N}/V5/prediction.json", v5)
        w(r, f"{N}/seal/{N}.json", v5)
        w(r, "JOBS.json", [])
    else:
        w(r, f"{N}/seal/{N}.json", pred)
    w(r, f"{N}/status.json", dict(steps=steps))
    w(r, f"{N}/SHA256SUMS", "".join(f"{sha(r / N / f)}  {f}\n" for f in ("deck.spice", "D/prediction.json",
                                                                         "inv/inverter_gate.json")))
    ph = [dict(instance=N, ok=None, why=I.U_PLACEHOLDER_WHY)]
    w(r, "RESULT.json", dict(at=f"2026-11-29T1{t}:00:00Z", controls=dict(U=ph) if not b_side else dict(U=ph)))
    w(r, "RESULT_INSTANCES.json", [dict(instance=N, eligible_K0=True, room_K3=False, C0="agrees",
                                        steps={k: v["status"] for k, v in steps.items() if k != "v5"})])


def pair(d):
    A, B = Path(d) / "root_A_campaign", Path(d) / "root_B_launch_v5"
    build(A, "A", 1, False)
    build(B, "B", 2, True)
    return A, B


def test_a_clean_pair_is_explained_and_every_positive_holds():
    with tempfile.TemporaryDirectory() as d:
        A, B = pair(d)
        res = I.Compare(A, B).run()
        assert res["summary"]["unexpected"] == 0, json.dumps(res["unexpected"], default=str)[:1500]
        assert res["summary"]["semantic"] == 0, res["semantic"]
        bad = {k: v for k, v in res["positive"].items() if not v["ok"]}
        assert not bad, json.dumps(bad, default=str)[:1500]
        assert "JOBS.json" in res["only_B"] and f"{N}/V5/prediction.json" in res["only_B"]


def mutate(fn, needle):
    with tempfile.TemporaryDirectory() as d:
        A, B = pair(d)
        fn(A, B)
        res = I.Compare(A, B).run()
        txt = json.dumps(dict(u=res["unexpected"], p={k: v for k, v in res["positive"].items() if not v["ok"]},
                              s=res["semantic"]), default=str)
        assert needle in txt, (needle, txt[:800])
        return res


def test_each_departure_is_caught():
    def deck(A, B):
        (B / N / "deck.spice").write_text("* deck\nX1 a b d\n")
    r = mutate(deck, "P1 deck.spice")
    assert r["summary"]["unexpected"] >= 1
    mutate(lambda A, B: w(B, f"{N}/D/prediction.json", dict(json.loads((B / N / "D/prediction.json").read_text()),
                                                            words={"1/0/0": "ss"})), "P2")
    mutate(lambda A, B: (B / N / "inv/n0/runs/6213/R1_absent/ngspice.log").write_text(
        "Circuit: x\nReference value :  9e-09\nwarning: other\n"), "ngspice.log")      # a warning differs
    mutate(lambda A, B: (B / N / "N0/input.spice").write_text("* N0 \nV1 a 0 1\n"), "input.spice")
    mutate(lambda A, B: w(B, f"{N}/N0/comparison.json", dict(verdict="refuted", differences=[1], compared=4,
                                                            seal_commit="B" * 4)), "P7")
    mutate(lambda A, B: w(B, "STRAY.json", {}), "STRAY.json")                       # one side only, not listed
    mutate(lambda A, B: w(B, f"{N}/N0/noisy_record.json", dict(slots=[2], seal_log=dict(commit="BBBB"), cost={})), "P6")


def test_u_placeholder_only_on_a_machine_not_assigned_u():
    with tempfile.TemporaryDirectory() as d:
        A, B = pair(d)
        assert I.Compare(A, B, u_assigned=False).run()["positive"]["controls/U of A"]["ok"] is True
        assert I.Compare(A, B, u_assigned=True).run()["positive"]["controls/U of A"]["ok"] is False


def test_a_chained_hash_of_an_unexplained_file_stays_unexpected():
    def f(A, B):
        p = B / N / "inv/n0/runs/6213/MEASURE.json"
        m = json.loads(p.read_text())
        m["latch_ns"] = [812, 901]                    # MEASURE.json itself now differs in a measured value
        p.write_text(json.dumps(m, sort_keys=True))
        g = json.loads((B / N / "inv/inverter_gate.json").read_text())
        g["measure_sha256"] = sha(p)
        (B / N / "inv/inverter_gate.json").write_text(json.dumps(g, sort_keys=True))
    r = mutate(f, "MEASURE.json")
    assert f"{N}/inv/inverter_gate.json" in r["unexpected"], list(r["unexpected"])   # its hash names an unexplained file


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
