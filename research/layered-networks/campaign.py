"""The campaign v6 driver (campaign-v6/PREDICTION.md): campaign.py of the freeze 5d02acce, which ran rehearsal 1 on 12
machines, with only the changes the text states (§7). It executes the plan and records what happened; it compares
nothing and assigns no verdict: one analysis (analysis_v6.py) assigns every verdict of Appendix A. The measuring
code is called unchanged, each step a subprocess:
- stage_d6.py (deck, D, seal), stage_d7.py (the v5 fields: eligibility, sealed ranges, announced letters, designation);
- indeck_noise4.py → the kit's invinst.indeck (the inverter gate);
- controls4.py (stage N, U);
- trace_extract.py (the extract of every network run).
records_v6.py publishes (the record commit, the results branch), draw_v6.py gives the split, rules_v6.py the
designation of U. No module attribute is reassigned at run time, and every plan or template value is read once
(`Plan`). A missing value is a refusal: there is no default.

  campaign.py launch MODE TEMPLATE PLAN OUTROOT [chaincheck=DIR]   the checks, then `run` detached (setsid nohup); returns its pid
  campaign.py run    MODE TEMPLATE PLAN OUTROOT     the run itself (what launch and resume start), in the foreground
  campaign.py resume MODE TEMPLATE PLAN OUTROOT     `run` detached on an existing OUTROOT, after a stop
  campaign.py u      MODE TEMPLATE PLAN OUTROOT [chaincheck=DIR] [machines=K06,K12,K13]
                                                    control U, once every machine's record commit is public, on a
                                                    finished OUTROOT of any machine (A.10); machines= in test mode only
  campaign.py steps  MODE TEMPLATE PLAN OUTROOT designated=yes|no
                                                    no-run mode: every step of every instance as JSON lines
  campaign.py check  MODE TEMPLATE PLAN             the template and plan checks alone, as JSON
  campaign.py wait   OUTROOT [seconds<=590]         exit 0 when the run has ended, 3 while it runs
  campaign.py status OUTROOT

MODE is `campaign` or `test`:
- **campaign:** TEMPLATE must be campaign_template_v6.json with the frozen sha256 (FROZEN_TEMPLATE_SHA256), every file
  of FREEZE_PINS.json must match its sha256, and this tree must be clean. Otherwise nothing starts;
- **test:** any other template, never the frozen one. Every output then says TEST; analysis_v6 refuses such roots.

THE PLAN. The template's keys, equal to the template's values, plus the per-machine keys: mode (rehearsal2 or
campaign), machine (K01 .. K15), base (the draw-result commit), draw_sha256, draw_groups (every group's seeds in draw
order), groups ({group: spec, seeds, d4_audit}, which must be draw_v6's split and D4 sample of draw_groups), and
zero_noise_case (rehearsal 2: the first XOR3 seed in draw order, on its machine; otherwise null).

ON EACH MACHINE, in a fixed sequence whatever the results (§2, §3):
1. **blocking checks** at every start: envcheck_layered4 and the chain check (XOR3_88529 case 3 against
   CHAIN_CHECK_REFERENCE.json, by dev/rehearsal1/replay/replay.py, on chaincheck=DIR); a failure runs nothing;
2. **stage D** of every instance: deck; inverters (front groups; inv/K3_BUDGET.json not ok refuses D: fail closed); D
   (stage_d6.py run, never with solo scans: every gate uses D4 = 0.005); v5 (stage_d7.py augment D → V5); seal (of V5);
3. **the record commit** (records_v6.push_record), once every stage D job has a final status, then **the stage D
   files** on the results branch;
4. **the barrier** (records_v6.barrier), checked at every start: no network run before it holds;
5. **stage N0** on every instance whose stage D is done; with it, **the D4 audit** (stage_d6.py run with solo scans
   into D4/, on the plan's d4_audit seeds, its gate unused) and, on the machine holding it, **the zero-noise case**
   (rehearsal 2: the noise path at amplitude 0 into NZ/); then **N1, N2, N3** on the instances the record designates
   (V5 prediction v5.designated_noisy). Each network run is controls4.py with seal_log = the record commit;
6. **one publication per stage** on the results branch: the run records, the SHA-256 of each extract and of each
   retained raw trace, the statuses, the D4 audit's records.

AFTER EACH NETWORK RUN (§3): the extract is written (trace_extract.py) and verified; the raw trace is then deleted,
except for the retention list (every XOR3 N0). If the extraction or its verification fails, the raw trace is kept and
the incident is reported. This holds for every run, U included.

TIME LIMITS: time_limits_s per kind. At the limit the child's process group is killed and the step is "timeout".

THE CHILDREN. `run` and `resume` refuse while an ngspice process runs, the OUTROOT's driver is alive, or any other
process names the OUTROOT on its command line. On SIGTERM or SIGINT the driver kills every running child's process
group (logged in SIGNALS.json) and exits; those steps stay "running" and become "interrupted" at the next run.

THE RESUME RULE. A step found "running" when a run starts becomes "interrupted". A step not done (failed, timeout,
interrupted, refused) is never started again. Its instance ends there: "not completed". `run` on an existing OUTROOT
therefore only starts what never started. A publication already in the results log is not pushed again.
"""
import concurrent.futures as cf
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import draw_v6  # noqa: E402
import envcheck_layered3 as E3  # noqa: E402
import envcheck_layered4 as E4  # noqa: E402
import records_v6 as RV  # noqa: E402
import rules_v6  # noqa: E402
import spec as specmod  # noqa: E402
import trace_extract  # noqa: E402

PY = sys.executable
FROZEN_TEMPLATE = HERE / "campaign_template_v6.json"
FROZEN_TEMPLATE_SHA256 = "c76f233cf32dde55fbe646be715215e18d3927ae1bb14e5c1940fa80e651bd55"
PINS = HERE / "FREEZE_PINS.json"
MUST_BE_PINNED = ("research/layered-networks/campaign.py", "research/layered-networks/analysis_v6.py",
                  "research/layered-networks/campaign_template_v6.json", "research/layered-networks/records_v6.py",
                  "research/layered-networks/draw_v6.py", "research/layered-networks/rules_v6.py",
                  "research/layered-networks/from_v5.py")
PER_MACHINE = ("mode", "machine", "base", "draw_sha256", "draw_groups", "groups", "zero_noise_case")
TEMPLATE_KEYS = {"cores", "disk_guard_gb", "disk_launch_gb", "k3_budget_sha256", "kit_commit", "noise_commit",
                 "overlay", "remote", "rounds", "stage_d_script", "stagen", "testError_rule", "time_limits_s",
                 "what"}
