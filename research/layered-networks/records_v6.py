"""Campaign v6: what a machine publishes, and the barrier (campaign-v6/PREDICTION.md, §2, §3 and A.14). git only, no
simulation; campaign.py calls it, and analysis_v6.py reads what it wrote.

Two branches per machine:
- the RECORD branch (evidence/campaign-v6-records-Knn; rehearsal 2: evidence/campaign-v6-rehearsal2-records-Knn): ONE
  commit above its base, the draw-result commit, that only ADDS files to the base's tree, all under
  research/layered-networks/campaign-v6/records/Knn/: RECORD.json (every instance drawn for the machine, failed ones
  included: status and cause, eligibility, room_K3, designation, and the SHA-256 of every stage D file) and each
  instance's prediction files themselves (its seal/ folder). It deletes or changes none of the base's files. A second
  push is refused;
- the RESULTS branch (evidence/campaign-v6-Knn; rehearsal 2: evidence/campaign-v6-rehearsal2-Knn), also based on the
  draw-result commit: first the stage D files, right after the record commit and before N0; then one publication per
  stage: the run records, the SHA-256 of each extract and of each retained raw trace, the statuses, the D4 audit's
  records. Each publication is one commit that only ADDS files, all under research/layered-networks/campaign-v6/
  results/Knn/, to the tree of the commit before it (the base's tree for the first): a file never changes once
  published, so a status is a new file per stage (<instance>/status/<stage>.json). Extracts and raw traces stay on
  the machine.

The barrier: the record commit is public (the branch fetched by name has it as its tip, one commit above the base),
the stage D files are pushed, and every stage D file on disk matches its SHA-256 in the record commit.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

RECORD = "RECORD.json"
RECORDS_DIR = "research/layered-networks/campaign-v6/records"     # the record commit's files: RECORDS_DIR/Knn/...
RESULTS_DIR = "research/layered-networks/campaign-v6/results"     # the results branch's files: RESULTS_DIR/Knn/...
STAGES = ("N0", "D4", "N1", "N2", "N3")                           # the stages that publish a status, in run order
FORMAT = "campaign-v6-record/1"
PUBLICATION = "PUBLICATION.json"
PUB_FORMAT = "campaign-v6-publication/1"
# the stage D files of an instance folder (relative to it), the ones the record hashes and the results branch carries
STAGE_D_DIRS = ("inv", "D", "V5", "seal")
STAGE_D_FILES = ("deck.spice",)
SKIP = ("lean_build", "kernel_build", "__pycache__")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def dumps(obj):
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


def branches(mode, machine):
    """(record branch, results branch) of a machine; MODE rehearsal2 or campaign (test runs use rehearsal2 names)."""
    if not re.fullmatch(r"K\d{2}", machine):
        raise SystemExit(f"refused: machine {machine!r}")
    mid = "campaign-v6-rehearsal2" if mode == "rehearsal2" else "campaign-v6"
    return f"evidence/{mid}-records-{machine}", f"evidence/{mid}-{machine}"


def record_dir(machine):
    """The folder, in the record commit's tree, that holds the machine's RECORD.json and seals."""
    if not re.fullmatch(r"K\d{2}", machine):
        raise SystemExit(f"refused: machine {machine!r}")
    return f"{RECORDS_DIR}/{machine}"


def results_dir(machine):
    """The folder, in the results branch's tree, under which every publication of the machine adds its files."""
    if not re.fullmatch(r"K\d{2}", machine):
        raise SystemExit(f"refused: machine {machine!r}")
    return f"{RESULTS_DIR}/{machine}"


def latest_status(inst_dir):
    """An instance's last published status in a results tree: <instance>/status/<stage>.json of the latest stage in
    STAGES that has one, as a dict; {} when none is published."""
    for stage in reversed(STAGES):
        f = Path(inst_dir) / "status" / f"{stage}.json"
        if f.is_file():
            return json.loads(f.read_text())
    return {}


def stage_d_files(inst_dir):
    """{relative path: sha256} of an instance's stage D files (deck, inverter gate, D, V5, seal)."""
    d = Path(inst_dir)
    out = {}
    for f in STAGE_D_FILES:
        if (d / f).is_file():
            out[f] = sha(d / f)
    for sub in STAGE_D_DIRS:
        for p in sorted((d / sub).rglob("*")) if (d / sub).is_dir() else []:
            if p.is_file() and not any(s in p.parts for s in SKIP):
                out[str(p.relative_to(d))] = sha(p)
    return out


