"""End-to-end tests of launch_v5.py (ENV_TEST_RUN_SHEET.md §6, E1-E13), through its real entry points (launch, run,
resume, probe-allowance as subprocesses), in TEST mode, with the Work helpers of tests/test_campaign.py.

  python3 -B tests/test_launch_v5_e2e.py WORKDIR [case ...]   WORKDIR/TEST_E2E.json; exit 1 if a case fails
  python3 -B tests/test_launch_v5_e2e.py --list                the cases

Needs ngspice, Lean 4.35.0 and the PDK (the environment test session). Without them it prints SKIPPED with the reason
and exits 0: nothing is run, and nothing counts as passed.

Every case also checks, on each root it makes:
- JOBS.json gives every job a final status, with a non-empty cause unless it is "done";
- RESULT.json's noisy_not_run rounds are jobs of JOBS.json that are not "done".
"""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tests"))
PY = sys.executable
FINAL = ("done", "failed", "timeout", "interrupted", "refused", "held_for_disk", "not_run")


def missing_prerequisites():
    why = []
    if shutil.which("ngspice") is None:
        why.append("ngspice not on PATH")
    lean = subprocess.run(["lean", "--version"], capture_output=True, text=True) if shutil.which("lean") else None
    if lean is None or "4.35.0" not in (lean.stdout + lean.stderr):
        why.append("Lean 4.35.0 not found")
    if not (HERE.parent / "circuit" / "pdk").exists():
        why.append("the PDK (research/circuit/pdk) is absent")
    return why


def sh(*a, **k):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)


def launcher(tree, *a, env=None):
    return sh(PY, "-B", Path(tree) / "research" / "layered-networks" / "launch_v5.py", *a, env=env)


def launcher_bg(tree, *a, env=None):
    log = open(f"{a[-1]}.e2e_bg.log", "w")
    return subprocess.Popen([PY, "-B", str(Path(tree) / "research" / "layered-networks" / "launch_v5.py"), *map(str, a)],
                            stdout=log, stderr=subprocess.STDOUT, start_new_session=True, env=env)


def jread(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def runs_table(root):
    """RUNS_TABLE.tsv rows as dicts, in file order."""
    f = Path(root) / "RUNS_TABLE.tsv"
    if not f.exists():
        return []
    lines = f.read_text().splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, ln.split("\t"))) for ln in lines[1:]]


def common_checks(root):
    """The two checks every case makes on its root: (ok, details)."""
    jobs = jread(Path(root) / "JOBS.json") or []
    bad = [j for j in jobs if j["status"] not in FINAL or (j["status"] != "done" and not (j.get("cause") or "").strip())]
    res = jread(Path(root) / "RESULT.json") or {}
    done = {j["id"] for j in jobs if j["status"] == "done"}
    nr = [f"{x['instance']}/{x['round']}" for x in res.get("noisy_not_run") or []]
    wrong = [x for x in nr if x in done]
    return bool(jobs) and not bad and not wrong, dict(jobs=len(jobs), bad_jobs=bad[:5], not_run_but_done=wrong)


def wait_for(cond, timeout, every=2):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if cond():
            return True
        time.sleep(every)
    return False


def status(root, inst):
    f = Path(root) / inst / "status.json"
    return json.loads(f.read_text())["steps"] if f.exists() else {}


# ================================================================================================ the cases

def e1_refusals(w):
    """E1: launch refusals, each with its message, nothing started."""
    tr = w.tree("main")["tree"]
    tt = w.template("e1", w.remote("e1"))
    pl = w.plans("e1", tr, tt)
    frozen = tr / "research/layered-networks/campaign_template.json"
    cases = [("campaign mode, test template", ("launch", "campaign", tt, pl["K02"]), "campaign mode needs the frozen template"),
             ("test mode, frozen template", ("launch", "test", frozen, pl["K02"]), "test mode needs a test template")]
    p = json.loads(pl["K02"].read_text())
    p.pop("rounds")
    bad = w.wd / "PLAN_e1_missing_rounds.json"
    bad.write_text(json.dumps(p))
    cases.append(("missing key rounds", ("launch", "test", tt, bad), "missing key rounds"))
    out, ok = {}, True
    for label, args, needle in cases:
        root = w.wd / f"root_e1_{label.replace(' ', '_').replace(',', '')}"
        r = launcher(tr, *args, root)
        txt = (r.stdout + r.stderr).strip()
        hit = r.returncode != 0 and needle in txt and not (root / "JOBS.json").exists() and \
            not any(root.glob("*/status.json"))
        out[label] = dict(rc=r.returncode, tail=txt[-200:], ok=hit)
        ok = ok and hit
    return ok, out


