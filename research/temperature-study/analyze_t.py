"""The temperature study's per-run analysis: one instance, one condition, one run, against the relevant prediction.
Development only, not preregistered. It assigns no verdict of any preregistration; it reports agreement letter by
letter.

  analyze_t.py run ARM SPEC PREDICTION.json RUN_RECORD.json [REF_RECORD.json] [write_mV=0.5] [--json OUT]
  analyze_t.py selftest

ARM is A, B or C.
- A: PREDICTION is the prediction made at T (V5/prediction.json of stage D at T); RUN is the training run at T (N0).
  Compared: every training word, then every test read's cell bits and output.
- B: PREDICTION is the 27 C seal (seal/<tag>_<seed>.json); RUN is the read-only run (readonly_record.json). There are
  no lessons: compared are the test reads' cell bits and outputs (every pass).
- C: PREDICTION is the 27 C seal; RUN is the training run from the transferred memories (noisy_record.json).
  Compared: the test reads' cell bits and outputs. The training words are reported, not compared (the seal predicts
  the training from the untrained preset, not from the transferred one). Re-anchoring writes are counted (below).
REF_RECORD (B and C): the 27 C training run whose memories were transferred (N0's noisy_record.json); the stored state
u of every port is then compared with its value at that run's last slot.

MARGIN of a read. For an F read (emission and latch): the v6 timing margin of PREDICTION.md A.2,
  margin = min(arrivals) + 20 000 - latch, in integer ns (20 000 ns = 1 tu, the read window);
for an inverter F read with an input arrival the same. An inverter that fires without input (its normal F, the
input absent) has no arrival, so no margin: its latch date relative to T is reported instead
(`inverter_latch_rel_ns`; v6's bound (a), 10 750 ns, applied to XOR3 only). An s read has no margin in v6's terms: it
is reported as null, not invented. The minimum per read slot is over that slot's F reads.

RE-ANCHORING WRITES (C, and the lessons of A). In a lesson slot, a port of a lesson cell has its write gate open. The
write's effect is measured, not assumed: du = u(next slot) - u(this slot) on each port of the lesson's cells, from the
u every slot records 35 us before its gates are set. A write counts when |du| >= write_mV (default 0.5 mV, about a
fifth of the measured dose per write of the v6 cells, 2.7 mV for NOT1_47121; well above the 0.1 uV read resolution).
Reported: the number of counting writes, and for each its slot index, slot date T (ns), cell, port, du (mV).

TIME BASE (every arm): the frozen calendar's dates (`timebase`): the preset ends at 2.1 us, the first slot follows,
slots 440 us apart (22 tu); for C (and A) the lesson calendar's span and the delay from the last lesson to the first
test read, and the write rate (writes per second of calendar). The u drift per second over the read-only (test)
slots (`u_drift_rate_mV_per_s`). PER PASS (B with passes > 1): agreement, outputs, minimum margin and u for each
read-only pass, so the first and last pass can be read apart (shift at transfer against drift during the run).

A MISSING or failed run is reported as such (status, reason), never compared.
Output: JSON on stdout (and --json OUT): per test read the predicted and observed cell bits and output, `agree`,
the margins, the u drift, and a summary {agree, n_reads, n_disagree, differences: [...]}.
"""
import json
from pathlib import Path
import sys

WINDOW_NS = 20000


def code(x):
    return sum(1 << j for j, b in enumerate(x) if b)


def load_json(p):
    p = Path(p)
    if not p.is_file():
        return None, f"missing: {p}"
    try:
        return json.loads(p.read_text()), None
    except ValueError as e:
        return None, f"unreadable: {p}: {e}"


def read_margin(read, start=None):
    """v6 A.2 timing margin of an F read, or None for an s read."""
    if read.get("emission") is None or read.get("latch") is None:
        return None
    arr = [a for a in (read.get("arrivals") or [read.get("arrival")]) if a is not None]
    if not arr:
        return None
    return min(arr) + WINDOW_NS - read["latch"]


def test_reads(spec, rec):
    """Each test slot: pattern, observed cell bits {c<l>_<i>: bool}, output bit, margins."""
    out = []
    for idx in rec["tests"]:
        s = rec["slots"][idx]
        pat = s["info"]["pattern"]
        bits = {f"c{r['layer']}_{r['index']}": r["emission"] is not None for r in s["reads"]}
        top = s["reads"][-1]
        margins = {f"c{r['layer']}_{r['index']}": read_margin(r) for r in s["reads"]}
        for j, v in enumerate(s.get("inv") or []):
            margins[f"n{j}"] = read_margin(dict(v, arrivals=[v.get("arrival")]))
        fm = [m for m in margins.values() if m is not None]
        inv_latch = {f"n{j}": (None if v.get("latch") is None else v["latch"] - s["T"])
                     for j, v in enumerate(s.get("inv") or [])}
        out.append(dict(slot=idx, T=s["T"], pattern=pat, code=code(pat), bits=bits, output=top["emission"] is not None,
                        margins_ns=margins, min_margin_ns=min(fm) if fm else None, u=s.get("u"),
                        inverter_latch_rel_ns=inv_latch, info=s["info"]))
    return out


