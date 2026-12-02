"""Campaign v6: the whole test suite, every tests/test_*.py run as a script, one after the other. No simulation.

  python -B tests/run_suite.py [--all]

Two tests need the environment with ngspice, Lean and SKY130 and are skipped here unless --all is given: test_envcheck3.py (the pinned Lean
4.35.0 binary) and test_campaign_run17.py (clean worktrees at the template's kit and noise commits). Two more read a
commit from git and are skipped, with or without --all, when that commit is not in the clone (a shallow clone, or one
of main only). Exit 0 when every test that ran passed.
"""
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
NEEDS_TESTER_ENV = {"test_envcheck3.py": "the pinned Lean 4.35.0 binary",
                    "test_campaign_run17.py": "clean worktrees at the template's kit and noise commits"}
NEEDS_COMMIT = {"test_from_v5.py": "b68fcccc", "test_inverter_c5.py": "c5c06e00"}


def has_commit(commit):
    return subprocess.run(["git", "cat-file", "-e", commit + "^{commit}"], cwd=HERE, capture_output=True).returncode == 0


def main(argv):
    every = "--all" in argv
    bad, n = [], 0
    for t in sorted(HERE.glob("test_*.py")):
        if t.name in NEEDS_TESTER_ENV and not every:
            print(f"SKIP {t.name}: needs {NEEDS_TESTER_ENV[t.name]}")
            continue
        if t.name in NEEDS_COMMIT and not has_commit(NEEDS_COMMIT[t.name]):
            print(f"SKIP {t.name}: needs commit {NEEDS_COMMIT[t.name]}, absent from this clone")
            continue
        t0 = time.time()
        r = subprocess.run([sys.executable, "-B", str(t)], cwd=HERE.parent, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        n += 1
        ok = r.returncode == 0
        last = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
        print(f"{'PASS' if ok else 'FAIL'} {t.name} ({time.time() - t0:.0f} s): {last[0][:100]}")
        if not ok:
            bad.append(t.name)
    print(f"{n - len(bad)} of {n} test files pass" + (f"; failing: {bad}" if bad else ""))
    return not bad


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
