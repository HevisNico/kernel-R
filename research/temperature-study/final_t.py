"""The temperature study's final analysis (AMENDMENT_3.md section 5). Development only, not preregistered.

  final_t.py run RECORDS SEALS SPECS OUT.json [--instances A,B,...]
  final_t.py selftest

RECORDS  a folder holding one folder per instance, as the workers committed them
         (research/temperature-study/evidence/<INST>/ of every evidence/temperature-study-Wnn branch).
SEALS    a folder holding the v6 27 C seal of every instance, <INST>.json
         (research/layered-networks/campaign-v6/records/<M>/<INST>/seal/<INST>.json of evidence/campaign-v6-records-<M>).
SPECS    the v6 specs folder at the freeze commit 08a14148 (research/layered-networks/specs: not1.json, andor3.json,
         xor3.json).
--instances  only for tests; by default the 54 instances are read from the worker table of AMENDMENT_1.md.

WHAT IT DOES. It compares nothing itself. Every comparison is the frozen analyze_t.py's `run` (and so its `compare`,
`test_reads` and what they call), imported unchanged. This script only enumerates every expected cell, classifies
each cell whose run is not compared, and counts:

- arm A, every (instance, T) with T in 0, 60, 85 and, for NOT1, the whole grid. Classification from A_T<T>/D/
  (AMENDMENT_3 section 2): "eligible" (record done, prediction made, V5 eligibility true: the plan's definition,
  kernel gate and, for XOR3, the timing rule), then compared with N0 at T; "not eligible" (record done, prediction
  null or V5 eligibility false); "not completed" (record not done, or a file missing).
- arms B and C, every (instance, T, variant) on the whole grid, variants i and ii. A failed probe makes the four runs
  at that T "not completed", reason "probe failed" (AMENDMENT_3 section 3). B "holds" when it agrees at its first and
  at its last read-only pass. C "does not follow" when an output is wrong or a cell fires where it should be silent
  (PLAN section 4), and "follows" otherwise; beside it, "identical on every cell and output", a read-count
  difference listed apart, and the counted writes whose cell's own read latched (expected none).
- when D/record.json is missing, the first chain step of A_T<T>/steps.json that did not end done gives the class
  (a, b, or "timeout", from its status and its log).
- every not-completed cell carries a class, read from the records: (a) a fatal simulator message or an interrupted
  transient, (b) the transient completed but a measurement failed, (c) a file missing or a step cut; or
  "controls failed" (AMENDMENT_1 section 7). Arm A also counts the not-completed pairs whose inverter gate at T is
  done with K0 false.
- the first grid temperature at which B fails, on each side of 27 C, per variant, at the first and at the last pass;
  a not-completed temperature reached before any failure is reported as such ("undetermined at T").
- arm C at 85 C beside arm A at 85 C, as a description (outputs, cell bits, u of each port, minimum margin).
- the identity check (AMENDMENT_3 section 5, condition 3): for every cell compared here, whether the worker's
  analyze_t.py output (status "compared") is identical (`compared_here_no_worker_file` counts the cells compared here
  without such a worker file); and the list of worker outputs with status "compared" for a cell NOT compared here,
  expected empty except for pairs whose V5 eligibility is false.
- the eligibility row of arm A at every T of arm A: K0 and K3 as stage D recorded them, the V5 eligibility (with the
  timing rule for XOR3), and "stage D not completed" only when stage D itself is not completed.
- ANDOR3 (AMENDMENT_4): arm A is read from A4_T<T> (ARMA4.sh), and RUNBOOK_2.sh's A_T<T> attempt is reported beside it.
- every table again without NOT1_10200 (the instance that informed AMENDMENT_3) and without the pilot instance.

Exit codes and per-worker summaries are not read as outcomes. NOT1_47121 (the pilot instance) is flagged.
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze_t  # noqa: E402  (frozen at the plan commit; imported unchanged)

GRID = [-40, -20, 0, 60, 70, 85, 125]
TA_ALL = [0, 60, 85]
VARIANTS = ["i", "ii"]
PILOT = "NOT1_47121"
DOSE_MV = 2.71                                     # PLAN.md section 3, measured on the pilot instance
A_LINES = ("Too many iterations without convergence", "tran simulation interrupted")


def load(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return None


def instances_from_amendment_1():
    out = []
    for line in (HERE / "AMENDMENT_1.md").read_text().splitlines():
        if re.match(r"^\| W\d\d \|", line):
            out += re.findall(r"(NOT1|ANDOR3|XOR3)_(\d+)", line.split("|")[2])
    return [f"{g}_{s}" for g, s in out]


def temps_a(inst):
    return GRID if inst.startswith("NOT1_") else TA_ALL


def step_cut(idir, step):
    st = idir / "status"
    return (st / f"{step}.started").exists() and not (st / f"{step}.ended").exists()


def failure(run_dir, record, idir, step):
    """None when the run's record exists with status done; otherwise dict(cls, why, line)."""
    rec = load(run_dir / record)
    if rec is None:
        if step_cut(idir, step):
            return dict(cls="c", why=f"step cut: {step}", line=None)
        return dict(cls="c", why=f"file missing: {run_dir.name}/{record}", line=None)
    status = rec.get("status")
    if status == "done":
        return None
    log = (run_dir / "session.log").read_text(errors="replace") if (run_dir / "session.log").exists() else ""
    lines = log.splitlines()
    hit = next((x.strip() for x in lines if any(k in x for k in A_LINES)), None)
    if hit or "fatal simulator message" in str(status):
        line = hit or next((x.strip() for x in lines if "singular matrix" in x), None)
        return dict(cls="a", why=str(status).splitlines()[0], line=line)
    line = next((x.strip() for x in lines if x.strip().startswith("Error:")), None)
    return dict(cls="b", why=str(status).splitlines()[0], line=line)