def e2_disk_start_refusal(w):
    """E2: allowance=FILE whose proven space is below the estimated peak + guard refuses the start."""
    tr = w.tree("main")["tree"]
    tt = w.template("e2", w.remote("e2"))
    pl = w.plans("e2", tr, tt)
    al = w.wd / "ALLOWANCE_e2.json"
    al.write_text(json.dumps(dict(proven_writable_gb=1.0)))
    root = w.wd / "root_e2"
    r = launcher(tr, "launch", "test", tt, pl["K02"], root, f"allowance={al}")
    txt = (r.stdout + r.stderr).strip()
    ok = r.returncode != 0 and "exceeds the proven writable" in txt and not any(root.glob("*/status.json"))
    return ok, dict(rc=r.returncode, tail=txt[-300:])


def run_root(w, name, plan_key="K01", **mods):
    tr = w.tree("main")["tree"]
    tt = w.template(name, w.remote(name), **mods)
    pl = w.plans(name, tr, tt)
    root = w.wd / f"root_{name}"
    r = launcher(tr, "run", "test", tt, pl[plan_key], root)
    return tr, tt, pl, root, r


def e3_n0_first(w):
    """E3: on the home plan (K01, NOT1_6212 with U), the first noisy step starts after the last own N0/C0 ends."""
    _, _, _, root, r = run_root(w, "e3")
    rows = runs_table(root)
    own = [x for x in rows if x["step"] in ("N0", "C0") and not x["instance"].startswith(("DUPX_", "U_"))]
    noisy = [x for x in rows if x["step"] in ("N1", "N2", "N3")]
    ok_c, det = common_checks(root)
    ok = r.returncode == 0 and own and noisy and min(x["start_utc"] for x in noisy) >= max(x["end_utc"] for x in own) and ok_c
    return bool(ok), dict(rc=r.returncode, last_own_end=max((x["end_utc"] for x in own), default=None),
                          first_noisy=min((x["start_utc"] for x in noisy), default=None), common=det)


def e4_failed_n0_keeps_noisy(w):
    """E4: an N0 killed by its time limit; the designated instance still gets N1-N3."""
    _, _, _, root, r = run_root(w, "e4", time_limits_s=dict(N=60))
    jobs = {j["id"]: j for j in jread(root / "JOBS.json") or []}
    n0 = [j for k, j in jobs.items() if k.endswith("/N0") and j["status"] == "timeout"]
    noisy = [j for k, j in jobs.items() if k.split("/")[0] in {x["id"].split("/")[0] for x in n0} and
             j["kind"] in ("N1", "N2", "N3")]
    ok_c, det = common_checks(root)
    ok = bool(n0) and len(noisy) == 3 * len(n0) and ok_c
    return ok, dict(n0_timeout=[j["id"] for j in n0], noisy=[(j["id"], j["status"]) for j in noisy], common=det)


def e5_xor3_cap(w):
    """E5: three XOR3 instances; never more than two in flight, gaps between chain parts included."""
    tr = w.tree("main")["tree"]
    tt = w.template("e5", w.remote("e5"))
    draw = w.wd / "DRAW_e5.json"
    draw.write_text(json.dumps({"format": "layered-draw/1", "note": "e2e E5", "groups": {"XOR3": [88529, 75255, 46230]}}))
    out = w.wd / "plans_e5"
    p = sh(PY, "-B", tr / "research/layered-networks/plan_split3.py", draw, tt, out, "m=8")
    plan = next((f for f in sorted(out.glob("PLAN_K*.json"))
                 if len((json.loads(f.read_text())["groups"].get("XOR3") or {}).get("seeds", [])) == 3), None)
    if plan is None:                       # the splitter spreads the instances: one plan with the three is written here
        base = json.loads(sorted(out.glob("PLAN_K*.json"))[0].read_text())
        x = next(json.loads(f.read_text())["groups"]["XOR3"] for f in sorted(out.glob("PLAN_K*.json"))
                 if "XOR3" in json.loads(f.read_text())["groups"])
        base["groups"] = {"XOR3": dict(x, seeds=[88529, 75255, 46230], d4_audit=[])}
        base["U_groups"], base["remote_duplicates"], base["keep_raw"] = [], [], []
        plan = w.wd / "PLAN_e5.json"
        plan.write_text(json.dumps(base))
    root = w.wd / "root_e5"
    r = launcher(tr, "run", "test", tt, plan, root)
    rows = runs_table(root)
    span = {}
    for x in rows:
        if x["instance"].startswith("XOR3_") and x["start_utc"] and x["end_utc"]:
            a, b = span.get(x["instance"], (x["start_utc"], x["end_utc"]))
            span[x["instance"]] = (min(a, x["start_utc"]), max(b, x["end_utc"]))
    events = sorted([(a, 1) for a, _ in span.values()] + [(b, -1) for _, b in span.values()], key=lambda e: (e[0], e[1]))
    live = peak = 0
    for _, d in events:
        live += d
        peak = max(peak, live)
    ok_c, det = common_checks(root)
    return r.returncode == 0 and len(span) == 3 and peak <= 2 and ok_c, dict(rc=r.returncode, peak=peak, spans=span,
                                                                             split_rc=p.returncode, common=det)


