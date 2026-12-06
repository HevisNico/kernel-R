"""Campaign v7: the runner. v6's driver (research/layered-networks/campaign.py) is imported unchanged; its step
machinery (statuses, the resume rule, time limits, the core budget, the extract after each run) is reused by
subclassing its Instance, with the v7 pair graph and the two v7 rules below. It executes the plan and records what
happened; it compares nothing (analysis_v7.py does).

  campaign_v7.py steps MODE PLAN.json OUTROOT      every step of every pair, as JSON lines (no run)
  campaign_v7.py run   MODE PLAN.json OUTROOT      the run, in the foreground
  campaign_v7.py u     MODE PLAN.json OUTROOT DRAW.json
                                                   control U (B.1, v6 A.10), the final step, once every machine's
                                                   record commit is public: per arm, U on its first eligible seed

MODE is campaign or test. Campaign mode refuses while PLACEHOLDERS.json holds a null or differs from the plan (tau_min,
single_port, eta_k3, time limits, disk guard, cores, threads: placeholders.plan_mismatches), and (the preflight) unless
OUTROOT is exactly /srv/campaign-v7/out, the neutral OUTROOT every machine uses; it publishes through
records_v7 (the record commit, the barrier, one results publication per stage, C.6). Test mode publishes into
OUTROOT/PUBLISHED only, or, with publish=git in the plan's mode "rehearsal", through records_v7 to the plan's remote.

ONE PAIR (one seed S; XOR3): deck and inverters (v6 steps, shared by the arms); the calibration (arms.py calib, noise
seed 10 S + 4) and the sealed plan; then, for each arm (selftrim, sham), stage D of the arm's network (arms.py stage_d:
the trim session's writes, then stage_d6 unchanged), v5 (stage_d7 augment) and the seal: the arm's K0 seal. After the
barrier: N0 of both arms, then N1, N2, N3 of both arms (arms.py stagen, the sealed commands replayed, D-2). Every pair
runs its four rounds in both arms, whatever stage D gave, as long as the arm's seal is done.

D-5, UP TO THREE AUTOMATIC RERUNS: a step found "interrupted" (it was running when the driver or the machine stopped:
the mechanical definition of v6's resume rule) is rerun automatically, at most MAX_RERUNS = 3 times. The k-th
interruption of a step (k = 1, 2, 3) moves its output folders to <folder>.interrupted<k> and its log to
<step>.interrupted<k>.log, and adds attempt k to the step's `reruns` entry (argv, started, found_at, why, moved_to,
rerun_at), saved before rerun k starts. A 4th interruption is final: the step's status becomes "interrupted beyond
the D-5 limit", a result; its partial output stays in place. A failure or a timeout is final at any attempt. A resume
is refused, before the preflight and writing nothing, while a child of a stale step is still alive (a live process
whose command line is the step's recorded argv: only the driver died).

PREFIX AUDIT (prefix_audit): when the final attempt of a step with reruns finishes (done, failed or timed out), each
interrupted attempt is compared, mechanically, with that final attempt ("the completed one" below): (a) every file the attempt wrote is byte-identical to the completed attempt's file of the same
path (a symbolic link: the same target), session.log excepted; (b) each session.log, normalised (CR and CR/LF read as
line ends, trailing blanks dropped, ngspice's wall-clock progress lines - "Reference value" - removed), is a line
prefix of the completed attempt's normalised log: every complete line equal, and a last line cut mid-write (no final
line end) a prefix of the corresponding line. The result per attempt (ok, or the first mismatch) is written into the
step's `reruns` entry, so it is in RECORD.json for calib and stage D and in status/<stage>.json for N0-N3. A failed
audit makes the step's status "rerun audit failed", a result (its outputs are kept and recorded, the final
attempt's own status in `finished_as`); a passed audit leaves a failed or timed-out step as it was. A completed or
failed step is never rerun. The audit runs once, also when the driver stopped between the completion and the audit.

EVERY ATTEMPT IS PUBLISHED (C.8): the stage_d publication carries every pair's status (status/stage_d.json) and every
interrupted attempt of its deck, inverters, calib, D, v5 and seal steps; each N publication every interrupted attempt
of that round; each attempt whole (its moved folder's files as written, symbolic links and build folders left out) with
its moved log <step>.interrupted<k>.log as a neutral copy; the result publication the final status
(status/result.json).

NO LOCAL PATH IN WHAT IS PUBLISHED: status.json keeps the absolute argv (the orphan guard needs them), but the status
published with each stage is a copy (PAIR/public/status.<stage>.json) in which neutral() replaces OUTROOT, the repo,
the kit and noise trees and the interpreter by $OUTROOT, $REPO, $KIT_TREE, $NOISE_TREE and $PY; RECORD.json's
`reruns` go through the same map, and PREFLIGHT.json names trees by item and commit only. Files written by the
frozen v6 steps are published as written (their bytes are hashed into SHA256SUMS, the predictions and the seal);
the paths they hold start with OUTROOT, which campaign mode fixes at /srv/campaign-v7/out (the preflight).

D-5, A RESUME ON ANOTHER HOST KERNEL: a platform interruption can bring the machine back on another kernel build.
On a RESUME (OUTROOT already holds ENV.json and at least one step of a pair is stale in "running"), a static ENV
difference limited to os/kernel is accepted: ENV.json stays as first written (the environment the earlier steps ran
under), and ENV_RESUMES.json gets an entry with the old and new kernel, the time, both static sha256 values and the
stale steps; RECORD.json carries ENV_RESUMES.json, and every later results publication (N0-N3, result) carries it as
env/ENV_RESUMES.<kind>.json. Any other difference, or any difference outside a resume, is
refused as in v6.

D-13, THREADS: plan key `threads` = 1 (one job per core) or "2x2" (two jobs of 2 OpenMP threads each on a 4-core
machine: each network or stage D job takes 2 cores and runs with OMP_NUM_THREADS=2). "2x2" is used only once the
rehearsal has shown it byte-identical.
"""
import concurrent.futures as cf
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))
sys.path.insert(0, str(HERE))
import campaign as V6  # noqa: E402
import draw_v7  # noqa: E402
import placeholders  # noqa: E402
import preflight  # noqa: E402

