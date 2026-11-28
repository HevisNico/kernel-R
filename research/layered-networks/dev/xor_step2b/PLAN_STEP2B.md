# XOR step 2b: widened separations on the step-2 cells. Plan

Dated 2026-11-28. Written before the trial and before any step-2b replay. This is exploratory development, a
prospective descriptive evaluation with no success criterion, and it changes no verdict. B_max and k are fixed in §4 and
§5 after the trial and before the seal. They are filled in by a later commit, and that commit's diff shows what changed.
The cell set (§1) was widened by the owner's decision before the seal, relayed by the coordinator at 21:34:58Z: an
18-cell primary analysis and a 13-cell secondary analysis.

## 1. Cells: two analyses, one parameter

The cell set is a single parameter (CELLSETS in predict_step2b.py). By the owner's decision it takes two values,
reported side by side.

- **PRIMARY: 18 cells.** These are the cells with a simultaneous-F calibration and a defined m_cal. Every m_cal is the
  official published value (H2, H3, H4 and H5 official attempts, in PREDICTION_STEP2.json at 08c0258b, sha256 60997354…),
  unchanged. No new calibration is run.

  | Seed | Cells, with m_cal in ns | K0 |
  |---|---|---|
  | 50009 | c1_0 1129, c1_1 3870 | admitted |
  | 55211 | c1_0 2692, c1_1 3461 | admitted |
  | 69132 | c1_0 3281, c1_1 1859 | admitted |
  | 69446 | c1_0 3394, c1_1 4376 | admitted |
  | 74900 | c1_0 4277, c1_1 2981 | admitted |
  | 76876 | c1_0 2514 | admitted |
  | 81338 | c1_0 3931, c1_1 4291 | admitted |
  | 67303 | c1_0 2740, c1_1 119 | eligible_K0 false |
  | 95656 | c1_0 4490, c1_1 4308 | eligible_K0 false |
  | 96067 | c1_1 3187 | eligible_K0 false |

  For the 5 cells on eligible_K0-false seeds, the m_cal is the official m_cal_diagnostic_ns of step 2. 67303 c1_1 is in
  the primary analysis; there is no separate exploration.
- **SECONDARY: 13 cells.** The 13 cells admitted under K0 (the first seven rows), designated secondary here, before the
  seal.
- **Out of both analyses: 76876 c1_1 and 96067 c1_0.** Their simultaneous calibration is not F (76876 c1_1: slot-2 read
  not F; 96067 c1_0: m_cal undefined). They sit on seeds that are replayed anyway; their observed symbols are reported,
  never scored.

## 2. Grid: a fixed sweep, independent of any rule

- **Mean 12.0 µs only.**
- **Separations.** Every legal separation from 2.4 µs up to B_max, in steps of 0.8 µs: 2.4, 3.2, 4.0, …, B_max.
  - All of these are legal on the 0.4 µs noise grid, since ±s/2 is a multiple of 0.4 µs.
  - Up to 9.6 µs there are 10 separations.
- **All 10 seeds of the draw.**
- **Both port orders.** Both cells are set in every run, with "net" and "swap" runs as in step 2. That gives
  10 seps × 2 runs × 10 seeds = 200 grid runs. Targeted readings: 18 cells × 10 seps × 2 orders = 360 (primary), of
  which 260 are secondary; plus 40 readings of the 2 excluded cells, observed only.
- **Total runs: 200 grid + 20 control = 220.**
- **No adaptive stop.** Every run is made, whatever the earlier results.
- **Non-monotone patterns.** An F after an s at a larger separation is reported as it is.
- **If B_max is below 9.6,** the upper end is cut, never the orders.
- **Out of reach.** A cell whose first s point under a rule lies beyond B_max is "out of reach" for that rule. It is not
  replaced.

## 3. Control

- **The runs.** 1.6 µs, both orders, on all 10 seeds: 20 runs, 40 readings of the 20 cells (36 primary, 26 of them
  secondary, and 4 of the excluded cells).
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

The trial ran on 2026-11-28 from 21:33:58Z to 21:42:12Z: 4 runs on XOR3_88529, recorded in TRIAL_STEP2B.json
(with the 2 extra runs below).
- **Status.** All runs are done, with deck_identical true.
- **Dates.** They were applied exactly as requested at both ends. At 2.4 µs the inputs came at 10.8 and 13.2 µs; at
  9.6 µs at 7.2 and 16.8 µs.
