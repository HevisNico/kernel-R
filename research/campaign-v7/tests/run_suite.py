"""Campaign v7: the whole test suite, every tests/test_*.py run as a script, one after the other. No simulation.

  python -B tests/run_suite.py

Exit 0 when every test passed. test_draw_v7.py's real BLS check runs only where py_ecc is importable.
"""
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def main():
    bad = []
    for t in sorted(HERE.glob("test_*.py")):
        t0 = time.time()
        r = subprocess.run([sys.executable, "-B", str(t)], cwd=HERE.parent, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        last = ((r.stdout + r.stderr).strip().splitlines() or [""])[-1]
        print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {t.name} ({time.time() - t0:.1f} s) {last}")
        if r.returncode:
            bad.append(t.name)
    print("all passed" if not bad else f"failed: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