def lesson_writes(rec, write_mV):
    """du per lesson slot and port of the lesson's cells; the writes that count."""
    slots, rows = rec["slots"], []
    for i, s in enumerate(slots):
        if s["kind"] != "lesson" or i + 1 >= len(slots):
            continue
        u0, u1 = s.get("u"), slots[i + 1].get("u")
        if not u0 or not u1:
            continue
        layer = s["info"]["layer"]
        for ci in s["info"]["cells"]:
            c = f"c{layer}_{ci}"
            for p in (1, 2):
                du = (u1[c][p - 1] - u0[c][p - 1]) * 1e3
                rows.append(dict(slot=i, T=s["T"], cell=c, port=p, du_mV=round(du, 6),
                                 write=abs(du) >= write_mV))
    w = [r for r in rows if r["write"]]
    return dict(write_mV=write_mV, n_writes=len(w), writes=w, all=rows)


def direction(predicted, observed):
    """A cell silent where it should fire: too weak, the direction a lesson's dose can repair. Firing where it should
    be silent: too excitable, which learning (doses only) cannot correct."""
    if predicted is True and observed is False:
        return "too weak (silent, predicted F): repairable by a dose"
    if predicted is False and observed is True:
        return "too excitable (F, predicted silent): not repairable by learning"
    return "not comparable"


SLOT_WATCH_NS = 12 * 20000                             # config.json calendar watch_tu = 12 tu after T


def per_pass(rows):
    """The test reads grouped by read-only pass (B: info.readonly_pass; A and C: one pass). Each pass: its slots'
    dates, agreement, outputs in pattern order, minimum margin, and u at its first slot."""
    groups = {}
    for r in rows:
        groups.setdefault(r["info"].get("readonly_pass", 0), []).append(r)
    out = []
    for k in sorted(groups):
        g = groups[k]
        mm = [r["min_margin_ns"] for r in g if r["min_margin_ns"] is not None]
        out.append(dict(pass_=k, T_first_ns=g[0]["T"], T_last_ns=g[-1]["T"], agree=all(r["agree"] for r in g),
                        outputs=[r["output"] for r in g], min_margin_ns=min(mm) if mm else None, u_first=g[0]["u"]))
    return out


def timebase(rec):
    """The run's dates as the frozen calendar sets them (ns of simulated time from t = 0, the preset ending at
    2.1 us): first slot, last lesson, first and last test, the slot spacing, the end of the last slot's watch;
    calendar_s = the lesson calendar's span (first lesson T to last lesson T + one slot), test_after_last_lesson_ns."""
    s = rec["slots"]
    T = [x["T"] for x in s]
    les = [x["T"] for x in s if x["kind"] == "lesson"]
    tst = [s[i]["T"] for i in rec["tests"]]
    out = dict(preset_end_ns=2101, first_slot_ns=T[0] if T else None, first_read_after_preset_ns=(T[0] - 2101) if T else None,
               slot_spacing_ns=sorted({b - a for a, b in zip(T, T[1:])}), n_slots=len(s), n_lessons=len(les),
               n_tests=len(tst), first_test_ns=tst[0] if tst else None, last_test_ns=tst[-1] if tst else None,
               end_ns=(T[-1] + SLOT_WATCH_NS) if T else None)
    if les:
        spacing = (T[1] - T[0]) if len(T) > 1 else 0
        out.update(first_lesson_ns=les[0], last_lesson_ns=les[-1],
                   calendar_s=(les[-1] - les[0] + spacing) * 1e-9,
                   test_after_last_lesson_ns=(tst[0] - les[-1]) if tst else None)
    return out


def drift_rate(rec):
    """u drift per second on each port between consecutive slots with no write gate open (test slots), and its mean
    over the run's first to last test slot. u is printed to 0.1 uV, so over one 440 us spacing the resolution is
    about 0.23 mV/s."""
    tests = [rec["slots"][i] for i in rec["tests"]]
    if len(tests) < 2 or not all(x.get("u") for x in tests):
        return None
    a, b = tests[0], tests[-1]
    dt = (b["T"] - a["T"]) * 1e-9
    return {c: [round((b["u"][c][i] - a["u"][c][i]) * 1e3 / dt, 6) for i in range(2)] for c in a["u"]} | \
        dict(over_s=dt)


