"""Campaign v6, the first end-to-end test: the analysis on real launcher roots (rehearsal 1, run by campaign.py at
5d02acce). Each root's stage D is brought into the v6 shape (stage_d7.py augment D -> V5, then the seal of V5, both
real), published on a local bare remote as a record commit and a results branch (records_v6, real), and analysed
by analysis_v6's per-machine and per-instance code, with the real regeneration (stage_d6.py predict and stage_d7.py
augment, through the Lean kernel) and the real compare_d2.compare. The K0 words are then set against rehearsal 1's
own comparison.json verdicts.

  python -B tests/e2e_analysis_v6.py ROOTS WORK [kernel_build=DIR] [--no-regen]

ROOTS: a folder holding out_K01 .. out_K12 (the evidence branches evidence/combined-rehearsal-Knn, exported).
WORK: an empty folder. kernel_build: the kernel library (campaign.build_kernel); without it one is built in WORK.
--no-regen: the regeneration is skipped (for a machine without Lean); every other step is real.

Pass criterion (exit 0): every instance's stage D files and seal verify; every regeneration is byte-identical (unless
--no-regen); and for every instance with a rehearsal-1 comparison, the v6 K0 word agrees with it: "agrees" ->
held, "refuted" -> refuted, unless v6 classes the instance observed (not v5-eligible) or premise violated (bound (b)),
which is printed with its reason.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import analysis_v6 as AV  # noqa: E402
import records_v6 as RV  # noqa: E402
import rules_v6 as R  # noqa: E402
import sealpush  # noqa: E402

PY = sys.executable


def sh(*a, cwd=None):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"failed: {' '.join(map(str, a))}: {(r.stderr or r.stdout)[-600:]}")
    return r.stdout.strip()


def shape(src, dst):
    """A rehearsal-1 instance folder SRC in the v6 shape at DST: deck, inv, D copied; V5 and seal made here."""
    for f in ("deck.spice",):
        if (src / f).exists():
            shutil.copyfile(src / f, dst / f)
    for sub in ("inv", "D"):
        if (src / sub).is_dir():
            shutil.copytree(src / sub, dst / sub, ignore=shutil.ignore_patterns("lean_build", "pdk", ".spiceinit"))
    tag = src.name.split("_")[0]
    spec = HERE / {"NOT1": "specs/not1.json", "ANDOR3": "specs/andor3.json", "XOR3": "specs/xor3.json"}[tag]
    inv = [f"inverters={dst / 'inv' / 'inverter_gate.json'}"] if (dst / "inv" / "inverter_gate.json").exists() else []
    sh(PY, "-B", HERE / "stage_d7.py", "augment", spec, dst / "D", dst / "V5", *inv, cwd=HERE)
    sh(PY, "-B", HERE / "stage_d.py", "seal", dst / "seal", dst / "V5", cwd=HERE)
    for n in range(4):
        f = src / f"N{n}" / "noisy_record.json"
        if f.exists():
            (dst / f"N{n}").mkdir(exist_ok=True)
            shutil.copyfile(f, dst / f"N{n}" / "noisy_record.json")
    st = json.loads((src / "status.json").read_text())
    (dst / "status.json").write_text(json.dumps(st))


def main(roots, work, *rest):
    roots, work = Path(roots), Path(work)
    kw = dict(a.split("=", 1) for a in rest if "=" in a)
    no_regen = "--no-regen" in rest
    if work.exists() and any(work.iterdir()):
        raise SystemExit(f"{work} is not empty")
    work.mkdir(parents=True, exist_ok=True)
    remote = work / "remote.git"
    sh("git", "init", "-q", "--bare", remote)
    sh("git", "-C", remote, "config", "uploadpack.allowAnySHA1InWant", "true")
    sealpush.install_hook(remote)
    src = work / "base"
    sh("git", "init", "-q", src)
    sh("git", "-C", src, "-c", "user.email=e2e@example.invalid", "-c", "user.name=e2e", "commit", "-q", "--allow-empty",
       "-m", "base")
    base = sh("git", "-C", src, "rev-parse", "HEAD")
    sh("git", "-C", src, "push", "-q", remote, "HEAD:refs/heads/main")
    kb = kw.get("kernel_build")
    if kb is None and not no_regen:
        import campaign
        kb = str(campaign.build_kernel(work / "kernel"))
    rows, machines, bad = [], {}, []
    for out in sorted(roots.glob("out_K*")):
        k = out.name[4:]
        root = work / "v6" / k
        insts, dirs = [], {}
        for d in sorted(p for p in out.iterdir() if p.is_dir() and (p / "D" / "prediction.json").exists()):
            dst = root / d.name
            dst.mkdir(parents=True)
            shape(d, dst)
            p = json.loads((dst / "V5" / "prediction.json").read_text())
            dirs[d.name] = dst
            insts.append(dict(instance=d.name, group=d.name.split("_")[0], seed=int(d.name.split("_")[1]), dir=dst,
                              stage_d_done=True, cause=None, prediction=p))
        if not insts:
            continue
        rb, xb = RV.branches("rehearsal2", k)
        rec = RV.record("rehearsal2", k, base, "e2e", insts)
        RV.push_record(remote, rb, base, rec, dirs, root / "record_push.json")
        files = {f"{x['instance']}/{rel}": dirs[x["instance"]] / rel for x in rec["instances"] for rel in x["files"]}
        RV.push_results(remote, xb, base, k, "stage_d", files, root / "results_log.json")
        runs = {f"{n}/{f.relative_to(dirs[n])}": f for n in dirs for f in sorted(dirs[n].rglob("noisy_record.json"))}
        runs.update({f"{n}/status.json": dirs[n] / "status.json" for n in dirs})
        RV.push_results(remote, xb, base, k, "N0", runs, root / "results_log.json")
        ctx = dict(mode="test", mode_names="rehearsal2", remote=remote, repo=AV.fetch(remote, work / "analysis"),
                   work=work / "analysis", draw=base, times="bare", kernel_build=kb,
                   regenerate=(lambda *a: (True, "skipped (--no-regen)")) if no_regen else AV.regenerate)
        m = AV.machine(ctx, k, list(dirs))
        machines[k] = dict(failed=m["failed"], checks={c: v for c, v in m["checks"].items()},
                           regeneration=m["regeneration"])
        for c in ("one_record", "instances", "files", "regeneration"):
            if not m["checks"][c][0]:
                bad.append(f"{k} {c}: {m['checks'][c][1]}")
        for name, x in m["instances"].items():
            r = AV.instance(x)
            old = out / name / "N0" / "comparison.json"
            ov = json.loads(old.read_text())["verdict"] if old.exists() else None
            row = dict(machine=k, instance=name, eligible_v5=x["row"]["eligible"], eligible_K0=x["row"]["eligible_K0"],
                       room_K3=x["row"]["room_K3"], v6_K0=r["K0"], v6_K3=r["K3"], N0=r["N0"], rehearsal1_C0=ov)
            want = {"agrees": R.HELD, "refuted": R.REFUTED}.get(ov)
            if want and r["K0"] != want and r["K0"] not in (R.OBSERVED, R.PREMISE_VIOLATED):
                bad.append(f"{name}: v6 K0 {r['K0']} against rehearsal 1's {ov}")
            rows.append(row)
    res = dict(machines=machines, instances=rows, problems=bad, regeneration="skipped" if no_regen else "real")
    (work / "E2E_ANALYSIS_V6.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    for r in rows:
        print(f"{r['machine']} {r['instance']:14} v5-eligible={r['eligible_v5']!s:5} K0={r['v6_K0']:32} "
              f"K3={r['v6_K3']:32} rehearsal1={r['rehearsal1_C0']}")
    print("PROBLEMS:" if bad else "E2E PASS", *bad, sep="\n  ")
    return not bad


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(0 if main(*sys.argv[1:]) else 1)