KINDS = ("deck", "inverters", "D", "v5", "seal", "N", "D4", "U")
LIMITS_FILE = HERE / "campaign-v6" / "LIMITS.json"         # the campaign's network limits (§3), not pinned
LIMITS_FORMAT = "campaign-v6-limits/1"
CAMPAIGN_LIMITS = ("N", "U", "D4")
WAIT_MAX_S = 590
LEAN_DIR = HERE.parent / "learned-coincidence"
KERNEL_SOURCES = {
    "Target.lean": "da5db52c5f04caa7599360a1538a8de8d5d396a8fcc91c550702cba7715fc7e5",
    "TwoLayerTarget.lean": "eed817c647d8db83c4a2015ec89d756eaeb000acdb18a8b4922737604a8eccf6",
    "MonotoneTarget.lean": "779797babfdaebf5bd4aeddf0128f7703093fa3b5c5cac762565f914f7f016e0",
    "MonotoneSupport.lean": "52156bbeb384840c67a3323c8335d7f1d7497cdd0b544e4addec0e56543a1678",
    "MonotoneOneSidedTarget.lean": "a44f60699aba2563c0ea4ab6e139bac71ab095e54a58673829335d93d567c8f3",
    "LayeredMonotoneTarget.lean": "521fdfee3f06893a879a1990b6d0e319536039cfe6d2acb7a47254e573fb6dec",
    "MonotonePremiseTargets.lean": "674e6783c0e4cba994d628f58e5ee66f8199010c5d5c25fb2f04c9393d27f30f",
    "LayeredMonotoneCheckerTargets.lean": "81c29cdf0c953a6ae7ef424c25dfde858a52f6c40dfe65cd29c9cb9c3f4d1fe8",
    "MonotonePremiseSoundness.lean": "57653f1f9644f5722038478a3d8837aec048b48f9042f90f874d74693d03d40f",
    "MonotonePremiseCompletenessTargets.lean": "e18070717f4d142d37ce10c4a3b78fa76699d1e35aeab7abea794044e5f69b5a",
    "MonotonePremiseCompleteness.lean": "6820f1b6f015e257d8b248e30ac361bfc9868dea5e529b64e36874f0608443a4",
    "LayeredMonotoneCheckerProofs.lean": "4dedf666f31dde8c9476c73bfd0fc5472850c5defc13e25e4dd8a0c696201657",
}
KERNEL_MODULES = [m[:-5] for m in KERNEL_SOURCES]


class Refused(SystemExit):
    pass


# ================================================================================================ small helpers

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def parse_utc(t):
    t = t.rstrip("Z")
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.datetime.strptime(t[:26], fmt).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            pass
    raise ValueError(t)


def dumps(obj):
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


def git_head(tree):
    """(HEAD, clean). Clean: no tracked file changed, and no untracked .py or .json file anywhere in the tree."""
    head = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(tree), "status", "--porcelain", "--untracked-files=all"],
                        capture_output=True, text=True, check=True).stdout.splitlines()
    dirty = [ln for ln in st if not ln.startswith("??") or ln.rstrip('"').endswith((".py", ".json"))]
    return head, not dirty


def pins_check():
    """Every file of FREEZE_PINS.json against its sha256, in this driver's own tree, and that tree clean."""
    top = Path(subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                              check=True).stdout.strip())
    pins = json.loads(PINS.read_text()) if PINS.exists() else {"groups": {}}
    files = {p: h for fs in pins["groups"].values() for p, h in fs.items()}
    bad = sorted(p for p, h in files.items() if not (top / p).is_file() or sha(top / p) != h)
    head, clean = git_head(HERE)
    return dict(pins_file=str(PINS.relative_to(top)), pins_sha256=sha(PINS) if PINS.exists() else None,
                pinned_files=len(files), mismatched=bad, not_pinned=sorted(set(MUST_BE_PINNED) - set(files)),
                tree_commit=head, tree_clean=clean)


def pins_refusal(pc):
    """The reason campaign mode refuses this tree, or None."""
    why = []
    if pc["mismatched"]:
        why.append(f"pinned files differ from FREEZE_PINS.json: {pc['mismatched'][:5]}")
    if pc["not_pinned"]:
        why.append(f"not in FREEZE_PINS.json: {pc['not_pinned']}")
    if not pc["tree_clean"]:
        why.append(f"the tree at {pc['tree_commit'][:12]} is not clean (a changed tracked file, or an untracked .py/.json)")
    return "; ".join(why) or None


CHILDREN, CHILD_LOCK = set(), threading.RLock()  # the process groups of the running children; re-entrant, because
#   the signal handler runs in the main thread, which may hold the lock in run_child when the signal arrives


def on_signal(root):
    """SIGTERM or SIGINT to the driver: kill every running child's process group, log it, and exit. The steps they ran
    stay "running" in their status, and the next run records them "interrupted"."""
    def handler(signum, frame):
        with CHILD_LOCK:
            pids = sorted(CHILDREN)
            for pid in pids:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        try:
            f = Path(root) / "SIGNALS.json"
            log = json.loads(f.read_text()) if f.exists() else []
            log.append(dict(signal=signal.Signals(signum).name, at=now(), killed_process_groups=pids))
            f.write_text(dumps(log))
        finally:
            os._exit(128 + signum)
    return handler


def processes_on(root):
    """Live processes whose command line names OUTROOT (a child of a stopped driver), other than this process, its
    parent (the launch or resume that started it) and campaign.py's own wait and status."""
    me = {os.getpid(), os.getppid()}
    out = []
    for line in subprocess.run(["pgrep", "-af", re.escape(str(root)) + "([/ ]|$)"], capture_output=True, text=True).stdout.splitlines():
        pid, _, cmd = line.partition(" ")
        if int(pid) in me or re.search(r"campaign\.py (wait|status) ", cmd) or cmd.startswith("pgrep "):
            continue
        out.append(dict(pid=int(pid), cmd=cmd[:200]))
    return out


def ngspice_running():
    """Live ngspice processes. A zombie (state Z: killed, not yet reaped by init) does not count: it runs nothing."""
    ps = subprocess.run(["ps", "-eo", "stat=,comm="], capture_output=True, text=True).stdout.splitlines()
    return sum(1 for ln in ps if ln.split()[1:2] == ["ngspice"] and not ln.split()[0].startswith("Z"))


def run_child(argv, cwd, log, timeout):
    """One child process, in its own session. Returns its exit code, its CPU seconds (user + system of the child and
    every descendant it waited for, from wait4) and whether it was killed at the time limit."""
    with Path(log).open("w") as fh:
        with CHILD_LOCK:
            p = subprocess.Popen([str(a) for a in argv], cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, env=dict(os.environ),
                                 start_new_session=True)
            CHILDREN.add(p.pid)
        killed = threading.Event()

        def kill():
            killed.set()
            try:
                os.killpg(p.pid, 9)
            except ProcessLookupError:
                pass
        timer = threading.Timer(timeout, kill)
        timer.start()
        _, status, ru = os.wait4(p.pid, 0)
        timer.cancel()
        with CHILD_LOCK:
            CHILDREN.discard(p.pid)
        rc = os.waitstatus_to_exitcode(status)
    return rc, round(ru.ru_utime + ru.ru_stime, 1), killed.is_set()



# ================================================================================================ template and plan

def load_template(mode, path):
    if mode not in ("campaign", "test"):
        raise Refused(f"refused: mode {mode!r} is neither campaign nor test")
    b = Path(path).read_bytes()
    h = sha_bytes(b)
    if mode == "campaign" and h != FROZEN_TEMPLATE_SHA256:
        raise Refused(f"refused: campaign mode needs the frozen template {FROZEN_TEMPLATE_SHA256[:12]}, not {h[:12]}")
    if mode == "test" and h == FROZEN_TEMPLATE_SHA256:
        raise Refused("refused: test mode needs a test template, not the frozen one")
    t = json.loads(b)
    if set(t) != TEMPLATE_KEYS:
        raise Refused(f"refused: template keys {sorted(set(t) ^ TEMPLATE_KEYS)} missing or extra")
    if t["stage_d_script"] != "stage_d6.py" or t["stagen"] != "controls4":
        raise Refused("refused: this driver runs stage_d6.py and controls4 only")
    if set(t["time_limits_s"]) != set(KINDS):
        raise Refused("refused: time_limits_s incomplete")
    if t["time_limits_s"]["D4"] != t["time_limits_s"]["D"]:
        raise Refused("refused: the D4 audit's limit follows stage D's (§3): time_limits_s D4 must equal D")
    return t, dict(mode="CAMPAIGN" if mode == "campaign" else "TEST", template=str(Path(path).resolve()),
                   template_sha256=h, driver_sha256=sha(__file__))


