"""Campaign v6: the one analysis (campaign-v6/PREDICTION.md, §4, §6 and Appendix A). It reads only what the machines
published (the record branches and the results branches), makes the checks of A.12, compares every network run with
its sealed prediction, and assigns every verdict of Appendix A. The launcher assigns none.

  analysis_v6.py MODE REMOTE WORK OUT.json seed=SEED_COMMIT draw=DRAW_COMMIT freeze=FREEZE_COMMIT
                 [times=github|bare] [kernel_build=DIR] [machines=K01,K02,...]   (machines=: test mode only)

MODE: rehearsal2, campaign, or test (a test run: any times source, TEST roots accepted, nothing else relaxed).
REMOTE: the repository (a URL, or a local bare repository in tests). WORK: an empty folder for the fetched files.

What it reuses, as libraries (§7): compare_d2.compare (the letters, cell bits, outputs and skew slots of a run against
its seal), arrival_bound.check_record (bound (b), XOR3 only), report_v5 (targeted reads, round reports, the measures),
v5_rules.k3_instance through rules_v6, d4_regate (the D4 audit's values and the regate), analysis.own_check, the logic
from_v5.regenerate_v5 (analysis_v5.regenerate_v5 of b68fcccc, body unchanged: stage_d6.py predict then
stage_d7.py augment, byte for byte),
draw_v6.check, sealpush.times (GitHub's push times), tests/check_noise_identity2.py (A.11's criterion). It calls none
of analysis.py's verdict paths (main, analyze_root, layer_seals, check_draw, layer_duplicates, layer_counts, word).

Order of the work:
1. global checks: the draw (draw_v6.check), the text (this file's bytes up to the Appendix B heading against the
   SHA-256 in the freeze commit's FREEZE_V6.json), the pins (the commit that publishes PREDICTION.md touches no
   pinned file; campaign only);
2. per machine: the record branch has one commit above the draw commit, which only adds files; its RECORD.json lists exactly the machine's
   drawn instances; the results branch, from the draw commit to its tip, only adds files (its files are read under
   campaign-v6/results/Knn/); the stage D files on it match the record's SHA-256; every prediction regenerates
   byte for byte; every network run started after GitHub's push time of the record commit;
3. per instance and level: A.3 (K0), A.4 (K3, R1), A.5 (observed N0, U, S, the XOR3 measures), A.9 (D4), A.12
   (failed checks only lower a verdict), the group words and the three groups together, A.8 and A.11 in rehearsal 2.
"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from fractions import Fraction as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))
import arrival_bound as A  # noqa: E402
import draw_v6  # noqa: E402
import records_v6 as RV  # noqa: E402
import report_v5  # noqa: E402
import rules_v6 as R  # noqa: E402

PY = sys.executable
FORMAT = "campaign-v6-results/1"
MODES = ("rehearsal2", "campaign", "test")
FREEZE_FILE = "research/layered-networks/campaign-v6/FREEZE_V6.json"
TEXT = "research/layered-networks/campaign-v6/PREDICTION.md"
PINS_FILE = "research/layered-networks/FREEZE_PINS.json"
FROZEN_D4 = F(1, 200)


class Refused(SystemExit):
    pass


def refuse(msg):
    raise Refused(f"refused: {msg}")


def canon(obj):
    return (json.dumps(obj, sort_keys=True, indent=1, default=str) + "\n").encode()


def sha(p):
    return RV.sha(p)


def git(repo, *a, binary=False):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True)
    if r.returncode:
        refuse(f"git {' '.join(a)}: {r.stderr.decode().strip()[-300:]}")
    return r.stdout if binary else r.stdout.decode()


# ================================================================================================ fetching

def fetch(remote, work):
    """A local repository in WORK/repo with the remote's refs fetched by name, on demand."""
    repo = Path(work) / "repo"
    if not repo.exists():
        repo.mkdir(parents=True)
        git(repo, "init", "-q", "--bare")
    return repo


def fetch_ref(repo, remote, ref):
    """The tip of REF on the remote, fetched by name, or None when it does not exist."""
    r = subprocess.run(["git", "-C", str(repo), "fetch", "-q", str(remote), f"+refs/heads/{ref}:refs/remotes/r/{ref}"],
                       capture_output=True, text=True)
    if r.returncode:
        return None
    return git(repo, "rev-parse", f"refs/remotes/r/{ref}").strip()


