"""Stage D of one v6 instance at one condition (temperature, process corner), through the frozen v6 steps.
Development only, not preregistered.

  condchain.py cfg   INSTANCE WORK CFG.json      the instance's configuration, from the v6 evidence branches
  condchain.py chain CFG.json OUT TEMP CORNER    deck, inverters, D, v5, seal at (TEMP, CORNER)
  condchain.py check OUT TEMP CORNER             every deck under OUT carries one `.option temp=TEMP` line and one
                                                 `.lib ... <CORNER>_mm` line (writes OUT/COND_CHECK.json)

`chain` is research/temperature-study/tchain.py's `chain` (imported, unchanged: campaign.py's argv for every step,
its limits, its records in OUT/steps.json, a failed step stops the chain and nothing is retried), with two
replacements in this process only: each step runs through ext/condwrap.py (temp and corner) instead of krwrap.py,
except at 27 °C and corner tt, where the frozen scripts run unwrapped as the campaign ran them; and the deck check
covers the corner as well as the temperature.

WORK holds the frozen trees as research/temperature-study/RUNBOOK_2.sh sets them up: WORK/freeze (08a14148),
WORK/noise (458bc7a6), WORK/kit (d599300d), each with the SKY130 models at 1232782c in research/circuit/pdk;
WORK/kernel_build (campaign.build_kernel); WORK/lean/lean-4.35.0-linux/bin.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "research" / "temperature-study"))
import tchain  # noqa: E402

PY = sys.executable
STATE = dict(corner="tt")
LIB = re.compile(r'(?m)^\s*\.lib\s+"pdk/models/sky130\.lib\.spice"\s+(\S+)\s*$')


def wrapped(argv, temp, c, preset=None, log=None):
    assert preset is None, "condchain runs no preset"
    if float(temp) == float(c["frozen_at"]) and STATE["corner"] == "tt":
        return argv
    opts = [f"temp={temp}", f"corner={STATE['corner']}"] + ([f"log={log}"] if log else [])
    return [PY, "-B", HERE / "condwrap.py", *opts, "--", *argv[2:]]


def check_decks(root, temp):
    t, want = float(temp), f"{STATE['corner']}_mm"
    rows, bad = [], []
    for p in tchain.decks(root):
        text = p.read_text(errors="replace")
        temps = re.findall(r"(?m)^\s*\.option[^\n]*\btemp\s*=\s*(\S+)", text)
        libs = LIB.findall(text)
        ok = len(temps) == 1 and float(temps[0]) == t and libs == [want]
        rows.append(dict(file=str(p.relative_to(root)), temp_lines=temps, lib_lines=libs, ok=ok))
        if not ok:
            bad.append(rows[-1])
    res = dict(requested_temp=t, requested_section=want, decks=len(rows), bad=bad, ok=bool(rows) and not bad)
    (Path(root) / "COND_CHECK.json").write_text(json.dumps(dict(res, rows=rows), indent=1) + "\n")
    return res


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True, text=True).stdout


def ensure(branch):
    ref = f"refs/remotes/origin/{branch}"
    if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", ref], capture_output=True).returncode:
        git("fetch", "-q", "--depth", "1", "origin", f"{branch}:{ref}")
    return f"origin/{branch}"


def cmd_cfg(inst, work, outp):
    """RUNBOOK_2.sh's cfg.json: spec, seed, trees, and the v6 values (env_sha256, seal_log, seal_branch)."""
    work = Path(work).resolve()
    a = ensure("evidence/campaign-v6-analysis")
    res = json.loads(git("show", f"{a}:research/layered-networks/campaign-v6/analysis/RESULTS.json"))
    m = res["instances"][inst]["machine"]
    r = ensure(f"evidence/campaign-v6-{m}")
    pub = f"research/layered-networks/campaign-v6/results/{m}/{inst}"
    argv = json.loads(git("show", f"{r}:{pub}/status/N0.json"))["steps"]["N0"]["argv"]
    kw = dict(x.split("=", 1) for x in argv if x.startswith(("seal_log=", "seal_branch=")))
    env = json.loads(git("show", f"{r}:{pub}/V5/prediction.json"))["env_sha256"]
    tag, seed = inst.split("_")
    cfg = dict(spec=f"specs/{tag.lower()}.json", seed=int(seed), freeze=str(work / "freeze"),
               noise=str(work / "noise"), kit=str(work / "kit"), kernel_build=str(work / "kernel_build"),
               env_sha256=env, seal_log=kw["seal_log"], seal_branch=kw["seal_branch"],
               lean_bin=str(work / "lean" / "lean-4.35.0-linux" / "bin"), frozen_at=27, machine=m, instance=inst)
    Path(outp).write_text(json.dumps(cfg, indent=1) + "\n")
    print(json.dumps(cfg))


def main(argv):
    if not argv or argv[0] not in ("cfg", "chain", "check"):
        print(__doc__)
        return 2
    cmd, *a = argv
    if cmd == "cfg":
        cmd_cfg(*a)
        return 0
    if cmd == "chain":
        cfgp, out, temp, corner = a
    else:
        out, temp, corner = a
    if corner not in ("tt", "ss", "ff", "sf", "fs"):
        print("corner must be one of tt, ss, ff, sf, fs")
        return 2
    STATE["corner"] = corner
    tchain.wrapped = wrapped
    tchain.check_decks = check_decks
    if cmd == "chain":
        tchain.cmd_chain(cfgp, out, temp)
        steps = json.loads((Path(out) / "steps.json").read_text()) if (Path(out) / "steps.json").exists() else {}
        done = all(steps.get(n, {}).get("status") == "done" for n in ("deck", "D", "v5", "seal"))
        return 0 if done and check_decks(out, temp)["ok"] else 1
    res = check_decks(out, temp)
    print(json.dumps(res))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