def campaign_limits(path=LIMITS_FILE):
    """§3: the campaign's network limits, from LIMITS.json (computed from rehearsal 2's measured costs, published with
    the preregistration). Refused when absent or malformed."""
    if not Path(path).is_file():
        raise Refused(f"refused: campaign mode needs {Path(path).name} (the campaign's network limits)")
    try:
        x = json.loads(Path(path).read_text())
        lim = x["time_limits_s"]
        ok = x.get("format") == LIMITS_FORMAT and set(lim) == set(CAMPAIGN_LIMITS) and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 for v in lim.values())
    except (ValueError, KeyError, TypeError, AttributeError):
        ok = False
    if not ok:
        raise Refused(f"refused: {Path(path).name} is malformed: format {LIMITS_FORMAT}, time_limits_s with exactly "
                      f"{list(CAMPAIGN_LIMITS)}, positive numbers")
    return {k: float(v) for k, v in lim.items()}, sha(path)


def check_plan(plan, t, mode):
    """The plan against the template and the draw: a list of reasons (empty: the plan is accepted). The machine's groups must be
    draw_v6's split of draw_groups for this machine, with draw_v6's D4 sample; the zero-noise case is the first XOR3
    seed in draw order in rehearsal 2, and none in the campaign."""
    bad = []
    for k in sorted(t):
        if k == "what":
            continue
        if k not in plan:
            bad.append(f"missing key {k}")
        elif plan[k] != t[k]:
            bad.append(f"{k} is {plan[k]!r}, the template's is {t[k]!r}")
    for k in sorted(set(plan) - set(t) - set(PER_MACHINE)):
        bad.append(f"key {k} is not allowed")
    for k in sorted(set(PER_MACHINE) - set(plan)):
        bad.append(f"missing per-machine key {k}")
    if bad:
        return bad
    if plan["mode"] not in draw_v6.SIZES:
        return [f"mode {plan['mode']!r} is not rehearsal2 or campaign"]
    if plan["machine"] not in draw_v6.MACHINES:
        return [f"machine {plan['machine']!r}"]
    if not re.fullmatch(r"[0-9a-f]{40}", str(plan["base"])):
        bad.append(f"base {plan['base']!r} is not a full commit hash (the draw-result commit)")
    dg = plan["draw_groups"]
    if {g: len(v) for g, v in dg.items()} != draw_v6.SIZES[plan["mode"]]:
        bad.append(f"draw_groups sizes are not {draw_v6.SIZES[plan['mode']]}")
    split, audit = draw_v6.split(dg), draw_v6.d4_audit(dg)
    want = {g: dict(spec=draw_v6.SPECS[g], seeds=v, d4_audit=[s for s in v if s in audit[g]])
            for g, v in split[plan["machine"]].items()}
    if plan["groups"] != want:
        bad.append("groups are not draw_v6's split and D4 sample of draw_groups for this machine")
    zc = None
    if plan["mode"] == "rehearsal2":
        s0 = dg["XOR3"][0]
        zc = dict(group="XOR3", seed=s0, machine=draw_v6.machine_of(split, "XOR3", s0))
    if plan["zero_noise_case"] != zc:
        bad.append(f"zero_noise_case is {plan['zero_noise_case']!r}, not {zc!r}")
    return bad


def worktrees():
    out = subprocess.run(["git", "-C", str(HERE), "worktree", "list", "--porcelain"], capture_output=True, text=True,
                         check=True).stdout
    trees = []
    for block in out.strip().split("\n\n"):
        d = dict((ln.split(" ", 1) + [""])[:2] for ln in block.splitlines())
        if "worktree" in d and "HEAD" in d:
            trees.append((d["worktree"], d["HEAD"]))
    return sorted(trees)


def resolve_trees(plan):
    res = {}
    trees = worktrees()
    for key, ck in (("kit_tree", "kit_commit"), ("noise_tree", "noise_commit")):
        commit = plan[ck]
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise Refused(f"refused: {ck} {commit!r} is not a full commit hash")
        found = [p for p, h in trees if h == commit and git_head(p)[1]]
        if not found:
            raise Refused(f"refused: no clean worktree at {ck} {commit[:12]} (git worktree add --detach DIR {commit})")
        res[key] = found[0]
    budget = Path(res["noise_tree"]) / "research" / "layered-networks" / "noise4_budget.json"
    if not budget.exists() or sha(budget) != plan["k3_budget_sha256"]:
        raise Refused(f"refused: {budget} is not the template's k3_budget_sha256")
    return res


def check(mode, template_path, plan_path):
    t, campaign = load_template(mode, template_path)
    b = Path(plan_path).read_bytes()
    plan = json.loads(b)
    bad = check_plan(plan, t, mode)
    if bad:
        raise Refused("refused: the plan differs from the template: " + "; ".join(bad))
    pc = pins_check()
    if mode == "campaign" and pins_refusal(pc):
        raise Refused("refused: campaign mode: " + pins_refusal(pc))
    trees = resolve_trees(plan)
    tc = dict(campaign, plan_input_sha256=sha_bytes(b), trees=trees, k3_budget_sha256=t["k3_budget_sha256"], pins=pc,
              ok=True)
    p = Plan(dict(plan, **trees), campaign)
    if p.mode == "campaign":                          # §3: the campaign's network limits come from LIMITS.json
        lim, h = campaign_limits()
        p.limits.update(lim)
        tc.update(limits_file=str(LIMITS_FILE.relative_to(HERE.parent.parent)), limits_sha256=h, limits=lim)
    return p, b, tc



class Plan:
    """Every value the run reads, read here once."""

    def __init__(self, p, campaign):
        self.raw = p
        self.campaign = campaign
        self.cores = int(p["cores"])
        self.guard_gb = float(p["disk_guard_gb"])
        self.launch_gb = float(p["disk_launch_gb"])
        self.overlay = p["overlay"]
        self.rounds = int(p["rounds"])
        self.remote = p["remote"]
        self.rule = p["testError_rule"]
        self.limits = {k: float(v) for k, v in p["time_limits_s"].items()}
        self.kit_tree, self.noise_tree = Path(p["kit_tree"]), Path(p["noise_tree"])
        self.nz = self.noise_tree / "research" / "layered-networks"
        self.kit = self.kit_tree / "research" / "circuit" / "inverter" / "instances"
        self.budget = self.nz / "noise4_budget.json"
        self.mode, self.machine, self.base = p["mode"], p["machine"], p["base"]
        self.groups = p["groups"]
        self.draw_groups = p["draw_groups"]
        self.split = draw_v6.split(p["draw_groups"])
        self.zero_noise_case = p["zero_noise_case"]
        self.record_branch, self.results_branch = RV.branches(self.mode, self.machine)

    def holder(self, group, seed):
        """The machine that holds a seed of the draw (draw_v6's split)."""
        return draw_v6.machine_of(self.split, group, seed)


def check_trees(plan_raw):
    out = {}
    for key, ck in (("noise_tree", "noise_commit"), ("kit_tree", "kit_commit")):
        if not plan_raw.get(key):
            continue
        head, clean = git_head(plan_raw[key])
        if not (head.startswith(plan_raw[ck]) and clean):
            raise Refused(f"refused: {key} is at {head} (clean {clean}), not the pinned {plan_raw[ck]}")
        out[key] = dict(path=str(plan_raw[key]), commit=head)
    out["stage_d_tree"] = dict(zip(("commit", "clean"), git_head(HERE)))
    return out


def inventory(plan_raw=None):
    up = subprocess.run(["uptime", "-s"], capture_output=True, text=True).stdout.strip()
    out = dict(uptime_s=up, nproc=os.cpu_count(), at=now())
    if plan_raw is not None:
        ng = subprocess.run(["sh", "-c", "readlink -f $(command -v ngspice)"], capture_output=True, text=True).stdout.strip()
        out.update(ngspice=ng, ngspice_sha256=hashlib.sha256(Path(ng).read_bytes()).hexdigest() if ng else None,
                   trees=check_trees(plan_raw))
    return json.dumps(out, indent=1, sort_keys=True) + "\n"


