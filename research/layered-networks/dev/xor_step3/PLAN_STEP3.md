# XOR step 3: the 2b variant, frozen, on fresh seeds. Plan

Dated 2026-11-29. Approved by the owner on 2026-11-29. The reviewed text (sha256
8dd7131417deb95fae56b87924f238b4116ea229a04b8cfb61386e120b1a0578) was pushed publicly at 2026-11-29T06:09:31Z as
0b051ac8; this commit changes only the plan's status. Nothing is drawn, calibrated or sealed before this approved plan
is public. It is exploratory development, a prospective descriptive evaluation with no success criterion; it changes no verdict.

## 0. The question

Do the sep² coefficient and the thresholds of step 2b hold on cells that were used neither to choose the thresholds
nor to fit the quadratic term?

The evaluation is descriptive. It reports the number of errors and their distribution by cell. No threshold is
announced, so it does not decide between "about as good" and "clearly worse".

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

- **Stage D at the freeze 5d02acce, with solo DISABLED on all 20 seeds.** There is no D4 witness.
- **K0, secondary.** It is computed for all seeds with the freeze's constant D4, so the K0 convention is identical
  everywhere in this batch. **It differs from step 2**, where the budget used the separation measured by that run's
  solo scans (D4_source "this run's solo scans").
- **The target.** The third two-port read (slot 2) of a first-layer cell.
- **Measurable margin.** For an official calibration finished within the deadline, the cell's slot-2 read must be a
  two-port read at the planned simultaneous arrivals, with emission F and a recorded, finite latch instant. m_cal is
  then the end of the first input minus the latch instant. A positive, zero or negative value is admissible.
  - Why zero and negative are kept: a latch exactly at the end of the input gives zero, and excluding it would leave a
    hole exactly at the boundary under study.
- **Deferred: the "first read giving F" cells.** Cells with need = 3 (first F predicted at the fourth read) go to a
  separate batch. It needs a driver extension and a check that the preset and the first three rounds are reproduced.
  76876 c1_1 and 96067 c1_0 will be uncounted trials there. In this batch, cells whose third read is not F in
  calibration (need = 3) count as "no prediction" among the 40 targeted cells; their symbols observed in the replays
  are reported separately and never scored, as in 2b (§5).

## 3. The predictors, frozen

- **(i) always-F.**
- **(ii) The original rule.** Expected margin = m_cal − 500·sep (ns, sep in µs).
- **(iii) The 2b variant.** Expected margin = m_cal − 500·sep − k·sep², with **k = 22.362415809996453** ns/µs². This is
  the literal constant copied from the 2b seal (PREDICTION_STEP2B.json at 29d1ec4b). It is not recomputed by any script.
- **The thresholds.** A = 150, B = 50 ns: s if the margin is ≤ −150, F if ≥ +50, abstain in between. They are applied
  to unrounded values.
- **The mean does not enter the formula**, as in step 2.
- **Analyses.** The local analysis (every cell with a measurable margin) is primary; the K0 subset is secondary.

## 4. Grid

- **The main grid.** Mean fixed at 12.0 µs. Separations 0, 0.8, 1.6, …, 9.6 µs (13 values). Each non-zero separation is
  run in both orders, net and swap as in 2b: 1 + 12 × 2 = 25 runs per seed, 500 runs in all.
- **The zero-separation control.** It is a separate control in the tally. The calibration's inputs are at 2.4 / 2.4 µs
  and the replay's at 12.0 / 12.0 µs, so the comparison uses the latch delay measured from input arrival (equivalently
  the signed margin), not absolute instants.
  - Pass: the same symbol and, if F, a delay equal to within 0.1 µs; if s, the symbol alone.
  - Example: 76876 c1_0 gives F on both sides, 2514 ns in calibration against 2529 ns in the replay.
  - On failure, the control and the cell stay visible, and the affected scores are flagged.
  - For context: in RESULTS_STEP2.json the calibration/replay gap at zero separation ranges from −1 to +15 ns over the
    13 admitted cells.