PY = sys.executable
MAX_RERUNS = 3                                                    # D-5: reruns per step
BEYOND = "interrupted beyond the D-5 limit"
AUDIT_FAILED = "rerun audit failed"
FINISHED = ("done", "failed", "timeout")                         # a final attempt the prefix audit judges
PROGRESS = b"Reference value"                                     # ngspice's wall-clock progress lines
ARMS = ("selftrim", "sham")
ROUNDS = (1, 2, 3)
PLACEHOLDERS = HERE / "PLACEHOLDERS.json"
PLAN_KEYS = {"mode", "machine", "seeds", "draw_sha256", "overlay", "testError_rule", "kit_tree", "noise_tree",
             "kit_commit", "noise_commit", "threads", "cores", "disk_guard_gb", "time_limits_s", "remote", "base",
             "tau_min", "single_port", "eta_k3", "d4_bound", "d4_audit"}
KINDS = ("deck", "inverters", "calib", "D", "v5", "seal", "N", "D4", "U")


class Refused(SystemExit):
    pass


def orphan_check(root, files=None):
    """Refused while a step stale in "running" (in OUTROOT's pair status files, read only) has a live child. The
    driver's first check, before the preflight and set_env, so a refused resume writes nothing."""
    alive = []
    for f in files or sorted(Path(root).glob("*/status.json")):
        steps = json.loads(Path(f).read_text()).get("steps", {}) if Path(f).is_file() else {}
        alive += [(f"{Path(f).parent.name}/{n}", v) for n, st in sorted(steps.items())
                  if st.get("status") == "running" and (v := live_pids(st.get("argv")))]
    if alive:
        raise Refused("refused: a stale step's child is still alive: "
                      + "; ".join(f"{n} pid {', '.join(map(str, v))}" for n, v in alive)
                      + ": only the driver stopped; stop that process group (kill -9 -- -PID) and relaunch "
                        "(nothing was written)")


def live_pids(argv):
    """The live processes whose command line is exactly ARGV (a step's recorded argv): a child that outlived its
    driver (the driver alone was killed: OOM, a crash). v6 starts each child in its own session, so it survives."""
    if not argv:
        return []
    want, out = [str(a) for a in argv], []
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                cmd = (d / "cmdline").read_bytes().split(b"\0")[:-1]
            except OSError:
                continue
            if [c.decode(errors="replace") for c in cmd] == want:
                out.append(int(d.name))
    return sorted(out)


def placeholders_missing(path=PLACEHOLDERS):
    return placeholders.missing(path)


# ================================================================================================ the plan

class Plan:
    def __init__(self, p, mode):
        missing = sorted(PLAN_KEYS - set(p))
        extra = sorted(set(p) - PLAN_KEYS)
        if missing or extra:
            raise Refused(f"refused: plan keys missing {missing}, not allowed {extra}")
        if p["threads"] not in (1, "2x2"):
            raise Refused(f"refused: threads {p['threads']!r} is not 1 or \"2x2\"")
        if p["threads"] == "2x2" and int(p["cores"]) != 4:
            raise Refused("refused: 2x2 scheduling is for 4-core machines")
        if sorted(KINDS) != sorted(p["time_limits_s"]):
            raise Refused(f"refused: time limits for {sorted(p['time_limits_s'])}, not {sorted(KINDS)}")
        if mode == "campaign":
            miss = placeholders_missing()
            if miss:
                raise Refused(f"refused: placeholders not set: {miss}")
            bad = placeholders.plan_mismatches(p)
            if bad:
                raise Refused("refused: the plan differs from PLACEHOLDERS.json: " +
                              "; ".join(f"{k} {a!r} against {b!r}" for k, a, b in bad))
        self.raw, self.mode = p, mode
        self.campaign = dict(mode=p["mode"])
        self.cores = int(p["cores"])
        self.guard_gb = float(p["disk_guard_gb"])
        self.overlay, self.rule = p["overlay"], p["testError_rule"]
        self.limits = {k: float(v) for k, v in p["time_limits_s"].items()}
        self.kit_tree, self.noise_tree = Path(p["kit_tree"]), Path(p["noise_tree"])
        self.nz = self.noise_tree / "research" / "layered-networks"
        self.kit = self.kit_tree / "research" / "circuit" / "inverter" / "instances"
        self.budget = self.nz / "noise4_budget.json"
        self.threads = p["threads"]
        from fractions import Fraction
        try:
            tm = Fraction(str(p["tau_min"]))
        except (ValueError, ZeroDivisionError):
            raise Refused(f"refused: tau_min {p['tau_min']!r} is not a fraction")
        if not 0 < tm < 1 or not isinstance(p["single_port"], bool) or float(p["eta_k3"]) < 0:
            raise Refused("refused: tau_min must lie in (0, 1), single_port be a boolean, eta_k3 >= 0")
        self.tau_min, self.single_port, self.eta_k3 = str(tm), p["single_port"], p["eta_k3"]
        self.seeds = [int(s) for s in p["seeds"]]
        if p["d4_bound"] is None:                                   # test only: v6's assumed 0.005 (calibration.json)
            if mode == "campaign":
                raise Refused("refused: d4_bound (P-11) is not set")
            self.d4_bound = None
        else:
            try:
                self.d4_bound = str(Fraction(str(p["d4_bound"])))
            except (ValueError, ZeroDivisionError):
                raise Refused(f"refused: d4_bound {p['d4_bound']!r} is not a fraction")
            if not Fraction(self.d4_bound) > 0:
                raise Refused("refused: d4_bound must be positive")
        self.d4_audit = [int(s) for s in p["d4_audit"]]
        if not set(self.d4_audit) <= set(self.seeds):
            raise Refused("refused: d4_audit names seeds this machine does not hold")
        self.remote, self.base, self.machine = p["remote"], p["base"], p["machine"]
        self.record_branch, self.results_branch = __import__("records_v7").branches(p["mode"], p["machine"])