def free_gb(path):
    p = Path(path)
    while not p.exists():
        p = p.parent
    return shutil.disk_usage(p).free / 1e9


# ================================================================================================ the environment

def set_env(plan_raw, root, campaign):
    bad = [k for k, v in E4.checks().items() if not v["ok"]]
    if bad:
        raise Refused("refused: envcheck_layered4 fails: " + ", ".join(bad))
    e = E3.env(plan_raw)
    e["campaign"] = campaign
    f = root / "ENV.json"
    if f.exists():
        old = json.loads(f.read_text())
        if old["static_sha256"] != e["static_sha256"] or old.get("campaign") != campaign:
            raise Refused(f"refused: mixed environment in {root}: ENV.json static {old['static_sha256'][:12]} / "
                          f"{(old.get('campaign') or {}).get('mode')}, this machine now {e['static_sha256'][:12]} / "
                          f"{campaign['mode']}")
        rs = root / "ENV_RESUMES.json"
        log = json.loads(rs.read_text()) if rs.exists() else []
        log.append(dict(uptime_s=e["uptime_s"], static_sha256=e["static_sha256"]))
        rs.write_text(json.dumps(log, indent=1) + "\n")
    else:
        f.write_bytes(E3.E.canon(e))
    return sha(f)


def build_kernel(root):
    have = {f"{m}.lean": sha(LEAN_DIR / f"{m}.lean") for m in KERNEL_MODULES}
    bad = sorted(k for k in KERNEL_SOURCES if have[k] != KERNEL_SOURCES[k])
    if bad:
        raise Refused(f"refused: the kernel's Lean sources differ from the pinned ones: {bad}")
    build = Path(root) / "kernel_build"
    meta_f = build / "KERNEL_BUILD.json"
    r = E3.lean_resolution()                           # envcheck's resolver: the real toolchain binary, not elan's proxy
    if not r.get("path"):
        raise Refused("refused: no lean binary found")
    lean, lean_sha = r["path"], r["sha256"]
    if meta_f.exists():
        meta = json.loads(meta_f.read_text())
        if meta.get("sources_sha256") == KERNEL_SOURCES and meta.get("lean_binary_sha256") == lean_sha and \
                (build / "LayeredMonotoneCheckerProofs.olean").exists():
            return build
        shutil.rmtree(build)
    build.mkdir(parents=True)
    t0 = time.time()
    env = dict(os.environ, LEAN_PATH=str(build))
    for m in KERNEL_MODULES:
        p = subprocess.run([lean, "-o", str(build / f"{m}.olean"), f"{m}.lean"], cwd=LEAN_DIR, env=env,
                           capture_output=True, text=True, timeout=3600)
        if p.returncode:
            raise Refused(f"refused: the kernel library does not build ({m}): {(p.stdout + p.stderr)[-1500:]}")
    meta_f.write_text(dumps(dict(format="layered-kernel-build/1", sources_sha256=KERNEL_SOURCES,
                                 lean_binary_sha256=lean_sha, lean_binary=lean, lean_resolved_by=r.get("resolved_by"),
                                 modules=KERNEL_MODULES, seconds=round(time.time() - t0, 1))))
    return build


# ================================================================================================ the machine's state

class Budget:
    """At most `cores` cores in use; acquire(n) waits until n are free. Records the peak in use."""

    def __init__(self, cores):
        self.cores, self.used, self.peak = cores, 0, 0
        self.cv = threading.Condition()

    def acquire(self, n):
        n = min(n, self.cores)
        with self.cv:
            while self.used + n > self.cores:
                self.cv.wait()
            self.used += n
            self.peak = max(self.peak, self.used)
        return n

    def release(self, n):
        with self.cv:
            self.used -= n
            self.cv.notify_all()



class Machine:
    def __init__(self, plan, root, env_add):
        self.plan, self.root, self.env_add = plan, root, env_add
        self.budget = Budget(plan.cores)
        self.lock = threading.Lock()
        self.held = []

    def guard(self, inst, step, kind):
        """(may start, free GB). Every kind is guarded."""
        free = round(free_gb(self.root), 2)
        if free >= self.plan.guard_gb:
            return True, free
        with self.lock:
            self.held.append(dict(instance=inst, step=step, free_gb=free))
        return False, free

    def incident(self, **kw):
        with self.lock:
            f = self.root / "INCIDENTS.json"
            log = json.loads(f.read_text()) if f.exists() else []
            log.append(dict(kw, at=now()))
            f.write_text(dumps(log))


# ================================================================================================ an instance

CHAIN = ("deck", "inverters", "D", "v5", "seal")