- **Two ranges, reported separately:** 0.8–1.6 µs (the main range at mean 12.0 µs) and 2.4–9.6 µs (the widened range).
  - In rehearsal 1, the exact 13.2 / 11.2 µs schedule (separation 2.0 µs) was observed only on c1_1: on 29179 without
    noise (all 10 of its two-port reads there), and once in a noisy round of another seed (75255 N2). c1_0 is at
    11.2 / 12.8 µs on all six seeds. Six seeds: a fact, not a frequency (§10).
- **No adaptive stop.** Every run is made.
- **No new replay code.** grid_replay3.py at 08c0258b (sha256 45edfa73…). Only the prediction and analysis scripts are
  adapted.
- **Budget trade-off, if one is needed:** 20 seeds at 0.8 µs steps rather than 10 seeds at 0.4 µs.

## 5. Tally, headline first

- **Who is counted.** All 40 targeted cells stay visible in the tally, including a cell with no measurable margin and a
  seed whose attempts all fail.
- **Three categories, kept separate:** "no prediction", "abstention", and "call issued but not verified". A need = 3
  cell (third read not F in calibration) is "no prediction"; its observed symbols are reported separately, never scored.
- **The denominators.** Zero separation is a separate control, so the main non-zero tally starts from 960 targeted
  readings (40 cells × 12 separations × 2 orders). For each rule, coverage is reported over all targeted readings,
  then over the analysable population.
- **A machine missing after the seal.** Its calls stay sealed and count as not verified, unless the planned
  replacement replays the same calibration.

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

## 7. The failure rule

This batch recalibrates, and calibration is where H1 was lost in step 2.

- **Timeout.** If the 7200 s elapsed-time timer of a stage-D attempt expires, the seed is "not calibrated", with NO
  reassignment. A process killed by the timer counts as a timeout.
  - Reason: an equal compute budget for all. Simulation determinism does not guarantee the same elapsed time on two
    machines.
- **Interruption.** If a documented infrastructure interruption happens before the deadline (machine lost, process
  killed by something other than the timer), ONE reassignment is allowed, with a fresh timer, to the next helper in
  order H1 → H2 → … → H5 → H1. That helper recalibrates from scratch.
- **A second failure** of any kind makes the seed "not calibrated". It is not replaced; the 20 seeds stay the 20 drawn.
- **An interrupted attempt** is recorded with its times and is never used.
- **Load.** At most TWO simultaneous stage-D calibrations per machine: four seeds in two waves, in the planned
  assignment order.
  - A reassigned seed waits for a free slot.
  - Its 7200 s start at the actual start of D; the waiting time is recorded separately.
- **Announcement.** A reassignment is "reported to the coordinator before the relaunch, published with the seal"
  ("signalée au coordinateur avant la relance, publiée avec le scellé").
  - Before the second attempt starts, the coordinator receives a timestamped message giving the seed, the source
    machine, the reason and the destination.
  - The log is then pushed with the seal.
  - This authorises the planned reassignment without a new night-time approval.
- **Not-yet-started seeds of a lost machine** (for example its second wave). They have had no attempt. They move to the
  next helper in order H1 → … → H5 → H1, and this move does NOT consume the single reassignment. They queue under the
  two-at-a-time load rule, and their 7200 s start at the actual start of D.
- **What documents an interruption.** It is recorded at the time, from objective evidence: a change of `uptime -s`
  (container replaced), the process absent without the timer having fired, and the last line of the run's log with its
  timestamp. An interruption cannot be declared after the fact on a seed that was merely running slowly; without such
  evidence, the timer rule applies.
- **Per-machine chain check**, as in PLAN_STEP2 §8.
  - Before its first calibration, each machine must pass `envcheck_layered4.py check` and reproduce the published
    XOR3_88529 case 3 with replay.py of 9618a665: the same symbols, latches within 0.1 µs, and the raw data
    byte-identical.
  - The same check runs again after any container loss.
  - A machine that fails computes nothing, and its seeds follow the not-yet-started rule above.
  - The ENVCHECK.json is published with that machine's records.
