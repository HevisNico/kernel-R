"""Worker side: run this worker's jobs of one phase, several at a time, and stop before a deadline.
Development only, not preregistered.

  python3 -I runner.py run  JOBS.json WORKER PHASE OUTROOT [deadline_s=6300] [cores=4] [work=/home/user/work]
  python3 -I runner.py show OUTROOT

`run` starts every job of WORKER in PHASE (1, 2 or 3) whose prerequisites are done, as cores free up, but only if its
estimate (x 1.3) still fits before deadline_s (default 6300 s: the platform stops a background command at 7200 s).
It returns when nothing more can start and nothing runs; call it again to go on. Each job is one subprocess in its
own session, logged in OUTROOT/logs/<id>.log; OUTROOT/STATUS.json records each job's attempts, times, exit code and
the sha256 of its outputs.

Interruptions: a job found "running" at start-up whose process is still alive (an earlier call of `run` that
stopped) is followed until its process ends, then judged on its outputs. One whose process is gone (a container
restart) is recorded "interrupted"; its folder is kept as <folder>.interrupted<attempt> and the job is run once more from scratch. A second
interruption leaves it "not completed". A job that fails is never retried. Nothing else is ever rerun.

Jobs:
  phase 1 run:      variant_run.py VARIANT INSTANCE OUTROOT/<id> ROUND [ns=FAKEPID]           (27 °C, tt: unwrapped)
  phase 3 run:      variant_run.py ADV_VARIANT INSTANCE OUTROOT/<id> 0   (adversary test 2, JOBS_P3.json; unwrapped)
  phase 2 chain:    ext/condchain.py chain CFG OUTROOT/<group>/chain TEMP CORNER
  phase 2 predict:  ext/predict_cond.py OUTROOT/<group>/chain INSTANCE TEMP CORNER OUTROOT/<group>/PREDICTIONS.json
  phase 2 run:      ext/condwrap.py temp=TEMP corner=CORNER log=... -- variant_run.py VARIANT INSTANCE
                    OUTROOT/<group>/<variant> 0
  A job with "wrap": "fix" (the supplementary run with the corrected start, JOBS_P2F.json) runs its chain through
  ext/fixchain.py and its runs through ext/diag_solver/optranwrap.py instead of condchain.py and condwrap.py.
A phase-2 run starts only after its group's predictions exist; their sha256 is recorded in STATUS.json first.
After a run, its trace.raw (about 1.6 GB) is deleted; trace.digest.json keeps its sha256.
"""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
LR = HERE.parent
PY = sys.executable
OUTPUTS = {"run": ["noisy_record.json", "trace.digest.json"], "chain": ["D/record.json", "D/fit_d.json",
           "V5/prediction.json", "seal/SHA256SUMS"], "predict": []}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p, default):
    return json.loads(Path(p).read_text()) if Path(p).exists() else default


def save(p, obj):
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1) + "\n")
    tmp.replace(p)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, TypeError):
        return False
    except PermissionError:
        return True


def group_of(job):
    return job.get("group") if job["phase"] == 2 else None


def folder(out, job):
    if job["phase"] in (1, 3):                             # phase 3: adversary runs, laid out as phase 1
        return out / job["id"]
    g = out / group_of(job)
    return {"chain": g / "chain", "predict": g, "run": g / job.get("variant", "")}[job["kind"]]


def command(job, out, work):
    d = folder(out, job)
    if job["kind"] == "run":
        argv = [PY, "-B", LR / "variant_run.py", job["variant"], job["instance"], d, str(job["round"])]
        if job.get("ns"):
            argv.append(f"ns={job['ns']}")
        if job["phase"] == 2:
            wrap = HERE / "diag_solver" / "optranwrap.py" if job.get("wrap") == "fix" else HERE / "condwrap.py"
            argv = [PY, "-B", wrap, f"temp={job['temp']}", f"corner={job['corner']}",
                    f"log={d}.WRAP_LOG.jsonl", "--", *argv[2:]]
        return argv
    if job["kind"] == "chain":
        chain = [HERE / "fixchain.py"] if job.get("wrap") == "fix" else [HERE / "condchain.py", "chain"]
        return [PY, "-B", *chain, out / "cfg" / f"{job['instance']}.json", d, str(job["temp"]), job["corner"]]
    return [PY, "-I", HERE / "predict_cond.py", out / group_of(job) / "chain", job["instance"], str(job["temp"]),
            job["corner"], out / group_of(job) / "PREDICTIONS.json"]


def outputs_of(job, out):
    if job["kind"] == "predict":
        return [str(out / group_of(job) / "PREDICTIONS.json")]
    return [str(folder(out, job) / f) for f in OUTPUTS[job["kind"]]]


def env_for(work):
    env = dict(os.environ)
    env["PATH"] = str(Path(work) / "lean" / "lean-4.35.0-linux" / "bin") + os.pathsep + env.get("PATH", "")
    return env


