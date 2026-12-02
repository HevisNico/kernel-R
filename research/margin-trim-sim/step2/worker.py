"""Step 2 of the margin-trim simulation: the procedure every worker runs, through one entry point:

  trimsim.py step2 prepare W        checks, kernel library, published files, control (i) (decks, no simulation)
  trimsim.py step2 stage_d W        per instance: untrimmed reproduction (stops everything on a failure) and the
                                    trimmed chain up to the trimmed seal
  trimsim.py step2 gate             the staged-content gate, before every commit
  trimsim.py step2 runs W COMMIT    N0..N3 of every instance on the trimmed deck, seal_log = COMMIT (the pushed
                                    trimmed seals), each extracted, verified, raw dropped, compared
  trimsim.py step2 control W        (the worker holding them) the zero-trim replays of control (ii)
  trimsim.py step2 summary W        OUTCOME.json per instance
  trimsim.py step2 redact W         the pilot redaction of side files holding a local path (AMENDMENT_1.md)

ASSIGN.json (next to this file) fixes each worker's instances and controls. Development only, not preregistered.
Nothing here changes a frozen file: the frozen modules are called unchanged (subprocesses), the trim is trimsim.py's
deck wrapper. Results go to research/margin-trim-sim/step2/<INSTANCE>/; scratch (kernel library, published copies,
probe sessions) to step2/.work/ (ignored by git).
"""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
ROOT = SIM.parent.parent
LN = ROOT / "research" / "layered-networks"
WORK = HERE / ".work"
PY = sys.executable
TRIMSIM = SIM / "trimsim.py"
SPECS = dict(XOR3="xor3.json", ANDOR3="andor3.json", NOT1="not1.json")
OVERLAY = "overlay=config_inverter_c5.json"
CORES = 4
KIT_COMMIT = "d599300d51fcf3a1a4c33d103b89827f8ac4da41"
NOISE_COMMIT = "458bc7a6d763127ff2fe0214e2cb79a1a6549f9b"
PDK_COMMIT = "1232782c1b9fab3aacda74d67ce7c92bf7da8105"
GATE_MAX_BYTES = 1_000_000
PROCEDURE = [f"research/margin-trim-sim/{f}" for f in ("trimsim.py", "repro.py", "step2/worker.py", "step2/ASSIGN.json",
                                                           "step2/RECOUNT.json", "step2/PLAN.md", "step2/AMENDMENT_1.md")]


def assign():
    return json.loads((HERE / "ASSIGN.json").read_text())


def recount():
    return json.loads((HERE / "RECOUNT.json").read_text())


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, default=str) + "\n"


def git(*a, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=check).stdout


def trees():
    return ROOT.parent / "kit", ROOT.parent / "noise"


def inst_info(name):
    """machine, tag, seed of a selected instance, from RECOUNT.json."""
    r = next(x for x in recount()["instances"] if x["instance"] == name)
    return r


def spec_of(name):
    return LN / "specs" / SPECS[name.split("_")[0]]


def front(name):
    return name.split("_")[0] in ("XOR3", "NOT1")


# ------------------------------------------------------------------------------------------------ steps

