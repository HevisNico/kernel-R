"""Campaign v6: set up the real complete pass before the freeze (the test strategy's step a). It runs nothing itself:
it builds a local bare remote standing for GitHub, a development "freeze" commit and its draw, the plans of the chosen
machines and a test template, and prints the commands to run on the environment with ngspice, Lean and SKY130. Development seeds only: every seed it
draws must join the exclusion list of rehearsal 2.

  python -B tests/devpass_v6.py WORK [machines=K06,K12,K13] [extra_excluded=FILE]

- the remote: WORK/remote.git, with sealpush's post-receive hook (the push times the analysis reads, times=bare);
- the freeze stand-in: one commit holding campaign-v6/PREDICTION.md (this tree's), campaign-v6/FREEZE_V6.json (the
  text's SHA-256 up to the Appendix B heading) and the exclusion list (EXCLUDED.json's seeds, rehearsal 1's draw
  seeds with 10 S + 0..3, and FILE's integers, one per line); its hash seeds the draw (rehearsal2 sizes and label);
- the draw-result commit (DRAW_REHEARSAL2.json), the base of every record and results branch;
- WORK/plans/PLAN_Knn.json, and WORK/template_test.json: campaign_template_v6.json with remote = WORK/remote.git.
U (A.10) runs at the end, once every machine's record commit is public. A partial test pass names its machines:
`campaign.py u test ... machines=K06,K12,K13` checks those machines' records only and designates from their seeds,
as the analysis does with the same machines= (test mode only; the campaign always requires all 15 records).
Under the 15-machine split (A.7): K13 holds the zero-noise case and the first XOR3 seed; K06 holds the 6th NOT1 and
the 24th XOR3 seeds (D4); K12 holds the 6th ANDOR3 and the 30th XOR3 seeds (D4). The three machines together run every
kind of step of every group.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import draw_v6 as D  # noqa: E402
import sealpush  # noqa: E402


def sh(*a, cwd=None):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"failed: {' '.join(map(str, a))}: {(r.stderr or r.stdout)[-400:]}")
    return r.stdout.strip()


def rehearsal1_seeds():
    """Rehearsal 1's drawn seeds, from evidence/combined-rehearsal-draw-result (fetched by name)."""
    top = HERE.parent.parent
    sh("git", "-C", top, "fetch", "-q", "origin", "evidence/combined-rehearsal-draw-result")
    d = json.loads(sh("git", "-C", top, "show", "FETCH_HEAD:DRAW.json"))
    return sorted(s for v in d["groups"].values() for s in v)


def main(work, *rest):
    kw = dict(a.split("=", 1) for a in rest)
    machines = kw.get("machines", "K06,K12,K13").split(",")
    work = Path(work).resolve()
    if work.exists() and any(work.iterdir()):
        raise SystemExit(f"{work} is not empty")
    work.mkdir(parents=True, exist_ok=True)
    remote = work / "remote.git"
    sh("git", "init", "-q", "--bare", remote)
    sh("git", "-C", remote, "config", "uploadpack.allowAnySHA1InWant", "true")
    sealpush.install_hook(remote)
    src = work / "src"
    sh("git", "init", "-q", src)
    ex = set(json.loads((HERE / "EXCLUDED.json").read_text())["seeds"])
    for s in rehearsal1_seeds():
        ex |= {s} | {10 * s + j for j in range(4)}
    if kw.get("extra_excluded"):
        ex |= {int(x) for x in Path(kw["extra_excluded"]).read_text().split()}
    exb = D.canon(dict(format=D.EXCLUDED_FORMAT, seeds=sorted(ex)))
    text = (HERE / "campaign-v6" / "PREDICTION.md").read_bytes()
    lines = text.split(b"\n")
    k = [i for i, ln in enumerate(lines) if ln.startswith(b"## Appendix B")]
    assert len(k) == 1, "the text must have one Appendix B heading"
    head = b"\n".join(lines[:k[0]]) + b"\n"
    L = src / "research" / "layered-networks" / "campaign-v6"
    L.mkdir(parents=True)
    (L / "PREDICTION.md").write_bytes(text)
    (L / "FREEZE_V6.json").write_text(json.dumps(dict(prediction_text_sha256=hashlib.sha256(head).hexdigest(),
                                                      what="development pass stand-in, not the freeze"), indent=1) + "\n")
    (src / D.EXCLUDED_PATH["rehearsal2"]).write_bytes(exb)
    git = lambda *a: sh("git", "-C", src, "-c", "user.email=none", "-c", "user.name=devpass", *a)
    git("add", ".")
    git("commit", "-q", "-m", "campaign v6 development pass: freeze stand-in")
    freeze = git("rev-parse", "HEAD")
    draw = D.draw("rehearsal2", freeze, exb)
    (src / D.DRAW_PATH["rehearsal2"]).write_bytes(D.canon(draw))
    git("add", ".")
    git("commit", "-q", "-m", "campaign v6 development pass: draw result")
    base = git("rev-parse", "HEAD")
    git("push", "-q", str(remote), "HEAD:refs/heads/main")
    t = json.loads((HERE / "campaign_template_v6.json").read_text())
    t.update(remote=str(remote))
    (work / "template_test.json").write_text(json.dumps(t, indent=1, sort_keys=True) + "\n")
    for m, p in D.plans(draw, t, base, machines).items():
        (work / "plans").mkdir(exist_ok=True)
        (work / "plans" / f"PLAN_{m}.json").write_text(json.dumps(p, indent=1, sort_keys=True) + "\n")
    used = sorted(s for m in machines for v in draw["machines"][m].values() for s in v["seeds"])
    (work / "DEV_SEEDS_USED.txt").write_text("".join(f"{s}\n" for s in used))
    info = dict(remote=str(remote), freeze=freeze, draw=base, machines={m: draw["machines"][m] for m in machines},
                zero_noise_case=draw["zero_noise_case"], dev_seeds_used=used)
    (work / "DEVPASS.json").write_text(json.dumps(info, indent=1, sort_keys=True) + "\n")
    print(json.dumps(info, indent=1, sort_keys=True))
    print("\nRun each machine (the same host is fine, one OUTROOT each), from research/layered-networks:")
    for m in machines:
        print(f"  python -B campaign.py run test {work}/template_test.json {work}/plans/PLAN_{m}.json {work}/out_{m} "
              f"chaincheck=<the published XOR3_88529 folder of rehearsal 1>")
    ms = ",".join(machines)
    print(f"\nThen U, once every listed machine's run is DONE, on any one of them (here the first):\n"
          f"  python -B campaign.py u test {work}/template_test.json {work}/plans/PLAN_{machines[0]}.json "
          f"{work}/out_{machines[0]} chaincheck=<the published XOR3_88529 folder of rehearsal 1> machines={ms}")
    print(f"\nThen the analysis:\n  python -B analysis_v6.py test {remote} {work}/analysis {work}/RESULTS.json "
          f"seed={freeze} draw={base} freeze={freeze} times=bare machines={','.join(machines)}")
    shutil.rmtree(src / ".git" / "hooks", ignore_errors=True)
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(0 if main(*sys.argv[1:]) else 1)