class Instance:
    def __init__(self, machine, group, seed):
        self.m, self.plan = machine, machine.plan
        self.group, self.seed = group, int(seed)
        self.spec_path = Path(self.plan.groups[group]["spec"])
        self.s = specmod.load(HERE / self.spec_path)
        self.audited = self.seed in self.plan.groups[group]["d4_audit"]
        self.dir = machine.root / f"{self.s['tag']}_{self.seed}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.status_path = self.dir / "status.json"
        self.lock = threading.Lock()
        self.status = json.loads(self.status_path.read_text()) if self.status_path.exists() else dict(
            tag=self.s["tag"], seed=self.seed, group=group, steps={})
        changed = False
        for st in self.status["steps"].values():               # started and never ended: interrupted, never rerun
            if st["status"] == "running":
                st.update(status="interrupted", why="found running at a resume (the driver or the machine stopped)",
                          found_at=now())
                changed = True
        sha_env = machine.env_add["LAYERED_ENV_SHA256"]
        have = self.status.get("env_sha256")
        if have and have != sha_env:
            raise Refused(f"refused: {self.dir.name} was run under ENV {have[:12]}, not {sha_env[:12]}")
        self.status["env_sha256"] = sha_env
        self.status["mode"] = self.plan.campaign["mode"]
        self.save()

    def save(self):
        with self.lock:
            tmp = self.status_path.with_suffix(".tmp")
            tmp.write_text(dumps(self.status))
            os.replace(tmp, self.status_path)

    def done(self, name):
        st = self.status["steps"].get(name)
        if not st or st["status"] != "done":
            return False
        for f, h in st["outputs"].items():
            if not (self.dir / f).exists() or sha(self.dir / f) != h:
                raise Refused(f"refused: {self.dir.name} step {name}: output {f} changed after it was recorded")
        return True

    # ---------------------------------------------------------------------------------------- one step
    def step(self, name, argv, outputs, kind, cwd, cores=1):
        if self.done(name):
            return True
        st = self.status["steps"].get(name)
        if st and st["status"] != "done":
            return False                                   # failed, timeout, interrupted or refused: never again
        if not self.m.guard(self.dir.name, name, kind)[0]:
            return False                                   # held: no status entry, a later run starts it
        got = self.m.budget.acquire(cores)
        try:
            t0 = time.time()
            rec = dict(argv=[str(a) for a in argv], started=now(), status="running")
            self.status["steps"][name] = rec
            self.save()
            rc, cpu, timed_out = run_child(argv, cwd, self.dir / f"{name}.log", self.plan.limits[kind])
            rec = dict(rec)
            if timed_out:
                rec.update(status="timeout", why=f"more than {self.plan.limits[kind]:g} s")
            else:
                missing = [f for f in outputs if not (self.dir / f).exists()]
                if rc == 0 and not missing:
                    rec.update(status="done", outputs={f: sha(self.dir / f) for f in outputs})
                else:
                    rec.update(status="failed", why=f"exit {rc}" + (f", missing {missing}" if missing else ""))
            rec.update(wall_s=round(time.time() - t0, 1), cpu_s=cpu, ended=now())
        finally:
            self.m.budget.release(got)
        rec["cores"] = got
        self.status["steps"][name] = rec
        self.save()
        return rec["status"] == "done"

    # ---------------------------------------------------------------------------------------- the steps' argv
    def steps_chain(self):
        """(name, argv, outputs, kind, cwd, cores) of deck .. seal. D never runs solo scans (A.9: every gate uses 0.005);
        v5 adds the v5 fields (stage_d7.py augment D -> V5); the seal seals V5."""
        d, sp, ov, seed, p = self.dir, HERE / self.spec_path, self.plan.overlay, self.seed, self.plan
        sd = HERE / "stage_d6.py"
        out = [("deck", [PY, "-B", sd, "deck", sp, d / "deck.spice", f"overlay={ov}"], ["deck.spice"], "deck", HERE, 1)]
        if self.s["front"]:
            out.append(("inverters", [PY, "-B", HERE / "indeck_noise4.py", p.kit, p.budget, d / "inv", "--deck",
                                      d / "deck.spice", "--seed", seed],
                        ["inv/inverter_gate.json", "inv/SHA256SUMS", "inv/K3_BUDGET.json"], "inverters", HERE,
                        self.s["m"]))
        inv = [f"inverters={d / 'inv' / 'inverter_gate.json'}"] if self.s["front"] else []
        out.append(("D", [PY, "-B", sd, "run", sp, d / "D", seed, f"overlay={ov}", f"rule={p.rule}", *inv],
                    ["D/record.json", "D/prediction.json"], "D", HERE, 1))
        out.append(("v5", [PY, "-B", HERE / "stage_d7.py", "augment", sp, d / "D", d / "V5", *inv],
                    ["V5/prediction.json"], "v5", HERE, 1))
        out.append(("seal", [PY, "-B", sd, "seal", d / "seal", d / "V5"], ["seal/SHA256SUMS", "seal/MANIFEST.json"],
                    "seal", HERE, 1))
        return out

    def step_d4(self):
        """The D4 audit (A.9): a separate stage D run with solo scans into D4/; its gate is not used."""
        d, sp, p = self.dir, HERE / self.spec_path, self.plan
        inv = [f"inverters={d / 'inv' / 'inverter_gate.json'}"] if self.s["front"] else []
        return ("D4", [PY, "-B", HERE / "stage_d6.py", "run", sp, d / "D4", self.seed, f"overlay={p.overlay}",
                       f"rule={p.rule}", *inv, "solo=1"], ["D4/record.json", "D4/prediction.json"], "D4", HERE, 1)

    def step_round(self, n, record, name=None, scale=None):
        """One network run: controls4.py stagen, seal_log = the machine's record commit. NAME/SCALE: the zero-noise
        case (NZ, the noise path of round 1 at amplitude 0)."""
        d, sp, p = self.dir, HERE / self.spec_path, self.plan
        name = name or f"N{n}"
        argv = [PY, "-B", p.nz / "controls4.py", "stagen", sp, d / name, self.seed, n, f"seal_log={record['commit']}",
                f"seal_branch={record['branch']}", f"overlay={p.overlay}"] + ([f"scale={scale}"] if scale is not None else [])
        return (name, argv, [f"{name}/noisy_record.json", f"{name}/trace.digest.json"], "N", p.nz, 1)

    # ---------------------------------------------------------------------------------------- stage D, the runs
    def chain(self):
        """deck .. seal. Returns True when stage D is done, None when the chain stopped."""
        for name, argv, outs, kind, cwd, cores in self.steps_chain():
            if not self.step(name, argv, outs, kind, cwd, cores):
                return None
            if name == "inverters" and not json.loads((self.dir / "inv" / "K3_BUDGET.json").read_text()).get("ok"):
                if "D" not in self.status["steps"]:          # fail closed: the reason is in the status
                    self.status["steps"]["D"] = dict(status="refused", ended=now(),
                                                     why="inv/K3_BUDGET.json is not ok (the inverters' K3 budget)")
                    self.save()
                return None
        return True

    def stage_d_done(self):
        return all(self.done(n) for n, *_ in self.steps_chain())

    def stage_d_cause(self):
        """The first step of the chain that is not done, and why. For a FAILED D, the why is the simulator's own status
        line: D/record.json's status when it is not "done", else the last line of D.log; the exit code only when
        neither exists. For a timeout, a refusal or an interruption, the step's own why is kept."""
        for name, *_ in self.steps_chain():
            st = self.status["steps"].get(name)
            if not st:
                return f"{name} not run"
            if st["status"] != "done":
                why = (self.simulator_status() if name == "D" and st["status"] == "failed" else None) or st.get("why")
                return f"{name} {st['status']}" + (f": {why}" if why else "")
        return None

    def simulator_status(self):
        """Stage D's own status line, or None: D/record.json's status (without its leading "failed: "), else the last
        non-empty line of D.log."""
        f = self.dir / "D" / "record.json"
        try:
            st = json.loads(f.read_text()).get("status") if f.is_file() else None
        except ValueError:
            st = None
        if isinstance(st, str) and st and st != "done":
            return st[len("failed: "):] if st.startswith("failed: ") else st
        log = self.dir / "D.log"
        lines = [x.strip() for x in log.read_text(errors="replace").splitlines() if x.strip()] if log.is_file() else []
        return lines[-1] if lines else None

    def prediction(self):
        f = self.dir / "V5" / "prediction.json"
        return json.loads(f.read_text()) if self.stage_d_done() and f.exists() else None

    def designated(self):
        p = self.prediction()
        return bool(p and p["v5"]["designated_noisy"])

    def run(self, step, keep):
        name, argv, outs, kind, cwd, cores = step
        ok = self.step(name, argv, outs, kind, cwd, cores)
        if self.status["steps"].get(name, {}).get("status") in ("done", "failed", "timeout"):
            after_run(self.m, self.dir.name, self.dir / name, keep)
        return ok

    def summary(self):
        """Statuses and costs only: no eligibility, no comparison, no verdict."""
        d = self.dir
        out = dict(tag=self.s["tag"], seed=self.seed, group=self.group,
                   steps={k: v["status"] for k, v in self.status["steps"].items()})
        out["cpu_s"] = {k: v.get("cpu_s") for k, v in self.status["steps"].items()}
        out["wall_s"] = {k: v.get("wall_s") for k, v in self.status["steps"].items()}
        files = sorted(p for p in d.rglob("*.json") if p.name != "status.json" and "lean_build" not in p.parts)
        (d / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(d)}\n" for p in files))
        return out


# ================================================================================================ after each network run

def drop(folder):
    raw, dig = Path(folder) / "trace.raw", Path(folder) / "trace.digest.json"
    if raw.exists() and dig.exists():
        raw.unlink()


def verify_extract(folder):
    """The extract's own SHA256SUMS, every line checked: (ok, why)."""
    ex = Path(folder) / "extract"
    sums = ex / "SHA256SUMS"
    if not (ex / "extract.json").exists() or not sums.exists():
        return False, "no extract.json or SHA256SUMS"
    for line in sums.read_text().splitlines():
        if not line.strip():
            continue
        h, n = line.split("  ", 1)
        if not (ex / n).is_file() or sha(ex / n) != h:
            return False, f"extract file {n} does not match its SHA256SUMS"
    return True, None


