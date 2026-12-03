"""One instance of the temperature study at one condition: the v6 steps, run through the frozen code, each a
subprocess, with the time and status of every step recorded. Development only, not preregistered.

  tchain.py chain   CFG.json OUT TEMP          stage D at TEMP: deck, inverters, D, v5, seal (campaign.py's argv)
  tchain.py n0      CFG.json OUT TEMP [preset=P.json] [name=N0]
                                               a noiseless training run (controls4.py stagen, round 0) at TEMP,
                                               optionally from a memory preset (arm C; arm A without preset)
  tchain.py readonly CFG.json OUT TEMP preset=P.json [name=B] [passes=1]
                                               arm B: read-only test reads from a memory preset (readonly.py)
  tchain.py check   OUT TEMP                   every deck under OUT carries exactly one `.option temp=TEMP` line
  tchain.py barrier OUT REPO COMMIT RELDIR      the seal at T is public: COMMIT is fetched from REPO's origin by its
                                               hash (so it is on the remote), and every file of OUT/seal is
                                               byte-identical to COMMIT:RELDIR/<file>; writes OUT/BARRIER.json,
                                               exit 1 otherwise. `n0 ... require_barrier=1` refuses to start
                                               unless OUT/BARRIER.json is ok and OUT/seal is unchanged since.

CFG.json: {"spec": "specs/not1.json", "seed": 47121, "freeze": DIR, "noise": DIR, "kit": DIR,
           "kernel_build": DIR, "env_sha256": <the value given to LAYERED_ENV_SHA256>, "seal_log": <40-hex>,
           "seal_branch": <branch>, "lean_bin": DIR, "frozen_at": 27}
FROZEN: when TEMP equals CFG "frozen_at" (27) and no preset is given, the scripts run without the wrapper, exactly as
the campaign ran them. Otherwise every step runs through krwrap.py (temp=TEMP, preset=...), and the step's decks are
then checked (check_decks). A step that fails or times out is recorded as such and stops the chain; nothing is retried
and no simulator option or stop point is changed.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PY = sys.executable
LIMITS = {"deck": 120, "inverters": 3600, "D": 7200, "v5": 600, "seal": 120, "N": 7200}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_cfg(path):
    c = json.loads(Path(path).read_text())
    for k in ("freeze", "noise", "kit", "kernel_build", "lean_bin"):
        c[k] = Path(c[k]).resolve()
    return c


def child_env(c):
    env = dict(os.environ)
    env["PATH"] = str(c["lean_bin"]) + os.pathsep + env.get("PATH", "")
    env["LAYERED_KERNEL_BUILD"] = str(c["kernel_build"])
    if c.get("env_sha256"):
        env["LAYERED_ENV_SHA256"] = c["env_sha256"]
    return env


def run_child(argv, cwd, log, timeout, env):
    """campaign.py's run_child: own session, wait4 CPU, killed at the limit."""
    with Path(log).open("w") as fh:
        p = subprocess.Popen([str(a) for a in argv], cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, env=env,
                             start_new_session=True)
        t0 = time.time()
        try:
            _, status, ru = os.wait4(p.pid, 0) if timeout is None else _wait(p, timeout)
        except TimeoutError:
            os.killpg(p.pid, 9)
            _, status, ru = os.wait4(p.pid, 0)
            return None, round(ru.ru_utime + ru.ru_stime, 1), round(time.time() - t0, 1), True
    return os.waitstatus_to_exitcode(status), round(ru.ru_utime + ru.ru_stime, 1), round(time.time() - t0, 1), False


def _wait(p, timeout):
    t_end = time.time() + timeout
    while True:
        pid, status, ru = os.wait4(p.pid, os.WNOHANG)
        if pid:
            return pid, status, ru
        if time.time() > t_end:
            raise TimeoutError
        time.sleep(0.5)


def wrapped(argv, temp, c, preset=None, log=None):
    """argv = [PY, -B, SCRIPT, ...]: run frozen when temp == frozen_at and no preset, else through krwrap."""
    if float(temp) == float(c["frozen_at"]) and preset is None:
        return argv
    opts = [f"temp={temp}"] + ([f"preset={preset}"] if preset else []) + ([f"log={log}"] if log else [])
    return [PY, "-B", HERE / "krwrap.py", *opts, "--", *argv[2:]]