def record(mode, machine, base, plan_sha256, instances):
    """RECORD.json's content. INSTANCES: [dict(instance, group, seed, dir, stage_d_done, cause, prediction)] for EVERY
    instance drawn for the machine; PREDICTION: the sealed V5/prediction.json (None when stage D is not done). Every
    instance's stage D files are hashed, a failed one's included (§2: the SHA-256 of every stage D file)."""
    rows = []
    for i in instances:
        p = i.get("prediction")
        v5 = (p or {}).get("v5") or {}
        rows.append(dict(instance=i["instance"], group=i["group"], seed=i["seed"],
                         status="done" if i["stage_d_done"] else "failed", cause=None if i["stage_d_done"] else i["cause"],
                         eligible=(v5.get("eligibility") or {}).get("eligible") if p else None,
                         eligible_K0=p.get("eligible_K0") if p else None, room_K3=p.get("room_K3") if p else None,
                         designated_noisy=v5.get("designated_noisy") if p else None,
                         files=stage_d_files(i["dir"])))
    return dict(format=FORMAT, mode=mode, machine=machine, base=base, plan_sha256=plan_sha256,
                instances=sorted(rows, key=lambda r: r["instance"]))


def git(*a, cwd=None, check=True, env=None):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, env=env)
    if check and r.returncode:
        raise SystemExit(f"refused: git {' '.join(map(str, a))}: {r.stderr.strip()[-400:]}")
    return r


def remote_tip(remote, branch):
    out = git("ls-remote", str(remote), f"refs/heads/{branch}").stdout.split()
    return out[0] if out else None


def _work(remote, start, keep=False):
    """A fresh repository in a temporary folder whose HEAD is START (a commit fetched from REMOTE). KEEP: START's tree
    stays (the record commit adds to it); otherwise the index and the folder are emptied."""
    w = tempfile.mkdtemp(prefix="v6push-")
    git("init", "-q", cwd=w)
    git("fetch", "-q", "--depth", "1", str(remote), start, cwd=w)
    git("checkout", "-q", "--detach", "FETCH_HEAD", cwd=w)
    if keep:
        return w
    git("rm", "-q", "-r", "--cached", "--ignore-unmatch", ".", cwd=w)          # an empty index: the tree is ours alone
    for p in Path(w).iterdir():
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    return w


def _commit_push(w, remote, branch, message, files, expect_tip):
    """Write FILES {path in the tree: bytes or source path} in W, commit, push to BRANCH as a fast-forward of
    EXPECT_TIP (None: the branch must not exist yet). Returns the new commit. A refused push is a failure."""
    for rel, src in files.items():
        dst = Path(w) / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(src, (bytes, bytearray)):
            dst.write_bytes(src)
        else:
            shutil.copyfile(src, dst)
    git("add", "-A", ".", cwd=w)
    git("commit", "-q", "--allow-empty", "-m", message, cwd=w)
    commit = git("rev-parse", "HEAD", cwd=w).stdout.strip()
    if remote_tip(remote, branch) != expect_tip:
        raise SystemExit(f"refused: {branch} is at {remote_tip(remote, branch)}, not {expect_tip}: nothing pushed")
    git("push", "-q", str(remote), f"HEAD:refs/heads/{branch}", cwd=w)
    if remote_tip(remote, branch) != commit:
        raise SystemExit(f"refused: after the push, {branch} is not at {commit}")
    return commit


def record_files(rec, inst_dirs):
    """{path in the record commit's tree: source}: RECORD.json and every done instance's seal/ folder, under
    record_dir(machine)."""
    top = record_dir(rec["machine"])
    files = {f"{top}/{RECORD}": dumps(rec).encode()}
    for r in rec["instances"]:
        if r["status"] != "done":
            continue
        d = Path(inst_dirs[r["instance"]])
        for rel in r["files"]:
            if rel.startswith("seal/"):
                files[f"{top}/{r['instance']}/{rel}"] = d / rel
    return files


