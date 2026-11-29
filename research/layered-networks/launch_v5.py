"""Plan v5 single launcher (dev/campaign_v5/LAUNCHER_DESIGN.md). Development only, not frozen.

  launch_v5.py launch  MODE TEMPLATE PLAN OUTROOT [chaincheck=DIR] [allowance=FILE]   checks, then `run` detached
  launch_v5.py run     MODE TEMPLATE PLAN OUTROOT [chaincheck=DIR] [allowance=FILE]   the run, in the foreground
  launch_v5.py resume  MODE TEMPLATE PLAN OUTROOT [chaincheck=DIR] [allowance=FILE]   `run` detached, after a stop
  launch_v5.py estimate MODE TEMPLATE PLAN                                            the disk peak estimate (§11.3)
  launch_v5.py probe-allowance DIR CAP_GB --step3-test-session                        proven writable space (§11.4)
  launch_v5.py commit BATCH_DIR MESSAGE                                               one commit of BATCH_DIR (§4.9)

What it takes from campaign.py, unchanged (§2): check (template, plan, pins and tree refusals), set_env,
build_kernel, check_trees, inventory, free_gb, ngspice_running, processes_on, run_child, on_signal, write_once, dumps,
sha, now, after_comparison, remote_duplicate, untrained, alive, and Machine and Instance as data holders with their
`step` (one step: status entry, time limit, outputs sha256, the disk guard). It NEVER calls cmd_run, cmd_launch,
cmd_resume, Instance.chain or Instance.round. The step argv are campaign.py's own (Instance.steps_chain and
steps_round, which `campaign.py steps` prints), with two listed changes (§9.9): one extra step "v5"
(stage_d7.py augment D -> V5) between D and seal, and the seal step sealing V5 instead of D.

What it replaces (§1, §10):
- scheduling: at most 2 XOR3 instances in flight; the cores budget for the rest; duplicates before noisy rounds;
- the noise rule: N1-N3 for every instance the SEAL designates (V5/prediction.json v5.designated_noisy), whatever N0
  gives; room_K3 is never read; K3_BUDGET.json never stops a step (it is recorded);
- N0 first, per machine: the noisy rounds start once every own D and N0 step has finished or has a final status;
- the seal gate before every N<n>: seal_push.json pushed with a 40-hex commit, the delay, and (new) the commit found
  public by a read-only fetch by name of the seal branch;
- the container watch, the disk log and guard (§11), the ps proofs, the batch files (RUNS_TABLE.tsv, CHECKS.json,
  JOURNAL.jsonl, OPS_NOTE.txt).
The driver recorded in ENV.json is this file (§3.2): campaign.driver_sha256 = sha(launch_v5.py),
steps_provider_sha256 = sha(campaign.py), driver = "launch_v5".
"""
import concurrent.futures as cf
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import campaign as CP  # noqa: E402

PY = sys.executable
Refused = CP.Refused
XOR3_IN_FLIGHT = 2
PS_SECOND_PROOF_S = 120
# §11.1, measured on rehearsal 1 (trace.digest.json sizes; GB); ANDOR3 noisy estimated
RAW_GB = dict(XOR3=dict(N0=1.85, noisy=2.18, extract=0.08, inv=0.014),
              ANDOR3=dict(N0=1.10, noisy=1.30, extract=0.04, inv=0.0),
              NOT1=dict(N0=0.02, noisy=0.034, extract=0.005, inv=0.008))
FINAL = ("done", "failed", "timeout", "interrupted", "refused")


# ================================================================================================ small helpers

def journal(root, **kw):
    kw.setdefault("utc", CP.now())
    with (Path(root) / "JOURNAL.jsonl").open("a") as fh:
        fh.write(json.dumps(kw, sort_keys=True) + "\n")


def uptime_s():
    return subprocess.run(["uptime", "-s"], capture_output=True, text=True).stdout.strip()


def dir_gb(p):
    tot = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try:
                tot += os.lstat(os.path.join(dp, f)).st_size
            except OSError:
                pass
    return tot / 1e9


def tag_of(group_spec):
    return json.loads((HERE / group_spec).read_text())["tag"]


# ================================================================================================ disk (§11)

