"""Campaign v7: the record commit, the barrier and the results publications (draft C.6, as v6 A.12-A.14, adapted).
v6's git primitives (records_v6: git, remote_tip, _work, _commit_push, additions, same_record, blob) are imported
unchanged; the v7 layout and branch names are here.

- ONE RECORD COMMIT PER MACHINE, append-only, one commit above the base (the draw-result commit), only adding files:
  RECORD.json lists every seed drawn for the machine and, for each of its two arms, the status, the cause, the
  eligibility, room_K3 and the SHA-256 of every stage D file; with it, per seed, the controller's sealed records
  (calib/PLAN.json, CALIB.json, CALIB_ACTIONS.json, CELLS.json: A.7) and, per arm, its seal/ folder and the stage-D
  trim log. Both arms of a seed are in the same record commit. RECORD.json also carries each pair's D-5 reruns and
  the machine's ENV_RESUMES.json entries, so an interruption before the record shows in the record commit itself.
- THE BARRIER, checked at every driver start: the record branch is at the pushed record commit, one commit above its
  base, only adding files; its RECORD.json is this machine's; the stage D files are published (the first publication
  of the results log is stage_d); every stage D file on disk matches its SHA-256 in the record. No network run of the
  machine starts before it holds.
- THE RESULTS BRANCH: one publication per stage (stage_d, N0, N1, N2, N3, result), each one commit that only adds
  files, a fast-forward of the last; every attempt of a rerun step (C.8) is published with its stage
  (stage_d for the deck, inverters, calibration, D, v5 and seal steps; N0-N3), by campaign_v7.attempt_files.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))
import records_v6 as RV  # noqa: E402

ARMS = ("selftrim", "sham")
RECORD = "RECORD.json"
RECORDS_DIR = "research/campaign-v7/records"
RESULTS_DIR = "research/campaign-v7/results"
FORMAT = "campaign-v7-record/1"
PUB_FORMAT = "campaign-v7-publication/1"
SHARED_FILES = ("deck.spice",)
SHARED_DIRS = ("inv", "calib")
ARM_DIRS = ("D", "V5", "seal")
SEALED_COMMANDS = ("calib/PLAN.json", "calib/CALIB.json", "calib/CALIB_ACTIONS.json", "calib/CELLS.json")
SKIP = ("lean_build", "kernel_build", "__pycache__", "session", "build")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dumps(obj):
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


def check_machine(machine):
    if not re.fullmatch(r"K\d{2}", machine):
        raise SystemExit(f"refused: machine {machine!r}")


def branches(mode, machine):
    check_machine(machine)
    mid = "campaign-v7" if mode == "campaign" else "campaign-v7-rehearsal"
    return f"evidence/{mid}-records-{machine}", f"evidence/{mid}-{machine}"


def record_dir(machine):
    check_machine(machine)
    return f"{RECORDS_DIR}/{machine}"


def results_dir(machine):
    check_machine(machine)
    return f"{RESULTS_DIR}/{machine}"


def files_under(d, subs):
    out = {}
    for sub in subs:
        p0 = Path(d) / sub
        for p in sorted(p0.rglob("*")) if p0.is_dir() else []:
            if p.is_file() and not any(s in p.relative_to(d).parts for s in SKIP):
                out[str(p.relative_to(d))] = sha(p)
    return out


def stage_d_files(pair_dir, arm):
    """{relative path: sha256}: the shared files (deck, inverters, calibration) and the arm's D, V5, seal."""
    d = Path(pair_dir)
    out = {f: sha(d / f) for f in SHARED_FILES if (d / f).is_file()}
    out.update(files_under(d, SHARED_DIRS))
    out.update(files_under(d, [f"{arm}/{x}" for x in ARM_DIRS]))
    return out


PLAN_SUMMARY = ("mode", "machine", "seeds", "draw_sha256", "time_limits_s", "tau_min", "single_port", "eta_k3",
                "d4_bound", "d4_audit", "threads", "cores", "kit_commit", "noise_commit", "overlay", "testError_rule")


def plan_summary(plan_raw):
    """The plan's keys the global checks read (draw, pins, limits), without its local paths (no tree, remote or base)."""
    return {k: plan_raw[k] for k in PLAN_SUMMARY if k in plan_raw}