- **Window and gate.** The raw trace covers T to T + 240.1 µs. The latest drive end is T + 33.2 µs at 2.4 µs and
  T + 36.8 µs at 9.6 µs, well inside the window and before the next gate (T + 380 µs).
- **The latch.** It was read where the cell fired: c1_0 at 2.4 µs latched at T + 28.124 µs (net) and T + 28.081 µs
  (swap). c1_1 did not fire at 2.4 µs, and neither cell fired at 9.6 µs.
- **The extra trial at 4.8 µs** (added at the coordinator's request, 21:45Z, because no latch was read at 9.6): 2 runs,
  net and swap, from 21:47:40Z to 21:55:12Z. Both are done, with deck_identical true. The dates were applied exactly
  (9.6 and 14.4 µs). The raw trace covers T to T + 240.2 µs, and the latest drive end is T + 34.4 µs. c1_0 fired in
  both orders and its latch was read: T + 28.501 µs (net, observed margin +1099 ns) and T + 28.418 µs (swap,
  +1182 ns). c1_1 is s. So a latch is read at a wide separation. For c1_0 the original rule expected +1617 ns and the
  variant +1102 ns; this is outside every count and changes neither k nor B_max.
- **The calls these runs would get.** For 88529 c1_0 (m_cal 4017 ns) the original rule gives +2817 ns (F) at 2.4 µs
  and −783 ns (s) at 9.6 µs. For c1_1 (638 ns) it gives −562 and −4162 ns (both s). These runs are outside every count.

**B_max = 9.6 µs.** The grid is 2.4, 3.2, 4.0, 4.8, 5.6, 6.4, 7.2, 8.0, 8.8 and 9.6 µs: 10 separations.

## 5. Three predictors, sealed side by side on every reading

- **(i) Always F.**
- **(ii) The original rule.** Expected margin = m_cal − sep/2 (ns). s if ≤ −150, F if ≥ +50, abstain in between.
- **(iii) One corrected variant.** Expected margin = m_cal − sep/2 − k·sep², with the margin in ns and sep in µs. The
  thresholds are the same.
  - **k** is recomputed by fit_k.py: least squares of (observed − expected) against sep², with no intercept, over all
    104 non-zero-separation F readings of step 2 (RESULTS_STEP2.json). These are the K0 cells' readings, the only
    ones scored in step 2; the same k is applied to all 18 cells. It also reports the rms of a linear fit against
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

For each predictor (always-F, original, variant), in BOTH analyses (primary 18, secondary 13), side by side:
- coverage (calls / targeted);
- accuracy on F calls and on s calls, separately;
- the distinct cells and seeds carrying each kind of call;
- the list of wrong calls, with expected and observed margins;
- the cells "out of reach" for each rule (no replacement).

Also stated: what the K0 filter removes in coverage (primary minus secondary: 5 cells, 3 seeds, 100 readings), and
whether it changes accuracy (each predictor's F and s accuracy, primary against secondary, and on the 5 removed cells
alone).

Every table states that separations beyond 1.6 µs are not the network's regime. The control (§3) is reported first.
76876 c1_1 and 96067 c1_0 are reported apart, observed only.

## 8. Inadmissible seeds

See NOTE_INADMISSIBLE.md: the cell and the clause that make eligible_K0 false for 67303, 95656 and 96067.

## 9. Assignment and running

- **Who runs what.** This is a new plan with its own assignment, fixed before the seal to balance the load (owner's
  decision, relayed by the coordinator at 21:47Z): 44 runs per machine (20 grid + 2 control per seed, 2 seeds each),
  5 machines.

  | Helper | Seeds | Calibration records replayed |
  |---|---|---|
  | H1 | 69446, 69132 | H2's OFFICIAL records, research/xor-step2-helper-H2 at 4cc88f30, helper_H2_reassigned_from_H1/ |
  | H2 | 67303, 95656 | H2's own records |
  | H3 | 76876, 50009 | H3's own records |
  | H4 | 74900, 55211 | H4's own records |
  | H5 | 81338, 96067 | H5's own records |

  - **Not a second attempt.** H1 replays the same official records, and the simulation is deterministic. H1's own
    diagnostic stage-D attempts stay unused.
  - **Cross-machine check.** The 1.6 µs control readings of 69446 and 69132 must reproduce step 2, which ran on H2, so
    they also check H1 against H2.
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