def estimate_peak(plan, fixed_gb=0.0):
    """(certain + transient + fixed, worst case) in GB for this machine's plan (§11.3)."""
    tags = {g: tag_of(v["spec"]) for g, v in plan.groups.items()}
    count = {t: 0 for t in RAW_GB}
    certain = 0.0
    for g, v in plan.groups.items():
        t = tags[g]
        rg = RAW_GB[t]
        for seed in v["seeds"]:
            count[t] += 1
            certain += rg["inv"] + 4 * rg["extract"]
            if f"{t}_{seed}" in plan.keep_raw:
                certain += rg["N0"] + 3 * rg["noisy"]
    for x in plan.duplicates:
        certain += RAW_GB[tag_of(x["spec"])]["N0"]
    noisy = sorted((RAW_GB[t]["noisy"] for t in count if count[t]), reverse=True)
    x3 = min(count["XOR3"], XOR3_IN_FLIGHT)
    others = sorted((RAW_GB[t]["noisy"] for t in count if t != "XOR3" and count[t]), reverse=True)
    transient = x3 * RAW_GB["XOR3"]["noisy"] + max(0, plan.cores - x3) * (others[0] if others else 0.0)
    worst = certain + transient + fixed_gb + count["XOR3"] * (RAW_GB["XOR3"]["N0"] + 3 * RAW_GB["XOR3"]["noisy"])
    return dict(certain_gb=round(certain, 2), transient_gb=round(transient, 2), fixed_gb=fixed_gb,
                peak_gb=round(certain + transient + fixed_gb, 2), worst_case_gb=round(worst, 2),
                largest_noisy_raw_gb=noisy[0] if noisy else 0.0, counts=count)


def probe_core(cap_gb, test_session_flag, write_1gb):
    """The bounded probe's decision, with the writing given as a callable (write_1gb(k) writes the k-th 1 GB file, or
    raises OSError when the space is spent). Refuses without the test-session flag and without a cap. Never writes
    more than the cap."""
    if not test_session_flag:
        return dict(refused=True, reason="no_test_session_flag", max_written_gb=0, err=None)
    if cap_gb is None:
        return dict(refused=True, reason="no_cap", max_written_gb=0, err=None)
    written, err = 0, None
    try:
        for k in range(int(cap_gb)):
            write_1gb(k)
            written += 1
    except OSError as e:
        err = repr(e)
    return dict(refused=False, reason=None, max_written_gb=written, err=err)


def probe_allowance(d, cap_gb, test_session_flag=True):
    """§11.4, BOUNDED (a fill-until-full probe was refused as destructive): write CAP_GB in 1 GB files (10^9 bytes),
    fsync each, record, delete them. The result is a lower bound: "at least X GB writable, proven at <time>". CAP_GB is
    chosen as the plan's estimated peak + guard + a margin. Only on the step-3 test session, after the install and
    before its envcheck and chain check."""
    d = Path(d)
    if CP.ngspice_running():
        raise Refused("refused: ngspice is running: the probe runs only on a session with nothing else running")
    pre = probe_core(cap_gb, test_session_flag, lambda k: None) if not test_session_flag or cap_gb is None else None
    if pre and pre["refused"]:
        raise Refused(f"refused: {pre['reason']}")
    d.mkdir(parents=True, exist_ok=True)
    pr = d / "allowance_probe"
    pr.mkdir(exist_ok=False)
    out = dict(start=CP.now(), df_before=shutil.disk_usage(d)._asdict(), cap_gb=cap_gb)
    block = b"\0" * 1000000

    def write_1gb(k):
        with (pr / f"probe_{k:04d}").open("wb") as fh:
            for _ in range(1000):
                fh.write(block)
            fh.flush()
            os.fsync(fh.fileno())
    try:
        r = probe_core(cap_gb, test_session_flag, write_1gb)
    finally:
        shutil.rmtree(pr, ignore_errors=True)
    err, proven = r["err"], float(r["max_written_gb"])
    out.update(end=CP.now(), bytes_written=r["max_written_gb"] * 10 ** 9, stopped_by=err or "cap reached",
               df_after_delete=shutil.disk_usage(d)._asdict(), proven_writable_gb=round(proven, 3),
               statement=f"at least {proven:.3f} GB writable, proven at {CP.now()}" + (f" (stopped early: {err})" if err else ""))
    (d / "ALLOWANCE.json").write_text(CP.dumps(out))
    print(json.dumps(out, indent=1))
    return err is None


# ================================================================================================ the seal gate (§3.6)