def chain_stop(ad):
    """When D/record.json is missing: the first chain step (A_T<T>/steps.json) that did not end done, classed from
    its status and its log (A_T<T>/<step>.log). None when steps.json says nothing."""
    st = load(ad / "steps.json") or {}
    for name, v in st.items():
        status = str(v.get("status"))
        if status == "done":
            continue
        log = (ad / f"{name}.log").read_text(errors="replace") if (ad / f"{name}.log").exists() else ""
        hit = next((x.strip() for x in log.splitlines() if any(k in x for k in A_LINES)), None)
        if "timeout" in status:
            cls = "timeout"
        elif hit or "fatal simulator message" in status or "fatal simulator message" in log:
            cls = "a"
        else:
            cls = "b"
        return dict(cls=cls, why=f"chain stopped at {name}: {status.splitlines()[0]}", line=hit)
    return None


def identity(idir, name, res):
    """Condition 3: the worker's analyze_t.py output for this cell, when it exists and was compared."""
    w = load(idir / "analysis" / f"{name}.json")
    if not w or w.get("status") != "compared":
        return None
    return w == json.loads(json.dumps(res))


def arm_prefix(inst):
    """AMENDMENT_4: for ANDOR3 (no front inverter), arm A is read from ARMA4.sh's A4_T<T> folders and A4_ steps;
    RUNBOOK_2.sh's own A_T<T> attempt (stopped at v5 by the tooling defect) is reported beside it, never counted."""
    return "A4" if inst.startswith("ANDOR3_") else "A"


