"""Checks of PREDICTION.md §10, run once on the analysis machine before analyze_campaign.py.

  check_campaign.py manifest OUT.json                      SHA-256 of every frozen file (written at the freeze)
  check_campaign.py check PUBLISH DRAWCOMMIT DRAW.json EXCLUDED.json FREEZE.json ROOT [EXTRA.json ...]

check: PUBLISH is the full hash of the publishing commit, DRAWCOMMIT the commit that publishes DRAW.json (every
machine starts from it, so its branch must hold exactly its records on top of it). Every machine's record branch
research/order-campaign-<label>-Knn and regeneration branch research/order-campaign-<label>-regen-Knn are fetched.
ROOT is filled with calib/SEED/ and runs/SEED/ of every machine (read from its branch), and ROOT/CHECKS.json gives:
  abort            the exclusion list or the draw cannot be rebuilt identically: nothing is established;
  removed          machines whose instances are removed from the counts, with the reason: frozen files that differ
                   from FREEZE.json; not exactly one calibration record, or more than one run record, or a run record
                   before the calibration record; machine check not passed; regeneration missing or failed;
  not_calibrated   per seed without a published CALIB.json, the cause (machine lost, machine check failed, stopped).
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
          "check_campaign.py", "MACHINE_PROMPT.md", "reference/ref56047.out", "reference/ref56047_race.json"]
SHARED = ["research/layered-networks/session.py", "research/layered-networks/deck.py",
          "research/layered-networks/config.json", "research/circuit/cell.spice", "research/circuit/noise.json",
          "research/circuit/spiceinit.txt"]


def git(*a, check=True):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, check=check)


def frozen_paths():
    return [f"{REL}/{f}" for f in FROZEN] + SHARED


def manifest(ref="HEAD"):
    return {p: hashlib.sha256(git("show", f"{ref}:{p}").stdout).hexdigest() for p in frozen_paths()}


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


def check(publish, draw_commit, draw_path, excl_path, freeze_path, root, extra):
    root = Path(root)
    draw, excl, freeze = (json.loads(Path(p).read_text()) for p in (draw_path, excl_path, freeze_path))
    out = dict(abort=None, removed={}, not_calibrated={})
    parent = git("rev-parse", f"{publish}^").stdout.decode().strip()
    ex = draw_seeds.build_excluded(parent, extra)
    re_draw = draw_seeds.draw(publish, draw["label"], len(draw["seeds"]), ex["seeds"])
    machines = {f"K{j + 1:02d}": re_draw["seeds"][j::len(draw["machines"])] for j in range(len(draw["machines"]))}
    if ex["seeds"] != excl["seeds"] or re_draw["seeds"] != draw["seeds"] or machines != draw["machines"]:
        out["abort"] = "the exclusion list or the draw does not rebuild identically"
    for k, seeds in draw["machines"].items():
        br = f"research/order-campaign-{draw['label']}-{k}"
        if git("fetch", "-q", "origin", br, check=False).returncode != 0:
            out["removed"][k] = "machine lost (no record branch)"
            for s in seeds:
                out["not_calibrated"][str(s)] = "machine lost"
            continue
        ref = f"origin/{br}"
        subj = git("log", "--reverse", "--format=%s", f"{draw_commit}..{ref}").stdout.decode().splitlines()
        cal = [i for i, x in enumerate(subj) if x.endswith(f"{k} calibration record")]
        run = [i for i, x in enumerate(subj) if x.endswith(f"{k} run record")]
        reasons = []
        if git("merge-base", "--is-ancestor", draw_commit, ref, check=False).returncode != 0:
            reasons.append("record branch does not start from the draw commit")
        if len(cal) != 1 or len(run) > 1 or (run and run[0] < cal[0]) or len(subj) != len(cal) + len(run):
            reasons.append(f"records: {subj}")
        tip = {p: hashlib.sha256(git("show", f"{ref}:{p}", check=False).stdout).hexdigest() for p in frozen_paths()}
        bad = [p for p in tip if tip[p] != freeze.get(p)]
        if bad:
            reasons.append(f"frozen files differ: {bad}")
        mc = git("show", f"{ref}:{REL}/machine_check/{k}.json", check=False)
        if mc.returncode != 0 or not json.loads(mc.stdout).get("passed"):
            reasons.append("machine check not passed")
        rbr = f"research/order-campaign-{draw['label']}-regen-{k}"
        if git("fetch", "-q", "origin", rbr, check=False).returncode != 0:
            reasons.append("regeneration missing")
        else:
            rg = git("show", f"origin/{rbr}:{REL}/regen/{k}.json", check=False)
            if rg.returncode != 0 or not json.loads(rg.stdout).get("passed"):
                reasons.append("regeneration failed")
        if reasons:
            out["removed"][k] = "; ".join(reasons)
        for s in seeds:
            if not extract(ref, f"calib/{s}", root):
                out["not_calibrated"][str(s)] = "machine check failed" if "machine check not passed" in reasons \
                    else "no published calibration (machine stopped)"
            extract(ref, f"runs/{s}", root)
    out["removed_seeds"] = sorted(s for k in out["removed"] for s in draw["machines"][k])
    (root / "CHECKS.json").write_text(json.dumps(out, indent=1))
    print("CHECKS", "ABORT: " + out["abort"] if out["abort"] else "ok", "removed:", out["removed"], flush=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "manifest":
        Path(sys.argv[2]).write_text(json.dumps(manifest(), indent=1))
    elif sys.argv[1] == "check":
        check(*sys.argv[2:8], sys.argv[8:])