FETCH_LOCK = threading.Lock()


def seal_public(remote, branch, commit):
    """(public, why): the commit is an ancestor of BRANCH as fetched by name, read-only (FETCH_HEAD only)."""
    with FETCH_LOCK:
        f = subprocess.run(["git", "-C", str(HERE), "fetch", "--quiet", str(remote), f"refs/heads/{branch}"],
                           capture_output=True, text=True)
        if f.returncode != 0:
            return False, f"fetch of {branch} failed: {f.stderr.strip()[-200:]}"
        a = subprocess.run(["git", "-C", str(HERE), "merge-base", "--is-ancestor", commit, "FETCH_HEAD"])
        return a.returncode == 0, "public" if a.returncode == 0 else f"{commit[:12]} not on {branch}"


# ================================================================================================ the run

class Runner:
    def __init__(self, mode, plan, root, m, env_add, insts, allowance):
        self.mode, self.plan, self.root, self.m, self.env_add = mode, plan, root, m, env_add
        self.insts, self.allowance = insts, allowance
        self.xor3 = threading.BoundedSemaphore(XOR3_IN_FLIGHT)
        self.stop = threading.Event()
        self.up0 = uptime_s()
        self.lock = threading.Lock()
        self.not_run = []                           # noisy rounds not executed, with their cause
        self.lost = []                              # instances lost by interruption
        self.est = estimate_peak(plan)
        self.table = root / "RUNS_TABLE.tsv"
        if not self.table.exists():
            self.table.write_text("instance\tstep\tstart_utc\tend_utc\tstatus\tcpu_s\twall_s\tfree_gb_before\t"
                                  "outroot_gb_before\tfree_gb_after\toutroot_gb_after\n")

    # ---- one step, through campaign.Instance.step, with the container watch and the disk log
    def step(self, inst, name, argv, outs, kind, cwd, cores=1):
        if self.stop.is_set():
            return False
        if uptime_s() != self.up0:
            self.container_changed()
            return False
        fb, ob = round(CP.free_gb(self.root), 2), round(dir_gb(self.root), 2)
        ok = inst.step(name, argv, outs, kind, cwd, cores)
        st = inst.status["steps"].get(name) or {}
        fa, oa = round(CP.free_gb(self.root), 2), round(dir_gb(self.root), 2)
        with self.lock, self.table.open("a") as fh:
            fh.write("\t".join(str(x) for x in (inst.dir.name, name, st.get("started", ""), st.get("ended", ""),
                                                 st.get("status", "held"), st.get("cpu_s", ""), st.get("wall_s", ""),
                                                 fb, ob, fa, oa)) + "\n")
        journal(self.root, instance=inst.dir.name, step=name, status=st.get("status", "held"), free_gb_before=fb,
                free_gb_after=fa)
        return ok

    def container_changed(self):
        with self.lock:
            if not self.stop.is_set():
                self.stop.set()
                (self.root / "CONTAINER_CHANGED.json").write_text(CP.dumps(dict(old=self.up0, new=uptime_s(), at=CP.now(),
                                                                                seen_by="runner, before a step")))
                journal(self.root, event="container changed", old=self.up0, new=uptime_s())

    # ---- phase A: deck .. C0 for one instance
    def phase_a(self, inst):
        sem = self.xor3 if inst.s["tag"] == "XOR3" else None
        if sem:
            sem.acquire()
        try:
            for name, argv, outs, kind, cwd, cores in self.chain_steps(inst):
                ctx = self.m.seal_lock if name == "sealpush" else CP._Null()
                with ctx:
                    if not self.step(inst, name, argv, outs, kind, cwd, cores):
                        return False
            return self.round(inst, 0)
        finally:
            if sem:
                sem.release()

    def chain_steps(self, inst):
        out = []
        for st in inst.steps_chain():
            name, argv, outs, kind, cwd, cores = st
            if name == "seal":
                v5 = inst.dir / "V5"
                out.append(("v5", [PY, "-B", HERE / "stage_d7.py", "augment", HERE / inst.spec_path, inst.dir / "D", v5]
                            + ([f"inverters={inst.dir / 'inv' / 'inverter_gate.json'}"] if inst.s["front"] else []),
                            ["V5/prediction.json"], "D", HERE, 1))
                argv = [a if a != inst.dir / "D" else v5 for a in argv]       # the seal seals V5 (§9.9)
            out.append((name, argv, outs, kind, cwd, cores))
        return out

    # ---- one round, with the seal gate
    def round(self, inst, n):
        name = f"N{n}"
        if inst.done(name) and inst.done(f"C{n}"):
            return True
        if name not in inst.status["steps"]:
            seal = inst.seal_log()
            why = None
            if seal is None:
                why = "no pushed seal-log commit (seal_push.json)"
            else:
                ok, w = seal_public(self.plan.remote, seal[1], seal[0])
                journal(self.root, instance=inst.dir.name, step=name, seal_public=ok, why=w)
                if not ok:
                    why = f"seal not public: {w}"
            if why:
                inst.status["steps"][name] = dict(status="refused", why=why, ended=CP.now())
                inst.save()
                return False
            r = json.loads((inst.dir / "seal_push.json").read_text())
            if r.get("pushed_at_machine_utc"):
                wait = self.plan.delay_s - (CP.parse_utc(CP.now()) - CP.parse_utc(r["pushed_at_machine_utc"])).total_seconds()
                if wait > 0:
                    time.sleep(wait)
            (inst.dir / name).mkdir(parents=True, exist_ok=True)
            (inst.dir / name / "SEAL_LOG.json").write_text(CP.dumps(dict(commit=r["commit"], branch=r.get("branch"),
                                                                        seal_sha256=r.get("seal_sha256"),
                                                                        line=r.get("line"), pushed=r.get("pushed"))))
        (nn, na, no, nk, nc, _), (cn, ca, co, ck, cc, _) = inst.steps_round(n, inst.seal_log() or ("", ""))
        ok = self.step(inst, nn, na, no, nk, nc) and self.step(inst, cn, ca, co, ck, cc)
        if ok:
            CP.after_comparison(inst.dir / name, inst.dir.name in self.plan.keep_raw)
        return ok

    def designated(self, inst):
        f = inst.dir / "V5" / "prediction.json"
        return f.exists() and json.loads(f.read_text()).get("v5", {}).get("designated_noisy") is True

    # ---- phase B: the noisy rounds, after every own D and N0 is final (§10), noisy deferred first (§11.6)
    def phase_b(self, inst, n):
        soft = self.plan.guard_gb + self.est["largest_noisy_raw_gb"]
        free = round(CP.free_gb(self.root), 2)
        if free < soft:
            with self.lock:
                self.not_run.append(dict(instance=inst.dir.name, round=f"N{n}",
                                         cause=f"deferred for disk: {free} GB free, below the soft margin {soft} GB "
                                               f"(guard {self.plan.guard_gb} + largest noisy raw)"))
                self.m.held.append(dict(instance=inst.dir.name, step=f"N{n}", free_gb=free, soft_margin_gb=soft))
            return False
        with NOISY:
            sem = self.xor3 if inst.s["tag"] == "XOR3" else None
            if sem:
                sem.acquire()
            try:
                ok = self.round(inst, n)
            finally:
                if sem:
                    sem.release()
        if not ok:
            st = inst.status["steps"].get(f"N{n}") or inst.status["steps"].get(f"C{n}") or {}
            with self.lock:
                self.not_run.append(dict(instance=inst.dir.name, round=f"N{n}",
                                         cause=st.get("why") or st.get("status") or "held, or the runner stopped"))
        return ok