class Machine(V6.Machine):
    def __init__(self, plan, root, env_add):
        super().__init__(plan, root, env_add)


# ================================================================================================ one pair

class Pair(V6.Instance):
    """One seed, two arms. V6.Instance's step() is used as it is; __init__ and the step graph are v7's."""

    def __init__(self, machine, seed):                                # V6.Instance.__init__ is not called: no D4, no group plan
        import threading
        import spec as specmod
        self.m, self.plan = machine, machine.plan
        self.group, self.seed = "XOR3", int(seed)
        self.spec_path = Path(draw_v7.SPEC)
        self.s = specmod.load(LN / self.spec_path)
        self.audited = False
        self.dir = machine.root / f"{self.s['tag']}_{self.seed}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.status_path = self.dir / "status.json"
        self.lock = threading.Lock()
        self.status = json.loads(self.status_path.read_text()) if self.status_path.exists() else dict(
            tag=self.s["tag"], seed=self.seed, group=self.group, steps={})
        orphan_check(self.dir.parent, [self.status_path])            # cmd_run checks first; this keeps Pair safe alone
        for st in self.status["steps"].values():
            if st["status"] == "running":
                st.update(status="interrupted", why="found running at a resume (the driver or the machine stopped)",
                          found_at=V6.now())
        sha_env = machine.env_add["LAYERED_ENV_SHA256"]
        have = self.status.get("env_sha256")
        if have and have != sha_env:
            raise Refused(f"refused: {self.dir.name} was run under ENV {have[:12]}, not {sha_env[:12]}")
        self.status["env_sha256"] = sha_env
        self.status["mode"] = self.plan.campaign["mode"]
        (self.dir / "pair.json").write_text(V6.dumps(dict(seed=self.seed, arms=list(ARMS))))
        self.save()

    # ---------------------------------------------------------------------------------------- D-5
    @staticmethod
    def out_paths(outputs):
        """The paths a step's attempt is moved by: each output's folder, or the output itself at the pair's top."""
        return sorted({str(Path(o).parent) if str(Path(o).parent) != "." else o for o in outputs})

    def step(self, name, argv, outputs, kind, cwd, cores=1):
        st = self.status["steps"].get(name)
        reruns = self.status.setdefault("reruns", {})
        if st and st["status"] == "interrupted":
            r = reruns.get(name, {})
            k = len(r.get("attempts", [])) + 1
            if k > MAX_RERUNS:
                st.update(status=BEYOND, why=f"interruption {k}: D-5 allows {MAX_RERUNS} reruns")
                self.save()
                return False
            moved = []
            for rel in self.out_paths(outputs):
                src = self.dir / rel
                if src.exists() or src.is_symlink():
                    dst = src.with_name(f"{src.name}.interrupted{k}")
                    if dst.exists() or dst.is_symlink():
                        raise Refused(f"refused: {dst} exists: rerun {k} of {name} was already prepared")
                    src.rename(dst)
                    moved.append(str(dst.relative_to(self.dir)))
            log, kept = self.dir / f"{name}.log", None
            if log.exists():
                kept = f"{name}.interrupted{k}.log"
                log.rename(self.dir / kept)
            att = dict(attempt=k, status=st["status"], argv=st.get("argv"), started=st.get("started"),
                       found_at=st.get("found_at"), why=st.get("why"), moved_to=moved, log=kept, rerun_at=V6.now())
            reruns[name] = dict(rerun=k, attempts=r.get("attempts", []) + [att])   # saved BEFORE rerun k starts
            del self.status["steps"][name]
            self.save()
        ok = super().step(name, argv, outputs, kind, cwd, cores)
        r = reruns.get(name)
        final = (self.status["steps"].get(name) or {}).get("status")
        if r and not r.get("audited") and final in FINISHED:
            return self.audit(name, outputs, r) and ok
        return ok

    def audit(self, name, outputs, r):
        """The prefix audit of every interrupted attempt of NAME against its completed attempt (module docstring)."""
        bad = []
        for a in r["attempts"]:
            pairs = [(m, re.sub(r"\.interrupted\d+$", "", m)) for m in a["moved_to"]]
            a["audit"] = prefix_audit(self.dir, pairs)
            if not a["audit"]["ok"]:
                bad.append(f"attempt {a['attempt']}: {a['audit']['first_mismatch']}")
        st = self.status["steps"][name]
        r["audited"] = V6.now()
        r["audit_ok"] = not bad
        r["audited_against"] = st["status"]
        if bad:
            st.update(status=AUDIT_FAILED, why="; ".join(bad), finished_as=st["status"],
                      **({"finished_why": st["why"]} if st.get("why") else {}))
        self.save()
        return not bad

    # ---------------------------------------------------------------------------------------- the step graph
    def cores_of(self):
        return 2 if self.plan.threads == "2x2" else 1

    def threaded(self, argv):
        return ["env", "OMP_NUM_THREADS=2", *argv] if self.plan.threads == "2x2" else argv

    def steps_chain(self):
        d, sp, p, seed = self.dir, LN / self.spec_path, self.plan, self.seed
        sd = LN / "stage_d6.py"
        inv = [f"inverters={d / 'inv' / 'inverter_gate.json'}"] if self.s["front"] else []
        out = [("deck", [PY, "-B", sd, "deck", sp, d / "deck.spice", f"overlay={p.overlay}"], ["deck.spice"], "deck",
                LN, 1)]
        if self.s["front"]:
            out.append(("inverters", [PY, "-B", LN / "indeck_noise4.py", p.kit, p.budget, d / "inv", "--deck",
                                      d / "deck.spice", "--seed", seed],
                        ["inv/inverter_gate.json", "inv/SHA256SUMS", "inv/K3_BUDGET.json"], "inverters", LN, self.s["m"]))
        out.append(("calib", self.threaded([PY, "-B", HERE / "arms.py", "calib", sp, seed, d / "calib",
                                            f"overlay={p.overlay}", f"tau_min={p.tau_min}",
                                            f"single_port={int(p.single_port)}"]),
                    ["calib/PLAN.json", "calib/CALIB.json", "calib/CALIB_ACTIONS.json", "calib/CELLS.json"], "calib",
                    LN, self.cores_of()))
        for arm in ARMS:
            a = d / arm
            out.append((f"D_{arm}", self.threaded([PY, "-B", HERE / "arms.py", "stage_d", arm, d / "calib" / "PLAN.json",
                                                   sp, a / "D", seed, f"eta_k3={p.eta_k3}", *self.d4_flag(),
                                                   f"overlay={p.overlay}", f"rule={p.rule}", *inv]),
                        [f"{arm}/D/record.json", f"{arm}/D/prediction.json", f"{arm}/D/TRIM_ACTIONS.json", f"{arm}/D/ETA_K3.json"], "D", LN,
                        self.cores_of()))
            out.append((f"v5_{arm}", [PY, "-B", LN / "stage_d7.py", "augment", sp, a / "D", a / "V5", *inv],
                        [f"{arm}/V5/prediction.json"], "v5", LN, 1))
            out.append((f"seal_{arm}", [PY, "-B", sd, "seal", a / "seal", a / "V5"],
                        [f"{arm}/seal/SHA256SUMS", f"{arm}/seal/MANIFEST.json"], "seal", LN, 1))
        return out

    def d4_flag(self):
        return [] if self.plan.d4_bound is None else [f"d4={self.plan.d4_bound}"]

    def step_d4(self, arm):
        """The D4 audit (C.7, v6 A.9 unchanged): ARM's stage D again, with solo scans, into ARM/D4; its gate is not used.
        On the plan's d4_audit seeds (the 6th, 12th, ... seed in draw order), after the record commit."""
        d, sp, p = self.dir, LN / self.spec_path, self.plan
        inv = [f"inverters={d / 'inv' / 'inverter_gate.json'}"] if self.s["front"] else []
        return (f"D4_{arm}", self.threaded([PY, "-B", HERE / "arms.py", "stage_d", arm, d / "calib" / "PLAN.json", sp,
                                            d / arm / "D4", self.seed, f"eta_k3={p.eta_k3}", *self.d4_flag(),
                                            f"overlay={p.overlay}", f"rule={p.rule}", *inv, "solo=1"]),
                [f"{arm}/D4/record.json", f"{arm}/D4/prediction.json"], "D4", LN, self.cores_of())

    def step_round(self, arm, n, record):
        d, sp, p = self.dir, LN / self.spec_path, self.plan
        name = f"N{n}_{arm}"
        argv = self.threaded([PY, "-B", HERE / "arms.py", "stagen", arm, d / "calib" / "PLAN.json", p.noise_tree, sp,
                              d / arm / f"N{n}", self.seed, n, f"seal_log={record['commit']}",
                              f"seal_branch={record['branch']}", f"overlay={p.overlay}"])
        return (name, argv, [f"{arm}/N{n}/noisy_record.json", f"{arm}/N{n}/trace.digest.json",
                             f"{arm}/N{n}/TRIM_ACTIONS.json"], "N", p.nz, self.cores_of())

    def arm_cause(self, arm):
        for n, *_ in self.steps_chain():
            if n in ("deck", "inverters", "calib") or n.endswith(f"_{arm}"):
                st = self.status["steps"].get(n)
                if not st or st["status"] != "done":
                    return f"{n} {st['status'] if st else 'not run'}" + (f": {st.get('why')}" if st and st.get("why") else "")
        return None

    def arm_sealed(self, arm):
        return all(self.done(n) for n, *_ in self.steps_chain() if n in ("deck", "inverters", "calib")
                   or n.endswith(f"_{arm}"))

    def run(self, step, keep):
        """V6's run, the extract taken in the arm's run folder."""
        name, argv, outs, kind, cwd, cores = step
        ok = self.step(name, argv, outs, kind, cwd, cores)
        if self.status["steps"].get(name, {}).get("status") in ("done", "failed", "timeout"):
            V6.after_run(self.m, self.dir.name, self.dir / Path(outs[0]).parent, keep)
        return ok


