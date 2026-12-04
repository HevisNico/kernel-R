# Phase 2: are the step-D failures numerical? (diagnostic, coordinator's machine, not counted)

## In short

- **The question.** In phase 2, 20 of the first 60 simulations crashed before the end. Was it the circuit or the
  simulator?
- **The answer: the simulator.** Away from 27 °C, ngspice has trouble finding where to start the simulation. It crashes
  in one of two ways:
  1. **It starts, but prints a warning on the way** ("singular matrix"). The frozen code stops as soon as it sees that
     warning, even when ngspice recovered by itself. This is the case for 17 simulations.
  2. **It cannot start.** ngspice then uses a fallback that is too short. That fallback leaves one neuron stuck
     "fired" from the very start. This is the case for 4 simulations.
- **Two fixes, tested on failed cases.**
  1. Ignore the warning when ngspice recovered: the three cases rerun now get past the start.
  2. Make the fallback longer (400 µs instead of 10 µs): the neuron starts at rest.

  Neither fix changes a simulation that already worked (checked, see "Is the fix neutral?").
- **Checked for both fixes:** the rescued simulations ran to the end, with results that agree with the
  neighbouring conditions (fix 1: 85 °C and 60 °C; fix 2: 27 °C, sf).
- **Not a simulator problem:** a separate effect in the circuit itself at high temperature, see the last section.
- **At the end of phase 2**, 51 calibrations had failed: 35 of the first kind, 13 of the second, 2 real simulator
  aborts and 1 timeout under overload ([table](#all-step-d-failures-at-the-end-of-phase-2)). A rerun of the failed
  calibrations with both fixes was prepared, then cancelled before it ran, when the repository owner cut the
  campaign's compute ([PLAN_EXT](../PLAN_EXT.md), section 7). So every failure stays a failure in the report.

The details follow.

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
used to abort 30 to 60 s in.

**Result (16:11 UTC): F1 and F2 ran to the end.**
- Every step is done: deck, inverters, D (5477 s and 5393 s), v5, seal. The deck check is ok (13 decks).
- The warning occurred once in each run, at the start of the transient, with ngspice's recovery notices; nothing else
  was relaxed.
- The results agree with their neighbours:
  - F1, XOR3_14328 at 85 °C, tt: the cells' starting gaps are within 0.6 mV of 27 °C, and close to the same instance at
    85 °C, ff (phase 2, which passed).
  - F2, XOR3_15785 at 60 °C, tt: the words are sssFF, between the same instance's ssFF at 0 °C and ssssFF at 85 °C
    (phase 2).

**Result (16:42 UTC): F3, XOR3_36320 at -40 °C, ss, ran to the end too.**
- Every step is done (D 6228 s); the deck check is ok; the warning was recovered once, at the start.
- At this cold, slow corner every cell fires after one write (words sFF), against two or three at 27 °C.

So the "fatal simulator message" failures are the frozen code stopping on a warning, not a circuit that cannot be
simulated: 3 of 3 cases tested (85 °C tt, 60 °C tt, -40 °C ss) run to the end.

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

**Result (16:31 UTC): O1 ran to the end.**
- At the start every operating-point method failed as before. The 400 us fallback was used, and c1_0 started at
  rest.
- Step D is done, with words 1/0/0 sssFF, 1/1/0 ssFF, 2/0/0 ssFF, 2/0/1 sssFF, 3/0/0 ssFF. Its prediction and kernel
  check passed: 114 theorems, the kernel agrees everywhere.
- The cells' starting gaps are those of 27 °C, tt to within 0.1 mV: c1_0 +6.72 mV (27 °C, tt: +6.72), c1_1 -5.22
  (-5.17), c2_0 +1.60 (+1.56), c3_0 -4.95 (-5.05). That is expected: sf is a skewed corner close to nominal.

## Is the fix neutral?

**In short: yes.** On a simulation that starts normally, the starting point is identical with and without the fix,
node by node.

- **Fix 1 (the warning).** It only acts when the output contains "singular matrix" together with ngspice's recovery
  notices. Otherwise the frozen code runs as it is.
- **Fix 2 (the fallback).** ngspice 42's built-in default is `optran 1 1 1 100n 10u 0` (source code: `init.c`). The fix
  sends `optran 1 1 1 100n 400u 0`, so the only change is the fallback's length. The fallback runs only after every
  other method has failed (`cktop.c`).
- **Test.** The same deck at tt, with the session's seed and `.spiceinit`, starts normally. Its 963 node voltages at
  the start are bit-for-bit identical with and without the fix ([`latch_evidence/NEUTRALITY.json`](latch_evidence/NEUTRALITY.json)).
- **A pitfall found on the way.** Without `setseed`, the same deck gives a different start on every run, because each
  run draws its own mismatch. An early comparison made that way had suggested the fix was not neutral. It was
  meaningless, so only seeded comparisons count.

## All step-D failures at the end of phase 2

**In short.** 48 of the 51 failed calibrations belong to the two start problems that the fixes address. Two are real
ngspice aborts that the fixes do not cover. One chain failed at the inverters under overload. Counted by
[`../summarize_ext.py`](../summarize_ext.py) from each chain's records (`failure_classes` in
`../RESULTS_EXT.json` (committed with the final results)).

| What happened | Chains | Fix |
|---|---|---|
| Warning at the start, ngspice recovered, the frozen code stopped | 35 | fix 1 (confirmed by F1, F2, F3) |
| A neuron's latch fired at the start (`xc1_0.p`, `xc1_1.p`) | 13 | fix 2 (confirmed by O1) |
| "Timestep too small" right at the first time point (XOR3_36320, 85 °C, tt) | 1 | not covered |
| "Timestep too small" in the middle of step D, on stimulus node `ksc1_12` (XOR3_57347, -40 °C, ss) | 1 | not covered |
| Inverter step timed out under overload (XOR3_14328, -40 °C, tt) | 1 | the declared rerun (cancelled) |

By condition: -40 °C tt 15, -40 °C ss 11, 27 °C sf 10, 27 °C fs 7, 60 °C tt 3, 85 °C tt 3, 27 °C ss 1, 85 °C ff 1; none
at 0 °C tt or 27 °C ff.

How the 35 are known to be the warning case: the record keeps only the last 2000 characters of ngspice's output. In
all 35, those characters end with ngspice's normal stop notice ("tran simulation interrupted" after `stop when`), and
contain no other fatal message. The warning sits earlier in the same output, as F1's and F2's logs show.

The rerun with the fixes would have taken every step-D failure at -40 °C and one per other condition, with 7 control
groups ([`../JOBS_P2F.json`](../JOBS_P2F.json)). It was cancelled before any of it ran.

## One picture for both classes

At 27 °C, tt, the transient's start converges at once (dynamic gmin stepping). Away from it, dynamic gmin stepping
fails, and then one of three things happens:
- true gmin stepping completes without a warning: the run goes on (e.g. XOR3_63563 at -40 °C, ss);
- true gmin stepping completes, but a "singular matrix" warning was printed on the way: the frozen session aborts (the
  "fatal simulator message" chains). ngspice's hint names stimulus-control nodes (`ksc2_01`, `vtsc2_01#branch`,
  `vampc2_01#branch`), not the cell's transistors;