class _Noisy:
    """Thread-local marker: steps run inside `with NOISY` yield cores to any other waiter (duplicates, N0)."""
    local = threading.local()

    def __enter__(self):
        self.local.on = True

    def __exit__(self, *a):
        self.local.on = False


NOISY = _Noisy()


class PriorityBudget(CP.Budget):
    """campaign.Budget, with noisy-round steps served last: a noisy acquire waits while any other acquire waits."""

    def __init__(self, cores):
        super().__init__(cores)
        self.waiting_hi = 0

    def acquire(self, n):
        n = min(n, self.cores)
        lo = getattr(NOISY.local, "on", False)
        with self.cv:
            if not lo:
                self.waiting_hi += 1
            try:
                while self.used + n > self.cores or (lo and self.waiting_hi > 0):
                    self.cv.wait()
            finally:
                if not lo:
                    self.waiting_hi -= 1
            self.used += n
            self.peak = max(self.peak, self.used)
            self.cv.notify_all()
        return n


def opts(rest):
    return dict(a.split("=", 1) for a in rest if "=" in a)


def blocking_checks(root, kw, mode, campaign_mode):
    """§4.3: envcheck_layered4 and the chain check XOR3_88529 case 3, before the first run and after a container change.
    The chain check runs dev/rehearsal1/replay/replay.py of this tree on chaincheck=DIR (the published instance
    folder) into OUTROOT/chaincheck/, and compares replay.json with the published sha256."""
    out = dict(at=CP.now(), host=socket.gethostname(), uptime_s=uptime_s())
    bad = [k for k, v in CP.E4.checks().items() if not v["ok"]]
    out["envcheck"] = dict(ok=not bad, failing=bad)
    cc = kw.get("chaincheck")
    if cc:
        d = Path(root) / "chaincheck" / CP.now().replace(":", "")
        tree = HERE.parent.parent
        rc = subprocess.run([PY, "-B", HERE / "dev/rehearsal1/replay/replay.py", tree, cc, "3", d], capture_output=True,
                            text=True).returncode
        got = CP.sha(d / "replay.json") if (d / "replay.json").exists() else None
        want = "468b166c4309fb25c2785daa1cff16178869227d0e34365491e9e37055aeead2"
        out["chain_check"] = dict(ok=rc == 0 and got == want, rc=rc, replay_json_sha256=got, want=want, dir=str(d))
    else:
        out["chain_check"] = dict(ok=not campaign_mode, why="no chaincheck=DIR" + ("" if campaign_mode else " (test mode)"))
    f = Path(root) / "CHECKS.json"
    log = json.loads(f.read_text()) if f.exists() else []
    log.append(out)
    f.write_text(CP.dumps(log))
    if not out["envcheck"]["ok"]:
        raise Refused("refused: envcheck_layered4 fails: " + ", ".join(bad))
    if not out["chain_check"]["ok"]:
        raise Refused(f"refused: the chain check XOR3_88529 case 3 fails: {out['chain_check']}")