def retained(arm, n):
    """The raw traces kept: every N0, both arms (v6 kept every XOR3 N0)."""
    return n == 0


# ================================================================================================ the run

class LocalPublisher:
    """Test mode only: the record and every stage's files copied into OUTROOT/PUBLISHED/<kind>/; the barrier is the
    record file's presence."""

    def __init__(self, root):
        self.top = Path(root) / "PUBLISHED"

    def publish(self, kind, files):
        d = self.top / kind
        if d.exists():
            return
        for rel, src in files.items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, d / rel)

    def record(self, pairs):
        files = {f"{p.dir.name}/{arm}/seal/{f.name}": f for p in pairs for arm in ARMS
                 for f in sorted((p.dir / arm / "seal").glob("*")) if f.is_file()}
        files |= {f"{p.dir.name}/calib/PLAN.json": p.dir / "calib" / "PLAN.json" for p in pairs
                  if (p.dir / "calib" / "PLAN.json").is_file()}
        pf = self.top.parent / preflight.PREFLIGHT
        if pf.is_file():
            files[preflight.PREFLIGHT] = pf
        self.publish("record", files)
        extra = {}
        for p in pairs:
            extra[f"{p.dir.name}/status/stage_d.json"] = public_status(p, "stage_d")
            extra |= attempt_files(p, stage_d_steps(p))
        self.publish("stage_d", extra)
        return dict(commit="0" * 40, branch="TEST")

    def barrier(self):
        return (self.top / "record").is_dir(), None