def arm_a(inst, T, idir, spec_p, pre):
    px = arm_prefix(inst)
    ad = idir / f"{px}_T{T}"
    inv = load(ad / "inv" / "inverter_gate.json")
    cell = dict(arm="A", T=T, inverter_gate_K0=None if inv is None else inv.get("K0"), folder=f"{px}_T{T}")
    if px == "A4":
        old = load(idir / f"A_T{T}" / "steps.json") or {}
        cell["runbook_2_attempt"] = {k: v.get("status") for k, v in old.items()} or None
    if pre:
        return dict(cell, cls="not completed", failure=pre)
    f = failure(ad / "D", "record.json", idir, f"{px}_chain_T{T}")
    if f and f["cls"] == "c" and f["why"].startswith("file missing"):
        f = chain_stop(ad) or f
    dp = load(ad / "D" / "prediction.json")
    if f is None and dp is None:
        f = dict(cls="c", why="file missing: D/prediction.json", line=None)
    if f:
        return dict(cell, cls="not completed", failure=f)
    cell.update(stage_d_done=True, eligible_K0=dp.get("eligible_K0"), room_K3=dp.get("room_K3"))
    v5p = ad / "V5" / "prediction.json"
    v5 = load(v5p)
    if v5 is None:
        return dict(cell, cls="not completed", failure=dict(cls="c", why="file missing: V5/prediction.json", line=None))
    el = v5.get("v5", {}).get("eligibility", {}).get("eligible")
    cell["v5_eligible"] = el is True
    if dp.get("prediction") is None or v5.get("prediction") is None or el is not True:
        return dict(cell, cls="not eligible", v5_eligibility=v5.get("v5", {}).get("eligibility"))
    f = failure(ad / "N0", "noisy_record.json", idir, f"{px}_n0_T{T}")
    if f:
        return dict(cell, cls="not completed", failure=dict(f, why="N0 at T: " + f["why"]))
    res = analyze_t.run("A", spec_p, v5p, ad / "N0" / "noisy_record.json")
    return dict(cell, cls="eligible", agree=res["summary"]["agree"], result=res,
                identical_to_worker=identity(idir, f"{px}_T{T}", res))


def arms_bc(inst, T, idir, spec_p, seal_p, pre):
    bd = idir / f"BC_T{T}"
    ref = idir / "T27" / "N0" / "noisy_record.json"
    out = {}
    probe = pre
    if probe is None:
        probe = failure(bd / "B_probe", "readonly_record.json", idir, f"BC_T{T}")
        if probe:
            probe = dict(probe, why="probe failed: " + probe["why"])
    for v in VARIANTS:
        for arm, run_name, rec_name in (("B", f"B_{v}", "readonly_record.json"), ("C", f"C_{v}", "noisy_record.json")):
            key = f"{arm}{v}_T{T}"
            cell = dict(arm=arm, variant=v, T=T)
            f = probe or failure(bd / run_name, rec_name, idir, f"BC_T{T}")
            if f:
                out[key] = dict(cell, cls="not completed", failure=f)
                continue
            res = analyze_t.run(arm, spec_p, seal_p, bd / run_name / rec_name, ref)
            if res.get("status") != "compared":
                out[key] = dict(cell, cls="not completed", failure=dict(cls="c", why=str(res.get("why")), line=None))
                continue
            ident = identity(idir, key, res)
            if arm == "B":
                p = res["passes"]
                first, last = p[0]["agree"], p[-1]["agree"]
                out[key] = dict(cell, cls="holds" if first and last else "fails", holds_first_pass=first,
                                holds_last_pass=last, n_passes=len(p), result=res, identical_to_worker=ident)
            else:
                out[key] = dict(cell, **classify_c(res), n_writes=res["summary"]["n_writes"],
                                writes_on_firing_reads=writes_on_firing_reads(bd / run_name / rec_name, res),
                                result=res, identical_to_worker=ident)
    return out


def classify_c(res):
    """PLAN section 4: 'does not follow' = a wrong output, or any read that fires where it should stay silent (a cell
    difference in the too-excitable direction); 'follows' otherwise. Beside it: the stricter 'identical on every cell
    and output', and a read-count difference, which is neither class and is listed apart."""
    d = res["summary"]["differences"]
    excit = len({x["slot"] for x in d if x["what"] == "cell bits" and any(
        str(c.get("direction", "")).startswith("too excitable") for c in x["cells"].values())})
    wrong_out = sum(1 for x in d if x["what"] == "output")
    return dict(cls="does not follow" if wrong_out or excit else "follows", wrong_outputs=wrong_out,
                too_excitable_reads=excit,
                identical_on_every_cell_and_output=not any(x["what"] in ("output", "cell bits") for x in d),
                read_count_differs=any(x["what"] == "read count" for x in d))