def record(mode, machine, base, plan_sha256, pairs, preflight_sha256=None, env_resumes=None, plan=None):
    """RECORD.json. PAIRS: [dict(seed, dir, arms={arm: dict(stage_d_done, cause, prediction)}, reruns)] for EVERY seed
    drawn for the machine; PREDICTION: the arm's sealed V5/prediction.json, or None; RERUNS: the pair's D-5 reruns
    (status.json `reruns`); ENV_RESUMES: OUTROOT's ENV_RESUMES.json entries (a resume, a kernel change); PLAN: the
    plan, of which plan_summary goes in (for the analysis's draw, pins and limits checks)."""
    rows = []
    for p in pairs:
        arms = {}
        for arm in ARMS:
            a = p["arms"][arm]
            pr = a.get("prediction")
            v5 = (pr or {}).get("v5") or {}
            arms[arm] = dict(status="done" if a["stage_d_done"] else "failed", cause=None if a["stage_d_done"] else a["cause"],
                             eligible=(v5.get("eligibility") or {}).get("eligible") if pr else None,
                             room_K3=pr.get("room_K3") if pr else None, files=stage_d_files(p["dir"], arm))
        d = Path(p["dir"])
        rows.append(dict(seed=int(p["seed"]), pair=d.name, arms=arms, reruns=p.get("reruns", {}),
                         sealed_commands={f: sha(d / f) for f in SEALED_COMMANDS if (d / f).is_file()},
                         plan_sha256=json.loads((d / "calib" / "PLAN.json").read_text()).get("sha256")
                         if (d / "calib" / "PLAN.json").is_file() else None))
    return dict(format=FORMAT, mode=mode, machine=machine, base=base, plan_sha256=plan_sha256,
                plan=plan_summary(plan) if plan is not None else None,
                preflight_sha256=preflight_sha256, env_resumes=list(env_resumes or []), seeds=sorted(rows, key=lambda r: r["seed"]))


def record_files(rec, pair_dirs, preflight=None):
    """{path in the record commit: source}: RECORD.json; the machine's recorded preflight (PREFLIGHT.json, C.8); per
    seed, its sealed commands; per done arm, its seal/ folder and its stage-D trim log."""
    top = record_dir(rec["machine"])
    files = {f"{top}/{RECORD}": dumps(rec).encode()}
    if preflight is not None:
        files[f"{top}/PREFLIGHT.json"] = Path(preflight)
    for r in rec["seeds"]:
        d = Path(pair_dirs[r["pair"]])
        for f in r["sealed_commands"]:
            files[f"{top}/{r['pair']}/{f}"] = d / f
        for arm in ARMS:
            a = r["arms"][arm]
            if a["status"] != "done":
                continue
            for rel in a["files"]:
                if rel.startswith(f"{arm}/seal/") or rel == f"{arm}/D/TRIM_ACTIONS.json":
                    files[f"{top}/{r['pair']}/{rel}"] = d / rel
    return files


def commit_meta(remote, branch):
    """dict(commit, commit_time, parents) of BRANCH's tip on REMOTE, read from git (the time the analysis also reads
    from a fresh clone: the committer time)."""
    with tempfile.TemporaryDirectory() as w:
        RV.git("init", "-q", "--bare", cwd=w)
        RV.git("fetch", "-q", "--depth", "2", str(remote), f"refs/heads/{branch}:refs/heads/r", cwd=w)
        commit = RV.git("rev-parse", "refs/heads/r", cwd=w).stdout.strip()
        when = RV.git("show", "-s", "--format=%cI", "refs/heads/r", cwd=w).stdout.strip()
        parents = RV.git("rev-list", "--parents", "-n", "1", "refs/heads/r", cwd=w).stdout.split()[1:]
    return dict(commit=commit, commit_time=when, parents=parents)


def push_record(remote, branch, base, rec, pair_dirs, out, preflight=None):
    """The record commit (records_v6.push_record's rule, v7's files): one commit above BASE, only adding, pushed once;
    a branch already there is accepted only if it is this record (the crash window)."""
    out = Path(out)
    if out.exists():
        raise SystemExit(f"refused: {out} exists: the record commit was already pushed")
    files = record_files(rec, pair_dirs, preflight)
    rec_sha = hashlib.sha256(dumps(rec).encode()).hexdigest()
    tip = RV.remote_tip(remote, branch)
    if tip is not None:
        ok, why = RV.same_record(remote, branch, base, files)
        if not ok:
            raise SystemExit(f"refused: {branch} already exists and is not this record ({why}): one record commit per machine")
        meta = commit_meta(remote, branch)
        out.write_text(dumps(dict(commit=tip, branch=branch, base=base, adopted=True, record_sha256=rec_sha,
                                  commit_time=meta["commit_time"], parents=meta["parents"])))
        return tip
    w = RV._work(remote, base, keep=True)
    try:
        there = [k for k in files if (Path(w) / k).exists()]
        if there:
            raise SystemExit(f"refused: the base already holds {there[:5]}: the record commit only adds files")
        commit = RV._commit_push(w, remote, branch, f"Campaign v7 record commit of {rec['machine']} ({rec['mode']})",
                                 files, None)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    meta = commit_meta(remote, branch)                         # as pushed: its git time and parents (C.10's checks)
    out.write_text(dumps(dict(commit=commit, branch=branch, base=base, record_sha256=rec_sha,
                              commit_time=meta["commit_time"], parents=meta["parents"])))
    return commit


