"""Checks of PREDICTION.md §10, run once on the analysis machine before analyze_campaign.py.

  check_campaign.py manifest OUT.json [REF]
      SHA-256 of every frozen file and of the text of PREDICTION.md (bytes up to the line that begins
      "## Appendix A"), at REF (default HEAD). Written as research/order-campaign/FREEZE.json in the freeze commit.
  check_campaign.py check LABEL FREEZE PUBLISH DRAW CUTOFF ROOT [--local-test]
      FREEZE, PUBLISH, DRAW, CUTOFF: full hashes of the freeze commit, the publishing commit (adds only
      EXCLUDED_<LABEL>.json), the draw commit (adds only DRAW_<LABEL>.json) and the cutoff commit (adds only
      CUTOFF_<LABEL>.json). Every input is read from git. ROOT must be empty or absent; it is filled with calib/SEED/
      and runs/SEED/ of every machine, read at its cutoff commit, and ROOT/CHECKS.json.

CHECKS.json:
  abort            a global check failed (nothing is established): FREEZE.json does not match the freeze commit;
                   the publishing, draw or cutoff commit does not have its parent or does not add exactly its file;
                   the commits between F and P are not exactly the rehearsals' publishing and draw pairs, the k-th
                   pair being the k-th rehearsal's (none before the first rehearsal, one before rehearsal2, at least
                   one before the campaign);
                   the frozen files or the prediction text at the publishing commit differ from FREEZE.json; the
                   exclusion list or the draw does not rebuild identically; the draw's size is not the label's;
  removed          machines whose instances are removed from the counts, with the reason: at its cutoff commit, its
                   branch does not start from the draw commit, does not hold exactly one calibration record and at
                   most one run record in that order and nothing else, has frozen files that differ, or its machine
                   check did not pass, or its last machine check at restart did not pass (earlier failed restart
                   checks followed by a passed one are reported only); its regeneration is missing, is not of that
                   commit, or failed;
  lost             machines with no record branch at the cutoff;
  not_calibrated   per seed without a published CALIB.json, the cause;
  exposed          runs reported as not completed whose regeneration replay completed with a refuting class;
  draw             the draw verified from git (commit, seeds, machines): the analysis takes the seeds from here only.
A regeneration whose commit is dated more than 3 hours after the cutoff commit counts as missing.
A removed machine's runs are still read: any refutation they hold is kept by the analysis.
"""
import hashlib
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import draw_seeds

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REL = "research/order-campaign"
FROZEN = ["ordeck.py", "ordrive.py", "shim.c", "verify_blind.py", "calib_order.py", "run_instance.py",
          "analyze_campaign.py", "draw_seeds.py", "machine_check.py", "run_machine.py", "regen_machine.py",
          "check_campaign.py", "cutoff.py", "MACHINE_PROMPT.md", "reference/ref56047.out",
          "reference/ref56047_race.json"]
SHARED = ["research/layered-networks/session.py", "research/layered-networks/deck.py",
          "research/layered-networks/config.json", "research/circuit/cell.spice", "research/circuit/blocks.spice", "research/circuit/noise.json",
          "research/circuit/spiceinit.txt"]
SIZES = {"campaign": (45, 15), "rehearsal": (15, 15), "rehearsal2": (15, 15)}
REHEARSALS_BEFORE = {"rehearsal": 0, "rehearsal2": 1, "campaign": None}   # None: at least one
LOCAL_TEST = {"test": (1, 1)}   # accepted only with --local-test (development tests on a local copy)


def git(*a, check=True):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, check=check)


def blob(ref, path):
    p = git("show", f"{ref}:{path}", check=False)
    return p.stdout if p.returncode == 0 else None


def text_part(b):
    i = b.find(b"\n## Appendix A")
    return b if i < 0 else b[:i + 1]


def manifest(ref="HEAD"):
    out = {p: hashlib.sha256(blob(ref, p) or b"").hexdigest() for p in [f"{REL}/{f}" for f in FROZEN] + SHARED}
    out[f"{REL}/PREDICTION.md#text"] = hashlib.sha256(text_part(blob(ref, f"{REL}/PREDICTION.md") or b"")).hexdigest()
    return out


def parent_and_added(c):
    parent = git("rev-parse", f"{c}^").stdout.decode().strip()
    diff = git("diff", "--name-status", parent, c).stdout.decode().split("\n")
    return parent, [l for l in diff if l]


def extract(ref, rel, dest):
    p = git("archive", ref, f"{REL}/{rel}", check=False)
    if p.returncode != 0:
        return False
    with tarfile.open(fileobj=io.BytesIO(p.stdout)) as t:
        for m in t.getmembers():
            if m.isfile():
                out = dest / Path(m.name).relative_to(REL)
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(t.extractfile(m).read())
    return True