class Steps:
    """Every step of a worker as a subprocess with its log and its wall time, under a core budget."""

    def __init__(self, w):
        self.w = w
        self.sem = threading.Semaphore(CORES)
        self.lock = threading.Lock()
        self.procs = set()
        self.stopped = False
        self.status_f = HERE / f"STATUS_{w}.json"
        self.status = json.loads(self.status_f.read_text()) if self.status_f.exists() else {}

    def save(self):
        with self.lock:
            self.status_f.write_text(dump(self.status))

    def run(self, key, argv, cwd, log, cores=1, env=None):
        if self.status.get(key, {}).get("status") == "done":
            return True
        if self.status.get(key, {}).get("status") not in (None,):
            return False                                    # failed or interrupted: never rerun
        got = 0
        try:
            for _ in range(cores):
                self.sem.acquire()
                got += 1
            if self.stopped:
                return False
            self.status[key] = dict(status="running", started=now(), argv=[str(a) for a in argv], cores=cores)
            self.save()
            t0 = time.time()
            with open(log, "w") as fh:
                p = subprocess.Popen([str(a) for a in argv], cwd=cwd, stdout=fh, stderr=subprocess.STDOUT,
                                     env=dict(os.environ, **(env or {})), start_new_session=True)
                with self.lock:
                    self.procs.add(p)
                rc = p.wait()
                with self.lock:
                    self.procs.discard(p)
            st = "done" if rc == 0 else ("stopped" if self.stopped else "failed")
            self.status[key].update(status=st, rc=rc, ended=now(), wall_s=round(time.time() - t0, 1))
            self.save()
            return rc == 0
        finally:
            for _ in range(got):
                self.sem.release()

    def stop_all(self, why):
        self.stopped = True
        with self.lock:
            for p in list(self.procs):
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        self.status["STOPPED"] = dict(at=now(), why=why)
        self.save()


# ------------------------------------------------------------------------------------------------ prepare

def published(name):
    """The published files of an instance into .work/pub/<name> (from the v6 evidence branches, fetched by name)."""
    r = inst_info(name)
    K = r["machine"]
    d = WORK / "pub" / name
    if (d / "DONE").exists():
        return d
    for b in (f"evidence/campaign-v6-{K}", f"evidence/campaign-v6-records-{K}"):
        git("fetch", "-q", "origin", b)
    res = f"origin/evidence/campaign-v6-{K}:research/layered-networks/campaign-v6/results/{K}/{name}"
    rec = f"origin/evidence/campaign-v6-records-{K}:research/layered-networks/campaign-v6/records/{K}/{name}"
    files = set(git("ls-tree", "-r", "--name-only", res.split(":")[0] + ":" + res.split(":")[1]).split())
    want = [(f"{res}/D/record.json", "D/record.json"), (f"{res}/deck.spice", "deck.spice")]
    want += [(f"{rec}/seal/{x}", f"seal/{x}") for x in (f"{name}.json", "MANIFEST.json", "SHA256SUMS")]
    if front(name):
        want.append((f"{res}/inv/inverter_gate.json", "inv/inverter_gate.json"))
    for n in ("N0", "N1", "N2", "N3"):
        for f in ("noisy_record.json", "trace.digest.json"):
            if f"{n}/{f}" in files:
                want.append((f"{res}/{n}/{f}", f"{n}/{f}"))
    for n in ("N0", "N1", "N2", "N3"):
        if f"status/{n}.json" in files:
            want.append((f"{res}/status/{n}.json", f"status/{n}.json"))
    for src, dst in want:
        b = subprocess.run(["git", "-C", str(ROOT), "show", src], capture_output=True, check=True).stdout
        (d / dst).parent.mkdir(parents=True, exist_ok=True)
        (d / dst).write_bytes(b)
    (d / "DONE").write_text(now() + "\n")
    return d


def cmd_prepare(w):
    a = assign()[w]
    out = dict(worker=w, at=now(), checks={})
    env = subprocess.run([PY, "-B", "envcheck_layered4.py", "check"], cwd=LN, capture_output=True, text=True)
    out["checks"]["envcheck_layered4"] = env.returncode == 0
    kit, noise = trees()
    out["checks"]["kit_tree"] = git("-C", str(kit), "rev-parse", "HEAD", check=False).strip() == KIT_COMMIT
    out["checks"]["noise_tree"] = git("-C", str(noise), "rev-parse", "HEAD", check=False).strip() == NOISE_COMMIT
    out["checks"]["ngspice_idle"] = subprocess.run(["pgrep", "-x", "ngspice"], capture_output=True).returncode != 0
    git("fetch", "-q", "origin", "research/margin-trim-sim")
    out["checks"]["procedure_equals_pushed_plan"] = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--quiet", "origin/research/margin-trim-sim", "--", *PROCEDURE]).returncode == 0
    sys.path.insert(0, str(LN))
    import campaign
    WORK.mkdir(parents=True, exist_ok=True)
    kb = campaign.build_kernel(WORK)
    out["checks"]["kernel_build"] = (kb / "LayeredMonotoneCheckerProofs.olean").exists()
    names = list(a["instances"]) + sorted({c["instance"] for c in a.get("controls", [])})
    for name in names:
        published(name)
    out["control_i"] = {}
    for name in names:
        out["control_i"][name] = control_decks(name)
    out["ok"] = all(out["checks"].values()) and all(all(v["equal"] for v in c.values())
                                                     for c in out["control_i"].values())
    (HERE / f"PREPARE_{w}.json").write_text(dump(out))
    print(dump(out))
    return out["ok"]