class GitPublisher:
    """records_v7: the record commit (once), the barrier (at every start), one results publication per stage."""

    def __init__(self, plan, root):
        import records_v7
        self.RC, self.plan, self.root = records_v7, plan, Path(root)
        self.log = self.root / "results_log.json"
        self.push_f = self.root / "record_push.json"
        self.rec_f = self.root / "RECORD.json"
        self.pairs = []

    def published(self, kind):
        log = json.loads(self.log.read_text()) if self.log.exists() else []
        return any(x["kind"] == kind for x in log)

    def publish(self, kind, files):
        if not self.published(kind):
            self.RC.push_results(self.plan.remote, self.plan.results_branch, self.plan.base, self.plan.machine, kind,
                                 files, self.log)

    def record(self, pairs):
        self.pairs = pairs
        if not self.rec_f.exists():
            rows = []
            for p in pairs:
                arms = {}
                for arm in ARMS:
                    done = p.arm_sealed(arm)
                    f = p.dir / arm / "V5" / "prediction.json"
                    arms[arm] = dict(stage_d_done=done, cause=None if done else p.arm_cause(arm),
                                     prediction=json.loads(f.read_text()) if done and f.is_file() else None)
                rows.append(dict(seed=p.seed, dir=p.dir, arms=arms,
                                 reruns=neutral(p.status.get("reruns", {}), local_roots(self.plan, self.root))))
            plan_sha = V6.sha_bytes(V6.dumps(self.plan.raw).encode())
            pf = self.root / preflight.PREFLIGHT
            rs = self.root / "ENV_RESUMES.json"
            self.rec_f.write_text(V6.dumps(self.RC.record(self.plan.raw["mode"], self.plan.machine, self.plan.base,
                                                          plan_sha, rows,
                                                          V6.sha_bytes(pf.read_bytes()) if pf.is_file() else None,
                                                          json.loads(rs.read_text()) if rs.is_file() else [],
                                                          plan=self.plan.raw)))
        rec = json.loads(self.rec_f.read_text())
        dirs = {p.dir.name: p.dir for p in pairs}
        if not self.push_f.exists():
            self.RC.push_record(self.plan.remote, self.plan.record_branch, self.plan.base, rec, dirs, self.push_f,
                                pf if (pf := self.root / preflight.PREFLIGHT).is_file() else None)
        extra = {}
        for p in pairs:                                             # C.8: the stage D steps' status and attempts
            extra[f"{p.dir.name}/status/stage_d.json"] = public_status(p, "stage_d")
            extra |= attempt_files(p, stage_d_steps(p))
        self.publish("stage_d", {f"{r['pair']}/{rel}": dirs[r["pair"]] / rel for r in rec["seeds"]
                                 for rel in sorted(set(r["sealed_commands"]) | {x for a in ARMS for x in r["arms"][a]["files"]})}
                     | extra)
        self.rec = rec
        return dict(commit=json.loads(self.push_f.read_text())["commit"], branch=self.plan.record_branch)

    def barrier(self):
        return self.RC.barrier(self.plan.remote, self.plan.record_branch, self.push_f, self.rec,
                               {p.dir.name: p.dir for p in self.pairs}, self.log)


def all_of(fn, items, errors, what):
    with cf.ThreadPoolExecutor(max_workers=64) as ex:
        futs = {ex.submit(fn, x): x for x in items}
        for f in cf.as_completed(futs):
            try:
                f.result()
            except BaseException as e:
                errors.append(dict(job=what, item=repr(futs[f])[:80], error=repr(e)))


def norm_log(data):
    """(lines, cut): a session.log normalised for the prefix audit: CR and CR/LF read as line ends, trailing blanks
    dropped, progress lines removed; CUT: the data ends without a line end (its last line was cut mid-write; a cut
    line that may be the start of a progress line is dropped)."""
    data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    cut = bool(data) and not data.endswith(b"\n")
    lines = data.split(b"\n")
    if not cut:
        lines = lines[:-1]
    elif PROGRESS in lines[-1] or (lines[-1].strip() and PROGRESS.startswith(lines[-1].strip())):
        lines, cut = lines[:-1], False
    out = [ln if cut and i == len(lines) - 1 else ln.rstrip(b" \t") for i, ln in enumerate(lines) if PROGRESS not in ln]
    return out, cut


def log_prefix(a, b):
    """None if session.log bytes A (an interrupted attempt) are a line prefix of B (the completed attempt), both
    normalised; else the first mismatch."""
    la, cut = norm_log(a)
    lb, _ = norm_log(b)
    for i, x in enumerate(la):
        if i >= len(lb):
            return f"line {i + 1} beyond the completed log's {len(lb)} lines"
        last_cut = cut and i == len(la) - 1
        if (x != lb[i]) and not (last_cut and lb[i].startswith(x)):
            return f"line {i + 1} differs: {x[:60]!r} vs {lb[i][:60]!r}"
    return None


def prefix_audit(pair_dir, pairs):
    """dict(ok, files, logs[, first_mismatch]): the prefix audit of one interrupted attempt. PAIRS: [(moved path,
    completed path)] relative to PAIR_DIR (a folder, or a file at the pair's top)."""
    pd = Path(pair_dir)
    n_files = n_logs = 0

    def walk(p):
        if p.is_symlink() or p.is_file():
            yield Path()
            return
        for dp, dns, fns in os.walk(p):
            for x in sorted(fns) + sorted(d for d in dns if (Path(dp) / d).is_symlink()):
                yield (Path(dp) / x).relative_to(p)
            dns[:] = sorted(d for d in dns if not (Path(dp) / d).is_symlink())

    for moved, done in pairs:
        for rel in walk(pd / moved):
            a, b = pd / moved / rel, pd / done / rel
            shown = str(Path(done) / rel)
            if not (b.exists() or b.is_symlink()):
                return dict(ok=False, files=n_files, logs=n_logs, first_mismatch=f"{shown}: not in the completed attempt")
            if a.is_symlink() or b.is_symlink():
                if not (a.is_symlink() and b.is_symlink() and os.readlink(a) == os.readlink(b)):
                    return dict(ok=False, files=n_files, logs=n_logs, first_mismatch=f"{shown}: link differs")
                n_files += 1
            elif a.name == "session.log":
                why = log_prefix(a.read_bytes(), b.read_bytes())
                if why:
                    return dict(ok=False, files=n_files, logs=n_logs, first_mismatch=f"{shown}: {why}")
                n_logs += 1
            elif a.read_bytes() != b.read_bytes():
                return dict(ok=False, files=n_files, logs=n_logs, first_mismatch=f"{shown}: bytes differ")
            else:
                n_files += 1
    return dict(ok=True, files=n_files, logs=n_logs)