def compare(arm, spec, pred, rec, ref=None, write_mV=0.5):
    p = pred["prediction"]
    reads = test_reads(spec, rec)
    diffs, rows = [], []
    if arm == "A":
        for k, w in sorted(p["words"].items()):
            got = rec["words"].get(k)
            if got != w:
                diffs.append(dict(what="word", key=k, predicted=w, observed=got))
    for r in reads:
        pc = p["cells"].get(str(r["code"]), {})
        po = p["outputs"].get(str(r["code"]))
        bad_cells = {c: dict(predicted=v, observed=r["bits"].get(c), direction=direction(v, r["bits"].get(c)))
                     for c, v in pc.items() if r["bits"].get(c) != v}
        ok = not bad_cells and po == r["output"]
        if bad_cells:
            diffs.append(dict(what="cell bits", slot=r["slot"], pattern=r["pattern"], cells=bad_cells))
        if po != r["output"]:
            diffs.append(dict(what="output", slot=r["slot"], pattern=r["pattern"], predicted=po, observed=r["output"],
                              direction=direction(po, r["output"])))
        rows.append(dict(r, predicted_cells=pc, predicted_output=po, agree=ok))
    expect_n = len(p["outputs"]) * (rec.get("passes") or 1)
    if len(reads) != expect_n:
        diffs.append(dict(what="read count", predicted=expect_n, observed=len(reads)))
    out = dict(arm=arm, status="compared", run_status=rec.get("status"), reads=rows,
               words_observed=rec.get("words"), words_predicted=p.get("words"),
               words_compared=arm == "A")
    if ref is not None:
        uref = ref["slots"][-1]["u"]
        out["u_ref_last"] = uref
        out["u_drift_mV"] = [{c: [round((r["u"][c][i] - uref[c][i]) * 1e3, 6) for i in range(2)] for c in uref}
                             for r in rows if r.get("u")]
        out["ref_margins_ns"] = [m["min_margin_ns"] for m in test_reads(spec, ref)]
    if arm in ("A", "C"):
        out["writes"] = lesson_writes(rec, write_mV)
    out["passes"] = per_pass(rows)
    out["timebase"] = timebase(rec)
    out["u_drift_rate_mV_per_s"] = drift_rate(rec)
    if "writes" in out:
        cal = out["timebase"].get("calendar_s")
        out["writes"]["writes_per_s_of_calendar"] = (out["writes"]["n_writes"] / cal) if cal else None
    mm = [r["min_margin_ns"] for r in rows if r["min_margin_ns"] is not None]
    out["summary"] = dict(agree=not diffs and rec.get("status") == "done", n_reads=len(rows),
                          n_disagree=sum(1 for r in rows if not r["agree"]), differences=diffs,
                          min_margin_ns=min(mm) if mm else None,
                          n_writes=out.get("writes", {}).get("n_writes"))
    return out


def run(arm, spec_p, pred_p, rec_p, ref_p=None, write_mV=0.5):
    spec, e1 = load_json(spec_p)
    pred, e2 = load_json(pred_p)
    rec, e3 = load_json(rec_p)
    ref, e4 = load_json(ref_p) if ref_p else (None, None)
    errs = [e for e in (e1, e2, e3, e4) if e]
    if errs:
        return dict(arm=arm, status="missing", why=errs, summary=dict(agree=None))
    if rec.get("status") != "done":
        return dict(arm=arm, status="run not done", why=[rec.get("status")], summary=dict(agree=None))
    return compare(arm, spec, pred, rec, ref, write_mV)


# ------------------------------------------------------------------------------------------------ self-test

def _synthetic(outputs_obs, word="ssFF", status="done", lessons_du=(0.0, 2.7, 0.0)):
    """A NOT1-shaped record: lessons then two test slots (x=0 fires, x=1 silent when outputs_obs = [True, False])."""
    u, slots = [-0.010, -0.013], []
    for k, du in enumerate(lessons_du):
        slots.append(dict(kind="lesson", T=1000 + k, info=dict(layer=1, group=0, cells=[0], stimulus=[1]),
                          reads=[dict(layer=1, index=0, arrivals=[500, None], latch=None, emission=None)],
                          inv=[], u={"c1_0": list(u)}))
        u[0] -= du * 1e-3
    tests = []
    for x, fired in enumerate(outputs_obs):
        T = 10000 * (x + 1)
        r = dict(layer=1, index=0, arrivals=[T + 2900, None] if x == 0 else [None, None],
                 latch=T + 2900 + 15000 if fired else None, emission=T + 2900 + 15000 if fired else None)
        slots.append(dict(kind="test", T=T, info=dict(pattern=[x]), reads=[r],
                          inv=[dict(arrival=T if x == 1 else None, latch=None, emission=None)], u={"c1_0": list(u)}))
        tests.append(len(slots) - 1)
    return dict(status=status, words={"1/0/0": word}, tests=tests, slots=slots)