- everything fails: the 10 us fallback leaves c1_0 fired (the "xc1_0.p" chains).

## A separate finding, not a simulator problem: one more write for cells at the limit

**In short.** A neuron that sits right at its limit can need one more write in the network than its calibration
predicted. It is always one more, never one fewer. It shows at 0, 60 and 85 °C and at 27 °C in the sf and ff corners. It
changed one key bit out of 296 compared (XOR3_37912 at 85 °C, ff, a cell already at −1.1 mV at 27 °C).

**Details (phase 2 final: 80 groups with runs, 240 runs judged; `../RESULTS_EXT.json` (committed with the final results)).**
- 37 word mispredictions in 33 refuted runs. 33 of them are "one more write": 85 °C tt (8), 60 °C tt (8), 27 °C sf
  (6), 85 °C ff (5), 0 °C tt (3) and 27 °C ff (3).
- The other four:
  - XOR3_36320 at 85 °C, ff, cell c1_0, in the group's three runs: ssFsFF predicted, sssFF observed (a fire expected at
    the third read did not happen);
  - XOR3_37912 at 85 °C, ff: c3_0 never fires (ssssssssss). Its upstream cell c2_0 took one more write, flipped sign
    and stopped sending it pulses.
- None at 27 °C, tt (phase 1: 68 of 68 runs held), 27 °C ss, 27 °C fs or −40 °C ss.
- In every case examined, stage D put the number of writes the cell needs just under a whole number: 1.9966, 1.9859,
  2.9608 and 1.8916 writes. Cells just above a whole number always matched.
- So in the network the firing threshold sits slightly higher than in calibration. The amount depends on the cell and
  the condition: from at least 0.003 write to at least 0.1 write (about 0.3 mV).
- A likely cause: in stage D, the pulses arrive 2.4 µs after the start of the slot; in the network, after routing,
  30 to 55 µs after. Not tested.
- The memories do not drift before training: at most 0.1 µV.
- End bits against 27 °C, tt (the observed `ref` runs, 64 distinct cells at 9 conditions): 295 the same, 24 within the
  0.5 mV margin at either condition, 1 flipped (the case above).
- **For a key:** cells within about 0.1 write of a whole number need a safety margin of about one dose, or a
  calibration done with the network's own timing.
