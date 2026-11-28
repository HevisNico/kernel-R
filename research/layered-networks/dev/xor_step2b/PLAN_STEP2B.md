# XOR step 2b: widened separations on the step-2 cells. Plan

Dated 2026-11-28. Written before the trial and before any step-2b replay. This is exploratory development, a
prospective descriptive evaluation with no success criterion, and it changes no verdict. B_max and k are fixed in §4 and
§5 after the trial and before the seal. They are filled in by a later commit, and that commit's diff shows what changed.

## 1. Cells

- **The 13 admitted cells.** These are the 13 admitted cells of step 2, with their sealed m_cal taken unchanged from
  PREDICTION_STEP2.json (08c0258b, sha256 60997354…). No new calibration is run.

  | Seed | Cells, with m_cal in ns |
  |---|---|
  | 50009 | c1_0 1129, c1_1 3870 |
  | 55211 | c1_0 2692, c1_1 3461 |
  | 69132 | c1_0 3281, c1_1 1859 |
  | 69446 | c1_0 3394, c1_1 4376 |
  | 74900 | c1_0 4277, c1_1 2981 |
  | 76876 | c1_0 2514 |
  | 81338 | c1_0 3931, c1_1 4291 |

- **76876 c1_1.** Its slot-2 read is not F. It is replayed (it shares the runs) but has no prediction, and it is
  reported apart.
- **67303 c1_1.** It is a separate exploration, outside every count. Its seed is inadmissible, and its diagnostic m_cal
  is 119 ns. Its runs and readings are reported in their own section.

## 2. Grid: a fixed sweep, independent of any rule

- **Mean 12.0 µs only.**
- **Separations.** Every legal separation from 2.4 µs up to B_max, in steps of 0.8 µs: 2.4, 3.2, 4.0, …, B_max.
  - All of these are legal on the 0.4 µs noise grid, since ±s/2 is a multiple of 0.4 µs.
  - Up to 9.6 µs there are 10 separations.
- **Both port orders.** Both cells are set in every run, with "net" and "swap" runs as in step 2. That gives
  10 seps × 2 runs × 7 seeds = 140 runs, and 13 cells × 10 seps × 2 orders = 260 targeted readings.
- **No adaptive stop.** Every run is made, whatever the earlier results.
- **Non-monotone patterns.** An F after an s at a larger separation is reported as it is.
- **If B_max is below 9.6,** the upper end is cut, never the orders.
- **Out of reach.** A cell whose first s point under a rule lies beyond B_max is "out of reach" for that rule. It is not
  replaced.

## 3. Control

- **The runs.** 1.6 µs, both orders, on the 7 seeds: 14 runs, 26 readings of the 13 cells.
- **The check.** The simulation is deterministic, so the control must reproduce the step-2 readings exactly: the same
  symbol and the same latch time in ns, for every cell, read from RESULTS_STEP2.json.
- **A failure.** Any difference is reported, and it blocks the opening of the step-2b tables.

## 4. Trial, before the seal and outside every count

- **The cell and the runs.** Development cell XOR3_88529 (published step-1 records), at both ends of the grid: 2.4 µs
  and 9.6 µs, net and swap. That is 4 runs.
- **What is checked:**
  - the applied dates (times_us and the read arrivals);
  - deck_identical;
  - that the run covers the whole decision window (T to T + watch_tu = 240 µs);
  - that the latest input's drive ends (latest arrival + tu = 20 µs) well before the end of the window and before the
    next slot's gate (slot_tu 22 tu = 440 µs, gate_lead_tu 3 tu = 60 µs, so the next gate is at T + 380 µs);
  - that a latch is read where the cell fires.
- **B_max** is the largest legal separation up to 9.6 µs that passes. It is fixed here before the seal. Value: see §4a,
  filled after the trial.

### 4a. Trial result and B_max

The trial ran on 2026-11-28 from 21:33:58Z to 21:42:12Z: 4 runs on XOR3_88529, recorded in TRIAL_STEP2B.json.
- **Status.** All runs are done, with deck_identical true.
- **Dates.** They were applied exactly as requested at both ends. At 2.4 µs the inputs came at 10.8 and 13.2 µs; at
  9.6 µs at 7.2 and 16.8 µs.
- **Window and gate.** The raw trace covers T to T + 240.1 µs. The latest drive end is T + 33.2 µs at 2.4 µs and
  T + 36.8 µs at 9.6 µs, well inside the window and before the next gate (T + 380 µs).