- **Replays.** Replays go to the machine that holds the official calibration. An interrupted replay may be relaunched
  freely, because the prediction is already sealed. A reading still missing at the end stays "issued, not verified".

## 8. Order

1. This plan, approved by the owner and pushed publicly before the first candidate is computed.
2. The draw, published.
3. The calibrations (stage D, solo disabled).
4. The seal: the predictions on every reading AND the analysis script, pushed together, before the first replay. The
   seal also contains the 80 complement readings (§10), with all three predictors.
5. The replays, per §1's assignment and §7.
6. The tables, opened only after every helper branch is pushed and verified.

## 9. Expected orders of magnitude (from step 2's 10 seeds, so fragile)

- About 33 candidates read.
- About 36 cells with a measurable margin, about 26 of them on K0-admitted seeds.
- 3 to 4 cells with a margin below 1100 ns.
- **Runs:** 500 main + 40 complement (§10) = 540.
- **Readings:** 960 non-zero main + 40 zero-separation controls + 80 complement.
- About 5 h on five machines. Calibration time without solo is still to be measured. 2b ran 44 runs per machine in 70
  to 85 min, so the 108 replays per machine here (4 seeds × 27) take about 3 h to 3 h 30.
- Losing a machine on the way is plausible (§7).

## 10. Targeted complement at 11.2 / 13.2 µs, reported separately

- **What is added.** The 500 main runs and their tally stay as planned. In addition, the exact schedule 11.2 / 13.2 µs
  and its reverse 13.2 / 11.2 µs (separation 2.0 µs, mean 12.2 µs): 2 runs per seed, 40 runs, 80 targeted readings.
- **Reported separately**, with the order observed in the network identified in the table.
  - **What was observed.** In rehearsal 1, the exact 13.2 / 11.2 µs schedule was observed only on c1_1: on 29179
    without noise (all 10 of its two-port reads there), and once in a noisy round of another seed (75255 N2). c1_0 is
    at 11.2 / 12.8 µs on all six seeds.
  - **The mechanism.** The separation is set by the inverter that feeds the cell: inverter 0 feeds c1_1 and inverter 1
    feeds c1_0. Each inverter's latch is stable to 1–7 ns over a run without noise, and to 10–18 ns with noise. On
    29179, inverter 0 latches at 10.449–10.450 µs and inverter 1 at 10.359–10.363 µs.
  - **Both cells are kept.** Nothing in the mechanism distinguishes the two cells. Besides 29179's inverter 0, four
    inverters are within 40 ns of the 10.4 µs step: three on the c1_0 side and one on the c1_1 side.
  - **Network order.** The driver's "net" run puts both cells in network order (40 of the 80 readings). Only c1_1 net
    (20 of the 80) matches a schedule actually observed in the network.
  - Six seeds: a fact, not a frequency.
- **The rule applies unchanged.** The mean does not enter the formula, as in step 2.
- **Scope.** Because the mean also changes, this complement answers "does the rule predict the symbol at these exact
  timings?". It does not let a difference from the 12.0 µs grid be attributed to the separation alone.
- **The frozen variant's exact thresholds at 2.0 µs.** It subtracts 1000 + 4k ≈ 1089.45 ns from m_cal. With
  calibration margins recorded in whole nanoseconds:
  - m_cal ≤ 939 ns → s;
  - 940 to 1139 ns → abstain;
  - m_cal ≥ 1140 ns → F.
- **Expectation, sealed in words:** "Mostly F calls are expected. The estimate of three or four cells below 1140 ns
  includes abstentions; the number of s calls could be zero."
- **The tally.** always-F is kept side by side. First come s calls right out of s issued, the cells concerned and the
  abstentions. The reference's score will be known after the replays.
