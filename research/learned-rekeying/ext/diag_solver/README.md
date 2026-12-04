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

Cases: F1 XOR3_14328 at 85 °C, tt; F2 XOR3_15785 at 60 °C, tt; F3 XOR3_36320 at -40 °C, ss.

All three pass the start of the transient: the warning is logged with `recovered: true` and step D goes on, where it
used to abort 30 to 60 s in. Whether D then completes is added below.

## The four "failed: xc1_0.p" chains: the initial operating point's fallback

Four chains failed in step D with "failed: xc1_0.p": XOR3_15785 at 27 °C sf and at -40 °C tt, XOR3_32449 at 27 °C sf,
XOR3_36320 at 27 °C sf. The message comes from `assert lt is not None, node` in `stage_d.py`'s `drive()`. The transient
stopped because the latch node `xc1_0.p` was above 0.9 V, but no rise of that node through 0.9 V was found.

[`latchwrap.py`](latchwrap.py) logs that node's state when the rise lookup finds nothing, and changes nothing else.
L1 (XOR3_15785, 27 °C, sf) reuses W11's inverter file (its SHA256SUMS line checks). The latch output p of cell c1_0
is at 1.8 V from t = 0: the cell starts fired.

The cell's latch is a NAND set/reset pair. It is set by the comparator `xcmpm`, which compares the charge node vq with
a reference: vfire = 0.8 V while p is low, vreopen = 1.2 V while p is high. vq is tied to vr0 = 1.25 V through rleak,
with rleak * cq = 40 us.

- [`nodesetwrap.py`](nodesetwrap.py), N1: a `.nodeset v(xc1_0.p)=0 v(xc1_0.pb)=1.8` line does not help. p is still at
  1.8 V.
- The same deck in batch, with the session's seed (`setseed 15785`, `reset`; the PDK's `_mm` sections draw the
  instance's mismatch from it) but without the session's `.spiceinit`: both an `op` and the transient's start converge
  (true gmin stepping) to the normal rest state: p = 0, vq = 1.25 V, a margin of 0.45 V above vfire.
- With the session's `.spiceinit` as well (`ngbehavior=hsa`, `skywaterpdk`, ...), as the frozen session runs it, the
  transient's start reproduces the failure:
  - dynamic gmin, true gmin and source stepping all fail;
  - ngspice 42 falls back to its "transient op", a pseudo-transient whose default length is 10 us;
  - it reports success, but leaves vq at 0.44 V, below vfire, so the latch is set: p = 1.8 V.
  10 us is a quarter of vq's time constant, so this is not a rest state of the circuit.
- The same start with ngspice's own control command `optran 1 1 1 100n 400u 0` (a 400 us pseudo-transient, 10 time
  constants) sent before `tran`: p = 0, vq = 1.2499 V, the comparator low. This is the normal rest state.

Every probe's control block, ngspice's notes and the printed values are in
[`latch_evidence/PROBES.json`](latch_evidence/PROBES.json), with the deck's sha256. L1's and N1's logs are next to it.

So these four failures come from how the simulator finds its starting point, not from the cell.

[`optranwrap.py`](optranwrap.py) is `fatalwrap.py` plus that one `optran` command, sent once, right before the first
`tran`. The pseudo-transient runs only when every other operating-point method has failed, so a run whose operating
point converges is unchanged. O1: XOR3_15785 at 27 °C, sf, the full step D with W11's inverters.

## One picture for both classes

At 27 °C, tt, the transient's start converges at once (dynamic gmin stepping). Away from it, dynamic gmin stepping
fails, and then one of three things happens:
- true gmin stepping completes without a warning: the run goes on (e.g. XOR3_63563 at -40 °C, ss);
- true gmin stepping completes, but a "singular matrix" warning was printed on the way: the frozen session aborts (the
  15 "fatal simulator message" chains). ngspice's hint names stimulus-control nodes (`ksc2_01`, `vtsc2_01#branch`,
  `vampc2_01#branch`), not the cell's transistors;
- everything fails: the 10 us fallback leaves c1_0 fired (the 4 "xc1_0.p" chains).