def selftest():
    spec = dict(tag="NOT1", m=1, front=True)
    pred = dict(prediction=dict(cells={"0": {"c1_0": True}, "1": {"c1_0": False}}, outputs={"0": True, "1": False},
                                words={"1/0/0": "ssFF"}))
    res = {}
    a = compare("A", spec, pred, _synthetic([True, False]))
    res["all agree (A)"] = a["summary"]["agree"] is True and a["summary"]["min_margin_ns"] == 5000 \
        and a["writes"]["n_writes"] == 1 and a["writes"]["writes"][0]["slot"] == 1
    f = compare("B", spec, pred, _synthetic([True, True]))
    res["flipped output (B)"] = f["summary"]["agree"] is False and f["summary"]["n_disagree"] == 1 and \
        {d["what"] for d in f["summary"]["differences"]} == {"cell bits", "output"} and \
        f["summary"]["differences"][-1]["direction"].startswith("too excitable")
    g = compare("B", spec, pred, _synthetic([False, False]))
    res["silenced output (B), repairable"] = g["summary"]["differences"][-1]["direction"].startswith("too weak")
    w = compare("A", spec, pred, _synthetic([True, False], word="sssFF"))
    res["wrong word (A)"] = w["summary"]["agree"] is False and w["summary"]["differences"][0]["what"] == "word"
    c = compare("C", spec, pred, _synthetic([True, False], word="FF"))
    res["C ignores the training word"] = c["summary"]["agree"] is True
    d = compare("C", spec, pred, _synthetic([True, False], word="FF"), ref=_synthetic([True, False]))
    res["u drift zero against itself"] = all(v == 0 for row in d["u_drift_mV"] for vs in row.values() for v in vs)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        m = run("B", Path(td) / "spec.json", Path(td) / "p.json", Path(td) / "none.json")
        res["missing run"] = m["status"] == "missing" and m["summary"]["agree"] is None
        Path(td, "s.json").write_text(json.dumps(spec))
        Path(td, "p.json").write_text(json.dumps(pred))
        Path(td, "r.json").write_text(json.dumps(_synthetic([True, False], status="failed: timestep too small")))
        x = run("B", Path(td) / "s.json", Path(td) / "p.json", Path(td) / "r.json")
        res["failed run not compared"] = x["status"] == "run not done"
    short = _synthetic([True, False])
    short["tests"] = short["tests"][:1]
    res["missing read"] = any(d["what"] == "read count" for d in compare("B", spec, pred, short)["summary"]["differences"])
    two = _synthetic([True, False])
    extra = [dict(s, info=dict(s["info"], readonly_pass=1), T=s["T"] + 30000) for s in (two["slots"][i] for i in two["tests"])]
    for s in two["slots"]:
        if s["kind"] == "test":
            s["info"]["readonly_pass"] = 0
    two["slots"] += extra
    two["tests"] = two["tests"] + [len(two["slots"]) - 2, len(two["slots"]) - 1]
    two["passes"] = 2
    pp = compare("B", spec, pred, two)
    res["per-pass summary"] = [x["pass_"] for x in pp["passes"]] == [0, 1] and all(x["agree"] for x in pp["passes"])
    res["timebase and write rate"] = a["timebase"]["n_lessons"] == 3 and a["writes"]["writes_per_s_of_calendar"] > 0 \
        and a["timebase"]["test_after_last_lesson_ns"] == 10000 - 1002
    print(json.dumps(res, indent=1))
    return all(res.values())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "selftest":
        sys.exit(0 if selftest() else 1)
    if not a or a[0] != "run":
        print(__doc__)
        sys.exit(2)
    js = a[a.index("--json") + 1] if "--json" in a else None
    a = [x for i, x in enumerate(a) if x != "--json" and (i == 0 or a[i - 1] != "--json")]
    kw = dict(x.split("=", 1) for x in a if "=" in x)
    pos = [x for x in a[1:] if "=" not in x]
    r = run(pos[0], *pos[1:5], write_mV=float(kw.get("write_mV", 0.5)))
    text = json.dumps(r, indent=1)
    if js:
        Path(js).write_text(text + "\n")
    print(text)