- **The latch.** It was read where the cell fired: c1_0 at 2.4 µs latched at T + 28.124 µs (net) and T + 28.081 µs
  (swap). c1_1 did not fire at 2.4 µs, and neither cell fired at 9.6 µs.
- **The calls these runs would get.** For 88529 c1_0 (m_cal 4017 ns) the original rule gives +2817 ns (F) at 2.4 µs
  and −783 ns (s) at 9.6 µs. For c1_1 (638 ns) it gives −562 and −4162 ns (both s). These runs are outside every count.

**B_max = 9.6 µs.** The grid is 2.4, 3.2, 4.0, 4.8, 5.6, 6.4, 7.2, 8.0, 8.8 and 9.6 µs: 10 separations.

## 5. Three predictors, sealed side by side on every reading

- **(i) Always F.**
- **(ii) The original rule.** Expected margin = m_cal − sep/2 (ns). s if ≤ −150, F if ≥ +50, abstain in between.
- **(iii) One corrected variant.** Expected margin = m_cal − sep/2 − k·sep², with the margin in ns and sep in µs. The
  thresholds are the same.
  - **k** is recomputed by fit_k.py: least squares of (observed − expected) against sep², with no intercept, over all
    104 non-zero-separation F readings of step 2 (RESULTS_STEP2.json). It also reports the rms of a linear fit against
    the quadratic one.
  - The audit proposed 22.4. Our value is the one sealed, and any difference is noted.
  - **k is fitted on sep ≤ 1.6 µs.** Beyond that it is an EXTRAPOLATION, up to 6 times the measured range (9.6 against
    1.6 µs).
- **Values used.** All values are unrounded, and each predictor's expected margin is published beside its call.

### 5a. k (fit_k.py on RESULTS_STEP2.json, see K_FIT.json)

- **k = 22.3624 ns/µs².** This is the value sealed. The audit proposed 22.4, which differs by
  0.0376.
- **The fits.** The rms of the quadratic fit (no intercept) is 13.06 ns. The linear fit (no
  intercept, a = 29.68 ns/µs) gives 14.85 ns, and no correction gives
  39.49 ns.
- **Fitted on sep ≤ 1.6 µs.** At 9.6 µs the variant's correction is k·9.6² ≈ 2061 ns, an
  EXTRAPOLATION 6 times beyond the measured range.

## 6. Descriptive, published but never sealed as a predictor

From step 2, fit_k.py reports:
- the per-cell drift coefficient k_c and its relation to m_cal;
- the port-order effect: the mean of (observed − expected) for p1 ahead against p2 ahead, per separation.

**The expected direction, sealed in words now:**
- the original rule's errors should fall on its last F calls, where it said F and s is observed;
- the variant should still be slightly optimistic for small m_cal and for p1 ahead.

## 7. Report

For each predictor:
- coverage (calls / targeted, and calls / (targeted − no prediction));
- accuracy on F calls and on s calls, separately;
- the distinct cells and seeds carrying each kind of call;
- the list of wrong calls, with expected and observed margins;
- the cells "out of reach" for each rule.

Every table states that separations beyond 1.6 µs are not the network's regime. The control (§3) is reported first. The
67303 c1_1 exploration and 76876 c1_1 are reported apart.

## 8. Inadmissible seeds

See NOTE_INADMISSIBLE.md: the cell and the clause that make eligible_K0 false for 67303, 95656 and 96067.

## 9. Assignment and running

- **Who runs what.** Replays follow the §8 rule of step 2: H1 → H2 for 69446 and 69132; H2 for 67303 and 95656 (only
  67303 c1_1 is used, as the exploration); H3 for 76876 and 50009; H4 for 74900 and 55211; H5 for 81338 (96067 is not
  replayed).
- **How.** 4 runs at a time, in the foreground, with timing logged per run.
- **Driver and code.** grid_replay3.py at 08c0258b (sha256 45edfa73…), freeze 5d02acce.
- **Rules.** The same identity and push rules apply. Nothing is run before the seal is pushed, by the owner's approval.

## 10. Order

1. This plan.
2. The trial.
3. B_max and k fixed (§4a, §5a).
4. PREDICTION_STEP2B.json written, with the three predictors on every reading.
5. STOP: the seal waits for the owner.
6. After the push of the seal: the replays, the control, then the tables.