def record_step(out, name, argv, rc, cpu, wall, timed_out, outputs):
    st_f = Path(out) / "steps.json"
    st = json.loads(st_f.read_text()) if st_f.exists() else {}
    missing = [f for f in outputs if not (Path(out) / f).exists()]
    status = "timeout" if timed_out else ("done" if rc == 0 and not missing else "failed")
    st[name] = dict(argv=[str(a) for a in argv], status=status, rc=rc, cpu_s=cpu, wall_s=wall, ended=now(),
                    missing=missing, outputs={f: sha(Path(out) / f) for f in outputs if (Path(out) / f).exists()})
    st_f.write_text(json.dumps(st, indent=1) + "\n")
    return status


def step(c, out, name, argv, cwd, kind, outputs, temp, preset=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    full = wrapped(argv, temp, c, preset, log=out / "WRAP_LOG.jsonl")
    rc, cpu, wall, to = run_child(full, cwd, out / f"{name}.log", LIMITS[kind], child_env(c))
    status = record_step(out, name, full, rc, cpu, wall, to, outputs)
    print(json.dumps(dict(step=name, status=status, wall_s=wall, cpu_s=cpu, rc=rc)), flush=True)
    return status == "done"


# ------------------------------------------------------------------------------------------------ the deck check

def decks(root):
    """Every SPICE deck that the simulator read under ROOT: input.spice files, deck.spice, *.spice except the
    copied library files (blocks.spice)."""
    return sorted(p for p in Path(root).rglob("*.spice") if p.name != "blocks.spice" and "pdk" not in p.parts)


def check_decks(root, temp):
    t = float(temp)
    rows, bad = [], []
    for p in decks(root):
        lines = re.findall(r"(?m)^\s*\.option[^\n]*\btemp\s*=\s*(\S+)", p.read_text(errors="replace"))
        ok = len(lines) == 1 and float(lines[0]) == t
        rows.append(dict(file=str(p.relative_to(root)), temp_lines=lines, ok=ok))
        if not ok:
            bad.append(rows[-1])
    res = dict(requested=t, decks=len(rows), bad=bad, ok=bool(rows) and not bad)
    (Path(root) / "TEMP_CHECK.json").write_text(json.dumps(dict(res, rows=rows), indent=1) + "\n")
    return res


# ------------------------------------------------------------------------------------------------ the commands

def cmd_chain(cfgp, out, temp):
    c, out = load_cfg(cfgp), Path(out).resolve()
    L = c["freeze"] / "research" / "layered-networks"
    sp, seed, sd = L / c["spec"], c["seed"], L / "stage_d6.py"
    ov = "config_inverter_c5.json"
    kit = c["kit"] / "research" / "circuit" / "inverter" / "instances"
    budget = c["noise"] / "research" / "layered-networks" / "noise4_budget.json"
    inv = [f"inverters={out / 'inv' / 'inverter_gate.json'}"]
    chain = [
        ("deck", [PY, "-B", sd, "deck", sp, out / "deck.spice", f"overlay={ov}"], ["deck.spice"]),
        ("inverters", [PY, "-B", L / "indeck_noise4.py", kit, budget, out / "inv", "--deck", out / "deck.spice",
                       "--seed", seed], ["inv/inverter_gate.json", "inv/SHA256SUMS", "inv/K3_BUDGET.json"]),
        ("D", [PY, "-B", sd, "run", sp, out / "D", seed, f"overlay={ov}", "rule=one-port", *inv],
         ["D/record.json", "D/prediction.json"]),
        ("v5", [PY, "-B", L / "stage_d7.py", "augment", sp, out / "D", out / "V5", *inv], ["V5/prediction.json"]),
        ("seal", [PY, "-B", sd, "seal", out / "seal", out / "V5"], ["seal/SHA256SUMS", "seal/MANIFEST.json"]),
    ]
    for name, argv, outs in chain:
        if name == "inverters" and not json.loads(Path(c["freeze"] / "research/layered-networks/specs" /
                                                       Path(c["spec"]).name).read_text())["front"]:
            continue
        if not step(c, out, name, argv, L, name, outs, temp):
            print(json.dumps(dict(chain="stopped", at=name)))
            break
        if name == "inverters" and not json.loads((out / "inv" / "K3_BUDGET.json").read_text()).get("ok"):
            print(json.dumps(dict(chain="stopped", at=name, why="inv/K3_BUDGET.json not ok (fail closed, as v6)")))
            break
    print(json.dumps(check_decks(out, temp)))


def cmd_barrier(out, repo, commit, reldir):
    out = Path(out).resolve()
    f = subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin", commit], capture_output=True, text=True)
    rows, ok = [], f.returncode == 0
    for p in sorted((out / "seal").iterdir()) if (out / "seal").is_dir() else []:
        g = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{reldir.rstrip('/')}/{p.name}"],
                           capture_output=True)
        same = g.returncode == 0 and g.stdout == p.read_bytes()
        rows.append(dict(file=p.name, sha256=sha(p), published=g.returncode == 0, identical=same))
        ok = ok and same
    ok = ok and bool(rows)
    res = dict(ok=ok, commit=commit, reldir=reldir, fetched=f.returncode == 0, fetch_err=f.stderr.strip()[-300:],
               files=rows, at=now())
    (out / "BARRIER.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res))
    return 0 if ok else 1


def barrier_ok(out):
    b = Path(out) / "BARRIER.json"
    if not b.exists():
        return False, "no BARRIER.json"
    r = json.loads(b.read_text())
    if not r.get("ok"):
        return False, "BARRIER.json not ok"
    for row in r["files"]:
        p = Path(out) / "seal" / row["file"]
        if not p.exists() or sha(p) != row["sha256"]:
            return False, f"seal/{row['file']} changed since the barrier"
    return True, None


def cmd_n0(cfgp, out, temp, *opts):
    c, out = load_cfg(cfgp), Path(out).resolve()
    kw = dict(o.split("=", 1) for o in opts)
    if kw.get("require_barrier") == "1":
        ok, why = barrier_ok(out)
        if not ok:
            print(json.dumps(dict(step=kw.get("name", "N0"), status="refused", why=f"barrier: {why}")))
            return
    name = kw.get("name", "N0")
    preset = str(Path(kw["preset"]).resolve()) if "preset" in kw else None
    N = c["noise"] / "research" / "layered-networks"
    sp = c["freeze"] / "research" / "layered-networks" / c["spec"]
    argv = [PY, "-B", N / "controls4.py", "stagen", sp, out / name, c["seed"], 0, f"seal_log={c['seal_log']}",
            f"seal_branch={c['seal_branch']}", "overlay=config_inverter_c5.json"]
    step(c, out, name, argv, N, "N", [f"{name}/noisy_record.json", f"{name}/trace.digest.json"], temp, preset)
    print(json.dumps(check_decks(out / name, temp)))


def cmd_readonly(cfgp, out, temp, *opts):
    c, out = load_cfg(cfgp), Path(out).resolve()
    kw = dict(o.split("=", 1) for o in opts)
    name = kw.get("name", "B")
    preset = str(Path(kw["preset"]).resolve())
    N = c["noise"] / "research" / "layered-networks"
    sp = c["freeze"] / "research" / "layered-networks" / c["spec"]
    argv = [PY, "-B", HERE / "readonly.py", N, sp, out / name, c["seed"], f"passes={kw.get('passes', 1)}"]
    # readonly.py is not a frozen script: always through krwrap (temp and preset), even at 27
    full = [PY, "-B", HERE / "krwrap.py", f"temp={temp}", f"preset={preset}", f"log={out / name}_WRAP_LOG.jsonl",
            "--", *argv[2:]]
    out.mkdir(parents=True, exist_ok=True)
    rc, cpu, wall, to = run_child(full, N, out / f"{name}.log", LIMITS["N"], child_env(c))
    status = record_step(out, name, full, rc, cpu, wall, to, [f"{name}/readonly_record.json"])
    print(json.dumps(dict(step=name, status=status, wall_s=wall, cpu_s=cpu, rc=rc)))
    print(json.dumps(check_decks(out / name, temp)))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    if cmd == "chain":
        cmd_chain(*a)
    elif cmd == "n0":
        cmd_n0(*a)
    elif cmd == "readonly":
        cmd_readonly(*a)
    elif cmd == "barrier":
        sys.exit(cmd_barrier(*a))
    elif cmd == "check":
        print(json.dumps(check_decks(Path(a[0]), a[1])))
    else:
        print(__doc__)
