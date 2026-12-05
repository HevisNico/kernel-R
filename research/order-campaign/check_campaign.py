"""Checks of PREDICTION.md §10, run once on the analysis machine before analyze_campaign.py.

  check_campaign.py manifest OUT.json [REF]
      SHA-256 of every frozen file and of the text of PREDICTION.md (bytes up to the line that begins
      "## Appendix A"), at REF (default HEAD). Written as research/order-campaign/FREEZE.json in the freeze commit.
  check_campaign.py check LABEL FREEZE PUBLISH DRAW CUTOFF ROOT
      FREEZE, PUBLISH, DRAW, CUTOFF: full hashes of the freeze commit, the publishing commit (adds only
      EXCLUDED_<LABEL>.json), the draw commit (adds only DRAW_<LABEL>.json) and the cutoff commit (adds only
      CUTOFF_<LABEL>.json). Every input is read from git. ROOT must be empty or absent; it is filled with calib/SEED/
      and runs/SEED/ of every machine, read at its cutoff commit, and ROOT/CHECKS.json.

CHECKS.json:
  abort            a global check failed (nothing is established): FREEZE.json does not match the freeze commit;
                   the publishing, draw or cutoff commit does not have its parent or does not add exactly its file;
                   the frozen files or the prediction text at the publishing commit differ from FREEZE.json; the
                   exclusion list or the draw does not rebuild identically; the draw's size is not the label's;
  removed          machines whose instances are removed from the counts, with the reason: at its cutoff commit, its
                   branch does not start from the draw commit, does not hold exactly one calibration record and at
                   most one run record in that order and nothing else, has frozen files that differ, or its machine
                   check did not pass; its regeneration is missing, is not of that commit, or failed;
  lost             machines with no record branch at the cutoff;
  not_calibrated   per seed without a published CALIB.json, the cause;
  exposed          runs reported as not completed whose regeneration replay completed with a refuting class.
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
          "research/layered-networks/config.json", "research/circuit/cell.spice", "research/circuit/noise.json",
          "research/circuit/spiceinit.txt"]
SIZES = {"campaign": (45, 15), "rehearsal": (5, 5), "rehearsal2": (5, 5), "test": (1, 1)}   # "test": local tests only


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


def check(label, freeze, publish, draw_c, cutoff_c, root):
    root = Path(root)
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"{root} is not empty")
    root.mkdir(parents=True, exist_ok=True)
    L = label.upper()
    git("fetch", "-q", "origin", f"research/order-campaign-{label}-cutoff", check=False)
    out = dict(abort=[], removed={}, lost=[], not_calibrated={}, exposed=[])
    fz = json.loads(blob(freeze, f"{REL}/FREEZE.json") or b"{}")
    if fz != manifest(freeze):
        out["abort"].append("FREEZE.json does not match the freeze commit")
    for c, par, name in ((publish, None, f"EXCLUDED_{L}.json"), (draw_c, publish, f"DRAW_{L}.json"),
                         (cutoff_c, draw_c, f"CUTOFF_{L}.json")):
        p, changes = parent_and_added(c)
        if (par is not None and p != par) or changes != [f"A\t{REL}/{name}"]:
            out["abort"].append(f"commit {c[:12]}: parent {p[:12]}, changes {changes}")
    if manifest(publish) != fz:
        out["abort"].append("frozen files or prediction text at the publishing commit differ from FREEZE.json")
    excl = json.loads(blob(publish, f"{REL}/EXCLUDED_{L}.json") or b"{}")
    draw = json.loads(blob(draw_c, f"{REL}/DRAW_{L}.json") or b"{}")
    cut = json.loads(blob(cutoff_c, f"{REL}/CUTOFF_{L}.json") or b"{}")
    ex = draw_seeds.build_excluded(git("rev-parse", f"{publish}^").stdout.decode().strip(), [])
    if ex["seeds"] != excl.get("seeds"):
        out["abort"].append("the exclusion list does not rebuild identically")
    n, m = SIZES.get(label, (None, None))
    if (len(draw.get("seeds", [])), len(draw.get("machines", {}))) != (n, m):
        out["abort"].append(f"draw size {len(draw.get('seeds', []))}/{len(draw.get('machines', {}))}, expected {n}/{m}")
    else:
        re_draw = draw_seeds.draw(publish, label, n, ex["seeds"])
        if re_draw["seeds"] != draw["seeds"] or draw["machines"] != {f"K{j + 1:02d}": re_draw["seeds"][j::m]
                                                                       for j in range(m)}:
            out["abort"].append("the draw does not rebuild identically")
    if cut.get("draw_commit") != draw_c:
        out["abort"].append("the cutoff is not of this draw commit")
    for k, seeds in draw.get("machines", {}).items():
        ref = cut.get("tips", {}).get(k)
        if ref is None:
            out["lost"].append(k)
            for s in seeds:
                out["not_calibrated"][str(s)] = "machine lost"
            continue
        git("fetch", "-q", "origin", f"research/order-campaign-{label}-{k}", check=False)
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
        rbr = f"research/order-campaign-{label}-regen-{k}"
        if git("fetch", "-q", "origin", rbr, check=False).returncode != 0:
            reasons.append("regeneration missing")
        else:
            rg = blob(f"origin/{rbr}", f"{REL}/regen/{k}.json")
            rg = json.loads(rg) if rg else {}
            if rg.get("record") != ref:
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
    (root / "CHECKS.json").write_text(json.dumps(out, indent=1))
    print("CHECKS", "ABORT: " + out["abort"] if out["abort"] else "ok", "removed:", out["removed"], "lost:", out["lost"],
          "exposed:", out["exposed"], flush=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "manifest":
        Path(sys.argv[2]).write_text(json.dumps(manifest(sys.argv[3] if len(sys.argv) > 3 else "HEAD"), indent=1) + "\n")
    elif sys.argv[1] == "check":
        check(*sys.argv[2:8])