def prepare(mode, template, plan_path, root):
    plan, b, tc = CP.check(mode, template, plan_path)
    plan.campaign.update(driver_sha256=CP.sha(Path(__file__)), steps_provider_sha256=CP.sha(HERE / "campaign.py"),
                         driver="launch_v5")
    tc.update(driver_sha256=plan.campaign["driver_sha256"], steps_provider_sha256=plan.campaign["steps_provider_sha256"],
              driver="launch_v5")
    plan.budget_core = None
    return plan, b, tc


def allowance_check(plan, kw, campaign_mode):
    est = estimate_peak(plan)
    a = kw.get("allowance")
    if a is None:
        if campaign_mode:
            raise Refused("refused: campaign mode needs allowance=FILE (the proven writable space, §11.4)")
        return dict(estimate=est, proven_writable_gb=None)
    al = json.loads(Path(a).read_text()).get("proven_writable_gb")
    if al is None:
        raise Refused(f"refused: {a} has no proven_writable_gb (the bounded probe's lower bound)")
    if est["peak_gb"] + plan.guard_gb > al:
        raise Refused(f"refused: estimated peak {est['peak_gb']} GB + guard {plan.guard_gb} GB exceeds the proven "
                      f"writable {al} GB (worst case {est['worst_case_gb']} GB)")
    return dict(estimate=est, proven_writable_gb=al)