def push_results(remote, branch, base, machine, kind, files, out):
    """One publication (records_v6.push_results' rule, v7's folder): FILES plus publications/KIND.json, only added, a
    fast-forward of the last publication (the first starts the branch at BASE)."""
    out = Path(out)
    log = json.loads(out.read_text()) if out.exists() else []
    if any(x["kind"] == kind for x in log):
        raise SystemExit(f"refused: the {kind} publication was already pushed")
    tip = RV.remote_tip(remote, branch)
    if (tip is None) != (not log):
        raise SystemExit(f"refused: {branch} is at {tip}, but the local log has {len(log)} publications")
    if log and tip != log[-1]["commit"]:
        raise SystemExit(f"refused: {branch} is at {tip}, not at the last publication {log[-1]['commit']}")
    top = results_dir(machine)
    w = RV._work(remote, tip or base, keep=True)
    try:
        manifest = dict(format=PUB_FORMAT, machine=machine, publications=[x["kind"] for x in log] + [kind],
                        files={k: hashlib.sha256(v).hexdigest() if isinstance(v, (bytes, bytearray)) else sha(v)
                               for k, v in files.items()})
        allf = {f"{top}/{k}": v for k, v in files.items()}
        allf[f"{top}/publications/{kind}.json"] = dumps(manifest).encode()
        there = sorted(k for k in allf if (Path(w) / k).exists())
        if there:
            raise SystemExit(f"refused: the {kind} publication would change files already published: {there[:5]}")
        commit = RV._commit_push(w, remote, branch, f"Campaign v7 {machine}: {kind}", allf, tip)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    log.append(dict(kind=kind, commit=commit, files=len(files)))
    out.write_text(dumps(log))
    return commit


def barrier(remote, branch, record_push, rec, pair_dirs, results_log):
    """(ok, why), re-checked at every start (records_v6.barrier's checks, v7's record)."""
    rp = json.loads(Path(record_push).read_text()) if Path(record_push).exists() else None
    if rp is None:
        return False, "no record commit pushed"
    tip = RV.remote_tip(remote, branch)
    if tip != rp["commit"]:
        return False, f"{branch} is at {tip}, not at the record commit {rp['commit']}"
    with tempfile.TemporaryDirectory() as w:
        RV.git("init", "-q", "--bare", cwd=w)
        RV.git("fetch", "-q", "--depth", "2", str(remote), f"refs/heads/{branch}:refs/heads/r", cwd=w)
        parents = RV.git("rev-list", "--parents", "-n", "1", "refs/heads/r", cwd=w).stdout.split()[1:]
        if parents != [rp["base"]]:
            return False, f"the record commit's parents are {parents}, not its base {rp['base']}"
        ok, why, _ = RV.additions(w, rp["base"], "refs/heads/r")
        if not ok:
            return False, why
        got = RV.git("show", f"refs/heads/r:{record_dir(rec['machine'])}/{RECORD}", cwd=w).stdout
    if got != dumps(rec):
        return False, "the public RECORD.json is not this machine's record"
    log = json.loads(Path(results_log).read_text()) if Path(results_log).exists() else []
    if not log or log[0]["kind"] != "stage_d":
        return False, "the stage D files are not published"
    bad = []
    for r in rec["seeds"]:
        d = Path(pair_dirs[r["pair"]])
        for rel, h in list(r["sealed_commands"].items()) + [x for a in ARMS for x in r["arms"][a]["files"].items()]:
            if not (d / rel).is_file() or sha(d / rel) != h:
                bad.append(f"{r['pair']}/{rel}")
    if bad:
        return False, f"stage D files on disk differ from the record commit: {bad[:5]}"
    return True, None


def public_record(remote, branch, machine):
    """(commit, RECORD.json as a dict, parents, files) of MACHINE's record branch, or None when not public; FILES(rel)
    reads one file of the record commit (bytes)."""
    tip = RV.remote_tip(remote, branch)
    if tip is None:
        return None
    w = tempfile.mkdtemp()
    RV.git("init", "-q", "--bare", cwd=w)
    RV.git("fetch", "-q", "--depth", "2", str(remote), f"refs/heads/{branch}:refs/heads/r", cwd=w)
    rec = json.loads(RV.git("show", f"refs/heads/r:{record_dir(machine)}/{RECORD}", cwd=w).stdout)
    parents = RV.git("rev-list", "--parents", "-n", "1", "refs/heads/r", cwd=w).stdout.split()[1:]

    def files(rel):
        import subprocess
        return subprocess.run(["git", "show", f"refs/heads/r:{record_dir(machine)}/{rel}"], cwd=w, check=True,
                              capture_output=True).stdout
    return tip, rec, parents, files
