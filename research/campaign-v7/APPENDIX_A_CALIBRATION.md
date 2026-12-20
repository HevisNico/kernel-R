# Appendix A. The controller and the calibration procedure [SET (completed text)]

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). Placeholders `⟨P-n⟩` and decisions `[OPEN D-n]` are
listed in `OPEN_ITEMS.md`. The procedure is the one validated terminal-only in the feasibility study (branch to be
named ⟨P-24: research/self-trim-sim at ac82647f6d2ebe934e1a95b0f8cc0ce21202d9af⟩); constants not yet frozen are placeholders.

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
cell-type inputs are the gate type (copy, both, either) and the declared schedule, both part of the declared
schematic. Its only other constants are frozen, the same for every cell: the probe range [0.1, 8.0] and its 14
reads (A.2), the dose points k = 1 and k = 1/4 and maxWrites_cal = 6 (A.3), τ_min (A.5) and k_min (A.6); nothing
else that is not measured at the cell's terminals.

**Bench criterion.** A cell on a bench with the same declared signals (input amplitudes, levels, gates, reset,
preset, latch output) could be calibrated by the same code. In a network this requires **test access** to each
cell's inputs, gates, reset and preset during calibration, independent of the upstream cells; the simulation provides
it through an ideal router (a stated limit). The audit (A.8) checks the boundary mechanically.

## A.2 Crossing

The **crossing** X of a read group is the probe amplitude at which the latch fires. It is found by **bisection in
log amplitude**, write gates closed, over the frozen probe range **[0.1, 8.0]** with **14 reads** (frozen constants
of the algorithm). The bisection ends with a bracket [X_lo, X_hi]: the latch stays silent at X_lo and fires at X_hi.
The crossing used in calculations is the **geometric mid** of the final bracket, X = √(X_lo · X_hi). A read with the
write gate closed writes nothing (checked in the rehearsal from internal voltages, D.3).

## A.3 Calibration session

**A separate simulator session**, from the preset, under the calibration noise seed (C.6). Within a phase, the read
groups of all cells are probed **in parallel**, not one cell at a time. An either cell's port 2 is calibrated in a
**second phase, without a preset** in between. Because the calibration is a separate session, stage D and every
network run start a new session from the same preset: the return to the preset is exact, and ε_reset = 0 by
construction (D.1). Both arms start from that same preset. Per read group:
1. **Initial crossing** X_0 (A.2).
2. **Climb.** Nominal writes, gate open on the group's ports, each at **half the lower end of the current bracket**
   (0.5 · X_lo, a sub-threshold amplitude, so the write is silent); after write n, the crossing X_n. The climb stops at
   the first write n whose bracket's upper end is ≤ A_train, the training amplitude. It is capped at
   **maxWrites_cal = 6** nominal writes (a frozen constant of the algorithm, from the terminal-trim code of the
   self-trim simulation study); a group still above A_train after 6 writes is refused (A.6).
3. **Fractional stop**, by local interpolation between the last silent state (n − 1) and the first firing state (n),
   with each X the geometric mid of its final bracket:
   s* = (n − 1) + ln(X_{n−1} / A_train) / ln(X_{n−1} / X_n).
   Only the last step's local dose ln(X_{n−1}/X_n) enters, so its error is not multiplied by the number of steps.
4. **Fractional dose.** One write at fraction **k = 1/4** (the levels switched for that write only), then the
   crossing. With the nominal write (k = 1), these **two frozen dose points** fix the normalised dose law
   dose(k) = A·k + B, in steps (dose(1) = 1 step). **The offset is then clamped**: B := min(B_est, 0), A := 1 − B.
   Under calibration noise the fitted offset is noisy in both directions while the physical offset is slightly
   negative (about −0.007 step); a positive estimate would command a fraction too small to be realised (seen in
   development: k = 0.007 commanded for a 0.033 step shift, 0.002 step realised).
5. **End of the session.** Nothing of the calibration session's state is carried over; only the sealed plan is (A.7).

**Both cells.** The group crossing (both ports driven together) is always measured. **Single-port crossings** are
added, for the silent-clause check, **if and only if the rehearsal shows them measurable** by the criterion
⟨P-25: a single-port crossing is measurable when its bisection bracket lies strictly inside [0.1, 8.0] (silent at X_lo, fires at X_hi) and its half-width is at most 0.002 step; in the rehearsal's single-port calibration of seed 75839 all 8 single-port crossings of the both cells met it (half-width 0.00140–0.00142 step, brackets 0.89–1.26), at a cost of about +1 h per seed (+38 %); with the same noise seed, single-port probing shifts the noise stream, so the commanded fractions differ from a calibration without it by noise-level amounts (up to 0.018 in k, within ε_noise), and the campaign runs with the switch on throughout⟩. The frozen code holds both modes behind one switch; the switch's value is written in
the completed text **before the announce commit** (section 9, step 4), from the rehearsal on the frozen code, and does
not change after it. Switch value: [SET single-port crossings in both cells: on (D-6 adopted)].