def cmd_run(mode, template, plan_path, root, *rest):
    kw = opts(rest)
    plan, b, tc = prepare(mode, template, plan_path, root)
    root = Path(root).resolve()
    if CP.ngspice_running():
        raise Refused(f"refused: {CP.ngspice_running()} ngspice process(es) running (a child of a stopped driver?)")
    left = CP.processes_on(root)
    if left:
        raise Refused(f"refused: processes still run on {root}: {left[:3]}")
    pf = root / "DRIVER_PID"
    if pf.exists():
        pid = int(pf.read_text().split()[0])
        if pid != os.getpid() and CP.alive(pid):
            raise Refused(f"refused: the driver {pid} of {root} is still running")
    root.mkdir(parents=True, exist_ok=True)
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, CP.on_signal(root))
    CP.write_once(root / "PLAN_INPUT.json", b)
    CP.write_once(root / "TEMPLATE_CHECK.json", CP.dumps(tc).encode())
    CP.write_once(root / "PLAN_RESOLVED.json", CP.dumps(plan.raw).encode())
    CP.write_once(root / "PLAN.json", CP.dumps(plan.raw).encode())
    env_sha = CP.set_env(plan.raw, root, plan.campaign)
    build = CP.build_kernel(root)
    env_add = dict(LAYERED_ENV_SHA256=env_sha, LAYERED_KERNEL_BUILD=str(build))
    os.environ.update(env_add)
    trees = CP.check_trees(plan.raw)
    (root / "trees.json").write_text(CP.dumps(trees))
    m = CP.Machine(plan, root, env_add)
    m.budget = PriorityBudget(plan.cores)
    insts = [CP.Instance(m, g, seed) for g, gp in plan.groups.items() for seed in gp["seeds"]]
    lost = [dict(instance=i.dir.name, step=k) for i in insts for k, v in i.status["steps"].items()
            if v["status"] == "interrupted"]
    R = Runner(mode, plan, root, m, env_add, insts, kw.get("allowance"))
    R.lost = lost
    journal(root, event="run start", host=socket.gethostname(), uptime_s=R.up0, estimate=R.est, pid=os.getpid())
    threading.Timer(PS_SECOND_PROOF_S, ps_proof, args=(root, "second, by the runner")).start()
    errors, controls, chain_done = [], dict(U=[], duplicate=[]), set()
    with cf.ThreadPoolExecutor(max_workers=64) as ex:
        dups = {ex.submit(CP.remote_duplicate, m, x): x for x in plan.duplicates}   # §10: not blocking, own priority
        live = {ex.submit(R.phase_a, i): ("A", i) for i in insts}
        while live:
            done, _ = cf.wait(live, return_when=cf.FIRST_COMPLETED)
            for f in done:
                kind, i = live.pop(f)
                try:
                    f.result()
                except BaseException as e:
                    errors.append(dict(job=kind, instance=i.dir.name, error=repr(e)))
                if kind == "A":
                    chain_done.add(i.dir.name)
                    group = [x for x in insts if x.group == i.group]
                    if i.group in plan.u_groups and all(x.dir.name in chain_done for x in group):
                        el = sorted((x for x in group if (x.dir / "D" / "prediction.json").exists() and
                                     json.loads((x.dir / "D" / "prediction.json").read_text())["eligible_K0"]),
                                    key=lambda x: x.seed)
                        if el:
                            live[ex.submit(CP.untrained, m, el[0])] = ("U", el[0])
                    if len(chain_done) == len(insts):          # every own D and N0 final: the noisy phase (§10)
                        journal(root, event="noisy phase opens")
                        for x in insts:
                            if R.designated(x):
                                for n in range(1, plan.rounds + 1):
                                    live[ex.submit(R.phase_b, x, n)] = ("B", x)
                            elif not (x.dir / "V5" / "prediction.json").exists():
                                for n in range(1, plan.rounds + 1):
                                    R.not_run.append(dict(instance=x.dir.name, round=f"N{n}",
                                                          cause="no sealed V5 prediction: designation unknown"))
                elif kind == "U":
                    try:
                        controls["U"].append(f.result())
                    except BaseException:
                        pass
        dup_results = []
        for f in cf.as_completed(dups):
            try:
                dup_results.append(f.result())
            except BaseException as e:
                errors.append(dict(job="dup", instance=dups[f].get("home_instance"), error=repr(e)))
    finish(R, insts, trees, controls, errors, dup_results)
    return True