def local_roots(plan, root):
    """[(prefix, label)]: the machine's own paths that a published file must not show, with the neutral label that
    replaces each (OUTROOT, the repo, the kit and noise trees, the interpreter), as given and resolved."""
    out = []
    for p, lab in ((root, "$OUTROOT"), (HERE.parent.parent, "$REPO"), (plan.raw.get("kit_tree"), "$KIT_TREE"),
                   (plan.raw.get("noise_tree"), "$NOISE_TREE"), (PY, "$PY")):
        if p:
            out += [(str(p), lab), (str(Path(p).resolve()), lab)]
    return out


def neutral(obj, roots):
    """OBJ (JSON) with every local prefix of ROOTS replaced by its label in every string, at the start of a path only
    (after nothing, '=', a quote or a blank): "$OUTROOT/XOR3_S/selftrim/D", "inverters=$OUTROOT/...", "$PY". The
    driver keeps the absolute argv in status.json (the orphan guard matches live command lines against it); only
    what is published goes through here."""
    pats = [(re.compile(r"(?<![\w./$-])" + re.escape(pre.rstrip("/")) + r"(?![\w.-])"), lab)
            for pre, lab in sorted(set(roots), key=lambda x: -len(x[0])) if pre.rstrip("/")]

    def f(o):
        if isinstance(o, str):
            for rx, lab in pats:
                o = rx.sub(lambda _m, lab=lab: lab, o)
            return o
        if isinstance(o, list):
            return [f(x) for x in o]
        if isinstance(o, dict):
            return {k: f(v) for k, v in o.items()}
        return o
    return f(obj)


def public_status(p, name):
    """PAIR/public/status.<name>.json: the pair's status as of the stage, through neutral() (the published copy)."""
    f = p.dir / "public" / f"status.{name}.json"
    f.parent.mkdir(exist_ok=True)
    f.write_text(V6.dumps(neutral(json.loads(p.status_path.read_text()), local_roots(p.plan, p.m.root))))
    return f


ATTEMPT_SKIP = ("lean_build", "kernel_build", "__pycache__", "build")


def attempt_files(p, steps=None):
    """{published path: source}: every interrupted attempt of the pair's steps STEPS (every step if None), C.8: each
    moved folder's files as written (the prefix audit compares their bytes; symbolic links, such as the pdk link, and
    build folders left out; a folder left with nothing gets a neutral stub, <folder>/ATTEMPT.json) and each moved step log <step>.interrupted<k>.log as a neutral copy (neutral(): no local
    path) in PAIR/public/."""
    out, roots = {}, local_roots(p.plan, p.m.root)
    for name, r in sorted(p.status.get("reruns", {}).items()):
        if steps is not None and name not in steps:
            continue
        for a in r.get("attempts", []):
            for rel in a.get("moved_to", []):
                src = p.dir / rel
                found = [src] if src.is_file() else sorted(src.rglob("*")) if src.is_dir() else []
                kept = 0
                for f in found:
                    if f.is_file() and not f.is_symlink() and not any(x in ATTEMPT_SKIP for x in f.relative_to(p.dir).parts):
                        out[f"{p.dir.name}/{f.relative_to(p.dir)}"] = f
                        kept += 1
                if not kept and (src.exists() or src.is_symlink()):  # nothing publishable: a neutral stub keeps it visible
                    stub = p.dir / "public" / "attempts" / rel / "ATTEMPT.json"
                    stub.parent.mkdir(parents=True, exist_ok=True)
                    stub.write_text(V6.dumps(dict(step=name, attempt=a.get("attempt"), moved_to=rel,
                                                  note="every file of this attempt is a link or a build file")))
                    out[f"{p.dir.name}/{rel}/ATTEMPT.json"] = stub
            if a.get("log") and (p.dir / a["log"]).is_file():
                dst = p.dir / "public" / a["log"]
                dst.parent.mkdir(exist_ok=True)
                dst.write_text(neutral((p.dir / a["log"]).read_text(errors="replace"), roots))
                out[f"{p.dir.name}/{a['log']}"] = dst
    return out


def stage_d_steps(p):
    return {n for n, *_ in p.steps_chain()}


def d4_files(pairs, audited):
    """The D4 publication (v6 A.9: every measured value published): each audited arm's D4/ folder (build folders and
    links left out), its status (neutral) and its interrupted attempts."""
    files = {}
    for p in pairs:
        if p.seed not in audited:
            continue
        files[f"{p.dir.name}/status/D4.json"] = public_status(p, "D4")
        for arm in ARMS:
            d = p.dir / arm / "D4"
            for f in sorted(d.rglob("*")) if d.is_dir() else []:
                if f.is_file() and not f.is_symlink() and not any(x in ATTEMPT_SKIP for x in f.relative_to(p.dir).parts):
                    files[f"{p.dir.name}/{f.relative_to(p.dir)}"] = f
        files |= attempt_files(p, {f"D4_{arm}" for arm in ARMS})
    return files


def stage_files(pairs, name):
    """Per pair: its status as of the stage (the neutral copy, public_status); per arm, the run's record, trace
    digest, trim log and extract sums; and every interrupted attempt of the stage's steps, whole (attempt_files, C.8:
    every attempt is published)."""
    files = {}
    for p in pairs:
        files[f"{p.dir.name}/status/{name}.json"] = public_status(p, name)
        for arm in ARMS:
            for f in ("noisy_record.json", "trace.digest.json", "TRIM_ACTIONS.json", "TRIM_VERIFY.json",
                      "extract/SHA256SUMS"):
                src = p.dir / arm / name / f
                if src.is_file():
                    files[f"{p.dir.name}/{arm}/{name}/{f}"] = src
        files |= attempt_files(p, {f"{name}_{arm}" for arm in ARMS})
    return files