def after_run(m, inst, folder, keep):
    """§3, after each N run (N0-N3, NZ, the D4 audit; never U, which has no extract), whatever it gave: the extract first, verified; then the raw trace is deleted, except
    for the retention list (KEEP). If the extraction or its verification fails, the raw trace is kept and the incident
    is reported. No comparison is read or made here."""
    folder = Path(folder)
    if not (folder / "trace.raw").exists():
        return
    if not (folder / "extract" / "extract.json").exists():
        try:
            trace_extract.extract(folder)
        except (SystemExit, Exception) as e:              # the whole trace is then kept
            (folder / "extract_failed.json").write_text(json.dumps(dict(ok=False, why=str(e)), indent=1) + "\n")
            m.incident(instance=inst, run=folder.name, what="extraction failed: raw trace kept", why=str(e)[:300])
            return
    ok, why = verify_extract(folder)
    if not ok:
        (folder / "extract_failed.json").write_text(json.dumps(dict(ok=False, why=why), indent=1) + "\n")
        m.incident(instance=inst, run=folder.name, what="extract verification failed: raw trace kept", why=why)
        return
    if not keep:
        drop(folder)


def retained(inst, name):
    """The retention list (§3), fixed by the text: the raw trace of every XOR3 N0 and of every U run."""
    return name == "U" or (inst.s["tag"] == "XOR3" and name == "N0")


# ================================================================================================ U

def untrained(m, group, seed, record):
    """U on GROUP's SEED (A.10 designated it, from the public record commits): controls4.py untrained, seal_log = the
    record commit that lists the seed (RECORD: commit, branch). The launcher records the run; the analysis checks the
    seed and judges U from untrained_record.json. U has no extract (§3): its raw trace is always kept
    (retained(…, "U")), and untrained.json, which the U publication carries, holds its SHA-256 and that of its
    trace digest. A missing raw trace is no incident: the exit, the timeout and the record say what happened."""
    p = m.plan
    name = f"{group}_{seed}"
    d = m.root / f"U_{name}"
    res_path = d / "untrained.json"
    if res_path.exists():
        return json.loads(res_path.read_text())
    ok_disk, free = m.guard(d.name, "U", "U")
    if not ok_disk:
        return dict(instance=name, held_for_disk=True, why=f"held: {free} GB free, below the {p.guard_gb} GB guard")
    d.mkdir(exist_ok=True)
    script = p.nz / "controls4.py"
    rc, cpu, to = run_child([PY, "-B", script, "untrained", HERE / draw_v6.SPECS[group], d / "U", seed,
                             f"seal_log={record['commit']}", f"seal_branch={record['branch']}", f"overlay={p.overlay}"],
                            p.nz, d / "U.log", p.limits["U"])           # as in the chain, U takes no core of the budget
    raw, digest = d / "U" / "trace.raw", d / "U" / "trace.digest.json"
    res = dict(instance=name, seed=seed, group=group, record_commit=record["commit"], exit=rc, timed_out=to, cpu_s=cpu, tool=script.name,
               record=(d / "U" / "untrained_record.json").exists(),
               raw_retained_sha256=sha(raw) if raw.is_file() else None,
               trace_digest_sha256=sha(digest) if digest.is_file() else None)
    res_path.write_text(dumps(res))
    return res


def u_designations(m, machines=None):
    """A.10, once every machine's record commit is public: {group: dict(state="designated", seed, machine, record)}
    for the group's first recorded-eligible seed in draw order, or dict(state="no eligible U"). Refused while a record
    commit is missing: U runs only once every prediction is published. A seed no record lists leaves its group without
    a designation ("seeds missing from the records"); U is then not run for it.
    MACHINES (a partial test pass only; cmd_u refuses it in campaign mode): "every machine" is these machines, and the
    designation is over the seeds they hold, from their records alone (analysis_v6's machines= does the same)."""
    p = m.plan
    ms = list(machines) if machines else list(draw_v6.MACHINES)
    recs, missing = {}, []
    for k in ms:
        try:
            pub = RV.public_record(p.remote, RV.branches(p.mode, k)[0], k)
        except SystemExit:
            pub = None
        if pub is None or pub[2] != [p.base]:
            missing.append(k)
        else:
            recs[k] = pub
    if missing:
        raise Refused(f"refused: U runs once every machine's record commit is public; not yet public: {missing}")
    fate = {g: {} for g in p.draw_groups}
    for k, (commit, rec, _) in recs.items():
        for r in rec["instances"]:
            fate[r["group"]][r["seed"]] = bool(r["status"] == "done" and r["eligible"])
    out = {}
    for g, seeds in p.draw_groups.items():
        seeds = [s for s in seeds if p.holder(g, s) in ms]
        state, x = rules_v6.u_designation(seeds, fate[g])
        if state == "designated":
            k = p.holder(g, x)
            out[g] = dict(state="designated", seed=x, machine=k,
                          record=dict(commit=recs[k][0], branch=RV.branches(p.mode, k)[0]))
        elif state == "no eligible U":
            out[g] = dict(state="no eligible U")
        else:
            out[g] = dict(state="seeds missing from the records", seeds=x)
    return out


# ================================================================================================ the blocking checks

def blocking_checks(root, chaincheck, campaign_mode):
    """At every driver start: from_v5.blocking_checks (launch_v5.blocking_checks of b68fcccc, body unchanged):
    envcheck_layered4, and the chain check, the byte replay of XOR3_88529 case 3 against CHAIN_CHECK_REFERENCE.json.
    A failure refuses: nothing runs."""
    import from_v5
    kw = dict(chaincheck=chaincheck) if chaincheck else {}
    return from_v5.blocking_checks(root, kw, "campaign" if campaign_mode else "test", campaign_mode)


# ================================================================================================ the run

def write_once(p, b):
    if p.exists():
        if p.read_bytes() != b:
            raise Refused(f"refused: {p} differs (OUTROOT was started with another plan or template)")
    else:
        p.write_bytes(b)


def run_record(i):
    """What a network run publishes (§3): its record, and the SHA-256 of its extract and of its retained raw trace."""
    out = {}
    for name in sorted(p.name for p in i.dir.iterdir() if p.is_dir() and re.fullmatch(r"N\d|NZ", p.name)):
        f = i.dir / name
        sums = f / "extract" / "SHA256SUMS"
        out[name] = dict(record=sha(f / "noisy_record.json") if (f / "noisy_record.json").exists() else None,
                         extract_sha256sums=sums.read_text() if sums.exists() else None,
                         raw_retained_sha256=sha(f / "trace.raw") if (f / "trace.raw").exists() else None,
                         extract_failed=json.loads((f / "extract_failed.json").read_text())
                         if (f / "extract_failed.json").exists() else None)
    return out


def publish(m, kind, files):
    """One publication on the results branch (records_v6.push_results), skipped when the results log has it."""
    log_f = m.root / "results_log.json"
    log = json.loads(log_f.read_text()) if log_f.exists() else []
    if any(x["kind"] == kind for x in log):
        return
    RV.push_results(m.plan.remote, m.plan.results_branch, m.plan.base, m.plan.machine, kind, files, log_f)


def stage_files(m, insts, kind, names):
    """The files stage KIND publishes: per instance, for each run folder in NAMES, its record and trace digest; the
    instance's status and run record (run_record) as of this stage, as new files status/KIND.json and RUNS/KIND.json
    (a publication only adds files); input.spice of the zero-noise case's N0 and NZ."""
    files = {}
    zc = m.plan.zero_noise_case
    for i in insts:
        runs = run_record(i)
        (i.dir / "RUNS.json").write_text(dumps(runs))
        files[f"{i.dir.name}/RUNS/{kind}.json"] = i.dir / "RUNS.json"
        files[f"{i.dir.name}/status/{kind}.json"] = i.status_path
        for n in names:
            for f in ("noisy_record.json", "trace.digest.json"):
                if (i.dir / n / f).exists():
                    files[f"{i.dir.name}/{n}/{f}"] = i.dir / n / f
            if zc and i.group == zc["group"] and i.seed == zc["seed"] and (i.dir / n / "input.spice").exists():
                files[f"{i.dir.name}/{n}/input.spice"] = i.dir / n / "input.spice"
    return files


