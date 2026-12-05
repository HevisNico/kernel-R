"""Blocking check of one machine before any campaign work (stage D or noisy run) on it.

  machine_check.py MACHINE [out=PATH]   writes machine_check/MACHINE.json (or PATH); exit code 0 only if every check
                                        passes

1. The pinned simulator and models: the ngspice binary's SHA-256 and the SKY130 model commit (session.prepare's
   assertions, through one noiseless read).
2. The getpid shim compiled from the frozen shim.c (ordrive.shim), with its SHA-256 recorded.
3. The reference noisy run: seed 56047's frozen configuration (reference/ref56047_race.json, owner story) with
   FAKEPID = REF_FAKEPID, run again; its VERIFY and TRUTH lines must be byte-identical to reference/ref56047.out.
A machine that fails a check runs nothing; its instances are reported as not calibrated (machine check failed).
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import ordrive

HERE = Path(__file__).resolve().parent
REF_FAKEPID = 5604799
OUT = None


def lines(text):
    return [l for l in text.splitlines() if l.startswith(("VERIFY ", "TRUTH "))]


def main(machine):
    out, ok = dict(machine=machine), True
    try:
        lat, _, _ = ordrive.calib_read(f"mc_{machine}_pins", 56047, "a", 1, 1.0, 0.3850, 0.0, 0, True)
        out["pins"] = "ok"
    except AssertionError as e:
        out["pins"], ok = f"FAILED: {e}", False
    so = ordrive.shim()
    out["shim"] = dict(path=so.name, sha256=hashlib.sha256(so.read_bytes()).hexdigest(),
                       shim_c_sha256=hashlib.sha256((HERE / "shim.c").read_bytes()).hexdigest())
    if ok:
        p = subprocess.run([sys.executable, str(HERE / "ordrive.py"), "run", "ref56047",
                            str(HERE / "reference" / "ref56047_race.json"), f"fakepid={REF_FAKEPID}"],
                           capture_output=True, text=True, cwd=HERE, timeout=3600)
        got, want = lines(p.stdout), lines((HERE / "reference" / "ref56047.out").read_text())
        out["reference_run"] = "identical" if got == want and len(want) == 2 else "DIFFERENT"
        out["reference_lines"] = got
        ok = ok and out["reference_run"] == "identical"
    out["passed"] = ok
    path = Path(OUT) if OUT else HERE / "machine_check" / f"{machine}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    print("MACHINE CHECK", machine, "passed" if ok else "FAILED", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    OUT = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("out=")), None)
    main(sys.argv[1])