def line_check(freeze, publish, label):
    """The commits from F (excluded) to P's parent (included) must be rehearsal publishing/draw pairs, one after the
    other, each adding exactly its one file, the first one's parent being F; their number fixed by the label."""
    errors = []
    pp = git("rev-parse", f"{publish}^").stdout.decode().strip()
    if git("merge-base", "--is-ancestor", freeze, publish, check=False).returncode != 0:
        return ["the publishing commit does not descend from the freeze commit"]
    commits = git("rev-list", "--reverse", f"{freeze}..{pp}").stdout.decode().split()
    prev, pairs = freeze, []
    for i, c in enumerate(commits):
        par, changes = parent_and_added(c)
        kind = "EXCLUDED" if i % 2 == 0 else "DRAW"
        k = i // 2 + 1                      # the k-th pair is the k-th rehearsal: REHEARSAL, then REHEARSAL2, ...
        ok = changes == [f"A\t{REL}/{kind}_REHEARSAL{'' if k == 1 else k}.json"]
        if par != prev or not ok:
            errors.append(f"commit {c[:12]} on the line between F and P: parent {par[:12]}, changes {changes}")
        if kind == "DRAW":
            pairs.append(c)
        prev = c
    if len(commits) % 2:
        errors.append("the line between F and P ends with a rehearsal publishing commit without its draw commit")
    need = REHEARSALS_BEFORE.get(label, 0)
    if (need is None and not pairs) or (need is not None and len(pairs) != need):
        errors.append(f"{len(pairs)} rehearsal(s) between F and P for label {label}")
    return errors