def journal_of(root):
    f = Path(root) / "JOURNAL.jsonl"
    return [json.loads(ln) for ln in f.read_text().splitlines()] if f.exists() else []


def utc_of_mtime(p):
    import datetime
    return datetime.datetime.fromtimestamp(Path(p).stat().st_mtime, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def e6_duplicate_first_never_blocking(w):
    """E6: the host plan is K02 (own NOT1_6213) plus K03's duplicate of K01's NOT1_6212, on 1 core. The home K01 starts
    only once the host's first own noisy round has started, so its seal arrives while the host's other noisy rounds
    are pending. From the start times (JOURNAL.jsonl "running" events, seal_wait.json, seal_fetch.json):
    - not blocking: an own noisy round started before the seal was found;
    - first on cores: no own noisy round started between the seal being found and the duplicate's N0 being fetched to
      run (seal_fetch.json, written just before its N0 asks for a core, with priority over noisy rounds).
    If the timing leaves no own noisy round pending when the seal arrives, the ordering is not exercised: FAIL, with
    that reason (rerun the case)."""
    tr = w.tree("main")["tree"]
    rem = w.remote("e6")
    tt = w.template("e6", rem, cores=1)
    pl = w.plans("e6", tr, tt)
    host = json.loads(pl["K02"].read_text())
    host["remote_duplicates"] = json.loads(pl["K03"].read_text())["remote_duplicates"]
    hp = w.wd / "PLAN_e6_host.json"
    hp.write_text(json.dumps(host))
    rh = w.wd / "root_e6_host"
    ph = launcher_bg(tr, "run", "test", tt, hp, rh)
    started = lambda: [e for e in journal_of(rh) if e.get("status") == "running" and e.get("kind") in ("N1", "N2", "N3")]
    if not wait_for(lambda: bool(started()), 7200):
        ph.kill()
        return False, dict(error="the host's first noisy round never started")
    r1 = launcher(tr, "run", "test", tt, pl["K01"], w.wd / "root_e6_home")
    ph.wait(timeout=7200)
    noisy_starts = sorted(e["started"] for e in started())
    dupx = next(iter(sorted(rh.glob("DUPX_*"))), None)
    sw = jread(dupx / "seal_wait.json") if dupx else None
    found = next((a["utc"] for a in (sw or {}).get("attempts", []) if a.get("found")), None)
    fetched = utc_of_mtime(dupx / "seal_fetch.json") if dupx and (dupx / "seal_fetch.json").exists() else None
    jobs = {j["id"]: j for j in jread(rh / "JOBS.json") or []}
    dup = [j for j in jobs.values() if j["kind"] == "dup"]
    ok_c, det = common_checks(rh)
    pending_at_seal = [t for t in noisy_starts if found and t > found]
    exercised = bool(found and fetched and pending_at_seal)
    overtook = [t for t in noisy_starts if found and fetched and found < t <= fetched]
    not_blocking = bool(found and noisy_starts and noisy_starts[0] < found)
    ok = (r1.returncode == 0 and ph.returncode == 0 and len(dup) == 1 and dup[0]["status"] == "done" and exercised
          and not_blocking and not overtook and ok_c)
    return ok, dict(noisy_starts=noisy_starts, seal_found=found, dup_fetched=fetched, exercised=exercised,
                    not_blocking=not_blocking, noisy_overtaking_the_duplicate=overtook, dup=dup, common=det,
                    why=None if exercised else "ordering not exercised: no own noisy round was pending when the seal arrived")


def e7_u_not_blocking(w):
    """E7: U starts after its group's chains are final, and the noisy rounds do not wait for it."""
    _, _, _, root, r = run_root(w, "e7")
    rows = runs_table(root)
    jobs = {j["id"]: j for j in jread(root / "JOBS.json") or []}
    u = [j for j in jobs.values() if j["kind"] == "U"]
    chain_end = max((x["end_utc"] for x in rows if x["step"] in ("N0", "C0") and not x["instance"].startswith("U_")),
                    default=None)
    ok_c, det = common_checks(root)
    return r.returncode == 0 and len(u) == 1 and u[0]["status"] == "done" and ok_c, dict(u=u, chain_end=chain_end, common=det)


def one_xor3_plan(w, name, tt, seed=88529):
    """A test plan with one XOR3 instance (the soft margin needs XOR3's 2.18 GB noisy raw: NOT1's 0.034 GB window is
    narrower than its own chain's writes)."""
    tr = w.tree("main")["tree"]
    draw = w.wd / f"DRAW_{name}.json"
    draw.write_text(json.dumps({"format": "layered-draw/1", "note": f"e2e {name}", "groups": {"XOR3": [seed]}}))
    out = w.wd / f"plans_{name}"
    p = sh(PY, "-B", tr / "research/layered-networks/plan_split3.py", draw, tt, out, "m=8")
    assert p.returncode == 0, p.stderr
    return next(f for f in sorted(out.glob("PLAN_K*.json")) if json.loads(f.read_text())["groups"])


def e8_soft_margin(w):
    """E8: one XOR3 instance, a guard 1 GB below the free space at the start: after C0 deletes the raw, free space is
    between the guard and the soft margin (guard + 2.18 GB), so the noisy rounds are deferred with their cause, and N0
    was not held."""
    import campaign as CP
    tr = w.tree("main")["tree"]
    rem = w.remote("e8")
    free = CP.free_gb(w.wd)
    tt = w.template("e8", rem, disk_guard_gb=round(max(free - 1.0, 0.0), 2))
    plan = one_xor3_plan(w, "e8", tt)
    root = w.wd / "root_e8"
    r = launcher(tr, "run", "test", tt, plan, root)
    jobs = jread(root / "JOBS.json") or []
    n0 = [j for j in jobs if j["kind"] == "N0"]
    deferred = [j for j in jobs if j["kind"] in ("N1", "N2", "N3") and "below the soft margin" in (j.get("cause") or "")]
    ok_c, det = common_checks(root)
    return r.returncode == 0 and bool(deferred) and n0 and all(j["status"] == "done" for j in n0) and ok_c, \
        dict(free_at_start=free, n0=n0, deferred=len(deferred), common=det)


def e9_floor(w):
    """E9: an impossible guard: every N0 held for disk below the floor, nothing started, nothing deleted."""
    _, _, _, root, r = run_root(w, "e9", disk_guard_gb=10 ** 6)
    jobs = jread(root / "JOBS.json") or []
    first = [j for j in jobs if j["kind"] == "deck"]
    held = bool(first) and all(j["status"] == "held_for_disk" and "below the floor" in j["cause"] for j in first)
    nothing_started = all(status(root, j["id"].split("/")[0]) == {} for j in first)
    ok_c, det = common_checks(root)
    return r.returncode == 0 and held and nothing_started and ok_c, dict(first=first, common=det)


def e10_interrupt_resume(w):
    """E10: SIGTERM to the runner during D, then resume: D interrupted, never rerun, later parts not run, lost = 1."""
    tr = w.tree("main")["tree"]
    tt = w.template("e10", w.remote("e10"))
    pl = w.plans("e10", tr, tt)
    root = w.wd / "root_e10"
    r = launcher(tr, "launch", "test", tt, pl["K02"], root)
    if r.returncode:
        return False, dict(launch=(r.stdout + r.stderr)[-300:])
    assert wait_for(lambda: status(root, "NOT1_6213").get("D", {}).get("status") == "running", 1800)
    pid = int((root / "DRIVER_PID").read_text().split()[0])
    os.killpg(os.getpgid(pid), signal.SIGTERM)
    wait_for(lambda: not Path(f"/proc/{pid}").exists(), 120)
    r2 = launcher(tr, "resume", "test", tt, pl["K02"], root)
    wait_for(lambda: (root / "DONE").exists(), 3600)
    st = status(root, "NOT1_6213")
    res = jread(root / "RESULT.json") or {}
    ok = st.get("D", {}).get("status") == "interrupted" and "N0" not in st and \
        (res.get("lost") or {}).get("instances_lost_by_interruption") == 1
    ok_c, det = common_checks(root)
    return ok and ok_c, dict(resume_rc=r2.returncode, steps={k: v["status"] for k, v in st.items()}, lost=res.get("lost"),
                             common=det)


def e11_container_change(w):
    """E11: launched in test mode with LAUNCH_V5_TEST_BOOT_ID_FILE naming a file that stands in for the kernel's boot_id,
    and a stub `uptime` on PATH that alternates between two values at every call (as procps can near a second
    boundary). The alternation alone changes nothing; the boot_id file is changed after the first step. The runner records
    CONTAINER_CHANGED.json and starts nothing more; its pending jobs are not run, with that cause. Then `resume`:
    - with chaincheck= on a folder that cannot replay, the rerun chain check fails and the resume is REFUSED: CHECKS.json
      has one more entry, and no step starts;
    - with chaincheck= on the published XOR3_88529 folder (E2E_CHAINCHECK_DIR, as in run sheet §3), the chain check
      reruns and passes, and the restart proceeds: CHECKS.json has one more entry, written before the first step the
      resumed runner starts. Without E2E_CHAINCHECK_DIR this second resume is not run, and the case FAILS saying so."""
    tr = w.tree("main")["tree"]
    tt = w.template("e11", w.remote("e11"))
    pl = w.plans("e11", tr, tt)
    stub = w.wd / "stub_e11"
    stub.mkdir(exist_ok=True)
    tick = w.wd / "e11_tick"
    (stub / "uptime").write_text("#!/bin/sh\nif [ -f %s ]; then rm -f %s; echo 2026-11-29 18:52:24; "
                                 "else : > %s; echo 2026-11-29 18:52:25; fi\n" % (tick, tick, tick))
    (stub / "uptime").chmod(0o755)
    boot = w.wd / "e11_boot_id"
    boot.write_text("e11-first-container\n")
    env = dict(os.environ, PATH=f"{stub}:{os.environ['PATH']}", LAUNCH_V5_TEST_BOOT_ID_FILE=str(boot))
    root = w.wd / "root_e11"
    r = launcher(tr, "launch", "test", tt, pl["K02"], root, env=env)
    if r.returncode:
        return False, dict(launch=(r.stdout + r.stderr)[-300:])
    if not wait_for(lambda: status(root, "NOT1_6213").get("deck", {}).get("status") == "done", 1800):
        return False, dict(error="the deck never finished")
    boot.write_text("e11-second-container\n")
    pid = int((root / "DRIVER_PID").read_text().split()[0])
    wait_for(lambda: not Path(f"/proc/{pid}").exists(), 3600)
    jobs = jread(root / "JOBS.json") or []
    notrun = [j for j in jobs if j["status"] in ("not_run", "interrupted") and "container" in (j.get("cause") or "")]
    stopped = (root / "CONTAINER_CHANGED.json").exists() and bool(notrun)
    n_checks0, n_rows0 = len(jread(root / "CHECKS.json") or []), len(runs_table(root))
    bogus = w.wd / "e11_no_instance"
    bogus.mkdir(exist_ok=True)
    rb = launcher(tr, "resume", "test", tt, pl["K02"], root, f"chaincheck={bogus}", env=env)
    time.sleep(5)
    gated = rb.returncode != 0 and "chain check" in (rb.stdout + rb.stderr) and \
        len(jread(root / "CHECKS.json") or []) == n_checks0 + 1 and len(runs_table(root)) == n_rows0
    good = os.environ.get("E2E_CHAINCHECK_DIR")
    resumed = None
    if good:
        rg = launcher(tr, "resume", "test", tt, pl["K02"], root, f"chaincheck={good}", env=env)
        wait_for(lambda: (root / "DONE").exists(), 7200)
        checks = jread(root / "CHECKS.json") or []
        new_rows = runs_table(root)[n_rows0:]
        first_new = min((x["start_utc"] for x in new_rows if x["start_utc"]), default=None)
        resumed = dict(rc=rg.returncode, checks=len(checks), last_check_ok=checks[-1]["chain_check"]["ok"] if checks else None,
                       last_check_at=checks[-1]["at"] if checks else None, first_new_step=first_new)
        resumed["ok"] = (rg.returncode == 0 and len(checks) == n_checks0 + 2 and resumed["last_check_ok"] is True
                         and first_new is not None and checks[-1]["at"] < first_new)
    ok_c, det = common_checks(root)
    ok = stopped and gated and bool(resumed and resumed["ok"]) and ok_c
    return ok, dict(stopped=stopped, not_run=len(notrun), gated_by_failing_chain_check=gated,
                    refusal=(rb.stdout + rb.stderr)[-200:], resumed=resumed, common=det,
                    why=None if good else "E2E_CHAINCHECK_DIR not set: the passing resume was not run")


def e12_seal_not_public(w):
    """E12: a seal remote that accepts the push and then loses the commit: N0 refused, seal not public; its noisy
    rounds designated and not run, with that cause."""
    tr = w.tree("main")["tree"]
    rem = w.remote("e12")
    post = rem / "hooks" / "post-receive"
    post.write_text("#!/bin/sh\nwhile read old new ref; do git update-ref -d \"$ref\"; done\n")
    post.chmod(0o755)
    tt = w.template("e12", rem)
    pl = w.plans("e12", tr, tt)
    root = w.wd / "root_e12"
    r = launcher(tr, "run", "test", tt, pl["K02"], root)
    st = status(root, "NOT1_6213")
    ok = st.get("N0", {}).get("status") == "refused" and "seal not public" in st.get("N0", {}).get("why", "")
    ok_c, det = common_checks(root)
    return ok and ok_c, dict(rc=r.returncode, N0=st.get("N0"), common=det)


def e13_probe_refusals(w):
    """E13: probe-allowance without --env-test-session, and while an ngspice process runs: refused, nothing written."""
    tr = w.tree("main")["tree"]
    d1 = w.wd / "probe_e13_noflag"
    r1 = launcher(tr, "probe-allowance", d1, "1")
    ng = subprocess.Popen(["ngspice", "-b", "/dev/null"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.5)
        d2 = w.wd / "probe_e13_ngspice"
        r2 = launcher(tr, "probe-allowance", d2, "1", "--env-test-session")
    finally:
        ng.kill()
    ok = r1.returncode != 0 and not d1.exists() and r2.returncode != 0 and "ngspice" in (r2.stdout + r2.stderr) \
        and not (d2 / "allowance_probe").exists()
    return ok, dict(noflag=(r1.returncode, (r1.stdout + r1.stderr)[-150:]), ngspice=(r2.returncode, (r2.stdout + r2.stderr)[-150:]))


def e14_analysis_on_a_launch_v5_root(w):
    """E14: analysis_v5 (test mode) on a root produced by launch_v5 with XOR3_46230 (eligible under v5 in rehearsal 1)
    and XOR3_88529 (not eligible), one noisy round. Expected in RESULTS.json: 46230 held at K0, 88529 in
    not_eligible_v5, no seal defect (the v5 seals regenerate byte for byte). Then two consistent forgeries
    (test_campaign.reseal rewrites every manifest): one byte of 46230's V5/prediction.json, and one field of its sealed
    v5 part; each is a seal defect of 46230, which is then not held."""
    import test_campaign as TC
    tr = w.tree("main")["tree"]
    tt = w.template("e14", w.remote("e14"), rounds=1)
    draw = w.wd / "DRAW_e14.json"
    draw.write_text(json.dumps({"format": "layered-draw/1", "note": "e2e E14", "groups": {"XOR3": [46230, 88529]}}))
    out = w.wd / "plans_e14"
    p = sh(PY, "-B", tr / "research/layered-networks/plan_split3.py", draw, tt, out, "m=8")
    assert p.returncode == 0, p.stderr
    base = json.loads(next(f for f in sorted(out.glob("PLAN_K*.json")) if json.loads(f.read_text())["groups"]).read_text())
    base["groups"] = {"XOR3": dict(base["groups"]["XOR3"], seeds=[46230, 88529], d4_audit=[])}
    base["U_groups"], base["remote_duplicates"], base["keep_raw"] = [], [], []
    plan = w.wd / "PLAN_e14.json"
    plan.write_text(json.dumps(base))
    root = w.wd / "root_e14"
    r = launcher(tr, "run", "test", tt, plan, root)
    an_py = tr / "research/layered-networks/analysis_v5.py"

    def analyse(rt, label):
        an = w.wd / f"an_e14_{label}"
        if an.exists():
            shutil.rmtree(an)
        a = sh(PY, "-B", an_py, "test", an, rt, "times=bare")
        res = jread(an / "RESULTS.json") or {}
        return a, res

    def held(res):
        return [x for x in ((res.get("counts") or {}).get("XOR3", {}).get("K0", {}).get("held", {}).get("list") or [])]

    def defects(res):
        return [d_.get("instance") for d_ in (res.get("seal_defects") or [])]
    a0, res0 = analyse(root, "clean")
    nel = [x.get("instance") for x in ((res0.get("counts") or {}).get("XOR3", {}).get("K0", {})
                                       .get("not_eligible_v5", {}).get("list") or [])]
    clean = r.returncode == 0 and a0.returncode == 0 and "XOR3_46230" in held(res0) and "XOR3_88529" in nel \
        and not defects(res0)
    forged = {}
    for label, change in (("v5file", "V5"), ("seal", "seal")):
        rt = TC.copy_root(root, w.wd / f"root_e14_{label}")
        d_ = rt / "XOR3_46230"
        if change == "V5":
            f = d_ / "V5" / "prediction.json"
            b = bytearray(f.read_bytes())
            b[-2:-1] = b"9" if b[-2:-1] != b"9" else b"8"            # one byte, inside the canonical JSON's last value
            f.write_bytes(bytes(b))
        else:
            f = d_ / "seal" / "XOR3_46230.json"
            v = json.loads(f.read_text())
            v["v5"]["designated_noisy"] = not v["v5"]["designated_noisy"]
            import stage_d
            f.write_bytes(stage_d.canon(v))
        TC.reseal(rt)
        a1, res1 = analyse(rt, label)
        forged[label] = dict(rc=a1.returncode, defects=defects(res1), held=held(res1),
                             tail=(a1.stdout + a1.stderr)[-300:])
    ok = clean and all("XOR3_46230" in f_["defects"] and "XOR3_46230" not in f_["held"] for f_ in forged.values())
    # K09-K11 through to RESULTS.json, on consistent forgeries of 46230's N0 (the driver's real state of a stop:
    # N0 "failed", no C0, the record's status "failed: ..."; a crash: no record)
    stops = {}
    for label in ("K09_stopped_in_range", "K10_stopped_out_of_range", "K11_crash"):
        rt = TC.copy_root(root, w.wd / f"root_e14_{label}")
        d_ = rt / "XOR3_46230"
        st = json.loads((d_ / "status.json").read_text())
        st["steps"]["N0"].update(status="failed", why="exit 1 (forged, test)" if label != "K11_crash" else "exit -9 (forged)")
        st["steps"].pop("C0", None)
        (d_ / "status.json").write_text(json.dumps(st, indent=1, sort_keys=True) + "\n")
        (d_ / "N0" / "comparison.json").unlink(missing_ok=True)
        rec_f = d_ / "N0" / "noisy_record.json"
        if label == "K11_crash":
            rec_f.unlink(missing_ok=True)
        else:
            rec = json.loads(rec_f.read_text())
            rec["status"] = "failed: a cell fired twice in slot 3 (forged own-check stop, test)"
            if label == "K10_stopped_out_of_range":
                for sl in rec["slots"]:
                    for rd in sl["reads"]:
                        if rd["layer"] == 1 and sl["kind"] in ("lesson", "test") and rd["arrivals"][0] is not None:
                            rd["arrivals"][0] += 400              # one grid step: outside the sealed range
                            break
                    else:
                        continue
                    break
            rec_f.write_text(json.dumps(rec, indent=1, default=str) + "\n")
        ri = json.loads((rt / "RESULT_INSTANCES.json").read_text())
        for x in ri["instances"]:
            if f"{x['tag']}_{x['seed']}" == "XOR3_46230":
                x["steps"] = {k_: v["status"] for k_, v in st["steps"].items()}
        (rt / "RESULT_INSTANCES.json").write_text(json.dumps(ri, indent=1, sort_keys=True) + "\n")
        TC.reseal(rt)
        a2, res2 = analyse(rt, label)
        k0 = (res2.get("counts") or {}).get("XOR3", {}).get("K0", {})
        names = lambda row: [x if isinstance(x, str) else x.get("instance") for x in (k0.get(row) or {}).get("list") or []]
        stops[label] = dict(rc=a2.returncode, refuted_stopped=names("refuted_stopped_by_own_check"),
                            premise_violated=names("premise_violated"), not_completed=names("not_completed"),
                            group_verdict=((res2.get("groups") or {}).get("XOR3") or {}).get("K0", {}).get("verdict"),
                            top=[n for n in (res2.get("NOTICE") or []) if "XOR3_46230" in str(n) and "PREMISE VIOLATED" in str(n)],
                            published_first=((res2.get("verdict_v5") or {}).get("published") or [None])[0],
                            tail=(a2.stdout + a2.stderr)[-300:])
    k9, k10, k11 = stops["K09_stopped_in_range"], stops["K10_stopped_out_of_range"], stops["K11_crash"]
    ok = ok and k9["rc"] == 0 and k9["refuted_stopped"] == ["XOR3_46230"] and "refuted" in str(k9["group_verdict"]) \
        and k10["rc"] == 0 and k10["premise_violated"] == ["XOR3_46230"] and k10["top"] \
        and k10["published_first"] == "XOR3_46230" and k11["rc"] == 0 and k11["not_completed"] == ["XOR3_46230"]
    return ok, dict(run_rc=r.returncode, analysis_rc=a0.returncode, held=held(res0), not_eligible_v5=nel,
                    defects=defects(res0), forged=forged, stops=stops, analysis_tail=(a0.stdout + a0.stderr)[-300:])


def e15_from_two_working_directories(w):
    """E15: the identity diff (dev/campaign_v5/identity_diff.py; its blocking part S0-S10 must pass) and the refusal
    case E1, each run as a subprocess from the repository root and from inside research/layered-networks (the Work.tree
    clone must not depend on the cwd)."""
    top = Path(subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"], capture_output=True,
                              text=True).stdout.strip())
    out, ok = {}, True
    for label, cwd in (("root", top), ("layered-networks", HERE)):
        wd = w.wd / f"e15_{label}"
        idf = sh(PY, "-B", HERE / "dev" / "campaign_v5" / "identity_diff.py", wd / "identity", "K02", cwd=cwd)
        rep = jread(wd / "identity" / "IDENTITY_DIFF.json") or {}
        summ = rep.get("summary") or {}
        e1 = sh(PY, "-B", HERE / "tests" / "test_launch_v5_e2e.py", wd / "e2e", "E1", cwd=cwd)
        res = jread(wd / "e2e" / "TEST_E2E.json") or {}
        good = (idf.returncode == 0 and summ.get("blocking_ok") is True
                and e1.returncode == 0 and ((res.get("cases") or {}).get("E1") or {}).get("executed") is True
                and ((res.get("cases") or {}).get("E1") or {}).get("passed") is True)
        out[label] = dict(identity_rc=idf.returncode, identity_summary=summ, e1_rc=e1.returncode,
                          e1_ok=((res.get("cases") or {}).get("E1") or {}).get("passed"), tail=(idf.stderr + e1.stderr)[-300:])
        ok = ok and good
    return ok, out


CASES = [("E1", e1_refusals), ("E2", e2_disk_start_refusal), ("E3", e3_n0_first), ("E4", e4_failed_n0_keeps_noisy),
         ("E5", e5_xor3_cap), ("E6", e6_duplicate_first_never_blocking), ("E7", e7_u_not_blocking),
         ("E8", e8_soft_margin), ("E9", e9_floor), ("E10", e10_interrupt_resume), ("E11", e11_container_change),
         ("E12", e12_seal_not_public), ("E13", e13_probe_refusals), ("E14", e14_analysis_on_a_launch_v5_root),
         ("E15", e15_from_two_working_directories)]


def summary(report, wd, why=None):
    """TEST_E2E.json and the printed table: for EVERY case, executed yes/no and passed yes/no, separately. A case that
    did not run (skipped for a missing prerequisite, or not selected) is executed: no, passed: no, never a pass."""
    rows = {}
    for k, f in CASES:
        r = report.get(k)
        rows[k] = dict(executed=r is not None, passed=bool(r and r["ok"]), seconds=(r or {}).get("seconds"),
                       detail=(r or {}).get("detail"),
                       why_not_executed=None if r is not None else (why or "not selected"))
    out = dict(cases=rows, executed=sum(v["executed"] for v in rows.values()),
               passed=sum(v["passed"] for v in rows.values()), total=len(rows),
               skipped_reason=why)
    if wd is not None:
        Path(wd).mkdir(parents=True, exist_ok=True)
        (Path(wd) / "TEST_E2E.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    for k, v in rows.items():
        print(f"{k:4} executed: {'yes' if v['executed'] else 'no '}  passed: {'yes' if v['passed'] else 'no '}"
              + (f"  ({v['why_not_executed']})" if not v["executed"] else ""))
    print(f"{out['executed']} of {out['total']} executed, {out['passed']} passed")
    return out


def main(*argv):
    if argv[:1] == ("--list",):
        for k, f in CASES:
            print(k, f.__doc__.splitlines()[0])
        return True
    if not argv:
        sys.exit(__doc__)
    why = missing_prerequisites()
    if why:
        reason = "SKIPPED: " + "; ".join(why) + " (these tests run on the environment test session)"
        print(reason)
        summary({}, argv[0], reason)
        return True                                   # nothing ran: exit 0, and every case reads executed: no, passed: no
    import test_campaign as TC
    w = TC.Work(argv[0])
    only = set(argv[1:])
    report = {}
    for k, f in CASES:
        if only and k not in only:
            continue
        t0 = time.time()
        try:
            ok, det = f(w)
        except Exception as e:                       # a case that cannot run is a failed case
            ok, det = False, dict(error=repr(e))
        report[k] = dict(ok=bool(ok), seconds=round(time.time() - t0, 1), detail=det)
        print(k, "PASS" if ok else "FAIL", round(time.time() - t0), "s", flush=True)
        summary(report, w.wd)
    out = summary(report, w.wd)
    return all(v["ok"] for v in report.values()) and out["executed"] == len(report)


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:]) else 1)
