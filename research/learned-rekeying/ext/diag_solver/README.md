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

## Wave 1 result: the solver method is not the cause

G1 and G2 failed again with `method=gear`, 32 s into step D. G0 was stopped once the cause below was found.
Both logs show what the phase-2 failures show:
- "Warning: singular matrix" during the initial operating point's dynamic gmin stepping;
- then "True gmin stepping completed" and "Initial Transient Solution": ngspice recovered;
- then an abort by the frozen session (`session.py`), whose FATAL list contains "singular matrix".

The integration method only acts on the transient, after that point. The temperature study met the same event in its
pilot (its README, "Simulator failures"). The "Too many iterations without convergence / tran simulation
interrupted" that follows every `stop when` is ngspice's normal stop notice.

## Wave 2: the session's abort rule

[`fatalwrap.py`](fatalwrap.py) and [`fatalchain.py`](fatalchain.py) keep the deck, the solver and every option. The
only change is to the session's abort rule:
- a "singular matrix" warning with ngspice's recovery notices in the same output no longer aborts, and is logged;
- without them it still aborts, as do the other FATAL messages.

Cases: F1 XOR3_14328 at 85 °C, tt; F2 XOR3_15785 at 60 °C, tt. Then XOR3_36320 at -40 °C, ss and XOR3_39913 at
27 °C, ss.
