# Appendix A. The controller and the calibration procedure (DRAFT)

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). Placeholders `⟨P-n⟩` and decisions `[OPEN D-n]` are
listed in `OPEN_ITEMS.md`.

## A.1 The boundary

The controller is a program outside the simulated circuit. Its interface to each cell is a fixed list of signals.

**Outputs of the controller (commands):**
- the input pulse amplitude of each port (the probe amplitude), in the cell's declared input format;
- the two dose levels (`upper`, `lower`), which set the write dose;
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
cell-type input is the gate type (copy, both, either), which is part of the declared schematic.

**Bench criterion.** A cell on a bench with the same declared signals (input amplitudes, levels, gates, reset,
preset, latch output) could be calibrated by the same code. In a network this requires **test access** to each
cell's inputs, gates, reset and preset during calibration, independent of the upstream cells; the simulation provides
it through an ideal router (a stated limit). The audit (A.7) checks the boundary mechanically.

## A.2 Calibration session (measurement)

Per cell, per port group, from the preset, write gates closed except where stated:
1. **Crossing.** The probe amplitude at which the cell fires, found by bisection over a declared range
   ⟨P-4: range and number of bisection steps⟩. A read with the write gate closed writes nothing (checked in the
   rehearsal from internal voltages, D.2). The result `ĉ` is ln(crossing amplitude).
2. **Dose.** ⟨P-5: number of nominal writes k_cal⟩ nominal writes with the gate open, then a new crossing measurement;
   the dose estimate is `d̂ = (ĉ_0 − ĉ_k)/k_cal`, the shift of ln(crossing) per nominal write.
3. **Reset**, then preset: the cell returns to its pre-calibration state, up to the reset reproducibility, which is
   part of ε (D.1).

For a both cell, the crossing is that of the group (both ports driven together) [OPEN D-6: group crossing only, or
also each port alone for the silent-clause check].

## A.3 Trim session

From the preset, before training, once per cell:
- **Shift.** `t = (ĉ − T) mod d̂`, with `T` the target phase (A.4), in ln units.
- **Minimum write (skip rule).** If `t < τ_min`, no write. Otherwise one write of dose `t`.
- **Realisation.** The dose levels are switched to `(upper, upper − t/8)` for that write only (the self-trim study's
  `trim_levels`; the factor follows the dose law d = 8·(upper − lower)); the write gate is open on the trimmed port
  only; then the levels return to nominal.
- **Gate types.**
  - copy: the used port only;
  - either: each port by its own group, one write each;
  - both: **one group write** of dose `t/2` on both ports at once (equal split).
- **Control arm (sham).** The same reads, the same session, the same slots and level commands; every write gate of the
  trim session stays closed. The calibration session (including its nominal writes and reset) is identical in both
  arms.

## A.4 Target

- **Default** [OPEN D-3]: the target that maximises the proved tolerance for the skip rule, `T = E + 1 + ε` in the
  guarded model (with equal errors E), equivalently `T = (d − τ_min)/2` in the native model; or the plain centre
  `⌈D/2⌉` / `d/2`; or `trainError + 1 + ε` when testError > trainError (`self_room_exists_iff`).
- **maxWrites variant** [OPEN D-4]: the highest target in the window, chosen to keep the stop within maxWrites for
  the worst measurement (`target_maxWrites_iff`). Used only if adopted before the freeze.

## A.5 When the trim cannot apply

Stated in advance, all counted as failures of the arm if they leave it unpredictable:
- a group whose start is within one step of its threshold (the precondition `s0 + target ≤ thr` fails);
- a crossing outside the probe range;
- a both cell for which the equal split breaks a single-port silent clause or the rail (no greedy split with one
  group write);
- a computed dose outside the level box.

The controller does not adapt to any of these; it records them.

## A.6 How the trim reaches the network runs

[OPEN D-2]. Proposed: the calibration and trim sessions run once per cell and arm; the controller's **commands**
(probe answers, `ĉ`, `d̂`, `t`, skip or write, levels, gates) are recorded and sealed. Stage D then measures the
trimmed cell (the trim write replayed from the sealed commands, at the preset), and every network run, N0 and N1–N3,
starts with the same sealed commands replayed at the preset, then training. Under K3, the replayed trim write sees
that round's noise; its effect is part of the write error in ε. The controller is never re-run after the seal.

## A.7 Boundary audit

Mechanical checks, run by the analysis, each a blocking check for the arm:
- the controller's code imports no simulator-output reader other than the latch-output reader;
- its recorded inputs are exactly the latch outputs of the declared reads;
- its recorded commands are exactly the declared signals;
- replaying its recorded inputs through the frozen code gives its recorded commands, byte for byte.

## A.8 Cost recorded

Per cell and in total: probe reads, nominal writes, fractional writes, skipped writes, simulated time and wall
time of the sessions. Reported without comparison.