def writes_on_firing_reads(rec_p, res):
    """The plan's 'all writes on reads that fell silent': every counted write (frozen `writes` field) whose cell's
    own read, in the write's lesson slot, latched. Empty when the condition holds. That such a read should fire is
    the lesson's role in the v6 calendar and is not re-derived here."""
    rec = load(rec_p) or {}
    out = []
    for wr in res.get("writes", {}).get("writes", []):
        layer, idx = (int(x) for x in wr["cell"][1:].split("_"))
        reads = rec["slots"][wr["slot"]]["reads"]
        r = next((x for x in reads if x.get("layer") == layer and x.get("index") == idx), None)
        if r is None or r.get("latch") is not None:
            out.append(dict(slot=wr["slot"], cell=wr["cell"], port=wr["port"], read=r and r.get("latch")))
    return out


def first_failing(cells, v, which):
    """Walking away from 27 C on each side: the first T where B fails at that pass; 'undetermined at T' when a
    not-completed T comes first; None when B holds at every T of that side."""
    out = {}
    for side, temps in (("cold", [0, -20, -40]), ("hot", [60, 70, 85, 125])):
        out[side] = None
        for T in temps:
            c = cells[f"B{v}_T{T}"]
            if c["cls"] == "not completed":
                out[side] = f"undetermined at {T}"
                break
            if not c[f"holds_{which}_pass"]:
                out[side] = T
                break
    return out


def c_vs_a_85(cells):
    a, out = cells.get("A_T85"), {}
    for v in VARIANTS:
        c = cells.get(f"C{v}_T85")
        if not a or not c or a["cls"] != "eligible" or "result" not in c:
            out[v] = dict(available=False, A=a and a["cls"], C=c and c["cls"])
            continue
        ra, rc = a["result"]["reads"], c["result"]["reads"]
        ua, uc = ra[-1].get("u") or {}, rc[-1].get("u") or {}
        du = {k: [round((uc[k][i] - ua[k][i]) * 1e3, 6) for i in range(2)] for k in ua if k in uc}
        out[v] = dict(available=True, outputs_A=[r["output"] for r in ra], outputs_C=[r["output"] for r in rc],
                      cells_A=[r["bits"] for r in ra], cells_C=[r["bits"] for r in rc],
                      u_C_minus_A_mV=du, u_C_minus_A_doses={k: [round(x / DOSE_MV, 4) for x in vs] for k, vs in du.items()},
                      min_margin_ns_A=a["result"]["summary"]["min_margin_ns"],
                      min_margin_ns_C=c["result"]["summary"]["min_margin_ns"])
    return out


def instance(inst, records, seals, specs):
    idir = Path(records) / inst
    group = inst.split("_")[0]
    spec_p = Path(specs) / f"{group.lower()}.json"
    ctl = load(idir / "analysis" / "CONTROLS.json")
    controls_ok = bool(ctl and ctl.get("controls_ok") is True)
    if not idir.is_dir():
        pre = dict(cls="c", why="no records for this instance", line=None)
    elif ctl is None:
        pre = dict(cls="c", why="file missing: analysis/CONTROLS.json", line=None)
    elif not controls_ok:
        pre = dict(cls="controls failed", why="27 C controls", line=None)
    else:
        pre = None
    cells = {}
    for T in temps_a(inst):
        cells[f"A_T{T}"] = arm_a(inst, T, idir, spec_p, pre)
    for T in GRID:
        cells.update(arms_bc(inst, T, idir, spec_p, Path(seals) / f"{inst}.json", pre))
    first = {v: {w: first_failing(cells, v, w) for w in ("first", "last")} for v in VARIANTS}
    unmatched = []
    for f in sorted((idir / "analysis").glob("*.json")) if idir.is_dir() else []:
        n = f.stem
        if re.match(r"^(A|A4|Bi|Bii|Ci|Cii)_T-?\d+$", n) and (load(f) or {}).get("status") == "compared":
            c = cells.get(n.replace("A4_", "A_", 1))
            if c is None or "result" not in c:
                unmatched.append(dict(cell=n, here=c and c["cls"], v5_eligible=c and c.get("v5_eligible")))
    return dict(instance=inst, group=group, pilot_instance=inst == PILOT, records_present=idir.is_dir(),
                controls_ok=controls_ok, cells=cells, b_first_failing=first, c_vs_a_85=c_vs_a_85(cells),
                worker_compared_not_compared_here=unmatched)