def control_decks(name):
    """Control (i): the zero-trim wrapper's deck of each published round equals its input_spice_sha256."""
    d = WORK / "pub" / name
    res = {}
    for n in ("N0", "N1", "N2", "N3"):
        f = d / n / "noisy_record.json"
        if not f.exists():
            continue
        want = json.loads(f.read_text())["input_spice_sha256"]
        p = subprocess.run([PY, "-B", TRIMSIM, "ndeck", trees()[1], spec_of(name), n[1], "zero",
                            WORK / "decks" / name / f"{n}.spice"], capture_output=True, text=True)
        got = p.stdout.strip().splitlines()[-1] if p.returncode == 0 else None
        res[n] = dict(published=want, wrapper=got, equal=got == want)
    return res


# ------------------------------------------------------------------------------------------------ stage D

def untrimmed_chain(S, name):
    seed = name.split("_")[1]
    pub = WORK / "pub" / name
    u = HERE / name / "untrimmed"
    u.mkdir(parents=True, exist_ok=True)
    inv = []
    if front(name):
        (u / "inv").mkdir(exist_ok=True)
        shutil.copy(pub / "inv" / "inverter_gate.json", u / "inv" / "inverter_gate.json")
        inv = [f"inverters={u / 'inv' / 'inverter_gate.json'}"]
    env_sha = json.loads((pub / "seal" / f"{name}.json").read_text())["env_sha256"]
    env = dict(LAYERED_KERNEL_BUILD=str(WORK / "kernel_build"), LAYERED_ENV_SHA256=env_sha)
    ok = S.run(f"{name}/untrimmed/D", [PY, "-B", "stage_d6.py", "run", spec_of(name), u / "D", seed, OVERLAY,
                                       "rule=one-port", *inv], LN, u / "D.log", 1, env)
    ok = ok and S.run(f"{name}/untrimmed/v5", [PY, "-B", "stage_d7.py", "augment", spec_of(name), u / "D", u / "V5", *inv],
                      LN, u / "v5.log")
    ok = ok and S.run(f"{name}/untrimmed/seal", [PY, "-B", "stage_d6.py", "seal", u / "seal", u / "V5"], LN, u / "seal.log")
    ok = ok and S.run(f"{name}/untrimmed/repro", [PY, "-B", SIM / "repro.py", u, pub, u / "REPRO.json"], LN,
                      u / "repro.log")
    if not ok:
        S.stop_all(f"{name}: the untrimmed reproduction did not pass (see {name}/untrimmed/)")
    return ok


