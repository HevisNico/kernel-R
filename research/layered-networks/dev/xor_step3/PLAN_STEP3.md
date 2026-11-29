# XOR step 3: the 2b variant, frozen, on fresh seeds. Plan (DRAFT)

Dated 2026-11-29. DRAFT for the owner's reading. Nothing is drawn, calibrated or sealed before the owner has read and
approved this plan. It is exploratory development, a prospective descriptive evaluation with no success criterion; it
changes no verdict.

## 0. The question

Do the sep² coefficient and the thresholds of step 2b hold on cells that were used neither to choose the thresholds
nor to fit the quadratic term? The answer this batch can give is "about as good on fresh cells" or "clearly worse".
Step 2b's one wrong cell in 18 is too imprecise to give a rate, and so is this batch.

## 1. Seeds and draw

- **N = 20 seeds, fixed before the draw.** No extension that depends on results. The first 20 admissible seeds are kept,
  even if they give few s calls.
- **The sequence.** The step-2 deterministic sequence continues, with no new scan:
  S_k = 10000 + (H_k mod 90000), H_k = SHA-256 of the ASCII string "kernel-R|xor-step2|XOR3|<k>" read as a big-endian
  integer.
  - It resumes at k = 17. DRAW_STEP2.json records 17 candidates tried, k = 0 to 16.
  - S_k is rejected if S_k is in E', if any 10·S_k + n (n = 0..3) is in E', or if it is already accepted.
- **The exclusion set E'.** E' = EXCLUDED_STEP2.json (sha256 1bf4ef05693b2ba4752bc4c79f3386bff7242039105d545f213288dee1679737,
  48 534 numbers) ∪ the 10 step-2 seeds ∪ their 40 noise seeds.
  - None of those 50 is in E (checked).
  - 88529 and its noise seeds are already in E.
- **Publication.** The draw file gives the 20 seeds in draw order, the rejected candidates with their reason, and the
  last index k examined.
- **Assignment.** Draw index i = 0..19 goes to helper H((i mod 5) + 1): 4 seeds per helper.

## 2. Calibration

- **Stage D at the freeze 5d02acce, solo off by default.**
- **An optional D4 witness.** On the first drawn seed only, a solo audit may be run as a D4 witness. It is announced as
  such before its calibration starts.
- **K0, secondary.** It is computed for ALL seeds with the freeze's constant D4.
  - If the first seed also has a solo audit, both rankings are published side by side; the constant one is used for
    the common table.
  - **This K0 convention differs from step 2**, where the budget used the separation measured by that run's solo scans
    (D4_source "this run's solo scans").
- **The target.** The third two-port read (slot 2) of a first-layer cell, when its simultaneous calibration (2.4 / 2.4
  µs) gives F with a measurable margin. m_cal is defined as in step 2 and 2b: (first arrival + 20 µs) − slot-2 latch, in
  ns.
- **Deferred: the "first read giving F" cells.** Cells with need = 3 (first F predicted at the fourth read) go to a
  separate batch. It needs a driver extension and a check that the preset and the first three rounds are reproduced.
  76876 c1_1 and 96067 c1_0 will be uncounted trials there.

## 3. The predictors, frozen

- **(i) always-F.**
- **(ii) The original rule.** Expected margin = m_cal − 500·sep (ns, sep in µs).
- **(iii) The 2b variant.** Expected margin = m_cal − 500·sep − k·sep², with **k = 22.362415809996453** ns/µs². This is
  the literal constant copied from the 2b seal (PREDICTION_STEP2B.json at 29d1ec4b). It is not recomputed by any script.
- **The thresholds.** A = 150, B = 50 ns: s if the margin is ≤ −150, F if ≥ +50, abstain in between. They are applied
  to unrounded values.
- **Analyses.** The local analysis (every cell with a defined m_cal) is primary; the K0 subset is secondary.

## 4. Grid

- **Mean fixed at 12.0 µs.** Separations 0, 0.8, 1.6, …, 9.6 µs (13 values). Each non-zero separation is run in both
  orders, net and swap as in 2b: 1 + 12 × 2 = 25 runs per seed, 500 runs in all.
- **The zero separation is a separate control in the tally.** It must reproduce the calibration's slot-2 symbol and
  latch.
- **Two ranges, reported separately:** 0.8–1.6 µs (the network's regime) and 2.4–9.6 µs (the widened range).
- **No adaptive stop.** Every run is made.
- **No new replay code.** grid_replay3.py at 08c0258b (sha256 45edfa73…). Only the prediction and analysis scripts are
  adapted.
- **Budget trade-off, if one is needed:** 20 seeds at 0.8 µs steps rather than 10 seeds at 0.4 µs.

## 5. Tally, headline first

For each predictor, side by side as in 2b, in the primary and the secondary analysis:
1. s calls right out of s calls issued, the number of distinct cells carrying them, and the abstentions;
2. then coverage and F correctness;
3. then the number of cells with at least one error, out of the cells that received a call, and the number of seeds
   affected.

## 6. Descriptive, never scored

- **The switch point, per cell, the two orders separately.**
  - When the sequence is monotone: the last separation tested with F and the first with s.
  - If an F reappears after an s, the whole sequence is kept and reported.
- **Late latches, measured with nothing refitted.** For each F, the signed margin = end of the first input (earlier
  arrival + 20 µs) − latch instant. The report gives how many are negative among all F, with cell, separation and
  order. For an s the margin is undefined. (The two 95656 c1_0 errors stay in the 2b tally; they are not carried here.)
- **The expected direction of errors, sealed in words now:** the variant should be too optimistic for small margins:
  it would say F where the cell gives s. At step 2 the per-cell coefficient ranged from about 20 to 29 ns/µs², stronger
  for small m_cal.

## 7. The failure rule, written in this plan

This batch recalibrates, and calibration is where H1 was lost in step 2. PROPOSED, for the owner to confirm:
- **An interrupted attempt** (container lost, timeout, any stage-D run that does not finish) is recorded with its times
  and is never used.
- **Reassignment.** The seed is reassigned once to the next helper in order H1 → H2 → … → H5 → H1, which recalibrates it
  from scratch. The reassignment is published before the new attempt starts.
- **The denominator.** If the second attempt also fails, the seed counts as "not calibrated" in the denominator and is
  not replaced. The 20 seeds stay the 20 drawn.

## 8. Order

1. This plan, approved by the owner.
2. The draw, published.
3. The calibrations (stage D), and the optional D4 witness, announced before it starts.
4. The seal: the predictions on every reading AND the analysis script, pushed together, before the first replay.
5. The replays, per §1's assignment.
6. The tables, opened only after every helper branch is pushed and verified.

## 9. Expected orders of magnitude (from step 2's 10 seeds, so fragile)

- About 33 candidates read.
- About 36 cells with a measurable margin, about 26 of them on K0-admitted seeds.
- 3 to 4 cells with a margin below 1100 ns.
- About 900 counted readings.
- About 5 h on five machines. Calibration time without solo is still to be measured. 2b ran 44 runs per machine in 70
  to 85 min, so the 100 replays per machine here take about 2 h 45.
- Losing a machine on the way is plausible (§7).