def tables(per):
    def bump(d, k):
        d[k] = d.get(k, 0) + 1

    A, E, B, C = {}, {}, {}, {}
    ident = dict(identical=0, different=[], compared_here_no_worker_file=0, worker_compared_not_compared_here=[])
    for r in per.values():
        ident["worker_compared_not_compared_here"] += [dict(x, instance=r["instance"])
                                                       for x in r["worker_compared_not_compared_here"]]
        for key, c in r["cells"].items():
            if "identical_to_worker" in c:
                if c["identical_to_worker"] is None:
                    ident["compared_here_no_worker_file"] += 1
                elif c["identical_to_worker"]:
                    ident["identical"] += 1
                else:
                    ident["different"].append(f"{r['instance']}/{key}")
            nc = c.get("failure", {}).get("cls")
            if c["arm"] == "A":
                t = A.setdefault(str(c["T"]), dict(expected=0, eligible=0, agree=0, disagree=0, not_eligible=0,
                                                    not_completed={}, not_completed_inverter_K0_false=0))
                bump(t, "expected")
                if c["cls"] == "eligible":
                    bump(t, "eligible")
                    bump(t, "agree" if c["agree"] else "disagree")
                elif c["cls"] == "not eligible":
                    bump(t, "not_eligible")
                else:
                    bump(t["not_completed"], nc)
                    if c["inverter_gate_K0"] is False:
                        bump(t, "not_completed_inverter_K0_false")
                e = E.setdefault(str(c["T"]), dict(of=0, eligible_K0=0, room_K3=0, v5_eligible=0,
                                                   stage_d_not_completed=0))
                bump(e, "of")
                if not c.get("stage_d_done"):
                    bump(e, "stage_d_not_completed")
                else:
                    e["eligible_K0"] += bool(c.get("eligible_K0"))
                    e["room_K3"] += bool(c.get("room_K3"))
                    e["v5_eligible"] += bool(c.get("v5_eligible"))
            else:
                tab = B if c["arm"] == "B" else C
                t = tab.setdefault(f"{c['variant']} {c['T']}", dict(expected=0, not_completed={}))
                bump(t, "expected")
                if nc:
                    bump(t["not_completed"], nc)
                elif c["arm"] == "B":
                    bump(t, "holds" if c["cls"] == "holds" else "fails")
                    bump(t, "holds_first_pass" if c["holds_first_pass"] else "fails_first_pass")
                    bump(t, "holds_last_pass" if c["holds_last_pass"] else "fails_last_pass")
                else:
                    bump(t, "follows" if c["cls"] == "follows" else "does_not_follow")
                    for k in ("wrong_outputs", "too_excitable_reads", "read_count_differs", "writes_on_firing_reads"):
                        if c[k]:
                            bump(t, f"with_{k}")
                    if c["identical_on_every_cell_and_output"]:
                        bump(t, "identical_on_every_cell_and_output")
    return dict(arm_A_agreement=A, arm_A_eligibility_all=E, arm_B=B, arm_C=C, identity_check=ident)


def run(records, seals, specs, insts=None):
    insts = insts or instances_from_amendment_1()
    per = {i: instance(i, records, seals, specs) for i in insts}
    rest = {k: v for k, v in per.items() if k not in ("NOT1_10200", PILOT)}
    return dict(format="temperature-study-final/1", n_instances=len(insts),
                note="in simulation, noiseless, ideal references; NOT1_10200's records informed AMENDMENT_3",
                tables=tables(per), tables_without_NOT1_10200_and_pilot=tables(rest), instances=per)