def trimmed_chain(S, name):
    seed = name.split("_")[1]
    pub = WORK / "pub" / name
    t = HERE / name / "trimmed"
    t.mkdir(parents=True, exist_ok=True)
    tr = t / "TRIMS.json"
    ok = S.run(f"{name}/trimmed/trims", [PY, "-B", TRIMSIM, "trims", spec_of(name), pub / "D",
                                         pub / "seal" / f"{name}.json", tr], LN, t / "trims.log")
    ok = ok and S.run(f"{name}/trimmed/probe", [PY, "-B", TRIMSIM, "probe", spec_of(name), seed, tr,
                                                pub / "D" / "record.json", WORK / "probe" / name], LN, t / "probe.log")
    ok = ok and S.run(f"{name}/trimmed/deck", [PY, "-B", TRIMSIM, "deck", spec_of(name), tr, t / "deck.spice"], LN,
                      t / "deck.log")
    inv = []
    if ok and front(name):
        kit, noise = trees()
        ok = S.run(f"{name}/trimmed/inverters", [PY, "-B", "indeck_noise4.py",
                                                 kit / "research" / "circuit" / "inverter" / "instances",
                                                 noise / "research" / "layered-networks" / "noise4_budget.json",
                                                 t / "inv", "--deck", t / "deck.spice", "--seed", seed],
                   LN, t / "inv.log", 2)
        inv = [f"inverters={t / 'inv' / 'inverter_gate.json'}"]
        if ok and not json.loads((t / "inv" / "K3_BUDGET.json").read_text()).get("ok"):
            ok = False
    if not ok:
        return False
    if not (t / "ENV.json").exists():
        subprocess.run([PY, "-B", "envcheck_layered4.py", "env", t], cwd=LN, capture_output=True, check=True)
    import hashlib
    env = dict(LAYERED_KERNEL_BUILD=str(WORK / "kernel_build"),
               LAYERED_ENV_SHA256=hashlib.sha256((t / "ENV.json").read_bytes()).hexdigest())
    ok = S.run(f"{name}/trimmed/D", [PY, "-B", TRIMSIM, "stage_d", spec_of(name), t / "D", seed, tr, OVERLAY,
                                     "rule=one-port", *inv], LN, t / "D.log", 1, env)
    ok = ok and S.run(f"{name}/trimmed/v5", [PY, "-B", "stage_d7.py", "augment", spec_of(name), t / "D", t / "V5", *inv],
                      LN, t / "v5.log")
    ok = ok and S.run(f"{name}/trimmed/seal", [PY, "-B", "stage_d6.py", "seal", t / "seal", t / "V5"], LN, t / "seal.log")
    if ok:
        redact(t)
    return ok


def redact(t):
    """The files holding a local absolute path get a redacted copy and the original's sha256 (pilot rule)."""
    import hashlib
    import re
    for f, field in ((t / "inv" / "inverter_gate.json", "deck"), (t / "ENV.json", None)):
        if not f.exists():
            continue
        b = f.read_bytes()
        txt = b.decode()
        new = re.sub(r'"(/[^"]*)"', '"<redacted local path>"', txt)
        f.with_name(f.stem + ".redacted.json").write_text(new)
        f.with_name(f.stem + ".sha256").write_text(
            f"{hashlib.sha256(b).hexdigest()}  {f.name} (not committed: it holds local absolute paths, replaced in "
            f"{f.stem}.redacted.json)\n")


def cmd_stage_d(w):
    a = assign()[w]
    S = Steps(w)
    threads, res = [], {}

    def go(name, fn, key):
        res[key] = fn(S, name)
    for name in a["instances"]:
        for fn, k in ((untrimmed_chain, "untrimmed"), (trimmed_chain, "trimmed")):
            th = threading.Thread(target=go, args=(name, fn, f"{name}/{k}"))
            th.start()
            threads.append(th)
    for th in threads:
        th.join()
    print(dump(dict(results=res, stopped=S.status.get("STOPPED"))))
    return all(res.values()) and not S.stopped


# ------------------------------------------------------------------------------------------------ the gate

