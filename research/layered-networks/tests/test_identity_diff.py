"""dev/campaign_v5/identity_diff.py on two small synthetic roots (no simulation): the blocking scientific equalities
S0-S10 and the non-blocking list. Run: python3 -B tests/test_identity_diff.py"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "dev" / "campaign_v5"))
import identity_diff as I  # noqa: E402
import stage_d  # noqa: E402

N = "NOT1_6213"
RUN = f"{N}/inv/n0/runs/6213"


def w(root, rel, obj):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=1, sort_keys=True) + "\n")


def jr(root, rel):
    return json.loads((Path(root) / rel).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(root, label, t, b_side):
    """One root as a driver leaves it, in the real shapes (times, root paths and the seal commit differ by driver)."""
    r = Path(root)
    commit = (label.lower() * 40)[:40]
    w(r, "ENV.json", dict(campaign=dict(mode="test", **(dict(driver="launch_v5", driver_sha256="d" * 64) if b_side else {}))))
    w(r, f"{N}/deck.spice", "* deck\nX1 a b c\n")
    w(r, f"{RUN}/R1_absent/trace.txt", "0 1\n1 2\n")
    w(r, f"{RUN}/R1_absent/ngspice.log", f"Circuit: x\nReference value :  1.0{t}e-09\nwarning: none\n")
    w(r, f"{RUN}/MEASURE.json", dict(latch_ns=[812, 900], measures=dict(machine_s=dict(R1_absent=t)),
                                     runs=dict(R1_absent=dict(files={"ngspice.log": sha(r / f"{RUN}/R1_absent/ngspice.log")}))))
    w(r, f"{N}/inv/inverter_gate.json", dict(deck=f"{root}/{N}/deck.spice", job_wall_s=dict(n0=t), network_op_s=t,
                                            wall_minutes=t / 60, inverters=dict(n0=dict(
                                                K0=True, machine_s=t, measure_sha256=sha(r / f"{RUN}/MEASURE.json")))))
    rec = dict(status="done", slots=[1, 2], cost=dict(cpu_s=t), scans=dict(wall_s=t, n=3))
    w(r, f"{N}/D/record.json", rec)
    w(r, f"{N}/D/kernel/K_NOT1_6213.lean", "theorem x : True := trivial\n")
    w(r, f"{N}/D/kernel/LEANCELL.json", dict(seconds_total=t, runs=[dict(prediction=f"{root}/{N}/D/prediction.json")]))
    pred = dict(tag="NOT1", seed=6213, words={"1/0/0": "sF"}, env_sha256=sha(r / "ENV.json"),
                inverter_gate=dict(source=dict(sha256=sha(r / f"{N}/inv/inverter_gate.json"))),
                record_core_sha256=hashlib.sha256(stage_d.canon(stage_d.record_core(rec))).hexdigest(),
                code={"stage_d6.py": "x"})
    w(r, f"{N}/D/prediction.json", pred)
    seal = pred
    if b_side:
        seal = dict(pred, v5=dict(eligibility=dict(eligible=True)),
                    code=dict(pred["code"], **{"stage_d7.py": "y", "arrival_bound.py": "z", "eligibility_v5.py": "e"}))
        w(r, f"{N}/V5/prediction.json", seal)
        w(r, "JOBS.json", [])
    w(r, f"{N}/seal/{N}.json", seal)
    w(r, f"{N}/N0/input.spice", "* N0\nV1 a 0 1\n")
    w(r, f"{N}/N0/noisy_record.json", dict(slots=[1], seal_log=dict(commit=commit), cost=dict(cpu_s=t)))
    w(r, f"{N}/N0/trace.digest.json", dict(date_line=f"Date: {t}", rows=5))
    w(r, f"{N}/N0/comparison.json", dict(verdict="agrees", differences=[], compared=dict(words=1),
                                        prediction_sha256=sha(r / f"{N}/seal/{N}.json"),
                                        inverter_gate=dict(sha256=sha(r / f"{N}/inv/inverter_gate.json"))))
    w(r, f"{N}/N0/extract/extract.json", dict(seal_log=dict(commit=commit), date_line=f"Date: {t}"))
    raw = b"Title: x\nDate: " + str(t).encode() + b"\nPlotname: y\n\xff\x00binary"
    (r / f"{N}/N0/extract").mkdir(parents=True, exist_ok=True)
    (r / f"{N}/N0/extract/trace.raw").write_bytes(raw)
    w(r, f"{N}/N0.log", f'{{\n "wall_s": {t},\n "status": "done"\n}}\n')
    steps = {"deck": dict(status="done", started=f"2026-11-29T1{t}:00:00Z", argv=[f"{root}/x"]),
             "D": dict(status="done", wall_s=t), "N0": dict(status="done", argv=[f"seal_log={commit}"]),
             "C0": dict(status="done", cpu_s=t)}
    if b_side:
        steps["v5"] = dict(status="done")
    w(r, f"{N}/status.json", dict(steps=steps))
    w(r, "kernel_build/KERNEL_BUILD.json", dict(built_at=f"2026-11-29T1{t}:00:00Z"))
    w(r, "kernel_build/X.olean", "olean-bytes")
    ph = [dict(instance=N, ok=None, why="U of this group runs on another machine")]
    w(r, "RESULT.json", dict(at=f"2026-11-29T1{t}:00:00Z", controls=dict(U=[] if b_side else ph)))
    w(r, "DONE", f"2026-11-29T1{t}:00:00.000000Z test\n")


def pair(d):
    A, B = Path(d) / "root_A_campaign", Path(d) / "root_B_launch_v5"
    build(A, "A", 1, False)
    build(B, "B", 2, True)
    return A, B


def bad(res):
    return {k: v for k, v in res["blocking"].items() if not v["ok"]}


def test_a_clean_pair_passes_and_lists_every_other_difference():
    with tempfile.TemporaryDirectory() as d:
        A, B = pair(d)
        res = I.Compare(A, B).run()
        assert res["summary"]["blocking_ok"], json.dumps(bad(res), default=str)[:1500]
        assert set(res["blocking"]) == set(I.BLOCKING_CHECKS)
        L = res["listed"]
        for rel in ("ENV.json", f"{N}/status.json", f"{N}/N0/extract/extract.json", "kernel_build/KERNEL_BUILD.json",
                    f"{N}/N0.log", "RESULT.json", "JOBS.json", f"{N}/V5/prediction.json", f"{N}/inv/inverter_gate.json"):
            assert rel in L, (rel, sorted(L))
        assert L["JOBS.json"] == [dict(what="only in B")]
        assert f"{RUN}/R1_absent/ngspice.log" in L       # "Reference value" removed, but the hash-free warning line equal
        assert L[f"{RUN}/R1_absent/ngspice.log"] == [dict(what="differs only in its Reference value lines")]
        assert any(x.get("pointer") == "/controls/U" for x in L["RESULT.json"])
        assert res["controls_U_of_A"][0]["ok"] is None
        assert f"{N}/deck.spice" not in L
        assert L[f"{N}/N0/extract/trace.raw"] == [dict(what="binary, differs", equal_without_its_Date_line=True)]


def mutate(fn, check):
    with tempfile.TemporaryDirectory() as d:
        A, B = pair(d)
        fn(A, B)
        res = I.Compare(A, B).run()
        assert not res["summary"]["blocking_ok"] and check in bad(res), (check, json.dumps(bad(res), default=str)[:800])
        return res


def edit(root, rel, **kw):
    o = jr(root, rel)
    o.update(kw)
    w(root, rel, o)


def test_each_blocking_departure_is_caught():
    mutate(lambda A, B: w(B, f"{N}/deck.spice", "* deck\nX1 a b d\n"), "S1 byte identity")
    mutate(lambda A, B: w(B, f"{N}/N0/input.spice", "* N0 \nV1 a 0 1\n"), "S1 byte identity")
    mutate(lambda A, B: w(B, f"{RUN}/R1_absent/trace.txt", "0 1\n1 3\n"), "S1 byte identity")
    mutate(lambda A, B: w(B, f"{N}/D/kernel/K_NOT1_6213.lean", "theorem y : True := trivial\n"), "S1 byte identity")
    mutate(lambda A, B: w(B, "kernel_build/X.olean", "other"), "S1 byte identity")
    mutate(lambda A, B: (Path(B) / f"{N}/D/kernel/K_NOT1_6213.lean").unlink(), "S1 byte identity")
    mutate(lambda A, B: edit(B, f"{N}/D/record.json", slots=[1, 3]), "S2 record_core")
    mutate(lambda A, B: edit(B, f"{N}/D/prediction.json", words={"1/0/0": "ss"}), "S3 D/prediction.json")
    mutate(lambda A, B: w(B, f"{N}/V5/prediction.json", json.dumps(jr(B, f"{N}/V5/prediction.json"))), "S4 seal = V5 = D")
    def v5_extra(A, B):
        for rel in (f"{N}/V5/prediction.json", f"{N}/seal/{N}.json"):
            edit(B, rel, words={"1/0/0": "ss"})
    mutate(v5_extra, "S4 seal = V5 = D")
    def gate(A, B):
        g = jr(B, f"{N}/inv/inverter_gate.json")
        g["inverters"]["n0"]["K0"] = False
        w(B, f"{N}/inv/inverter_gate.json", g)
    mutate(gate, "S5 inverter_gate.json")
    mutate(lambda A, B: edit(B, f"{RUN}/MEASURE.json", latch_ns=[812, 901]), "S6 MEASURE.json")
    mutate(lambda A, B: edit(B, f"{N}/N0/noisy_record.json", slots=[2]), "S7 noisy_record.json")
    mutate(lambda A, B: edit(B, f"{N}/N0/trace.digest.json", rows=6), "S8 trace.digest.json")
    mutate(lambda A, B: edit(B, f"{N}/N0/comparison.json", verdict="refuted"), "S9 comparisons")
    mutate(lambda A, B: (Path(B) / f"{N}/N0/comparison.json").unlink(), "S9 comparisons")
    def status(A, B):
        s = jr(B, f"{N}/status.json")
        s["steps"]["C0"]["status"] = "failed"
        w(B, f"{N}/status.json", s)
    mutate(status, "S10 steps and statuses")
    mutate(lambda A, B: w(B, "NOT1_9999/status.json", dict(steps={})), "S0 instances")


def test_other_differences_are_listed_and_do_not_block():
    with tempfile.TemporaryDirectory() as d:
        A, B = pair(d)
        edit(B, "ENV.json", campaign=dict(mode="campaign"))
        w(B, "STRAY.json", {})
        s = jr(B, f"{N}/status.json")
        s["steps"]["D"]["argv"] = ["anything"]
        w(B, f"{N}/status.json", s)
        res = I.Compare(A, B).run()
        assert res["summary"]["blocking_ok"], json.dumps(bad(res), default=str)[:800]
        assert {"ENV.json", "STRAY.json", f"{N}/status.json"} <= set(res["listed"])
        assert any(x.get("pointer") == "/steps/D/argv" for x in res["listed"][f"{N}/status.json"])


def test_empty_roots_do_not_pass():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "a").mkdir()
        (Path(d) / "b").mkdir()
        res = I.Compare(Path(d) / "a", Path(d) / "b").run()
        assert not res["summary"]["blocking_ok"] and not res["blocking"]["S0 instances"]["ok"]
        assert not res["blocking"]["S1 byte identity"]["ok"]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