def check(label, freeze, publish, draw_c, cutoff_c, root, local_test=False):
    root = Path(root)
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"{root} is not empty")
    root.mkdir(parents=True, exist_ok=True)
    L = label.upper()
    # a fresh session's clone can be shallow: make it complete, and fetch the freeze line and the cutoff commit
    if git("rev-parse", "--is-shallow-repository").stdout.decode().strip() == "true":
        git("fetch", "-q", "--unshallow", "origin")
    git("fetch", "-q", "origin", "+refs/heads/research/order-campaign-freeze:refs/remotes/origin/research/order-campaign-freeze",
        check=False)
    pub8 = publish[:8]
    cb = f"research/order-campaign-{label}-{pub8}-cutoff"
    git("fetch", "-q", "origin", f"+refs/heads/{cb}:refs/remotes/origin/{cb}", check=False)
    out = dict(abort=[], removed={}, lost=[], not_calibrated={}, exposed=[], restart_check_failures={},
               barrier_restorations={})
    fz = json.loads(blob(freeze, f"{REL}/FREEZE.json") or b"{}")
    if fz != manifest(freeze):
        out["abort"].append("FREEZE.json does not match the freeze commit")
    for c, par, name in ((publish, None, f"EXCLUDED_{L}.json"), (draw_c, publish, f"DRAW_{L}.json"),
                         (cutoff_c, draw_c, f"CUTOFF_{L}.json")):
        p, changes = parent_and_added(c)
        if (par is not None and p != par) or changes != [f"A\t{REL}/{name}"]:
            out["abort"].append(f"commit {c[:12]}: parent {p[:12]}, changes {changes}")
    out["abort"] += line_check(freeze, publish, label if label in REHEARSALS_BEFORE else "rehearsal")
    if manifest(publish) != fz:
        out["abort"].append("frozen files or prediction text at the publishing commit differ from FREEZE.json")
    excl = json.loads(blob(publish, f"{REL}/EXCLUDED_{L}.json") or b"{}")
    draw = json.loads(blob(draw_c, f"{REL}/DRAW_{L}.json") or b"{}")
    cut = json.loads(blob(cutoff_c, f"{REL}/CUTOFF_{L}.json") or b"{}")
    ex = draw_seeds.build_excluded(git("rev-parse", f"{publish}^").stdout.decode().strip(), [])
    if ex["seeds"] != excl.get("seeds"):
        out["abort"].append("the exclusion list does not rebuild identically")
    n, m = (dict(SIZES, **LOCAL_TEST) if local_test else SIZES).get(label, (None, None))
    if (len(draw.get("seeds", [])), len(draw.get("machines", {}))) != (n, m):
        out["abort"].append(f"draw size {len(draw.get('seeds', []))}/{len(draw.get('machines', {}))}, expected {n}/{m}")
    else:
        re_draw = draw_seeds.draw(publish, label, n, ex["seeds"])
        if re_draw["seeds"] != draw["seeds"] or draw["machines"] != {f"K{j + 1:02d}": re_draw["seeds"][j::m]
                                                                       for j in range(m)}:
            out["abort"].append("the draw does not rebuild identically")
    if git("rev-parse", f"origin/{cb}", check=False).stdout.decode().strip() != cutoff_c:
        out["abort"].append(f"the tip of {cb} is not the cutoff commit")
    if cut.get("draw_commit") != draw_c:
        out["abort"].append("the cutoff is not of this draw commit")
    for k, seeds in draw.get("machines", {}).items():
        ref = cut.get("tips", {}).get(k)
        if ref is None:
            out["lost"].append(k)
            for s in seeds:
                out["not_calibrated"][str(s)] = "machine lost"
            continue
        mb = f"research/order-campaign-{label}-{pub8}-{k}"
        git("fetch", "-q", "origin", f"+refs/heads/{mb}:refs/remotes/origin/{mb}", check=False)
        reasons = []
        if git("merge-base", "--is-ancestor", draw_c, ref, check=False).returncode != 0:
            reasons.append("record branch does not start from the draw commit")
        subj = git("log", "--reverse", "--format=%s", f"{draw_c}..{ref}").stdout.decode().splitlines()
        cal = [i for i, x in enumerate(subj) if x == f"Race-order campaign ({label}): {k} calibration record"]
        run = [i for i, x in enumerate(subj) if x == f"Race-order campaign ({label}): {k} run record"]
        if len(cal) != 1 or len(run) > 1 or (run and run[0] < cal[0]) or len(subj) != len(cal) + len(run):
            reasons.append(f"records: {subj}")
        bad = [p for p, h in manifest(ref).items() if h != fz.get(p)]
        if bad:
            reasons.append(f"frozen files differ: {bad}")
        mc = blob(ref, f"{REL}/machine_check/{k}.json")
        if mc is None or not json.loads(mc).get("passed"):
            reasons.append("machine check not passed")
        restarts = [f for f in git("ls-tree", "--name-only", ref, f"{REL}/machine_log/").stdout.decode().split()
                    if Path(f).name.startswith(f"{k}.check_")]
        passed = [bool(json.loads(blob(ref, f) or b"{}").get("passed")) for f in sorted(restarts)]
        if passed and not passed[-1]:      # a failed host computes nothing; only a failure not followed by a pass
            reasons.append("its last machine check at restart did not pass")   # (a later checked host) removes
        elif not all(passed):
            out["restart_check_failures"][k] = [Path(f).name for f, ok in zip(sorted(restarts), passed) if not ok]
        log = (blob(ref, f"{REL}/machine_log/{k}.txt") or b"").decode(errors="replace").splitlines()
        if [l for l in log if "BARRIER" in l]:    # a calibration restored by the barrier: reported (§11 stop rule)
            out["barrier_restorations"][k] = [l for l in log if "BARRIER" in l]
        rbr = f"research/order-campaign-{label}-{pub8}-regen-{k}"
        if git("fetch", "-q", "origin", f"+refs/heads/{rbr}:refs/remotes/origin/{rbr}", check=False).returncode != 0:
            reasons.append("regeneration missing")
        else:
            rg = blob(f"origin/{rbr}", f"{REL}/regen/{k}.json")
            rg = json.loads(rg) if rg else {}
            late = int(git("log", "-1", "--format=%ct", f"origin/{rbr}").stdout) - \
                int(git("log", "-1", "--format=%ct", cutoff_c).stdout) > 3 * 3600
            rsub = git("log", "--format=%s", f"{draw_c}..origin/{rbr}").stdout.decode().splitlines()
            rbad = [p for p, h in manifest(f"origin/{rbr}").items() if h != fz.get(p)]
            if late:
                reasons.append("regeneration pushed more than 3 hours after the cutoff commit (missing)")
            elif git("merge-base", "--is-ancestor", draw_c, f"origin/{rbr}", check=False).returncode != 0 or \
                    rsub != [f"Race-order campaign ({label}): {k} regeneration"]:
                reasons.append(f"regeneration branch is not one regeneration commit on the draw commit: {rsub}")
            elif rbad:
                reasons.append(f"regeneration made with frozen files that differ: {rbad}")
            elif rg.get("record") != ref:
                reasons.append("regeneration missing or not of the cutoff commit")
            elif not rg.get("passed"):
                reasons.append("regeneration failed")
            out["exposed"] += rg.get("exposed", [])
        if reasons:
            out["removed"][k] = "; ".join(reasons)
        for s in seeds:
            if not extract(ref, f"calib/{s}", root):
                out["not_calibrated"][str(s)] = "machine check failed" if "machine check not passed" in reasons \
                    else "no published calibration (machine stopped)"
            extract(ref, f"runs/{s}", root)
    out["abort"] = "; ".join(out["abort"]) or None
    out["removed_seeds"] = sorted(s for k in out["removed"] for s in draw["machines"][k])
    out["draw"] = dict(commit=draw_c, file=f"DRAW_{L}.json", seeds=draw.get("seeds", []),
                       machines=draw.get("machines", {}))      # the analysis takes the drawn seeds from here only
    (root / "CHECKS.json").write_text(json.dumps(out, indent=1))
    print("CHECKS", "ABORT: " + out["abort"] if out["abort"] else "ok", "removed:", out["removed"], "lost:", out["lost"],
          "exposed:", out["exposed"], flush=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "manifest":
        Path(sys.argv[2]).write_text(json.dumps(manifest(sys.argv[3] if len(sys.argv) > 3 else "HEAD"), indent=1) + "\n")
    elif sys.argv[1] == "check":
        check(*sys.argv[2:8], local_test="--local-test" in sys.argv[8:])