def cmd_gate():
    """Refuses the commit when a staged file is larger than 1 MB, is named trace.raw* or lies in an extract folder
    other than its small files, is a symbolic link, holds a local path or an e-mail address, or lies outside
    research/margin-trim-sim/. Prints every staged file with its size."""
    import re
    out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split("\0")
    bad = []
    keep = {"SHA256SUMS", "PARTS.txt", "extract.json", "noisy_record.json"}
    for f in [x for x in out if x]:
        mode = git("ls-files", "-s", "--", f).split()[0] if git("ls-files", "-s", "--", f) else ""
        blob = subprocess.run(["git", "-C", str(ROOT), "show", f":{f}"], capture_output=True).stdout
        why = []
        if not f.startswith("research/margin-trim-sim/"):
            why.append("outside research/margin-trim-sim/")
        if mode == "120000":
            why.append("symbolic link")
        if len(blob) > GATE_MAX_BYTES:
            why.append(f"{len(blob)} bytes > {GATE_MAX_BYTES}")
        base = f.rsplit("/", 1)[-1]
        if base.startswith("trace.raw") or ("/extract/" in f and base not in keep):
            why.append("raw trace or extract part")
        txt = blob.decode(errors="replace")
        if re.search("|".join("/" + d + "/" for d in ("home", "root", "tmp", "Users")), txt):
            why.append("local path")
        if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", txt):
            why.append("e-mail address")
        print(f"{len(blob):>10}  {f}" + (f"   REFUSED: {', '.join(why)}" if why else ""))
        if why:
            bad.append(f)
    print(f"gate: {len(bad)} refused" if bad else "gate: ok")
    return not bad


# ------------------------------------------------------------------------------------------------ redaction (amendment 1)

LOCAL = "|".join("/" + d + "/" for d in ("home", "root", "tmp", "Users"))
SEALED = ("V5/prediction.json", "D/prediction.json", "D/record.json", "TRIMS.json", "REPRO.json")


def redact_tree(top):
    """AMENDMENT_1.md: every file under TOP (not ignored by git) that holds a local absolute path gets the pilot rule:
    a copy <stem>.redacted<suffix> with each local path replaced by "<redacted local path>", the original's sha256 in
    <name>.sha256, the original's exact name in TOP's .gitignore and out of the index. A sealed or measured file
    (SEALED) holding a local path is not redacted: the command refuses."""
    import hashlib
    import re
    top = Path(top)
    pat = re.compile(r"(?:" + LOCAL + r")[^\s\"']*")
    done, refused = [], []
    ign = top / ".gitignore"
    names = set(ign.read_text().splitlines()) if ign.exists() else set()
    for f in sorted(p for p in top.rglob("*") if p.is_file() and not p.is_symlink()):
        rel = f.relative_to(top).as_posix()
        if ".redacted." in f.name or f.name.endswith(".sha256") or f.name == ".gitignore":
            continue
        if rel in names:
            continue
        if subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", str(f)]).returncode == 0:
            continue
        b = f.read_bytes()
        try:
            txt = b.decode()
        except UnicodeDecodeError:
            continue
        if not pat.search(txt):
            continue
        if "seal" in rel.split("/")[:-1] or any(rel == s or rel.endswith("/" + s) for s in SEALED):
            refused.append(rel)
            continue
        f.with_name(f.stem + ".redacted" + f.suffix).write_text(pat.sub("<redacted local path>", txt))
        f.with_name(f.name + ".sha256").write_text(
            f"{hashlib.sha256(b).hexdigest()}  {f.name} (not committed: it holds local absolute paths, replaced in "
            f"{f.stem}.redacted{f.suffix}; AMENDMENT_1.md)\n")
        names.add(rel)
        subprocess.run(["git", "-C", str(ROOT), "rm", "-q", "--cached", "--ignore-unmatch", str(f)], check=True)
        done.append(rel)
    if done:
        ign.write_text("".join(f"{n}\n" for n in sorted(names)))
    return done, refused


def cmd_redact(w):
    a = assign()[w]
    tops = [HERE / n for n in a["instances"]] + ([HERE / "controls"] if a.get("controls") else [])
    out = {}
    for t in tops:
        if t.exists():
            d, r = redact_tree(t)
            out[t.name] = dict(redacted=d, refused=r)
    pf = HERE / f"PREPARE_{w}.json"
    if pf.exists():
        import re
        if re.search(LOCAL, pf.read_text()):
            out[pf.name] = dict(redacted=[], refused=[pf.name])
    print(dump(out))
    return not any(v["refused"] for v in out.values())


# ------------------------------------------------------------------------------------------------ the runs

