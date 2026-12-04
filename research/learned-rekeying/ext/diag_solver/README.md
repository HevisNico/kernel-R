# Phase 2: are the step-D failures numerical? (diagnostic, coordinator's machine, not counted)

Decided by the repository owner on 2026-12-04 at about 14:15 UTC, before any of these runs.

The protocol freezes the simulator settings. A failed chain is a result, and is never rerun with other settings.
This diagnostic is declared apart. It reruns a few failed (instance, condition) chains and changes one thing only:
ngspice's solver options. It asks whether the failures are numerical (the solver) or physical (the circuit).

- [`solverwrap.py`](solverwrap.py) is `condwrap.py` (temperature and corner) plus one extra `.option ...` line,
  inserted after the deck's last `.option` line so that it overrides the deck's own setting. The built deck differs
  from the plain deck only by the temperature, the corner and that line.
- [`solverchain.py`](solverchain.py) runs `condchain.py chain` with every step through `solverwrap.py`, at 27 °C, tt
  as well, so that a control at the baseline shows how far the solver change alone moves the result.
- The deck's own options: `reltol=1e-5 abstol=1e-13 vntol=1e-7 chgtol=1e-17 gmin=1e-16`, default integration method
  (trapezoidal).

Wave 1, `method=gear`:
- G1: XOR3_14328 at 85 °C, tt (failed on W04);
- G2: XOR3_15785 at 60 °C, tt (failed on W07);
- G0: XOR3_14328 at 27 °C, tt, the control.

Results are added here when they are known.