def env_resumes_file(root, kind):
    """{env/ENV_RESUMES.<kind>.json: OUTROOT/ENV_RESUMES.json} if the machine has resumed, else {}: the resume log as
    of this publication (publications only add files, hence one path per stage), so a resume after the record commit,
    a kernel change included, is published with the next stage."""
    rs = Path(root) / "ENV_RESUMES.json"
    return {f"env/ENV_RESUMES.{kind}.json": rs} if rs.is_file() else {}


def run_pairs(plan, root, env_add, publisher):
    m = Machine(plan, root, env_add)
    pairs = [Pair(m, s) for s in plan.seeds]
    errors = []

    def chain(p):
        """deck, inverters, calib (shared: a stop ends both arms), then the two arms' D, v5, seal side by side (a stop
        ends that arm only)."""
        steps = p.steps_chain()
        for name, argv, outs, kind, cwd, cores in steps:
            if not any(name.endswith(f"_{a}") for a in ARMS) and not p.step(name, argv, outs, kind, cwd, cores):
                return

        def arm_chain(arm):
            for name, argv, outs, kind, cwd, cores in steps:
                if name.endswith(f"_{arm}") and not p.step(name, argv, outs, kind, cwd, cores):
                    return
        all_of(arm_chain, ARMS, errors, f"stage D {p.dir.name}")
    all_of(chain, pairs, errors, "stage D")
    record = publisher.record(pairs)
    ok, why = publisher.barrier()
    if not ok:
        raise Refused(f"refused: the barrier does not hold: {why}")
    for n in (0, *ROUNDS):
        jobs = [(p, p.step_round(arm, n, record), retained(arm, n)) for p in pairs for arm in ARMS if p.arm_sealed(arm)]
        audits = [(p, p.step_d4(arm)) for p in pairs for arm in ARMS
                  if n == 0 and p.seed in plan.d4_audit and p.arm_sealed(arm)]             # C.7: alongside N0
        all_of(lambda j: j[0].run(j[1], j[2]) if len(j) == 3 else j[0].step(*j[1]), jobs + audits, errors, f"N{n}")
        publisher.publish(f"N{n}", stage_files(pairs, f"N{n}") | env_resumes_file(root, f"N{n}"))
        if n == 0 and plan.d4_audit:
            publisher.publish("D4", d4_files(pairs, plan.d4_audit))
    result = dict(pairs=[p.summary() for p in pairs], job_errors=errors, threads=plan.threads,
                  core_budget=dict(cores=m.budget.cores, peak_in_use=m.budget.peak))
    (root / "RESULT.json").write_text(V6.dumps(result))
    publisher.publish("result", {"RESULT.json": root / "RESULT.json"} | env_resumes_file(root, "result")
                      | {f"{p.dir.name}/status/result.json": public_status(p, "result") for p in pairs})
    return result


def cmd_steps(mode, plan_path, root):
    plan = Plan(json.loads(Path(plan_path).read_text()), mode)
    root = Path(root)
    m = Machine(plan, root, dict(LAYERED_ENV_SHA256="steps"))
    for s in plan.seeds:
        p = Pair(m, s)
        rec = dict(commit="<record>", branch="<branch>")
        for st in p.steps_chain() + [p.step_round(a, n, rec) for n in (0, *ROUNDS) for a in ARMS]:
            name, argv, outs, kind, cwd, cores = st
            print(json.dumps(dict(pair=p.dir.name, name=name, argv=[str(x) for x in argv], outputs=outs, kind=kind,
                                  cores=cores)))
    return 0


def static_diff(a, b, pre=""):
    """The sorted field paths where two ENV static blocks differ."""
    out = []
    for k in sorted(set(a) | set(b)):
        x, y = a.get(k), b.get(k)
        if isinstance(x, dict) and isinstance(y, dict):
            out += static_diff(x, y, f"{pre}{k}/")
        elif x != y:
            out.append(f"{pre}{k}")
    return out


def stale_steps(root):
    """['<pair>/<step>', ...]: the steps of OUTROOT's pairs found in "running" (the driver or the machine stopped)."""
    out = []
    for f in sorted(Path(root).glob("*/status.json")):
        st = json.loads(f.read_text())
        out += [f"{f.parent.name}/{k}" for k, v in sorted(st.get("steps", {}).items()) if v.get("status") == "running"]
    return out


def set_env(plan_raw, root, campaign):
    """V6.set_env, but on a resume a static difference limited to os/kernel is accepted and logged (D-5)."""
    f = Path(root) / "ENV.json"
    if f.exists():
        old = json.loads(f.read_text())
        bad = [k for k, v in V6.E4.checks().items() if not v["ok"]]
        if bad:
            raise Refused("refused: envcheck_layered4 fails: " + ", ".join(bad))
        e = V6.E3.env(plan_raw)
        if old["static_sha256"] != e["static_sha256"] and old.get("campaign") == campaign:
            diff, stale = static_diff(old["static"], e["static"]), stale_steps(root)
            if diff == ["os/kernel"] and stale:
                rs = Path(root) / "ENV_RESUMES.json"
                log = json.loads(rs.read_text()) if rs.exists() else []
                log.append(dict(uptime_s=e["uptime_s"], static_sha256=e["static_sha256"], at=V6.now(),
                                kernel_change=dict(old=old["static"]["os"]["kernel"], new=e["static"]["os"]["kernel"],
                                                   static_sha256_old=old["static_sha256"],
                                                   static_sha256_new=e["static_sha256"], stale_steps=stale)))
                rs.write_text(json.dumps(log, indent=1) + "\n")
                return V6.sha(f)
    return V6.set_env(plan_raw, root, campaign)