## A.4 Trim plan and trim write

The trim plan is computed once per cell, from the shared calibration session (A.7), and sealed. The trim write is
applied by replaying the sealed plan at the preset, before training, at the start of stage D, N0 and each of N1–N3;
there is no separate trim session.
- **Shift**, in steps: u = (s* − T) mod 1, with T the target phase in steps (A.5).
- **Minimum write (skip rule).** If u < τ_min (in steps), no write. Otherwise one write.
- **Realisation.** The fraction is k = (u − B)/A (A.3, step 4); with the clamp, k ≥ u. The skip rule is unchanged. The write is at **half the lower end of X_0's final bracket** (sub-threshold); the
  dose levels are switched to encode k for that write only; the write gate is open on the trimmed port only; then the
  levels return to nominal.
- **Gate types.**
  - copy: the used port only;
  - either: each port by its own group, one write each;
  - both: **one group write** on both ports at once (equal split).
- **Sham arm.** The same sealed plan is replayed with the same slots and level commands, and every trim write gate
  closed. The calibration session is the same session for both arms (A.7).

## A.5 Target

- **The target is T = (step − τ_min)/2**, for every cell (in steps: T = (1 − τ_min)/2), and the write is skipped iff
  u < τ_min. With the skip rule the phase lies in [T − ε, T + ε + τ_min]; this target centres that band in the step
  (`native_skip_needIs_bound`).
- **τ_min is a parameter of the frozen controller** (P-2). The rehearsal runs with the default τ_min = 1/64
  (T = 63/128). The campaign runs with **τ_min := max(measured τ_min, k_min)**, k_min = 1/64 (A.6); both the value
  measured in the rehearsal and the value used are printed in the completed text.
- **No maxWrites variant** (decided). Its target, step − ε − max(trainError, testError) (`target_maxWrites_iff`),
  would need the error budget as an algorithm constant. A cell whose centred target leaves its stop above maxWrites
  is a failure of the self-trim arm (A.6; `PREDICTION.md` §5a).

## A.6 When the trim cannot apply

Stated in advance. **Any condition below, on any group of any cell, makes the self-trim arm fail** on that seed, with
the category `trim not applicable` (C.2), **even if the arm has a seal and its runs conform**: the claim says the cells
acquired their margin through their own reads and writes. The conditions concern the trim and apply to the self-trim
arm only. A skipped write (u < τ_min, A.4) is not such a condition and does not fail the arm; skipped writes are
counted per network. Conformity (C.4.1) is unchanged.
- **Recorded by the controller** during the calibration session or the computation of the plan, on terminal data,
  before any trim write:
  - the cell fires at the preset (n = 0: the initial crossing is already below the training amplitude);
  - **the trim would cross the threshold: s* < T**. This is possible only with n = 1, when the first nominal write
    already fires at A_train with a fractional stop below T; then u = s* + 1 − T > s*, and the trimmed cell would fire
    at the first training read. Known in advance: 0 of 70 development group plans and 0 of 334 v6 XOR3 sealed groups
    have s* < T (smallest s* 0.654);
  - **a write pulse fired**: the cell fired during a nominal write of the climb;
  - **still above A_train after 6 writes** (maxWrites_cal, A.3);
  - a crossing outside the probe range;
  - a fraction k outside the level box;
  - a fraction k below the write path's minimum k_min = 1/64, a frozen constant. With the clamp (k ≥ u) and the
    skip rule (no write when u < τ_min, and τ_min ≥ k_min by A.5) it cannot fire; it is kept as a check.
  Frequency of the two climb refusals: 0 of 45 terminal calibration groups in development and 0 of 10 in the two
  end-to-end tests; at most 4 writes were seen per group. Like every condition here, each fails the self-trim arm as
  `trim not applicable`.
- **Decided by the analysis** after stage D, from the sealed Lean record:
  - a both cell for which the equal split breaks a single-port silent clause or the rail (no greedy split with one
    group write);
  - a stop above maxWrites at the centred target.

The controller does not adapt to any of these. The precondition `s0 + target ≤ thr` of the theorems is enforced by the
controller's s* < T refusal, not tested on the post-trim record: after a correct trim every stop-1 group sits about T
below its threshold by construction, so a post-trim test would flag correct trims (found in the end-to-end test).

## A.7 How the trim reaches the network runs

**The calibration session runs once per seed and is shared by both arms**: same seed, same noise seed 10 S + 4, same
commands, so the two arms' calibrations would be identical by construction. The trim plan computed from it (probe
answers, X_0, the climb, s*, A and B, u, skip or write, k, levels, gates) is recorded and sealed. The self-trim arm
replays the plan with the trim write gates as computed; the sham arm replays it with every trim write gate closed.
Stage D then measures each arm's cells, the sealed plan replayed at the preset. Every network run, N0 and each noisy round, starts with the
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