def fetch_commit(repo, remote, commit):
    subprocess.run(["git", "-C", str(repo), "fetch", "-q", str(remote), commit], capture_output=True)
    return subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{commit}^{{commit}}"]).returncode == 0


def export(repo, commit, dest, path=None):
    """The tree of COMMIT (or only its folder PATH), written into DEST (git archive)."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    b = git(repo, "archive", "--format=tar", commit, *([path] if path else []), binary=True)
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        t.extractall(dest, filter="data")
    return dest


# ================================================================================================ 1. global checks

def check_text(repo, text_commit, freeze_commit):
    """A.12 text: the file's bytes from its start to the line before the heading line that begins "## Appendix B"
    have the SHA-256 recorded at the freeze (FREEZE_V6.json, prediction_text_sha256)."""
    b = git(repo, "show", f"{text_commit}:{TEXT}", binary=True)
    lines = b.split(b"\n")
    k = [i for i, ln in enumerate(lines) if ln.startswith(b"## Appendix B")]
    if len(k) != 1:
        return False, f"{len(k)} lines begin with '## Appendix B', not one"
    head = b"\n".join(lines[:k[0]]) + b"\n"
    want = json.loads(git(repo, "show", f"{freeze_commit}:{FREEZE_FILE}"))["prediction_text_sha256"]
    got = hashlib.sha256(head).hexdigest()
    return got == want, None if got == want else f"the text's SHA-256 {got[:12]} is not the freeze's {want[:12]}"


LIMITS = "research/layered-networks/campaign-v6/LIMITS.json"


def check_limits(repo, seed_commit):
    """A.12 limits (campaign): the commit the seeds come from contains LIMITS.json, and its time_limits_s equal the
    limits written in Appendix B of the preregistration in that commit (the first ```json block of Appendix B)."""
    try:
        lim = json.loads(git(repo, "show", f"{seed_commit}:{LIMITS}"))["time_limits_s"]
    except (Refused, ValueError, KeyError):
        return False, "the seed commit holds no readable LIMITS.json"
    text = git(repo, "show", f"{seed_commit}:{TEXT}")
    if "\n## Appendix B" not in text:
        return False, "no Appendix B"
    b = text.split("\n## Appendix B", 1)[1]
    m = re.search(r"```json\n(.*?)\n\s*```", b, re.S)
    if not m:
        return False, "Appendix B writes no limits block"
    try:
        written = json.loads(m.group(1))
    except ValueError:
        return False, "Appendix B's limits block is not JSON"
    return (written == lim), None if written == lim else f"LIMITS.json {lim} differs from Appendix B's {written}"


def check_pins(repo, publish_commit, freeze_commit):
    """A.12 pins: the commit that publishes this file touches no file of the freeze's FREEZE_PINS.json."""
    pins = json.loads(git(repo, "show", f"{freeze_commit}:{PINS_FILE}"))
    pinned = {p for fs in pins["groups"].values() for p in fs}
    touched = set(git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", publish_commit).split())
    bad = sorted(touched & pinned)
    return not bad, None if not bad else f"the publishing commit touches pinned files {bad[:5]}"


# ================================================================================================ 2. per machine

def regenerate(res_dir, name, row, status, kernel_build):
    """A.12 regeneration: from_v5.regenerate_v5 (analysis_v5.regenerate_v5 of b68fcccc, body unchanged), on an
    analysis.Root of the machine's results tree whose readable files are exactly the record's
    stage D files of this instance, anchored at their SHA-256 in the record commit. Returns (ok, why)."""
    import analysis
    import from_v5
    R_ = analysis.Root(res_dir)
    R_.anchored = {f"{name}/{rel}": h for rel, h in row["files"].items()}
    plan = dict(groups={row["group"]: dict(spec=draw_v6.SPECS[row["group"]])})
    status = dict(status, group=row["group"])
    return from_v5.regenerate_v5(R_, name, plan, status, kernel_build, f"{name}/seal/{name}.json")


def seal_prediction(seal_dir, tag, seed):
    """(bytes, dict) of the sealed prediction <TAG>_<seed>.json in a seal folder, after seal.verify."""
    import seal as sealmod
    if not Path(seal_dir).is_dir():
        return None, None
    pred = sealmod.load(seal_dir, tag, seed)
    if pred is None:
        return None, None
    return (Path(seal_dir) / f"{tag}_{seed}.json").read_bytes(), pred


def push_times(remote, branch, source):
    import sealpush
    return sealpush.times(remote, branch, source)


def parse_utc(t):
    import datetime
    t = t.rstrip("Z")
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.datetime.strptime(t[:26], fmt).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            pass
    raise ValueError(t)


NETWORK_STEPS = re.compile(r"N\d|NZ|D4")


def machine(ctx, k, expected):
    """Everything about one machine: fetched, checked (A.12, per machine), and its instances' inputs."""
    rb, xb = RV.branches(ctx["mode_names"], k)
    out = dict(machine=k, record_branch=rb, results_branch=xb, checks={}, instances={})
    tip = fetch_ref(ctx["repo"], ctx["remote"], rb)
    top = RV.record_dir(k)
    missing = ("no record branch" if tip is None else None if subprocess.run(
        ["git", "-C", str(ctx["repo"]), "cat-file", "-e", f"{tip}:{top}/{RV.RECORD}"]).returncode == 0
        else f"no {top}/{RV.RECORD} in the record commit")
    if missing:                        # its drawn instances stay in the report, with no prediction
        out["missing"] = missing
        out["checks"]["one_record"] = (False, missing)
        for name in expected:
            gname, seed = name.split("_")
            out["instances"][name] = dict(row=dict(instance=name, group=gname, seed=int(seed), status="failed",
                                                   cause="no record commit", eligible=None, room_K3=None,
                                                   designated_noisy=None, files={}),
                                          dir=None, seal=None, pred=None, status={})
        out["failed"] = ["one_record"]
        return out
    parents = git(ctx["repo"], "rev-list", "--parents", "-n", "1", tip).split()[1:]
    out["record_commit"] = tip
    adds, why_adds, _ = (RV.additions(ctx["repo"], ctx["draw"], tip) if parents == [ctx["draw"]]
                         else (False, None, None))
    out["checks"]["one_record"] = (parents == [ctx["draw"]] and adds,
                                   f"parents {parents}, not the draw commit" if parents != [ctx["draw"]] else why_adds)
    rec_dir = export(ctx["repo"], tip, ctx["work"] / k / "record", top) / top
    rec = json.loads((rec_dir / RV.RECORD).read_text())
    out["record"] = rec
    names = sorted(r["instance"] for r in rec["instances"])
    out["checks"]["instances"] = (names == sorted(expected), None if names == sorted(expected) else
                                  f"the record lists {names}, the draw gives {sorted(expected)}")
    xtip = fetch_ref(ctx["repo"], ctx["remote"], xb)
    rtop = RV.results_dir(k)
    has_res = xtip is not None and subprocess.run(["git", "-C", str(ctx["repo"]), "cat-file", "-e",
                                                   f"{xtip}:{rtop}"], capture_output=True).returncode == 0
    res_dir = export(ctx["repo"], xtip, ctx["work"] / k / "results", rtop) / rtop if has_res else None
    out["results_commit"], out["results_dir"] = xtip, res_dir
    if xtip is not None:               # A.12: every publication only adds files, from the base to the tip
        out["checks"]["results_append"] = RV.results_appended(ctx["repo"], ctx["draw"], xtip)
    if res_dir and (res_dir / "RESULT.json").exists():
        r = json.loads((res_dir / "RESULT.json").read_text())
        if ctx["mode"] != "test" and (r.get("campaign") or {}).get("mode") == "TEST":
            refuse(f"{k} is a TEST root")
    # the stage D files against the record, and the regeneration
    bad_files, regen = [], {}
    for row in rec["instances"]:
        name = row["instance"]
        d = res_dir / name if res_dir else None
        for rel, h in row["files"].items():
            p = d / rel if d else None
            if p is None or not p.is_file() or sha(p) != h:
                bad_files.append(f"{name}/{rel}")
        st = RV.latest_status(d) if d else {}
        sealb, pred = (seal_prediction(rec_dir / name / "seal", name.split("_")[0], row["seed"])
                       if row["status"] == "done" else (None, None))
        if row["status"] == "done":
            same_seal = sealb is not None and d is not None and (d / "seal" / f"{name}.json").is_file() and \
                (d / "seal" / f"{name}.json").read_bytes() == sealb
            regen[name] = ctx["regenerate"](res_dir, name, row, st, ctx["kernel_build"]) if same_seal \
                else (False, "no sealed prediction in the record commit, or not the one on the results branch")
        out["instances"][name] = dict(row=row, dir=d, seal=rec_dir / name / "seal", pred=pred, status=st)
    out["checks"]["files"] = (not bad_files, None if not bad_files else f"stage D files differ: {bad_files[:5]}")
    bad_regen = sorted(n for n, (ok, _) in regen.items() if not ok)
    out["regeneration"] = {n: dict(ok=ok, why=why) for n, (ok, why) in regen.items()}
    out["checks"]["regeneration"] = (not bad_regen, None if not bad_regen else f"not regenerated: {bad_regen}")
    # order: every network run started after GitHub's push time of the record commit
    times = push_times(ctx["remote"], rb, ctx["times"])
    t_rec = times.get(tip)
    early = []
    if t_rec is None:
        out["checks"]["order"] = (False, "no recorded push time for the record commit")
    else:
        for name, x in out["instances"].items():
            for step, st in (x["status"].get("steps") or {}).items():
                if NETWORK_STEPS.fullmatch(step) and st.get("started") and parse_utc(st["started"]) <= parse_utc(t_rec):
                    early.append(f"{name}/{step}")
        xt = push_times(ctx["remote"], xb, ctx["times"]) if xtip else {}
        pubs = git(ctx["repo"], "rev-list", "--reverse", xtip).split() if xtip else []
        for c in pubs:
            if c in xt and c != pubs[0] and parse_utc(xt[c]) <= parse_utc(t_rec):
                early.append(f"publication {c[:12]}")
        out["checks"]["order"] = (not early, None if not early else f"before the record commit: {early[:5]}")
    out["record_push_time"] = t_rec
    out["failed"] = sorted(c for c, (ok, _) in out["checks"].items() if not ok)
    return out


# ================================================================================================ 3. per instance

def summary(x, run, kind):
    """The run summary of rules_v6 for run folder RUN (N0, N1 ..): status, out_of_range (XOR3), comparison."""
    import analysis
    d = x["dir"]
    f = d / run / "noisy_record.json" if d else None
    if f is None or not f.exists():
        return None, None
    rec = json.loads(f.read_text())
    st = rec.get("status")
    status = "finished" if st == "done" else "stopped_by_check" if analysis.own_check(st) else "not completed"
    pred = x["pred"]
    rg = report_v5.ranges_of(pred) if pred else None
    oor = A.check_record(rec, rg)["premise_violated"] if rg is not None else None
    comp = None
    if status == "finished":
        import compare_d2
        c = compare_d2.compare(x["seal"], HERE / draw_v6.SPECS[x["row"]["group"]], f, kind)
        comp = R.compare_word(c["verdict"])
    return dict(status=status, out_of_range=oor, comparison=comp), rec


def instance(x):
    """The per-instance words at K0 and K3, the measures' report, and the records for S."""
    row, pred = x["row"], x["pred"]
    done = row["status"] == "done" and pred is not None
    eligible = bool(row["eligible"]) if done else False
    n0, rec0 = summary(x, "N0", "noiseless") if done else (None, None)
    k0 = R.k0_instance(done, eligible, n0)
    rounds, recs = {}, [("N0", rec0)] if rec0 else []
    for k in ("N1", "N2", "N3"):
        s, rec = summary(x, k, "noisy") if done else (None, None)
        if s is not None:
            rounds[k] = s
            recs.append((k, rec))
    k3, per = R.k3_instance(done, eligible, bool(row.get("room_K3")), rounds)
    if row["group"] == "XOR3":
        if done:
            rep = dict(instance=row["instance"], tag="XOR3", seed=row["seed"], eligible=eligible,
                       targeted=report_v5.targeted_reads(pred), rounds={"N0": {}})
            if rec0 is not None:
                rep["rounds"]["N0"] = report_v5.round_report(pred, rec0) if n0["status"] == "finished" else \
                    report_v5.partial_dates(pred, rec0)
        else:
            rep = report_v5.failed_instance_report(row["instance"], "XOR3", row["seed"])
    else:
        rep = None
    return dict(instance=row["instance"], group=row["group"], seed=row["seed"], K0=k0, K3=k3, K3_rounds=per,
                N0=n0, rounds=rounds, report=rep, records=recs)


def d4(machines, rows):
    """A.9: per group, the audit's largest value D4*, and, when it exceeds 0.005, the regate of every counted
    instance of the group (the audited ones included) at each level. Returns {group: section}."""
    import d4_regate
    vals = {g: [] for g in R.GROUPS}
    for m in machines.values():
        for name, x in m["instances"].items():
            d = x["dir"]
            if d is not None and (d / "D4" / "record.json").exists():
                for c, by_g in sorted(d4_regate.audited_lines(d / "D4").items()):
                    for grp, v in sorted(by_g.items()):
                        vals[x["row"]["group"]].append(dict(instance=name, cell=c, group=grp, value=str(v)))
    out = {}
    for g in R.GROUPS:
        star = max((F(v["value"]) for v in vals[g]), default=None)
        sec = dict(lines=vals[g], D4_star=None if star is None else str(star), exceeds=bool(star and star > FROZEN_D4),
                   regated={})
        if sec["exceeds"]:
            for m in machines.values():
                for name, x in m["instances"].items():
                    r = rows.get(name)
                    if not r or r["group"] != g or not any(r[lv] in (R.HELD, R.REFUTED) for lv in ("K0", "K3")):
                        continue
                    reg = d4_regate.regate(HERE / draw_v6.SPECS[g], x["dir"], star)
                    if not reg["reproduces_sealed"]:
                        refuse(f"{name}: the D4 regate at 0.005 does not reproduce the sealed gate ({reg['sealed']})")
                    sec["regated"][name] = dict(K0=reg["gate_holds_K0"], K3=reg["gate_holds_K3"])
        out[g] = sec
    return out


def zero_noise(machines, case):
    """A.11 in rehearsal 2: the case's N0 against its NZ (noise path at amplitude 0), by tests/check_noise_identity2."""
    if case is None:
        return None
    name = f"XOR3_{case['seed']}"
    x = (machines.get(case["machine"]) or {}).get("instances", {}).get(name)
    d = x["dir"] if x else None
    if d is None or not all((d / r / f).exists() for r in ("N0", "NZ") for f in ("noisy_record.json", "input.spice")):
        return R.zero_noise_status(False, None, "the N0 and NZ records and decks of the case are not all published")
    import check_noise_identity2 as CI
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = CI.main(d / "N0", d / "NZ")
    return dict(R.zero_noise_status(True, ok), output=buf.getvalue())


# ================================================================================================ the whole

def u_control(ms, seeds, g):
    """A.10: the designated seed from the published records (the group's first recorded-eligible seed in draw order),
    every U run found on any machine's results branch, and the verdict from the runs on the designated seed only (refuted
    if one has an emission, held if one holds and none is refuted, otherwise "not completed"). A run on another seed is
    reported and not used. SEEDS: the group's seeds in draw order; in a partial test pass (machines=, test mode only),
    those of the listed machines, as campaign.py u designates them."""
    fate = {}
    for m in ms.values():
        for r in (m.get("record") or {}).get("instances", []):
            if r["group"] == g:
                fate[r["seed"]] = bool(r["status"] == "done" and r["eligible"])
    state, x = R.u_designation(seeds, fate)
    runs = {}
    for k, m in ms.items():
        rd = m.get("results_dir")
        for f in sorted(rd.glob(f"U_{g}_*/U/untrained_record.json")) if rd else []:
            runs.setdefault(int(f.parent.parent.name.split("_")[-1]), []).append((k, json.loads(f.read_text())))
    found = {s: [k for k, _ in v] for s, v in runs.items()}
    if state == "no eligible U":
        return dict(verdict="no eligible U", designated=None, runs=found)
    if state != "designated":
        return dict(verdict=R.NOT_COMPLETED, designated=None, runs=found,
                    why=f"no designation: seeds {x} are in no published record")
    words = [R.u_verdict(rec) for _, rec in runs.get(x, [])]
    other = {s: v for s, v in found.items() if s != x}
    if not words:
        return dict(verdict=R.NOT_COMPLETED, designated=x, runs=found, other_seeds=other,
                    why="U was not run on the designated seed")
    fires = [f for w, fs in words for f in fs]
    verdict = R.REFUTED if any(w == R.REFUTED for w, _ in words) else \
        R.HELD if any(w == R.HELD for w, _ in words) else R.NOT_COMPLETED
    return dict(verdict=verdict, designated=x, instance=f"{g}_{x}", fires=fires, runs=found, other_seeds=other)


def analyse(mode, remote, work, seed, draw_commit, freeze, times="github", kernel_build=None, machines=None,
            regenerate_fn=regenerate):
    if mode not in MODES:
        refuse(f"mode {mode!r}")
    if machines and mode != "test":
        refuse("machines= is for a partial test pass; rehearsal 2 and the campaign analyse all 15 machines")
    work = Path(work)
    if work.exists() and any(work.iterdir()):
        refuse(f"{work} is not empty")
    work.mkdir(parents=True, exist_ok=True)
    repo = fetch(remote, work)
    for c in (seed, draw_commit, freeze):
        if not fetch_commit(repo, remote, c):
            refuse(f"commit {c} cannot be fetched")
    names = "campaign" if mode == "campaign" else "rehearsal2"
    dmode = names
    ctx = dict(mode=mode, mode_names=names, remote=remote, repo=repo, work=work, draw=draw_commit, times=times,
               kernel_build=kernel_build, regenerate=regenerate_fn)
    # 1. global checks
    g = {}
    g["draw"] = draw_v6.check(dmode, repo, seed, draw_commit)
    text_commit = seed if mode == "campaign" else freeze
    g["text"] = check_text(repo, text_commit, freeze)
    g["pins"] = check_pins(repo, seed, freeze) if mode == "campaign" else (True, "not applicable (rehearsal 2)")
    g["limits"] = check_limits(repo, seed) if mode == "campaign" else (True, "not applicable (rehearsal 2)")
    if not g["draw"][0]:
        refuse(f"the draw check fails: {g['draw'][1]}")               # A.12: the analysis refuses
    draw = json.loads(git(repo, "show", f"{draw_commit}:{draw_v6.DRAW_PATH[dmode]}"))
    expected = {k: [f"{gname}_{s}" for gname, v in gs.items() for s in v["seeds"]]     # tag = group (specs/*.json)
                for k, gs in draw["machines"].items()}
    # 2. per machine
    ms = {}
    for k in (machines or draw_v6.MACHINES):
        ms[k] = machine(ctx, k, expected[k])
    # instances (A.12): GLOBAL when a record lists an instance outside the draw, one drawn for another machine, or
    # one listed in another record (no instance can ever be added); a record that does not list all its machine's
    # drawn instances, or a machine with no record, fails that machine's own check.
    listed = [(k, r["instance"]) for k, m in ms.items() for r in (m.get("record") or {}).get("instances", [])]
    names = [n for _, n in listed]
    extra = sorted({n for k, n in listed if n not in expected.get(k, [])}) + sorted({n for n in names if names.count(n) > 1})
    g["instances"] = (not extra, None if not extra else f"instances outside the draw or listed twice: {extra[:5]}")
    global_failed = sorted(c for c, (ok, _) in g.items() if not ok)
    # 3. per instance
    rows = {}
    for k, m in ms.items():
        for name, x in m["instances"].items():
            r = instance(x)
            r["machine"] = k
            rows[name] = r
    d4s = d4(ms, rows)
    flags = {}
    for gname in R.GROUPS:
        for lv in ("K0", "K3"):
            sec = d4s[gname]
            cand = [dict(id=n, word=r[lv], keeps_margin=(sec["regated"].get(n) or {}).get(lv))
                    for n, r in rows.items() if r["group"] == gname and r[lv] in (R.HELD, R.REFUTED)]
            for n, (w, f) in R.d4_effect(F(sec["D4_star"]) if sec["D4_star"] else None, FROZEN_D4, cand).items():
                rows[n][lv] = w
                if f:
                    flags.setdefault(n, []).append(lv)
    machine_failed = {k: bool(m["failed"]) for k, m in ms.items()}
    groups, lowered = {}, {}
    for lv in ("K0", "K3"):
        lw, gf = R.apply_checks([dict(id=n, machine=r["machine"], level=lv, word=r[lv]) for n, r in rows.items()],
                                machine_failed, global_failed)
        lowered[lv] = {x["id"]: x["word"] for x in lw}
        groups[lv] = {}
        for gname in R.GROUPS:
            v = R.group_verdict([lowered[lv][n] for n, r in rows.items() if r["group"] == gname],
                                R.THRESHOLDS[lv][gname])
            groups[lv][gname] = R.final_group_verdict(v, gf)
        groups[lv]["all three groups"] = R.all_groups({gname: groups[lv][gname]["verdict"] for gname in R.GROUPS})
    # controls: U (A.10), on the seed designated from the published records, wherever it ran
    holder = {(g, s): k for k, gs in draw["machines"].items() for g, v in gs.items() for s in v["seeds"]}
    in_scope = (lambda g, s: holder[(g, s)] in machines) if (mode == "test" and machines) else (lambda g, s: True)
    u = {g: u_control(ms, [s for s in draw["groups"][g] if in_scope(g, s)], g) for g in R.GROUPS if g in draw["groups"]}
    s = R.s_verdict([(f"{n}/{run}", rec) for n, r in rows.items() for run, rec in r["records"]])
    measures = report_v5.measures([r["report"] for r in rows.values() if r["report"] is not None])
    result = dict(format=FORMAT, mode=mode, seed_commit=seed, draw_commit=draw_commit, freeze_commit=freeze,
                  global_checks={c: dict(ok=ok, why=why) for c, (ok, why) in g.items()}, global_failed=global_failed,
                  machines={k: dict(record_commit=m.get("record_commit"), results_commit=m.get("results_commit"),
                                    record_push_time=m.get("record_push_time"), missing=m.get("missing"),
                                    checks={c: dict(ok=ok, why=why) for c, (ok, why) in m["checks"].items()},
                                    failed=m["failed"], regeneration=m.get("regeneration")) for k, m in ms.items()},
                  groups=groups, d4=d4s, d4_flags=flags, U=u, S=s, measures=measures,
                  instances={n: dict(machine=r["machine"], group=r["group"], seed=r["seed"], K0=lowered["K0"][n],
                                     K3=lowered["K3"][n], K0_before_checks=r["K0"], K3_before_checks=r["K3"],
                                     N0=r["N0"], rounds=r["rounds"], K3_rounds=r["K3_rounds"])
                             for n, r in sorted(rows.items())})
    if mode in ("rehearsal2", "test") and draw.get("zero_noise_case"):
        zn = zero_noise(ms, draw["zero_noise_case"])
        any_ref = any(lowered[lv][n] == R.REFUTED for lv in ("K0", "K3") for n in rows)
        xc = sum(lowered["K0"][n] in (R.HELD, R.REFUTED) for n, r in rows.items() if r["group"] == "XOR3")
        xk3 = sum(1 for r in rows.values() if r["group"] == "XOR3" and r["K3"] not in (R.NO_PREDICTION, R.OBSERVED, R.NO_ROOM))
        result["zero_noise_identity"] = zn
        result["rehearsal2"] = dict(R.rehearsal2_outcome(any_ref, xc, xk3, zn), xor3_counted_K0=xc, xor3_K3_candidates=xk3)
    return result


def main(argv):
    if len(argv) < 4:
        sys.exit(__doc__)
    mode, remote, work, out = argv[:4]
    kw = dict(a.split("=", 1) for a in argv[4:])
    for k in ("seed", "draw", "freeze"):
        if not re.fullmatch(r"[0-9a-f]{40}", kw.get(k, "")):
            refuse(f"{k}= must be a full commit hash")
    times = kw.get("times", "github")
    if mode != "test" and times != "github":
        refuse("only GitHub's push times outside test mode")
    kb = kw.get("kernel_build")
    if kb is None:                                     # the analysis builds and uses its own kernel library
        import campaign
        Path(work).mkdir(parents=True, exist_ok=True)
        kb = str(campaign.build_kernel(Path(work).parent / (Path(work).name + "_kernel")))
    res = analyse(mode, remote, work, kw["seed"], kw["draw"], kw["freeze"], times, kb,
                  kw["machines"].split(",") if kw.get("machines") else None)
    Path(out).write_bytes(canon(res))
    print(json.dumps(dict(groups=res["groups"], global_failed=res["global_failed"],
                          rehearsal2=res.get("rehearsal2")), indent=1))
    return True


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