def finish(R, insts, trees, controls, errors, dups):
    root, plan, m = R.root, R.plan, R.m
    summ = []
    for i in insts:
        s_ = i.summary()
        f = i.dir / "V5" / "prediction.json"
        v5 = json.loads(f.read_text()).get("v5", {}) if f.exists() else {}
        s_.update(designated_noisy=v5.get("designated_noisy"), eligible_v5=(v5.get("eligibility") or {}).get("eligible"))
        summ.append(s_)
    groups = {}
    for s_ in summ:
        g = groups.setdefault(s_["group"], dict(instances=0, longest_instance_s=0))
        g["instances"] += 1
        g["longest_instance_s"] = max(g["longest_instance_s"], s_["critical_path"]["total_s"])
    controls["U"].sort(key=lambda x: x["instance"])
    lost_by_machine = dict(machine=socket.gethostname(), instances_lost_by_interruption=len({x["instance"] for x in R.lost}),
                           steps=R.lost)
    part = dict(trees=trees, instances=summ, controls=controls, critical_path_per_group=groups, job_errors=errors,
                stopped_for_disk=list(m.held), campaign=plan.campaign, noisy_not_run=R.not_run, lost=lost_by_machine)
    (root / "RESULT_INSTANCES.json").write_text(CP.dumps(part))
    inst_files = sorted(p for p in root.glob("*/SHA256SUMS") if not p.parent.name.startswith("DUPX_"))
    inst_files += sorted(root.glob("U_*/untrained.json")) + [root / "RESULT_INSTANCES.json", root / "PLAN.json",
                                                              root / "trees.json"]
    (root / "SHA256SUMS.instances").write_text("".join(f"{CP.sha(p)}  {p.relative_to(root)}\n" for p in inst_files))
    (root / "INSTANCES_DONE").write_text(f"{CP.now()} {plan.campaign['mode']}\n")
    for d in sorted(root.glob("DUPX_*")):
        files = sorted(p for p in d.rglob("*.json"))
        files += [p for p in (d / "N0" / "input.spice", d / "seal" / "SHA256SUMS") if p.exists()]
        (d / "SHA256SUMS").write_text("".join(f"{CP.sha(p)}  {p.relative_to(d)}\n" for p in sorted(set(files))))
    result = dict(part, core_budget=dict(cores=m.budget.cores, peak_in_use=m.budget.peak, written="after every job"),
                  end_held_until_every_job=True, remote_duplicates=dups)
    (root / "RESULT.json").write_text(CP.dumps(result))
    (root / "SHA256SUMS").write_text("".join(f"{CP.sha(p)}  {p.relative_to(root)}\n" for p in CP.top_files(root)))
    (root / "INVENTORY_END").write_text(CP.inventory())
    (root / "DONE").write_text(f"{CP.now()} {plan.campaign['mode']}\n")


def ps_proof(root, which):
    try:
        sid = os.getsid(0)
        out = subprocess.run(["ps", "-o", "pid,ppid,sid,pgid,etime,cmd", "--sid", str(sid)], capture_output=True,
                             text=True).stdout
        journal(root, event="ps proof", which=which, sid=sid, ps=out)
    except Exception as e:                              # a proof that cannot be taken is logged, never fatal
        journal(root, event="ps proof failed", which=which, error=repr(e))


def detach(mode, template, plan_path, root, logname, rest):
    log = (root / logname).open("w")
    p = subprocess.Popen(["nohup", PY, "-B", str(Path(__file__)), "run", mode, str(Path(template).resolve()),
                          str(Path(plan_path).resolve()), str(root), *rest], stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True, cwd=HERE)
    (root / "DRIVER_PID").write_text(f"{p.pid}\n")
    with (root / "DRIVER_PIDS.log").open("a") as fh:
        fh.write(f"{CP.now()} {p.pid} {logname}\n")
    time.sleep(2)
    caller_sid = os.getsid(0)
    out = subprocess.run(["ps", "-o", "pid,ppid,sid,pgid,etime,cmd", "-p", str(p.pid)], capture_output=True, text=True).stdout
    runner_sid = os.getsid(p.pid) if CP.alive(p.pid) else None
    journal(root, event="ps proof", which="first, by the launcher", runner_pid=p.pid, runner_sid=runner_sid,
            caller_sid=caller_sid, detached=runner_sid is not None and runner_sid != caller_sid, ps=out)
    print(f"launched pid {p.pid} (sid {runner_sid}; caller sid {caller_sid})")
    return True


def cmd_launch(mode, template, plan_path, root, *rest):
    kw = opts(rest)
    plan, b, tc = prepare(mode, template, plan_path, root)
    have = CP.free_gb(root)
    if have < plan.launch_gb:
        raise Refused(f"refused: {have:.1f} GB free at launch, {plan.launch_gb:g} GB needed (disk_launch_gb)")
    root = Path(root).resolve()
    if CP.ngspice_running():
        raise Refused(f"refused: {CP.ngspice_running()} ngspice process(es) running")
    if root.exists() and any(root.iterdir()):
        raise Refused(f"refused: {root} exists and is not empty (no run folders before a launch)")
    disk = allowance_check(plan, kw, mode == "campaign")
    root.mkdir(parents=True, exist_ok=True)
    blocking_checks(root, kw, mode, mode == "campaign")
    (root / "INVENTORY_START").write_text(CP.inventory(json.loads(b)))
    (root / "DISK_AT_LAUNCH.json").write_text(json.dumps(dict(free_gb=round(have, 2), required_gb=plan.launch_gb,
                                                              v5=disk)) + "\n")
    (root / "OPS_NOTE.txt").write_text(
        f"OPS_NOTE {root.name}\nmachine: {socket.gethostname()}\nuptime -s at launch: {uptime_s()}\n"
        f"checks: CHECKS.json\nps proofs: JOURNAL.jsonl (first by the launcher, second by the runner at ~2 min)\n"
        "No symbol or latch was read from any record by the launcher.\n")
    return detach(mode, template, plan_path, root, "driver.log", rest)


