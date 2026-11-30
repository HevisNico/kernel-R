"""Campaign v6: the two functions kept from v5 (campaign-v6/PREDICTION.md §7), copied from `b68fcccc` with their
helpers, bodies unchanged; tests/test_from_v5.py checks them against the originals loaded from that commit's blobs.

- the launcher's blocking checks, from launch_v5.py: `blocking_checks`, with `container_id`, `uptime_s`,
  `raw_without_date` and `raw_sha256_without_date`;
- the analysis's regeneration of a sealed prediction, from analysis_v5.py: `regenerate_v5`, with `regen_d6`.

What they use outside this file, measured on the originals: `blocking_checks` uses campaign.py (CP.E4, CP.now, CP.sha,
CP.dumps, CP.Refused), dev/rehearsal1/replay/replay.py and CHAIN_CHECK_REFERENCE.json; `regenerate_v5` uses
stage_d.canon, stage_d6.py predict and stage_d7.py augment (as subprocesses), and, of `from analysis import *`, only
PY and REGEN_ENV (both restated below). The analysis.Root it reads through is passed in by analysis_v6. Neither uses
report_v5 or v5_rules. The original's module cache _REGEN_V5, filled for analysis_v5.layer_v5 when a regeneration
differs, is not kept: nothing in v6 reads it.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PY = sys.executable
REGEN_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")      # analysis.REGEN_ENV at the freeze
V5_CODE_ENTRIES = ("stage_d7.py", "arrival_bound.py", "eligibility_v5.py")
CHAIN_REF = HERE / "CHAIN_CHECK_REFERENCE.json"
BOOT_ID = Path("/proc/sys/kernel/random/boot_id")
PROC_STAT = Path("/proc/stat")
TEST_BOOT_ID_ENV = "LAUNCH_V5_TEST_BOOT_ID_FILE"     # test mode only (the e2e container-change case); ignored otherwise


def _cp():
    import campaign
    return campaign


def Refused(msg):
    return _cp().Refused(msg)


# ================================================================================================ the launcher's checks

def uptime_s():
    """`uptime -s`, informative only: procps computes it as now - /proc/uptime truncated to the second, so two calls
    in one boot can differ by a second. It never identifies the container (container_id does)."""
    return subprocess.run(["uptime", "-s"], capture_output=True, text=True).stdout.strip()


def container_id(mode="campaign"):
    """The container's identity, stable for a whole boot: "boot_id:<the kernel's per-boot UUID>", or, if that cannot be
    read, "btime:<the boot time in /proc/stat, an integer>". In test mode only, a file named by
    LAUNCH_V5_TEST_BOOT_ID_FILE stands in for boot_id (the e2e tests change it to simulate a new container)."""
    f = os.environ.get(TEST_BOOT_ID_ENV)
    if mode == "test" and f:
        return "boot_id:" + Path(f).read_text().strip()
    try:
        b = BOOT_ID.read_text().strip()
        if b:
            return "boot_id:" + b
    except OSError:
        pass
    for ln in PROC_STAT.read_text().splitlines():
        if ln.startswith("btime "):
            return "btime:" + ln.split()[1]
    raise Refused("refused: the container cannot be identified (no boot_id, no btime in /proc/stat)")


def raw_without_date(b):
    """The chain check's raw rule, on bytes: delete the single line that starts with "Date:", from "Date:" through the
    next newline inclusive; nothing else is touched (the raw has no final newline). Refused unless exactly one."""
    at, i = ([0] if b.startswith(b"Date:") else []), b.find(b"\nDate:")
    while i >= 0:
        at.append(i + 1)
        i = b.find(b"\nDate:", i + 1)
    if len(at) != 1:
        raise Refused(f"refused: the raw has {len(at)} lines starting with 'Date:', not one")
    end = b.find(b"\n", at[0])
    if end < 0:
        raise Refused("refused: the raw's 'Date:' line has no newline after it")
    return b[:at[0]] + b[end + 1:]


def raw_sha256_without_date(path):
    out = raw_without_date(Path(path).read_bytes())
    return hashlib.sha256(out).hexdigest(), len(out)


def blocking_checks(root, kw, mode, campaign_mode):
    """§4.3: envcheck_layered4 and the chain check XOR3_88529 case 3, before the first run and after a container change.
    The chain check runs dev/rehearsal1/replay/replay.py of this tree on chaincheck=DIR (the published instance
    folder) into OUTROOT/chaincheck/, and compares with CHAIN_CHECK_REFERENCE.json, with no search: replay.json's
    sha256, and the raw's sha256 and size under the reference's rule (its Date line deleted)."""
    CP = _cp()
    out = dict(at=CP.now(), host=socket.gethostname(), container_id=container_id(mode), uptime_s=uptime_s())
    bad = [k for k, v in CP.E4.checks().items() if not v["ok"]]
    out["envcheck"] = dict(ok=not bad, failing=bad)
    cc = kw.get("chaincheck")
    if cc:
        d = Path(root) / "chaincheck" / CP.now().replace(":", "")
        tree = HERE.parent.parent
        rc = subprocess.run([PY, "-B", HERE / "dev/rehearsal1/replay/replay.py", tree, cc, "3", d], capture_output=True,
                            text=True).returncode
        ref = json.loads(CHAIN_REF.read_text())
        got = CP.sha(d / "replay.json") if (d / "replay.json").exists() else None
        raw = None
        if (d / "replay.raw").exists():
            try:
                raw = list(raw_sha256_without_date(d / "replay.raw"))
            except SystemExit as e:
                raw = str(e)
        want_raw = [ref["raw_without_date_sha256"], ref["raw_without_date_bytes"]]
        out["chain_check"] = dict(ok=rc == 0 and got == ref["replay_json_sha256"] and raw == want_raw, rc=rc,
                                  replay_json_sha256=got, raw_without_date=raw, reference=str(CHAIN_REF.name),
                                  reference_sha256=CP.sha(CHAIN_REF), dir=str(d))
    else:
        out["chain_check"] = dict(ok=not campaign_mode, why="no chaincheck=DIR" + ("" if campaign_mode else " (test mode)"))
    f = Path(root) / "CHECKS.json"
    log = json.loads(f.read_text()) if f.exists() else []
    log.append(out)
    f.write_text(CP.dumps(log))
    if not out["envcheck"]["ok"]:
        raise Refused("refused: envcheck_layered4 fails: " + ", ".join(bad))
    if not out["chain_check"]["ok"]:
        raise Refused(f"refused: the chain check XOR3_88529 case 3 fails: {out['chain_check']}")


# ================================================================================================ the analysis's regeneration

def regen_d6(args, t, env):
    """`stage_d6.py predict` into the fresh folder t (args built by regenerate_v5); None, or why it failed."""
    r = subprocess.run(args, cwd=HERE, capture_output=True, text=True, env=env)
    if r.returncode or not (t / "prediction.json").exists():
        return "regeneration failed: " + r.stderr.strip().replace(str(t), "<scratch>")[-300:]
    return None


def regenerate_v5(R, name, plan, status, kernel_build, seal_rel):
    """The v5 seal check. The seal is V5/prediction.json (stage_d7 augment of D/prediction.json).
    1. the sealed prediction's code and kernel fields agree (it names stage_d6.py exactly when it has a kernel field),
       and it has a v5 field;
    2. the seal without its v5 field and without the entries stage_d7 adds to `code` is D/prediction.json, byte for
       byte (stage_d.canon);
    3. `stage_d6.py predict` on the instance's D/record.json, in a fresh folder, gives D/prediction.json byte for byte;
    4. `stage_d7.py augment` on that regenerated prediction, in a fresh folder, gives the seal byte for byte: the
       eligibility, the sealed ranges, the announced letters and the designation are recomputed, not read;
    5. V5/prediction.json is the seal byte for byte.
    R: an analysis.Root (bytes, file, exists, path). Returns (ok, why)."""
    import stage_d
    d = R.path / name
    sealed = R.bytes(seal_rel)
    pred = json.loads(sealed)
    names6, kernel = "stage_d6.py" in pred.get("code", {}), "kernel" in pred
    if names6 and not kernel:
        return False, "the sealed prediction names stage_d6.py but has no kernel field"
    if kernel and not names6:
        return False, "the sealed prediction has a kernel field but does not name stage_d6.py"
    if "v5" not in pred:
        return False, "the sealed prediction has no v5 field (launch_v5 seals V5/prediction.json)"
    if not R.exists(f"{name}/D/record.json") or not R.exists(f"{name}/D/prediction.json"):
        return False, "no stage-D record or prediction"
    dpred = R.bytes(f"{name}/D/prediction.json")
    base = {k: v for k, v in pred.items() if k != "v5"}
    base["code"] = {k: v for k, v in pred["code"].items() if k not in V5_CODE_ENTRIES}
    if stage_d.canon(base) != dpred:
        return False, "the seal without its v5 fields is not D/prediction.json"
    spec = HERE / plan["groups"][status["group"]]["spec"]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for f in ("record.json", "overlay_d.json"):
            shutil.copyfile(R.file(f"{name}/D/{f}"), t / f)
        args = [PY, "-B", str(HERE / "stage_d6.py"), "predict", str(spec), str(t), f"rule={pred.get('testError_rule', 'one-port')}"]
        inv = None
        if (d / "inv" / "inverter_gate.json").exists():
            (t / "inv").mkdir()
            shutil.copyfile(R.file(f"{name}/inv/inverter_gate.json"), t / "inv" / "inverter_gate.json")
            inv = t / "inv" / "inverter_gate.json"
            args.append(f"inverters={inv}")
        env = {k: os.environ[k] for k in REGEN_ENV if k in os.environ}       # B11: a minimal environment
        env["LAYERED_KERNEL_BUILD"] = str(kernel_build)
        if status.get("env_sha256"):
            env["LAYERED_ENV_SHA256"] = status["env_sha256"]
        why = regen_d6(args, t, env)
        if why:
            return False, why
        if (t / "prediction.json").read_bytes() != dpred:
            a, b = json.loads((t / "prediction.json").read_bytes()), json.loads(dpred)
            return False, f"stage_d6 regeneration differs from D/prediction.json in {sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))}"
        args = [PY, "-B", str(HERE / "stage_d7.py"), "augment", str(spec), str(t), str(t / "V5")] + \
            ([f"inverters={inv}"] if inv else [])
        r = subprocess.run(args, cwd=HERE, capture_output=True, text=True, env=env)
        if r.returncode or not (t / "V5" / "prediction.json").exists():
            return False, "v5 regeneration failed: " + (r.stderr + r.stdout).strip().replace(str(t), "<scratch>")[-300:]
        again = (t / "V5" / "prediction.json").read_bytes()
    if again != sealed:
        a = json.loads(again)
        keys = sorted(k for k in set(a) | set(pred) if a.get(k) != pred.get(k))
        sub = sorted(k for k in set(a.get("v5", {})) | set(pred.get("v5", {})) if a.get("v5", {}).get(k) != pred.get("v5", {}).get(k))
        return False, f"regenerated v5 prediction differs from the seal in {keys}" + (f" (v5: {sub})" if sub else "")
    if R.bytes(f"{name}/V5/prediction.json") != sealed:
        return False, "V5/prediction.json differs from its seal"
    return True, None