def cmd_runs(w, commit):
    a = assign()[w]
    branch = f"evidence/margin-trim-sim-{w}"
    git("fetch", "-q", "origin", branch)
    if git("rev-parse", f"origin/{branch}").strip() != commit and subprocess.run(
            ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", commit, f"origin/{branch}"]).returncode != 0:
        raise SystemExit(f"refused: {commit} is not on origin/{branch}")
    for name in a["instances"]:
        sealed = git("show", f"{commit}:research/margin-trim-sim/step2/{name}/trimmed/seal/{name}.json")
        if sealed.encode() != (HERE / name / "trimmed" / "seal" / f"{name}.json").read_bytes():
            raise SystemExit(f"refused: {name}'s trimmed seal differs from the pushed one")
    S = Steps(w)
    jobs = []
    for name in a["instances"]:
        cost = inst_info(name)
        for n in ("N0", "N1", "N2", "N3"):
            jobs.append((name, n))
    pub_wall = {}
    for name, n in jobs:
        st = WORK / "pub" / name / "status"
        wall = 0
        for f in sorted(st.glob("N*.json")) if st.exists() else []:
            x = json.loads(f.read_text())["steps"].get(n)
            if x and x.get("wall_s"):
                wall = x["wall_s"]
        pub_wall[(name, n)] = wall
    jobs.sort(key=lambda j: -pub_wall[j])                    # the longest first (published walls)
    res = {}

    def one(name, n):
        t = HERE / name / "trimmed"
        ok = S.run(f"{name}/trimmed/{n}", [PY, "-B", TRIMSIM, "stagen", trees()[1], spec_of(name), t / n,
                                           name.split("_")[1], n[1], t / "TRIMS.json", f"seal_log={commit}",
                                           f"seal_branch={branch}", OVERLAY], LN, t / f"{n}.log")
        if (t / n / "trace.raw").exists():
            S.run(f"{name}/trimmed/{n}/after", [PY, "-B", TRIMSIM, "after", t / n], LN, t / f"{n}.after.log")
        if (t / n / "noisy_record.json").exists():
            round_summary(name, n)
        res[f"{name} {n}"] = ok
    threads = [threading.Thread(target=one, args=j) for j in jobs]
    for th in threads:
        th.start()
        time.sleep(2)
    for th in threads:
        th.join()
    print(dump(res))
    return all(res.values())


def round_summary(name, n):
    """One trimmed round: XOR3 dates first (arrival_bound against the trimmed seal's ranges), the stop by its own check,
    then compare_d2 against the trimmed seal (official verdict) and the differences from the trimmed sealed word."""
    sys.path.insert(0, str(LN))
    import analysis
    import arrival_bound
    import compare_d2
    import report_v5
    import seal as sealmod
    import spec as specmod
    t = HERE / name / "trimmed"
    f = t / n / "noisy_record.json"
    rec = json.loads(f.read_text())
    pred = sealmod.load(t / "seal", rec["tag"], rec["seed"])
    st = rec.get("status")
    status = "finished" if st == "done" else "stopped_by_check" if analysis.own_check(st) else "not completed"
    rg = report_v5.ranges_of(pred)
    oor = arrival_bound.check_record(rec, rg)["premise_violated"] if rg is not None else None
    off = compare_d2.compare(t / "seal", spec_of(name), f, "auto")
    diffs = compare_d2.differences(pred["prediction"], compare_d2.observed(specmod.load(spec_of(name)), rec)) \
        if pred["prediction"] is not None and st == "done" else None
    if oor:
        outcome = "premise violated (arrival out of its sealed range)"
    elif status == "stopped_by_check":
        outcome = "stopped by its own check"
    elif status != "finished":
        outcome = "not completed"
    elif diffs is None:
        outcome = "no sealed word (not eligible after trim)"
    else:
        outcome = "agrees" if not diffs else "differs"
    out = dict(instance=name, round=n, noise_seed=rec.get("noise_seed"), status=status, out_of_range=oor,
               official_verdict=off["verdict"], official_why=off.get("why"), differences=diffs, outcome=outcome,
               input_spice_sha256=rec.get("input_spice_sha256"))
    (t / f"round_{n}.json").write_text(dump(out))
    return out


# ------------------------------------------------------------------------------------------------ control (ii)

def cmd_control(w):
    """Zero-trim replays of published v6 rounds: controls4 through the wrapper with no trim, seal_log as the v6 run's
    own (its published argv). The record must equal the published one except its cost; the trace digest is compared."""
    S = Steps(w)
    res = {}
    for c in assign()[w].get("controls", []):
        name, n = c["instance"], c["round"]
        pub = WORK / "pub" / name
        argv = None
        for f in sorted((pub / "status").glob("N*.json")):
            x = json.loads(f.read_text())["steps"].get(n)
            if x:
                argv = x["argv"]
        kw = dict(a.split("=", 1) for a in argv if a.startswith(("seal_log=", "seal_branch=")))
        d = HERE / "controls" / f"{name}_{n}"
        d.parent.mkdir(parents=True, exist_ok=True)
        S.run(f"control/{name}/{n}", [PY, "-B", TRIMSIM, "stagen", trees()[1], spec_of(name), d, name.split("_")[1],
                                      n[1], "zero", f"seal_log={kw['seal_log']}", f"seal_branch={kw['seal_branch']}",
                                      OVERLAY], LN, d.parent / f"{name}_{n}.log")
        mine = json.loads((d / "noisy_record.json").read_text())
        theirs = json.loads((pub / n / "noisy_record.json").read_text())
        strip = lambda r: {k: v for k, v in r.items() if k != "cost"}       # noqa: E731
        dg_m = json.loads((d / "trace.digest.json").read_text()) if (d / "trace.digest.json").exists() else None
        dg_p = json.loads((pub / n / "trace.digest.json").read_text())
        res[f"{name} {n}"] = dict(record_equal_except_cost=strip(mine) == strip(theirs), trace_digest_equal=dg_m == dg_p)
        if (d / "trace.raw").exists():
            S.run(f"control/{name}/{n}/after", [PY, "-B", TRIMSIM, "after", d], LN, d.parent / f"{name}_{n}.after.log")
    (HERE / "controls" / f"CONTROL_{w}.json").write_text(dump(res))
    print(dump(res))
    return all(v["record_equal_except_cost"] for v in res.values())


# ------------------------------------------------------------------------------------------------ summary

def cmd_summary(w):
    rc = {x["instance"]: x for x in recount()["instances"]}
    for name in assign()[w]["instances"]:
        t, u = HERE / name / "trimmed", HERE / name / "untrimmed"
        ld = lambda p: json.loads(p.read_text()) if p.exists() else None    # noqa: E731
        pred = ld(t / "V5" / "prediction.json")
        rows = {}
        for n in ("N0", "N1", "N2", "N3"):
            v6 = rc[name]["rounds"].get(n) or {}
            r = ld(t / f"round_{n}.json")
            rows[n] = dict(v6=dict(status=v6.get("status") or v6.get("step_status"), differs=v6.get("differs"),
                                   official_verdict=v6.get("official_verdict")),
                           trimmed=None if r is None else dict(outcome=r["outcome"], status=r["status"],
                                                               official_verdict=r["official_verdict"],
                                                               out_of_range=r["out_of_range"]))
        out = dict(instance=name, reproduction=ld(u / "REPRO.json"),
                   after_trim=None if pred is None else dict(
                       eligible_K0_kernel=pred["eligible_K0"], kernel_agrees=pred["kernel"]["agrees"],
                       v5_eligible=pred["v5"]["eligibility"].get("eligible"),
                       v5_why=pred["v5"]["eligibility"].get("why"), room_K3=pred["room_K3"]),
                   rounds=rows)
        (HERE / name / "OUTCOME.json").write_text(dump(out))
        print(dump(out))
    return True


def main(argv):
    cmd, *a = argv or ["help"]
    fn = dict(prepare=cmd_prepare, stage_d=cmd_stage_d, gate=cmd_gate, runs=cmd_runs, control=cmd_control,
              summary=cmd_summary, redact=cmd_redact).get(cmd)
    if fn is None:
        raise SystemExit(__doc__)
    return fn(*a)