def cmd_resume(mode, template, plan_path, root, *rest):
    kw = opts(rest)
    prepare(mode, template, plan_path, root)
    root = Path(root).resolve()
    if not (root / "PLAN_INPUT.json").exists():
        raise Refused(f"refused: {root} was never launched (no PLAN_INPUT.json)")
    pf = root / "DRIVER_PID"
    if pf.exists() and CP.alive(int(pf.read_text().split()[0])):
        raise Refused(f"refused: the driver {pf.read_text().split()[0]} of {root} is still running")
    if CP.ngspice_running():
        raise Refused(f"refused: {CP.ngspice_running()} ngspice process(es) running (a child of a stopped driver?)")
    left = CP.processes_on(root)
    if left:
        raise Refused(f"refused: processes still run on {root}: {left[:3]}")
    start = json.loads((root / "INVENTORY_START").read_text()).get("uptime_s")
    now_up = uptime_s()
    if start != now_up:                               # §4.7: detected at resume, the checks rerun before anything
        f = root / "CONTAINER_CHANGED.json"
        (root / f"CONTAINER_CHANGED_resume_{len(list(root.glob('CONTAINER_CHANGED*'))) + 1}.json").write_text(
            CP.dumps(dict(old=start, new=now_up, at=CP.now(), seen_by="resume", earlier=f.exists())))
        blocking_checks(root, kw, mode, mode == "campaign")
    k = len(list(root.glob("driver_resume_*.log"))) + 1
    if (root / "DONE").exists():
        os.replace(root / "DONE", root / f"DONE.before_resume_{k}")
    return detach(mode, template, plan_path, root, f"driver_resume_{k}.log", rest)


def cmd_estimate(mode, template, plan_path):
    plan, _, _ = prepare(mode, template, plan_path, None)
    print(json.dumps(estimate_peak(plan), indent=1))
    return True


def cmd_commit(batch, message):
    """§4.9: one commit of BATCH_DIR only. Refused if any staged path lies outside BATCH_DIR. Never pushes."""
    batch = Path(batch).resolve()
    top = Path(subprocess.run(["git", "-C", str(batch), "rev-parse", "--show-toplevel"], capture_output=True,
                              text=True).stdout.strip())
    rel = batch.relative_to(top).as_posix().rstrip("/") + "/"
    subprocess.run(["git", "-C", str(top), "add", "--", rel], check=True)
    staged = subprocess.run(["git", "-C", str(top), "diff", "--cached", "--name-only"], capture_output=True,
                            text=True).stdout.split()
    outside = [p for p in staged if not p.startswith(rel)]
    if outside:
        raise Refused(f"refused: staged paths outside {rel}: {outside[:5]}")
    subprocess.run(["git", "-C", str(top), "commit", "-q", "-m", message], check=True)
    print(subprocess.run(["git", "-C", str(top), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
    return True


if __name__ == "__main__":
    c, *a = sys.argv[1:] or ["help"]
    if c in ("run", "launch", "resume") and len(a) >= 4:
        fn = dict(run=cmd_run, launch=cmd_launch, resume=cmd_resume)[c]
        sys.exit(0 if fn(*a) else 1)
    elif c == "estimate" and len(a) == 3:
        sys.exit(0 if cmd_estimate(*a) else 1)
    elif c == "probe-allowance" and len(a) == 3 and a[2] == "--step3-test-session":
        sys.exit(0 if probe_allowance(a[0], float(a[1])) else 1)
    elif c == "commit" and len(a) == 2:
        sys.exit(0 if cmd_commit(*a) else 1)
    else:
        sys.exit(__doc__)