def push_record(remote, branch, base, rec, inst_dirs, out):
    """The record commit: record_files, ADDED to BASE's tree, ONE commit above BASE, pushed once. A branch that already
    exists refuses the push (append-only: a second push is refused). OUT: the local record_push.json (commit, branch,
    base), written only after a successful push."""
    out = Path(out)
    if out.exists():
        raise SystemExit(f"refused: {out} exists: the record commit was already pushed")
    files = record_files(rec, inst_dirs)
    tip = remote_tip(remote, branch)
    if tip is not None:                     # the crash window (§2): the same commit is accepted, nothing else
        ok, why = same_record(remote, branch, base, files)
        if not ok:
            raise SystemExit(f"refused: {branch} already exists on the remote and is not this record ({why}): one "
                             f"record commit per machine")
        out.write_text(dumps(dict(commit=tip, branch=branch, base=base, adopted=True, record_sha256=hashlib.sha256(
            dumps(rec).encode()).hexdigest())))
        return tip
    w = _work(remote, base, keep=True)
    try:
        there = [k for k in files if (Path(w) / k).exists()]
        if there:
            raise SystemExit(f"refused: the base already holds {there[:5]}: the record commit only adds files")
        commit = _commit_push(w, remote, branch, f"Campaign v6 record commit of {rec['machine']} ({rec['mode']})",
                              files, None)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    out.write_text(dumps(dict(commit=commit, branch=branch, base=base, record_sha256=hashlib.sha256(
        dumps(rec).encode()).hexdigest())))
    return commit


def blob(src):
    b = src if isinstance(src, (bytes, bytearray)) else Path(src).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(b) + bytes(b)).hexdigest()


def additions(repo, base, tip):
    """(ok, why, {path: blob}) in the git repository REPO holding both commits: TIP's changes against BASE are only
    added files (none of BASE's files deleted, changed, renamed or retyped); the added paths with their blobs."""
    out = git("diff-tree", "-r", "--no-renames", "--no-commit-id", base, tip, cwd=repo).stdout
    added, other = {}, []
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        f = meta.split()
        if f[4] == "A":
            added[path] = f[3]
        else:
            other.append(f"{f[4]} {path}")
    if other:
        return False, f"it does not only add files to its base: {other[:5]}", added
    return True, None, added


def results_appended(repo, base, tip):
    """(ok, why) in REPO holding the results branch: from BASE to TIP it is a line of commits (one parent each, the
    first one's parent BASE), and each commit only adds files to the one before it."""
    chain = git("rev-list", "--parents", "--reverse", f"{base}..{tip}", cwd=repo).stdout.split("\n")
    prev = base
    for line in filter(None, chain):
        c, *parents = line.split()
        if parents != [prev]:
            return False, f"commit {c[:12]} has parents {parents}, not {prev[:12]}: not a line from the base"
        ok, why, _ = additions(repo, prev, c)
        if not ok:
            return False, f"commit {c[:12]}: {why}"
        prev = c
    if prev != tip:
        return False, f"the branch's tip {tip[:12]} does not descend from the base {base[:12]}"
    return True, None


def same_record(remote, branch, base, files):
    """(ok, why): the remote record branch holds exactly one commit above BASE, that commit only adds files to BASE's
    tree, and the files it adds are exactly FILES (same paths, same content). Then it is this machine's record commit,
    pushed before a crash."""
    with tempfile.TemporaryDirectory() as w:
        git("init", "-q", "--bare", cwd=w)
        git("fetch", "-q", "--depth", "2", str(remote), f"refs/heads/{branch}:refs/heads/r", cwd=w)
        parents = git("rev-list", "--parents", "-n", "1", "refs/heads/r", cwd=w).stdout.split()[1:]
        if parents != [base]:
            return False, f"its tip's parents are {parents}, not the base {base}"
        ok, why, added = additions(w, base, "refs/heads/r")
    if not ok:
        return False, why
    want = {k: blob(v) for k, v in files.items()}
    if added != want:
        diff = sorted(set(added) ^ set(want)) + sorted(k for k in set(added) & set(want) if added[k] != want[k])
        return False, f"the files it adds differ from the local record in {diff[:5]}"
    return True, None


