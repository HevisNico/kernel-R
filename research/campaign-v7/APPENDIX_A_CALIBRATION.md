# Appendix A. The controller and the calibration procedure (DRAFT)

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). Placeholders `⟨P-n⟩` and decisions `[OPEN D-n]` are
listed in `OPEN_ITEMS.md`. The procedure is the one validated terminal-only in the feasibility study (branch to be
named ⟨P-24⟩); constants not yet frozen are placeholders.

## A.1 The boundary

The controller is a program outside the simulated circuit. Its interface to each cell is a fixed list of signals.

**Outputs of the controller (commands):**
- the input pulse amplitude of each port (the probe amplitude), in the cell's declared input format;
- the two dose levels (`upper`, `lower`), which set the write dose, and the fraction k they encode;
- the write gate of each port (open / closed);
- reset and preset.

**Inputs to the controller (observations):**
- the cell's latch output after each read: fire or no fire. Nothing else.

**Forbidden:** any internal node voltage, current or state variable of the simulator (stored voltages `u_p`, sums,
latch node waveforms, device parameters, mismatch values), and any quantity computed from them. These are used only
after the fact, to verify the dose obtained and to fit the cell for its seal (stage D), never to choose a probe, a
dose or a gate.

**One algorithm.** The same frozen code, with the same constants, calibrates every cell of every network in both
arms. It holds no per-cell, per-group or per-seed constant other than what it measures through its inputs. Its only
cell-type input is the gate type (copy, both, either), which is part of the declared schematic, and, under option (b)
of D-4, the per-gate-type constant E (A.5).

**Bench criterion.** A cell on a bench with the same declared signals (input amplitudes, levels, gates, reset,
preset, latch output) could be calibrated by the same code. In a network this requires **test access** to each
cell's inputs, gates, reset and preset during calibration, independent of the upstream cells; the simulation provides
it through an ideal router (a stated limit). The audit (A.8) checks the boundary mechanically.

## A.2 Crossing

The **crossing** X of a read group is the probe amplitude at which the latch fires. It is found by **bisection in
log amplitude**, write gates closed, over a declared range ⟨P-4: range, and number of reads; 14 reads in the
feasibility study⟩. A read with the write gate closed writes nothing (checked in the rehearsal from internal
voltages, D.3).

## A.3 Calibration session

Per cell, per read group, from the preset, under the calibration noise seed (C.6):
1. **Initial crossing** X_0 (A.2).
2. **Climb.** Nominal writes, each at **half the current crossing** (a sub-threshold amplitude, so the write is
   silent), gate open on the group's ports; after write n, the crossing X_n. Repeat until X_n < A_train, the training
   amplitude. Let n be the first such write.
3. **Fractional stop**, by local interpolation between the last silent state (n − 1) and the first firing state (n):
   s* = (n − 1) + ln(X_{n−1} / A_train) / ln(X_{n−1} / X_n).
   Only the last step's local dose ln(X_{n−1}/X_n) enters, so its error is not multiplied by the number of steps.
4. **Fractional dose.** One write at fraction **k = 1/4** (the levels switched for that write only), then the
   crossing; with the nominal write (k = 1), this fixes the normalised dose law dose(k) = A·k + B, in steps, from the
   two measured points ⟨P-5: whether more points are used⟩.
5. **Reset, then preset**: the cell returns to its pre-calibration state, up to the reset reproducibility, which is
   part of ε (D.1).

**Both cells.** The group crossing (both ports driven together) is always measured. **Single-port crossings** are
added, for the silent-clause check, **if and only if the rehearsal shows them measurable** by the criterion
⟨P-25: measurability criterion⟩. The frozen code holds both modes behind one switch; the switch's value is written in
the completed text **before its OSF timestamp** (section 9, step 4), from the rehearsal on the frozen code, and does
not change after it. [Decision point fixed; outcome pending the rehearsal.]

## A.4 Trim session

From the preset, before training, once per cell:
- **Shift**, in steps: u = (s* − T) mod 1, with T the target phase in steps (A.5).
- **Minimum write (skip rule).** If u < τ_min (in steps), no write. Otherwise one write.
- **Realisation.** The fraction k solves dose(k) = u (A.3, step 4). The write is at **half X_0** (sub-threshold); the
  dose levels are switched to encode k for that write only; the write gate is open on the trimmed port only; then the
  levels return to nominal.
- **Gate types.**
  - copy: the used port only;
  - either: each port by its own group, one write each;
  - both: **one group write** on both ports at once (equal split).
- **Control arm (sham).** The same reads, the same sessions, the same slots and level commands; every write gate of
  the trim session stays closed. The calibration session (including its nominal writes and reset) is identical in
  both arms.

## A.5 Target

- **The target is T = (step − τ_min)/2**, for every cell (in steps: (1 − τ_min)/2). With the skip rule the phase lies
  in [T − ε, T + ε + τ_min]; this target centres that band in the step (`native_skip_needIs_bound`).
- **maxWrites variant** [OPEN D-4], exactly two options, one rule for all cells in either case:
  - **(a)** drop the maxWrites variant;
  - **(b)** keep it, with E frozen as an algorithm constant, per gate type, from the rehearsal: its target,
    step − ε − max(trainError, testError) (`target_maxWrites_iff`), depends on E. E and ε then enter the frozen
    code as values of a parameter file, filled from the rehearsal in the completed text (section 9, step 4).

## A.6 When the trim cannot apply

Stated in advance, all counted as failures of the arm if they leave it unpredictable:
- a group whose start is within one step of its threshold (the precondition `s0 + target ≤ thr` fails);
- a crossing outside the probe range;
- a both cell for which the equal split breaks a single-port silent clause or the rail (no greedy split with one
  group write);
- a fraction k outside the level box.

The controller does not adapt to any of these; it records them.

## A.7 How the trim reaches the network runs

The calibration and trim sessions run once per cell and arm. The controller's **commands** (probe answers, X_0, the
climb, s*, A and B, u, skip or write, k, levels, gates) are recorded and sealed. Stage D then measures the trimmed
cell, the trim write replayed from the sealed commands at the preset. Every network run, N0 and N1–N3, starts with the
same sealed commands replayed at the preset, then training. Under K3, the replayed trim write sees that round's
noise; its error enters the sealed K3 budget (D.4). **The controller is never re-run after the seal.**

## A.8 Boundary audit

Mechanical checks, run by the analysis, each a blocking check for the arm:
- the controller's code imports no simulator-output reader other than the latch-output reader;
- its recorded inputs are exactly the latch outputs of the declared reads;
- its recorded commands are exactly the declared signals;
- replaying its recorded inputs through the frozen code gives its recorded commands, byte for byte;
- every network run's replayed trim commands equal the sealed ones.

## A.9 Cost recorded

Per cell and in total: probe reads, nominal writes, fractional writes, skipped writes, simulated time and wall
time of the sessions. Reported without comparison.