def cmd_run(mode, template_path, plan_path, root, *rest):
    kw = dict(a.split("=", 1) for a in rest)
    plan, b, tc = check(mode, template_path, plan_path)
    root = Path(root).resolve()
    n = ngspice_running()
    if n:
        raise Refused(f"refused: {n} ngspice process(es) running")
    left = processes_on(root)
    if left:
        raise Refused(f"refused: processes still run on {root}: {left[:3]}")
    pf = root / "DRIVER_PID"
    if pf.exists():
        pid = int(pf.read_text().split()[0])
        if pid != os.getpid() and alive(pid):
            raise Refused(f"refused: the driver {pid} of {root} is still running")
    root.mkdir(parents=True, exist_ok=True)
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, on_signal(root))
    write_once(root / "PLAN_INPUT.json", b)
    write_once(root / "TEMPLATE_CHECK.json", dumps(tc).encode())
    write_once(root / "PLAN.json", dumps(plan.raw).encode())
    blocking_checks(root, kw.get("chaincheck"), mode == "campaign")       # 1. at every start
    env_sha = set_env(plan.raw, root, plan.campaign)
    build = build_kernel(root)
    env_add = dict(LAYERED_ENV_SHA256=env_sha, LAYERED_KERNEL_BUILD=str(build))
    os.environ.update(env_add)                        # the children's environment: these two added, nothing else
    trees = check_trees(plan.raw)
    (root / "trees.json").write_text(dumps(trees))
    m = Machine(plan, root, env_add)
    insts = [Instance(m, g, seed) for g, gp in plan.groups.items() for seed in gp["seeds"]]
    errors = []

    def all_of(fn, items, what):
        with cf.ThreadPoolExecutor(max_workers=64) as ex:       # room for every job: the core budget is the limit
            futs = {ex.submit(fn, x): x for x in items}
            for f in cf.as_completed(futs):
                try:
                    f.result()
                except BaseException as e:                       # reported, never retried; the other jobs go on
                    x = futs[f]
                    errors.append(dict(job=what, instance=getattr(x, "dir", Path(str(x))).name, error=repr(e)))

    # 2. stage D of every instance
    all_of(lambda i: i.chain(), insts, "stage D")
    # 3. the record commit, once, then the stage D files
    rec_f, push_f = root / "RECORD.json", root / "record_push.json"
    if not rec_f.exists():
        rec = RV.record(plan.mode, plan.machine, plan.base, sha_bytes(b), [
            dict(instance=i.dir.name, group=i.group, seed=i.seed, dir=i.dir, stage_d_done=i.stage_d_done(),
                 cause=i.stage_d_cause(), prediction=i.prediction()) for i in insts])
        rec_f.write_text(dumps(rec))
    rec = json.loads(rec_f.read_text())
    dirs = {i.dir.name: i.dir for i in insts}
    if not push_f.exists():
        RV.push_record(plan.remote, plan.record_branch, plan.base, rec, dirs, push_f)
    publish(m, "stage_d", {f"{r['instance']}/{rel}": dirs[r["instance"]] / rel for r in rec["instances"]
                           for rel in r["files"]})
    # 4. the barrier, checked at every start
    ok, why = RV.barrier(plan.remote, plan.record_branch, push_f, rec, dirs, root / "results_log.json")
    (root / "BARRIER.json").write_text(dumps(dict(ok=ok, why=why, at=now())))
    if not ok:
        raise Refused(f"refused: the barrier does not hold: {why}")
    record = dict(commit=json.loads(push_f.read_text())["commit"], branch=plan.record_branch)
    done_d = [i for i in insts if i.stage_d_done()]
    # 5. N0 on every instance whose stage D is done, with the D4 audit and the zero-noise case; then N1, N2, N3
    zc = plan.zero_noise_case
    jobs = [(i, i.step_round(0, record), retained(i, "N0")) for i in done_d]
    jobs += [(i, i.step_d4(), None) for i in done_d if i.audited]
    jobs += [(i, i.step_round(1, record, name="NZ", scale=0), False) for i in done_d
             if zc and zc["machine"] == plan.machine and i.group == zc["group"] and i.seed == zc["seed"]]
    all_of(lambda j: j[0].run(j[1], j[2]) if j[2] is not None else j[0].step(*j[1]), jobs, "N0")
    publish(m, "N0", stage_files(m, insts, "N0", ("N0", "NZ")))
    publish(m, "D4", {f"{i.dir.name}/D4/{p.relative_to(i.dir / 'D4')}": p for i in done_d if i.audited
                      for p in sorted((i.dir / "D4").rglob("*")) if p.is_file() and "lean_build" not in p.parts}
            | {f"{i.dir.name}/status/D4.json": i.status_path for i in done_d if i.audited})
    for k in range(1, plan.rounds + 1):
        all_of(lambda i: i.run(i.step_round(k, record), False), [i for i in done_d if i.designated()], f"N{k}")
        publish(m, f"N{k}", stage_files(m, insts, f"N{k}", (f"N{k}",)))
    # the machine's result: statuses only (U is a separate final step: campaign.py u)
    summ = [i.summary() for i in insts]
    result = dict(trees=trees, instances=summ, job_errors=errors, stopped_for_disk=m.held,
                  core_budget=dict(cores=m.budget.cores, peak_in_use=m.budget.peak), campaign=plan.campaign,
                  record=record, incidents=json.loads((root / "INCIDENTS.json").read_text())
                  if (root / "INCIDENTS.json").exists() else [])
    (root / "RESULT.json").write_text(dumps(result))
    files = sorted(p for p in root.glob("*/SHA256SUMS")) + [root / f for f in ("RESULT.json", "PLAN.json", "trees.json",
                                                                               "RECORD.json")]
    (root / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(root)}\n" for p in files if p.exists()))
    publish(m, "result", {"RESULT.json": root / "RESULT.json", "SHA256SUMS": root / "SHA256SUMS"})
    (root / "INVENTORY_END").write_text(inventory())
    (root / "DONE").write_text(f"{now()} {plan.campaign['mode']}\n")
    return True


def cmd_u(mode, template_path, plan_path, root, *rest):
    """Control U (A.10), the final step, on the finished OUTROOT of any machine of this plan: refused until every
    machine's record commit is public; then, per group, U on the designated seed (whichever machine holds it: U is
    deterministic and needs only the spec and the seed), or "no eligible U". U_STATUS.json and every U run are
    published once, as the "U" publication of this machine's results branch."""
    kw = dict(a.split("=", 1) for a in rest)
    plan, b, tc = check(mode, template_path, plan_path)
    machines = None
    if "machines" in kw:
        if mode == "campaign":
            raise Refused("refused: machines= is for a partial test pass; the campaign always requires all 15 records")
        machines = kw["machines"].split(",")
        if not machines or any(k not in draw_v6.MACHINES for k in machines) or len(set(machines)) != len(machines):
            raise Refused(f"refused: machines={kw['machines']} is not a list of distinct machines of {draw_v6.MACHINES}")
    root = Path(root).resolve()
    if not (root / "DONE").exists():
        raise Refused(f"refused: {root} is not a finished run of this plan (no DONE)")
    write_once(root / "PLAN.json", dumps(plan.raw).encode())
    if ngspice_running():
        raise Refused("refused: ngspice processes are running")
    blocking_checks(root, kw.get("chaincheck"), mode == "campaign")
    env_sha = set_env(plan.raw, root, plan.campaign)
    env_add = dict(LAYERED_ENV_SHA256=env_sha, LAYERED_KERNEL_BUILD=str(build_kernel(root)))
    os.environ.update(env_add)
    m = Machine(plan, root, env_add)
    des = u_designations(m, machines)
    out = {} if machines is None else {"machines": machines}
    for g, x in des.items():
        out[g] = dict(x, run=untrained(m, g, x["seed"], x["record"])) if x["state"] == "designated" else x
    (root / "U_STATUS.json").write_text(dumps(out))
    ufiles = {"U_STATUS.json": root / "U_STATUS.json"}
    for d in sorted(root.glob("U_*")):
        if d.is_dir():
            for f in ("untrained.json", "U/untrained_record.json", "U/trace.digest.json"):
                if (d / f).exists():
                    ufiles[f"{d.name}/{f}"] = d / f
    publish(m, "U", ufiles)
    return True