def push_results(remote, branch, base, machine, kind, files, out):
    """One publication on the results branch: FILES {path under results_dir(machine): source}, plus
    publications/KIND.json (KIND: stage_d, or the stage), ADDED to the tree of the branch's tip (BASE's tree for the
    first, which starts the branch at BASE); every later one is a fast-forward. A path already in the tree is refused:
    a publication only adds. OUT: the local publication log (appended)."""
    out = Path(out)
    log = json.loads(out.read_text()) if out.exists() else []
    if any(x["kind"] == kind for x in log):
        raise SystemExit(f"refused: the {kind} publication was already pushed")
    tip = remote_tip(remote, branch)
    if (tip is None) != (not log):
        raise SystemExit(f"refused: {branch} is at {tip}, but the local log has {len(log)} publications")
    if log and tip != log[-1]["commit"]:
        raise SystemExit(f"refused: {branch} is at {tip}, not at the last publication {log[-1]['commit']}")
    top = results_dir(machine)
    w = _work(remote, tip or base, keep=True)            # keep the tree: a publication only adds
    try:
        pubs = [x["kind"] for x in log] + [kind]
        manifest = dict(format=PUB_FORMAT, machine=machine, publications=pubs,
                        files={k: sha(v) if not isinstance(v, (bytes, bytearray)) else hashlib.sha256(v).hexdigest()
                               for k, v in files.items()})
        allf = {f"{top}/{k}": v for k, v in files.items()}
        allf[f"{top}/publications/{kind}.json"] = dumps(manifest).encode()
        there = sorted(k for k in allf if (Path(w) / k).exists())
        if there:
            raise SystemExit(f"refused: the {kind} publication would change files already published: {there[:5]}")
        commit = _commit_push(w, remote, branch, f"Campaign v6 {machine}: {kind}", allf, tip)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    log.append(dict(kind=kind, commit=commit, files=len(files)))
    out.write_text(dumps(log))
    return commit


def barrier(remote, branch, record_push, rec, inst_dirs, results_log):
    """The barrier (§2), re-checked at every start: (ok, why). The record branch, fetched by name, is at the pushed
    record commit, one commit above its base, only adding files to it; its RECORD.json is this record; the stage D
    files are pushed (the first
    publication of the results log is stage_d); every stage D file on disk matches its SHA-256 in the record."""
    rp = json.loads(Path(record_push).read_text()) if Path(record_push).exists() else None
    if rp is None:
        return False, "no record commit pushed"
    tip = remote_tip(remote, branch)
    if tip != rp["commit"]:
        return False, f"{branch} is at {tip}, not at the record commit {rp['commit']}"
    with tempfile.TemporaryDirectory() as w:
        git("init", "-q", "--bare", cwd=w)
        git("fetch", "-q", "--depth", "2", str(remote), f"refs/heads/{branch}:refs/heads/r", cwd=w)
        parents = git("rev-list", "--parents", "-n", "1", "refs/heads/r", cwd=w).stdout.split()[1:]
        if parents != [rp["base"]]:
            return False, f"the record commit's parents are {parents}, not its base {rp['base']}"
        ok, why, _ = additions(w, rp["base"], "refs/heads/r")
        if not ok:
            return False, why
        got = git("show", f"refs/heads/r:{record_dir(rec['machine'])}/{RECORD}", cwd=w).stdout
    if got != dumps(rec):
        return False, "the public RECORD.json is not this machine's record"
    log = json.loads(Path(results_log).read_text()) if Path(results_log).exists() else []
    if not log or log[0]["kind"] != "stage_d":
        return False, "the stage D files are not pushed"
    bad = []
    for r in rec["instances"]:
        for rel, h in r["files"].items():
            p = Path(inst_dirs[r["instance"]]) / rel
            if not p.is_file() or sha(p) != h:
                bad.append(f"{r['instance']}/{rel}")
    if bad:
        return False, f"stage D files on disk differ from the record commit: {bad[:5]}"
    return True, None


def public_record(remote, branch, machine):
    """(commit, RECORD.json as a dict, parents) of MACHINE's record branch, or None when not public."""
    tip = remote_tip(remote, branch)
    if tip is None:
        return None
    with tempfile.TemporaryDirectory() as w:
        git("init", "-q", "--bare", cwd=w)
        git("fetch", "-q", "--depth", "2", str(remote), f"refs/heads/{branch}:refs/heads/r", cwd=w)
        rec = json.loads(git("show", f"refs/heads/r:{record_dir(machine)}/{RECORD}", cwd=w).stdout)
        parents = git("rev-list", "--parents", "-n", "1", "refs/heads/r", cwd=w).stdout.split()[1:]
    return tip, rec, parents