# ------------------------------------------------------------------------------------------------ self-test

def selftest():
    import tempfile
    spec = dict(tag="NOT1", m=1, front=True)
    pred = dict(prediction=dict(cells={"0": {"c1_0": True}, "1": {"c1_0": False}}, outputs={"0": True, "1": False},
                                words={"1/0/0": "ssFF"}))
    syn = analyze_t._synthetic
    res = {}
    with tempfile.TemporaryDirectory() as td:
        R, S, P = Path(td, "rec"), Path(td, "seals"), Path(td, "specs")
        for d in (S, P):
            d.mkdir()
        (P / "not1.json").write_text(json.dumps(spec))

        def w(path, obj):
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(obj if isinstance(obj, str) else json.dumps(obj))

        def readonly(outputs, passes=1):
            r = syn(outputs, word="")
            if passes > 1:
                for s in r["slots"]:
                    if s["kind"] == "test":
                        s["info"]["readonly_pass"] = 0
                extra = [dict(s, info=dict(s["info"], readonly_pass=1), T=s["T"] + 30000)
                         for s in (r["slots"][i] for i in r["tests"])]
                r["slots"] += extra
                r["tests"] = r["tests"] + [len(r["slots"]) - 2, len(r["slots"]) - 1]
                r["passes"] = passes
            return r

        for inst in ("NOT1_1", "NOT1_2"):
            w(S / f"{inst}.json", pred)
            I = R / inst
            w(I / "analysis" / "CONTROLS.json", dict(controls_ok=inst == "NOT1_1"))
            w(I / "T27" / "N0" / "noisy_record.json", syn([True, False]))
            ok_pred = dict(pred, eligible_K0=True, room_K3=True, status="done")
            v5_ok = dict(pred, v5=dict(eligibility=dict(eligible=True, rule="eligible_K0 (kernel)")))
            for T in GRID:
                A = I / f"A_T{T}"
                w(A / "inv" / "inverter_gate.json", dict(K0=T != -40))
                if T == -40:                           # (a): interrupted transient, inverter gate K0 false
                    w(A / "D" / "record.json", dict(status="failed: xc1_0.p"))
                    w(A / "D" / "prediction.json", dict(eligible_K0=False, room_K3=False, prediction=None))
                    w(A / "D" / "session.log", "doAnalyses: Too many iterations without convergence\ntran simulation interrupted\nError: measure r31 when(WHEN) : out of interval\n")
                elif T == -20:                         # (b): a measurement failed, the transient completed
                    w(A / "D" / "record.json", dict(status="failed: xc1_0.p"))
                    w(A / "D" / "prediction.json", dict(eligible_K0=False, room_K3=False, prediction=None))
                    w(A / "D" / "session.log", "Error: measure r31 when(WHEN) : out of interval\n")
                elif T == 70:                          # (c): step cut, no record
                    w(I / "status" / "A_chain_T70.started", "x")
                elif T == 125:                         # done, prediction null: not eligible
                    w(A / "D" / "record.json", dict(status="done"))
                    w(A / "D" / "prediction.json", dict(eligible_K0=False, room_K3=False, prediction=None))
                    w(A / "V5" / "prediction.json", dict(prediction=None, v5=dict(eligibility=dict(eligible=False))))
                else:                                  # eligible; at 60 N0 trains to a wrong output; at 85 N0 fails
                    w(A / "D" / "record.json", dict(status="done"))
                    w(A / "D" / "prediction.json", ok_pred)
                    w(A / "V5" / "prediction.json", v5_ok)
                    w(A / "N0" / "noisy_record.json", syn([True, True] if T == 60 else [True, False],
                                                          status="failed: timestep too small" if T == 85 else "done"))
                BC = I / f"BC_T{T}"
                if T == 85:                            # failed probe
                    w(BC / "B_probe" / "readonly_record.json", dict(status="failed: fatal simulator message during: tran"))
                    w(BC / "B_probe" / "session.log", "Warning: singular matrix:  check nodes a and b\n")
                    continue
                w(BC / "B_probe" / "readonly_record.json", dict(status="done"))
                for v in VARIANTS:
                    hot = T in (70, 125)
                    w(BC / f"B_{v}" / "readonly_record.json", readonly([not hot, False], passes=2))
                    w(BC / f"C_{v}" / "noisy_record.json", syn([True, T == 125], word="FF"))
            if inst == "NOT1_1":                       # worker outputs for the identity check
                r0 = analyze_t.run("A", P / "not1.json", I / "A_T0" / "V5" / "prediction.json", I / "A_T0" / "N0" / "noisy_record.json")
                w(I / "analysis" / "A_T0.json", r0)
                bad = json.loads(json.dumps(r0))
                bad["summary"]["n_reads"] += 1
                w(I / "analysis" / "A_T-20.json", bad)  # a worker file beside a not-completed cell
                w(I / "analysis" / "Ci_T85.json", r0)   # a worker "compared" beside a failed probe
        I4 = R / "NOT1_4"                              # the chain stopped before stage D, at the inverters
        w(S / "NOT1_4.json", pred)
        w(I4 / "analysis" / "CONTROLS.json", dict(controls_ok=True))
        w(I4 / "A_T0" / "steps.json", dict(deck=dict(status="done"), inverters=dict(status="failed")))
        w(I4 / "A_T0" / "inverters.log", "Warning: singular matrix\ntran simulation interrupted\n")
        (P / "andor3.json").write_text(json.dumps(spec))
        I5 = R / "ANDOR3_5"                            # amendment 4: arm A from A4_T, the A_T attempt beside it
        w(S / "ANDOR3_5.json", pred)
        w(I5 / "analysis" / "CONTROLS.json", dict(controls_ok=True))
        w(I5 / "T27" / "N0" / "noisy_record.json", syn([True, False]))
        for T in TA_ALL:
            w(I5 / f"A_T{T}" / "steps.json", dict(deck=dict(status="done"), D=dict(status="done"), v5=dict(status="failed")))
        w(I5 / "A4_T0" / "D" / "record.json", dict(status="done"))
        w(I5 / "A4_T0" / "D" / "prediction.json", dict(pred, eligible_K0=True, room_K3=True, status="done"))
        w(I5 / "A4_T0" / "V5" / "prediction.json", dict(pred, v5=dict(eligibility=dict(eligible=True))))
        w(I5 / "A4_T0" / "N0" / "noisy_record.json", syn([True, False]))
        out = run(R, S, P, ["NOT1_1", "NOT1_2", "NOT1_3", "NOT1_4", "ANDOR3_5"])
    c = out["instances"]["NOT1_1"]["cells"]
    t = out["tables"]
    res["eligible and agrees (A 0)"] = c["A_T0"]["cls"] == "eligible" and c["A_T0"]["agree"] is True
    res["eligible and disagrees (A 60)"] = c["A_T60"]["cls"] == "eligible" and c["A_T60"]["agree"] is False
    res["prediction null: not eligible (A 125)"] = c["A_T125"]["cls"] == "not eligible"
    res["interrupted transient: not completed (a)"] = c["A_T-40"]["cls"] == "not completed" and \
        c["A_T-40"]["failure"]["cls"] == "a" and "Too many iterations" in c["A_T-40"]["failure"]["line"]
    res["measurement failed: not completed (b)"] = c["A_T-20"]["failure"]["cls"] == "b"
    res["step cut: not completed (c)"] = c["A_T70"]["failure"] == dict(cls="c", why="step cut: A_chain_T70", line=None)
    res["inverter K0 false counted among not completed"] = t["arm_A_agreement"]["-40"]["not_completed_inverter_K0_false"] == 2
    res["failed probe: four runs not completed (a)"] = all(
        c[k]["cls"] == "not completed" and c[k]["failure"]["cls"] == "a" and c[k]["failure"]["why"].startswith("probe failed")
        for k in ("Bi_T85", "Bii_T85", "Ci_T85", "Cii_T85"))
    res["B holds / fails"] = c["Bi_T0"]["cls"] == "holds" and c["Bi_T70"]["cls"] == "fails"
    res["B first failing"] = out["instances"]["NOT1_1"]["b_first_failing"]["i"]["first"] == dict(cold=None, hot=70)
    res["C follows / too excitable"] = c["Ci_T0"]["cls"] == "follows" and c["Ci_T125"]["cls"] == "does not follow" \
        and c["Ci_T125"]["too_excitable_reads"] == 1
    res["C 85 vs A 85 unavailable when the probe failed"] = out["instances"]["NOT1_1"]["c_vs_a_85"]["i"]["available"] is False
    res["controls failed"] = out["instances"]["NOT1_2"]["cells"]["A_T0"]["failure"]["cls"] == "controls failed" and \
        out["instances"]["NOT1_2"]["cells"]["Bi_T0"]["failure"]["cls"] == "controls failed"
    res["instance without records: every cell (c)"] = all(
        x["failure"]["cls"] == "c" for x in out["instances"]["NOT1_3"]["cells"].values()) and \
        out["instances"]["NOT1_3"]["records_present"] is False
    res["identity check"] = c["A_T0"]["identical_to_worker"] is True and t["identity_check"]["different"] == []
    res["eligibility row counts"] = t["arm_A_eligibility_all"]["0"] == dict(
        of=5, eligible_K0=2, room_K3=2, v5_eligible=2, stage_d_not_completed=3)
    a5 = out["instances"]["ANDOR3_5"]["cells"]
    res["ANDOR3 arm A read from A4_T (amendment 4)"] = a5["A_T0"]["cls"] == "eligible" and a5["A_T0"]["agree"] is True \
        and a5["A_T0"]["folder"] == "A4_T0" and a5["A_T0"]["runbook_2_attempt"]["v5"] == "failed" \
        and a5["A_T60"]["cls"] == "not completed" and a5["A_T60"]["failure"]["cls"] == "c"
    res["N0 failed: not completed, eligibility kept (case 1)"] = c["A_T85"]["cls"] == "not completed" and \
        t["arm_A_eligibility_all"]["85"]["eligible_K0"] == 1
    weak = dict(summary=dict(differences=[dict(what="cell bits", slot=4, cells={"c2_0": dict(
        direction="too weak (silent, predicted F): repairable by a dose")})]))
    excit = dict(summary=dict(differences=[dict(what="cell bits", slot=4, cells={"c2_0": dict(
        direction="too excitable (F, predicted silent): not repairable by learning")})]))
    cw, ce = classify_c(weak), classify_c(excit)
    res["C: too weak with right outputs follows (case 2)"] = cw["cls"] == "follows" and \
        cw["identical_on_every_cell_and_output"] is False
    res["C: too excitable cell does not follow (case 2)"] = ce["cls"] == "does not follow" and ce["too_excitable_reads"] == 1
    res["C: writes on silent reads"] = c["Ci_T0"]["writes_on_firing_reads"] == []
    res["worker compared, not compared here (case 3)"] = [x["cell"] for x in
        t["identity_check"]["worker_compared_not_compared_here"]] == ["A_T-20", "Ci_T85"]
    res["chain stopped before stage D: classed from steps.json"] = \
        out["instances"]["NOT1_4"]["cells"]["A_T0"]["failure"]["cls"] == "a" and \
        out["instances"]["NOT1_4"]["cells"]["A_T0"]["failure"]["why"].startswith("chain stopped at inverters")
    res["instances from AMENDMENT_1 (54)"] = len(instances_from_amendment_1()) == 54 and \
        len(set(instances_from_amendment_1())) == 54
    print(json.dumps(res, indent=1))
    return all(res.values())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "selftest":
        sys.exit(0 if selftest() else 1)
    if len(a) < 5 or a[0] != "run":
        print(__doc__)
        sys.exit(2)
    only = a[a.index("--instances") + 1].split(",") if "--instances" in a else None
    r = run(a[1], a[2], a[3], only)
    Path(a[4]).write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
    print(json.dumps(r["tables"], indent=1))