def detach(mode, template_path, plan_path, root, logname, rest=()):
    log = (root / logname).open("w")
    p = subprocess.Popen(["nohup", PY, "-B", str(HERE / "campaign.py"), "run", mode, str(Path(template_path).resolve()),
                          str(Path(plan_path).resolve()), str(root), *rest], stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True, cwd=HERE)
    (root / "DRIVER_PID").write_text(f"{p.pid}\n")
    with (root / "DRIVER_PIDS.log").open("a") as fh:
        fh.write(f"{now()} {p.pid} {logname}\n")
    print(f"launched pid {p.pid}")
    return True


def cmd_launch(mode, template_path, plan_path, root, *rest):
    plan, b, tc = check(mode, template_path, plan_path)      # refused before anything is written
    have = free_gb(root)
    if have < plan.launch_gb:
        raise Refused(f"refused: {have:.1f} GB free at launch, {plan.launch_gb:g} GB needed (disk_launch_gb)")
    bad = [k for k, v in E4.checks().items() if not v["ok"]]
    if bad:
        raise Refused("refused: envcheck_layered4 fails: " + ", ".join(bad))
    root = Path(root).resolve()
    n = ngspice_running()
    if n:
        raise Refused(f"refused: {n} ngspice process(es) running")
    if root.exists() and any(root.iterdir()):
        raise Refused(f"refused: {root} exists and is not empty (no run folders before a launch)")
    root.mkdir(parents=True, exist_ok=True)
    (root / "INVENTORY_START").write_text(inventory(json.loads(b)))
    (root / "DISK_AT_LAUNCH.json").write_text(json.dumps(dict(free_gb=round(have, 2), required_gb=plan.launch_gb)) + "\n")
    return detach(mode, template_path, plan_path, root, "driver.log", rest)


def cmd_resume(mode, template_path, plan_path, root, *rest):
    """A detached `run` on an existing OUTROOT, after a stop. Same refusals as `run` (another driver alive, ngspice
    running); a DONE of the earlier run is moved aside so that `wait` waits for this one."""
    check(mode, template_path, plan_path)
    root = Path(root).resolve()
    if not (root / "PLAN_INPUT.json").exists():
        raise Refused(f"refused: {root} was never launched (no PLAN_INPUT.json)")
    pf = root / "DRIVER_PID"
    if pf.exists() and alive(int(pf.read_text().split()[0])):
        raise Refused(f"refused: the driver {pf.read_text().split()[0]} of {root} is still running")
    n = ngspice_running()
    if n:
        raise Refused(f"refused: {n} ngspice process(es) running (a child of a stopped driver?)")
    left = processes_on(root)
    if left:
        raise Refused(f"refused: processes still run on {root}: {left[:3]}")
    k = len(list(root.glob("driver_resume_*.log"))) + 1
    if (root / "DONE").exists():
        os.replace(root / "DONE", root / f"DONE.before_resume_{k}")
    return detach(mode, template_path, plan_path, root, f"driver_resume_{k}.log", rest)


def cmd_steps(mode, template_path, plan_path, root, *rest):
    """No-run mode: every step of every instance, as the run would start it, without running anything. The designation
    stage D would decide is given (designated=yes|no)."""
    kw = dict(a.split("=", 1) for a in rest)
    designated = kw["designated"] == "yes"
    plan, b, tc = check(mode, template_path, plan_path)
    root = Path(root).resolve()
    env_add = ["LAYERED_ENV_SHA256", "LAYERED_KERNEL_BUILD"]
    m = Machine.__new__(Machine)
    m.plan, m.root = plan, root
    record = dict(commit="<record commit>", branch=plan.record_branch)
    rows = []

    def row(inst, name, argv, outs, kind, cwd, cores):
        rows.append(dict(instance=inst, step=name, argv=[str(a) for a in argv], cwd=str(cwd), env_added=env_add,
                         outputs=outs, time_limit_s=plan.limits[kind], cores=cores))
    zc = plan.zero_noise_case
    for g, gp in plan.groups.items():
        spec = specmod.load(HERE / gp["spec"])
        for seed in gp["seeds"]:
            i = Instance.__new__(Instance)
            i.m, i.plan, i.group, i.seed = m, plan, g, int(seed)
            i.spec_path, i.s, i.audited = Path(gp["spec"]), spec, int(seed) in gp["d4_audit"]
            i.dir = root / f"{spec['tag']}_{seed}"
            for st in i.steps_chain():
                row(i.dir.name, *st)
            row(i.dir.name, *i.step_round(0, record))
            if i.audited:
                row(i.dir.name, *i.step_d4())
            if zc and zc["machine"] == plan.machine and g == zc["group"] and int(seed) == zc["seed"]:
                row(i.dir.name, *i.step_round(1, record, name="NZ", scale=0))
            for n in (range(1, plan.rounds + 1) if designated else []):
                row(i.dir.name, *i.step_round(n, record))
    for r in rows:
        print(json.dumps(r, sort_keys=True))
    return True


def cmd_check(mode, template_path, plan_path):
    try:
        _, _, tc = check(mode, template_path, plan_path)
    except Refused as e:
        print(json.dumps(dict(ok=False, why=str(e))))
        return False
    print(json.dumps(tc, sort_keys=True))
    return True


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def cmd_status(root):
    for p in sorted(Path(root).glob("*/status.json")):
        st = json.loads(p.read_text())
        print(p.parent.name, {k: v["status"] for k, v in sorted(st["steps"].items())})


def cmd_wait(root, seconds=str(WAIT_MAX_S)):
    root = Path(root)
    limit = min(float(seconds), WAIT_MAX_S)
    pid = int((root / "DRIVER_PID").read_text())
    t0 = time.time()
    while time.time() - t0 < limit and alive(pid) and not (root / "DONE").exists():
        time.sleep(5)
    cmd_status(root)
    ended = (root / "DONE").exists() or not alive(pid)
    print("ENDED" if ended else "RUNNING", "DONE" if (root / "DONE").exists() else "",
          "INSTANCES_DONE" if (root / "INSTANCES_DONE").exists() else "")
    return ended


if __name__ == "__main__":
    c, *a = sys.argv[1:] or ["help"]
    if c == "run" and len(a) >= 4:
        sys.exit(0 if cmd_run(*a) else 1)
    elif c == "u" and len(a) >= 4:
        sys.exit(0 if cmd_u(*a) else 1)
    elif c == "launch" and len(a) >= 4:
        sys.exit(0 if cmd_launch(*a) else 1)
    elif c == "resume" and len(a) >= 4:
        sys.exit(0 if cmd_resume(*a) else 1)
    elif c == "steps" and len(a) >= 4:
        sys.exit(0 if cmd_steps(*a) else 1)
    elif c == "check" and len(a) == 3:
        sys.exit(0 if cmd_check(*a) else 1)
    elif c == "wait":
        sys.exit(0 if cmd_wait(*a) else 3)
    elif c == "status":
        cmd_status(*a)
    else:
        sys.exit(__doc__)