def cmd_run(jobsp, worker, phase, out, deadline_s=6300, cores=4, work="/home/user/work"):
    t0, phase, cores, deadline_s = time.time(), int(phase), int(cores), float(deadline_s)
    out = Path(out).resolve()
    (out / "logs").mkdir(parents=True, exist_ok=True)
    plan = json.loads(Path(jobsp).read_text())
    if phase == 1:
        mine = [j for j in plan["phase1"] if j["id"] in set(plan["workers"][worker]["p1"])]
    elif phase == 3:
        mine = [j for j in plan["phase3"] if j["id"] in set(plan["workers"][worker].get("p3", []))]
    else:
        gs = set(plan["workers"][worker]["p2"])
        mine = [j for g in plan["phase2"] if g["id"] in gs for j in g["jobs"]]
    stp = out / "STATUS.json"
    st = load(stp, {})
    for j in mine:                                         # interruptions found at start-up
        s = st.get(j["id"])
        if s and s["status"] == "running" and not alive(s.get("pid")):
            d = folder(out, j)
            if j["kind"] != "predict" and d.exists():
                d.rename(Path(f"{d}.interrupted{s['attempt']}"))
            s["status"] = "interrupted"
            s["interrupted_at"] = now()
            s["history"] = s.get("history", []) + [dict(attempt=s["attempt"], status="interrupted",
                                                         started=s.get("started"))]
    adopted = {j["id"]: j for j in mine if st.get(j["id"], {}).get("status") == "running"}   # alive: an earlier call
    save(stp, st)
    if phase == 2:                                         # one configuration per instance, from the v6 evidence
        (out / "cfg").mkdir(exist_ok=True)
        for inst in sorted({j["instance"] for j in mine}):
            c = out / "cfg" / f"{inst}.json"
            if not c.exists():
                subprocess.run([PY, "-B", HERE / "condchain.py", "cfg", inst, work, c], check=True,
                               stdout=subprocess.DEVNULL)
    running = {}

    def startable(j):
        s = st.get(j["id"])
        if s and (s["status"] in ("done", "failed", "not completed", "running")):
            return False
        if s and s["status"] == "interrupted" and s["attempt"] >= 2:
            s["status"] = "not completed"
            return False
        if any(st.get(a, {}).get("status") != "done" for a in j.get("after", [])):
            return False
        return time.time() - t0 + 1.3 * j["est_h"] * 3600 < deadline_s

    while True:
        for jid, j in list(adopted.items()):           # not our child: done when its process is gone
            if alive(st[jid].get("pid")):
                continue
            outs = outputs_of(j, out)
            missing = [o for o in outs if not Path(o).exists()]
            s = st[jid]
            s.update(status="done" if not missing else "failed", rc=None, ended=now(), adopted=True,
                     missing=[str(Path(o).relative_to(out)) for o in missing],
                     outputs={str(Path(o).relative_to(out)): sha(o) for o in outs if Path(o).exists()})
            s["history"] = s.get("history", []) + [dict(attempt=s["attempt"], status=s["status"],
                                                         started=s.get("started"), ended=s["ended"], rc=None,
                                                         adopted=True)]
            raw = folder(out, j) / "trace.raw"
            if j["kind"] == "run" and raw.exists():
                s["trace_raw_bytes_removed"] = raw.stat().st_size
                raw.unlink()
            del adopted[jid]
            save(stp, st)
        used = sum(j["cores"] for j, _ in running.values()) + sum(j["cores"] for j in adopted.values())
        for j in mine:
            if j["id"] in running or used + j["cores"] > cores or not startable(j):
                continue
            if j["phase"] == 2 and j["kind"] == "run":
                pf = out / group_of(j) / "PREDICTIONS.json"
                st.setdefault("_predictions", {})[group_of(j)] = dict(sha256=sha(pf), recorded=now())
            attempt = st.get(j["id"], {}).get("attempt", 0) + 1
            log = open(out / "logs" / f"{j['id']}.log", "a")
            p = subprocess.Popen([str(a) for a in command(j, out, work)], cwd=LR, stdout=log,
                                 stderr=subprocess.STDOUT, env=env_for(work), start_new_session=True)
            st[j["id"]] = dict(st.get(j["id"], {}), status="running", attempt=attempt, pid=p.pid, started=now(),
                               argv=[str(a) for a in command(j, out, work)])
            running[j["id"]] = (j, p)
            used += j["cores"]
            save(stp, st)
        if not running and not adopted:
            break
        time.sleep(5)
        for jid, (j, p) in list(running.items()):
            rc = p.poll()
            if rc is None:
                continue
            outs = outputs_of(j, out)
            missing = [o for o in outs if not Path(o).exists()]
            s = st[jid]
            s.update(status="done" if rc == 0 and not missing else "failed", rc=rc, ended=now(),
                     missing=[str(Path(o).relative_to(out)) for o in missing],
                     outputs={str(Path(o).relative_to(out)): sha(o) for o in outs if Path(o).exists()})
            s["history"] = s.get("history", []) + [dict(attempt=s["attempt"], status=s["status"],
                                                         started=s["started"], ended=s["ended"], rc=rc)]
            raw = folder(out, j) / "trace.raw"
            if j["kind"] == "run" and raw.exists():      # 1.6 GB; its sha256 is in trace.digest.json
                s["trace_raw_bytes_removed"] = raw.stat().st_size
                raw.unlink()
            del running[jid]
            save(stp, st)
    counts = {}
    for j in mine:
        k = st.get(j["id"], {}).get("status", "pending")
        counts[k] = counts.get(k, 0) + 1
    left = counts.get("pending", 0) + counts.get("interrupted", 0)
    print(json.dumps(dict(worker=worker, phase=phase, jobs=len(mine), counts=counts, wall_s=round(time.time() - t0),
                          all_ended=left == 0)))
    return 0


def cmd_show(out):
    st = load(Path(out) / "STATUS.json", {})
    counts = {}
    for k, s in st.items():
        if not k.startswith("_"):
            counts[s["status"]] = counts.get(s["status"], 0) + 1
    print(json.dumps(counts))
    return 0


def main(argv):
    if not argv or argv[0] not in ("run", "show"):
        print(__doc__)
        return 2
    kw = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    pos = [a for a in argv[1:] if "=" not in a]
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    return cmd_run(*pos, **kw) if argv[0] == "run" else cmd_show(*pos)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