def u_designations(plan, draw, public=None):
    """B.1, v6 A.10, once every machine's record commit is public: {arm: dict(state="designated", seed, machine,
    record=dict(commit, branch), files)} for the arm's first recorded-eligible seed in draw order (rules_v6.u_designation),
    or its other states ("no eligible U", "waiting"). Refused while a machine's record commit is missing."""
    import records_v7
    import rules_v6
    public = public or records_v7.public_record
    recs, missing = {}, []
    for k in sorted(draw["machines"]):
        branch = records_v7.branches(plan.raw["mode"], k)[0]
        pub = public(plan.remote, branch, k)
        if pub is None or pub[2] != [plan.base]:
            missing.append(k)
        else:
            recs[k] = (branch, *pub)
    if missing:
        raise Refused(f"refused: U runs once every machine's record commit is public; not yet public: {missing}")
    holder = {s: k for k, v in draw["machines"].items() for s in v}
    out = {}
    for arm in ARMS:
        fate = {}
        for k, (branch, commit, rec, parents, files) in recs.items():
            for r in rec["seeds"]:
                a = r["arms"][arm]
                fate[r["seed"]] = bool(a["status"] == "done" and a.get("eligible"))
        state, x = rules_v6.u_designation(list(draw["seeds"]), fate)
        if state == "designated":
            k = holder[x]
            branch, commit, rec, parents, files = recs[k]
            row = next(r for r in rec["seeds"] if r["seed"] == x)
            out[arm] = dict(state=state, seed=x, machine=k, pair=row["pair"], record=dict(commit=commit, branch=branch),
                            plan_sha256=row["sealed_commands"].get("calib/PLAN.json"), files=files)
        else:
            out[arm] = dict(state=state, **({"seeds": x} if x else {}))
    return out


def cmd_u(mode, plan_path, root, draw_path, public=None, publisher=None):
    """Control U (B.1, v6 A.10), the final step, on a finished OUTROOT of any machine of the plan: refused until every
    machine's record commit is public; then, per arm, U on the designated seed (U is deterministic: it needs the
    spec, the seed and the seed's sealed calib/PLAN.json, read from its record commit), published as "U" on this
    machine's results branch with U_STATUS.json."""
    import hashlib
    plan = Plan(json.loads(Path(plan_path).read_text()), mode)
    root = Path(root).resolve()
    raw = Path(draw_path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != plan.raw["draw_sha256"] and not (mode == "test" and
                                                                          set(plan.raw["draw_sha256"]) == {"0"}):
        raise Refused("refused: the draw file is not the plan's (draw_sha256)")
    draw = json.loads(raw)
    des = u_designations(plan, draw, public)
    status, files = dict(designations={a: {k: v for k, v in d.items() if k != "files"} for a, d in des.items()},
                         runs={}), {}
    for arm, d in des.items():
        if d["state"] != "designated":
            continue
        u = root / f"U_{arm}_{d['seed']}"
        u.mkdir(parents=True, exist_ok=True)
        pb = d["files"](f"{d['pair']}/calib/PLAN.json")
        if hashlib.sha256(pb).hexdigest() != d["plan_sha256"]:
            raise Refused(f"refused: {d['pair']}'s calib/PLAN.json does not match its record")
        (u / "PLAN.json").write_bytes(pb)
        res_path = u / "untrained.json"
        if not res_path.exists():
            argv = [PY, "-B", HERE / "arms.py", "untrained", arm, u / "PLAN.json", plan.noise_tree,
                    LN / draw_v7.SPEC, u / "U", d["seed"], f"seal_log={d['record']['commit']}",
                    f"seal_branch={d['record']['branch']}", f"overlay={plan.overlay}"]
            rc, cpu, to = V6.run_child(argv, plan.nz, u / "U.log", plan.limits["U"])
            digest, rawt = u / "U" / "trace.digest.json", u / "U" / "trace.raw"      # v6: U's raw trace is kept
            res_path.write_text(V6.dumps(dict(arm=arm, seed=d["seed"], machine=d["machine"], pair=d["pair"],
                                              record_commit=d["record"]["commit"], exit=rc, timed_out=to, cpu_s=cpu,
                                              record=(u / "U" / "untrained_record.json").exists(),
                                              raw_retained_sha256=V6.sha(rawt) if rawt.is_file() else None,
                                              trace_digest_sha256=V6.sha(digest) if digest.is_file() else None)))
        status["runs"][arm] = json.loads(res_path.read_text())
        for f in sorted(u.rglob("*")):
            if f.is_file() and not f.is_symlink() and not any(x in ATTEMPT_SKIP for x in f.relative_to(root).parts) \
                    and f.name != "trace.raw":
                files[str(f.relative_to(root))] = f
    (root / "U_STATUS.json").write_text(V6.dumps(status))
    pub = publisher or (LocalPublisher(root) if mode == "test" and plan.raw["mode"] == "test" else GitPublisher(plan, root))
    pub.publish("U", {"U_STATUS.json": root / "U_STATUS.json"} | files)
    return status


def cmd_run(mode, plan_path, root):
    plan = Plan(json.loads(Path(plan_path).read_text()), mode)
    root = Path(root).resolve()
    orphan_check(root)                                              # D-5: only the driver died? then nothing is written
    preflight.run(plan.raw, root, mode=mode)                        # C.8: blocking; a failure stops here, nothing run
    V6.write_once(root / "PLAN.json", V6.dumps(plan.raw).encode())
    env_sha = set_env(dict(plan.raw, rounds=len(ROUNDS)), root, plan.campaign)
    build = V6.build_kernel(root)
    env_add = dict(LAYERED_ENV_SHA256=env_sha, LAYERED_KERNEL_BUILD=str(build))
    os.environ.update(env_add)
    pub = LocalPublisher(root) if mode == "test" and plan.raw["mode"] == "test" else GitPublisher(plan, root)
    run_pairs(plan, root, env_add, pub)
    (root / "DONE").write_text(f"{V6.now()} {plan.campaign['mode']}\n")
    return 0


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    fn = dict(steps=cmd_steps, run=cmd_run, u=cmd_u).get(cmd)
    if fn is None or len(a) != (4 if cmd == "u" else 3):
        sys.exit(__doc__)
    sys.exit(fn(*a))
