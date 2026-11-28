# XOR step 2: predicting the third-read symbol at IMPOSED times on new development seeds. DRAFT plan

Dated 2026-11-28. This is a DRAFT for the owner's review. Nothing in it has been run: not the seed draw, not stage D,
not a replay. It is exploratory development and changes no verdict.

## 0. Background (step 1, research/xor-step1)

- **The four development cells.** XOR3_27735 c1_0/c1_1 and XOR3_88529 c1_1/c1_0, replayed at the third read (lesson
  slot 2) with imposed input dates.
- **What step 1 observed.**
  - At mean 12.0 µs the two refuted cells give F at 0 and 0.8 µs separation, then `s` at 1.6 µs. The witnesses give F
    everywhere.
  - Reversing the port order kept every symbol.
  - At 1.2 µs (mean 11.8 or 12.2, in each of the four conditions), 27735 c1_0 gives `s` and 88529 c1_1 gives F.
- **The margin.** The time margin is (end of the first input) − (latch). It is described against the
  isolated-calibration margin m_cal: +395, +638, +2 755 and +4 017 ns.
- **The rule below is fitted on those four cells only.** Step 2 tests it on new seeds.

## 1. Seed selection, fixed before any cell is seen

- **Candidates.** S_k = 10000 + (H_k mod 90000), with H_k the SHA-256 of the ASCII string `kernel-R|xor-step2|XOR3|<k>`
  read as a big-endian integer, for k = 0, 1, 2, ….
  - No beacon is used: this is development, and the string is fixed by this commit, before any draw.
  - Anyone can recompute the list.
  - Cherry-picking is excluded because the rule, the string and the count are committed before any candidate is
    computed or any cell looked at.
- **The exclusion set E.** It is fixed and committed BEFORE the draw. It is the union of:
  1. the frozen EXCLUDED.json of the freeze 5d02acce (15 741 numbers, sha256 d9975dee…), built by draw_seeds.py's scan
     rule over every branch;
  2. a rescan by the same rule (draw_seeds.py's `numbers()` on every line matching its LINE regex) of every
     origin ref that is new, or whose tip differs from the tip recorded in EXCLUDED.json. Text blobs larger than 5 MB
     are skipped and listed, since those are raw traces; this keeps the evidence branches (~23 GB) out of the fetch. The
     refs are fetched by name with `--filter=blob:none`, and the blobs are pulled one by one;
  3. explicitly, the rehearsal-1 XOR3 seeds and every seed named in the rehearsal-1 analysis, the draw, the seals and
     dev/rehearsal1. That includes 27735, 88529, 46230 and 75255, and their noise seeds 10S+0..3.
  - The result is written as EXCLUDED_STEP2.json, with its sha256 and the refs and tips scanned. It is committed
    locally before the draw.
- **Rejection.** S_k is rejected if S_k ∈ E, if any of 10·S_k + n (n = 0..3) ∈ E, or if S_k was already accepted.
- **Count.** The first **N = 10** accepted seeds, in draw order. No seed is added, dropped or replaced afterwards.
- **Cells.** XOR3 has two two-port cells, the `both` gates andL = c1_0 and andR = c1_1 (specs/xor3.json). So 20
  two-port cells are expected.
- **A seed with no stage-D prediction** (status ≠ done, or eligible_K0 false) is COUNTED as such, with its two cells,
  and is not replaced. Its readings go to "readings that did not occur" (§5).

## 2. Calibration (stage D, as frozen)

- **The pipeline.** For each seed, the frozen per-instance pipeline of the campaign up to stage D, with no stage N and
  no seal push:
  - the deck (stage_d6.py deck);
  - the inverter in-deck measurement (kit d599300);
  - stage D (stage_d6.py run, overlay config_inverter_c5.json).
  The code is the freeze 5d02acce, on the pinned chain checked by envcheck_layered4.py. The exact commands are taken
  from campaign.py and recorded per seed.
- **The predictor, per cell.** m_cal = (2.4 µs + 20 µs) − (stage-D latch of the third read, in µs from slot 2's T),
  in ns. This is measured exactly as for the four step-1 cells.
  - 2.4/2.4 µs are stage D's simultaneous arrivals.
  - 20 µs is tu, the drive length of each input.
- **When m_cal is undefined.** If stage D's slot-2 read of a cell is not a two-port read, or is not F, m_cal is
  undefined. The cell's readings then go to "did not occur" (§5) and get no prediction.

## 3. Imposed times (slot 2 only, as in replay.py and grid_replay2.py)

- **Mean 12.0 µs**, separations 0, 0.8 and 1.6 µs.
- **1.2 µs is NOT legal at mean 12.0.** The noise grid step is 0.4 µs from T (noise_step 4e-7, offset 1e-7, T on the
  grid), so ±0.6 µs is off the grid. As in step 1, 1.2 µs is run at the two nearest legal means, 11.8 µs (11.2/12.4)
  and 12.2 µs (11.6/12.8).
  - Those readings are labelled "mean ≠ 12.0".
  - They are counted in their own line of every table, as well as in the total.
- **Both port orders** at every non-zero separation.
- **Targeted readings per cell: 9.**

  | Sep (µs) | Mean (µs) | Readings | Dates |
  |---|---|---|---|
  | 0 | 12.0 | 1 | 12.0/12.0 |
  | 0.8 | 12.0 | p1 ahead, p2 ahead | 11.6/12.4, 12.4/11.6 |
  | 1.6 | 12.0 | p1 ahead, p2 ahead | 11.2/12.8, 12.8/11.2 |
  | 1.2 | 11.8 | p1 ahead, p2 ahead | 11.2/12.4, 12.4/11.2 |
  | 1.2 | 12.2 | p1 ahead, p2 ahead | 11.6/12.8, 12.8/11.6 |

- **Totals.** 10 seeds × 2 cells × 9 = **180 targeted readings**.
- **Runs.** Each run sets both cells of a seed, with the order chosen per cell. At each (separation, mean) there is a
  "net" run (c1_0 p1 ahead, c1_1 p2 ahead) and a "swap" run, plus one run at 0. That is 9 runs per seed and 90 in all.
- **Time.** At about 8 minutes per run, 4 at a time, the replays take about 3 hours. Stage D's time per seed is
  measured on the first seed and reported before the rest are run.
- **The driver.** grid_replay2.py, generalised from its two hard-coded instances to any XOR3 instance (cells c1_0 and
  c1_1). That change is committed before calibration.

## 4. The rule, fixed now

- **Expected margin** = m_cal − separation/2, in ns. It is used unchanged at means 11.8 and 12.2: at s = 0, the latch
  relative to the mean did not change with the mean in step 1. That is a convention of the rule.
- **The calls.**
  - **s** if the expected margin ≤ −A;
  - **F** if the expected margin ≥ +B;
  - **abstain** in between.
- **A = 150 ns and B = 50 ns.** The abstention zone is the open interval (−150, +50) ns.
- **Where these values come from.** They were CHOSEN ON THE FOUR DEVELOPMENT CELLS and are NOT validated.
  - On those cells, F was observed at expected margins −5 ns (observed −35 and −19 ns) and +38 ns (observed −25 to
    +12 ns).
  - `s` was observed at expected margins of −162 ns and below.
  - A puts the `s` boundary just inside the closest observed `s` (−162).
  - B is set above the two F points that came closest to their input's end (−5 and +38). Both of those would be
    abstentions under this rule.
  - Zero is not used as a boundary: step 1 observed an F 35 ns past the end of the first input.
- **Applies to** two-port reads of `both` cells at the third read only.

## 5. Counting, fixed in advance

Every count is given with its denominator, overall and split by separation (0, 0.8, 1.2 at mean ≠ 12.0, 1.6).

- **Targeted readings T = 180.** They split into:
  - **D:** readings that did not occur. The seed had no stage-D prediction, m_cal is undefined, or the replay failed
    (status ≠ done, or deck not identical). Each is listed with its reason.
  - **P:** predicted (F or s).
  - **Ab:** abstained. Each is listed with its expected margin and its observed symbol.
  - So T = D + P + Ab.
- **Coverage** = P / T, and also P / (T − D).
- **Accuracy** = (correct calls) / P. Every wrong call is listed with its expected and observed margins. Accuracy is
  also given separately for the F calls and the s calls.
- **Reported, not counted.** The observed symbol of every abstained reading.
- **The 0 µs readings are counted like the others.** They are called F whenever m_cal ≥ +B, which holds for every cell
  whose stage-D third read latched more than 50 ns before its input's end.
- **No pooling.** Step 1's four cells are not pooled with step 2. Nothing is dropped after the table is opened.

## 6. Sealing

1. The plan is committed locally, then EXCLUDED_STEP2.json, then the draw (DRAW_STEP2.json), each before the next step.
2. Stage D runs on the N seeds.
3. **The prediction file** PREDICTION_STEP2.json is written AFTER calibration and BEFORE any replay. It holds one line
   per targeted reading: seed, cell, separation, mean, order, dates, m_cal, expected margin, and call (F, s or abstain).
   Readings that will not occur are marked with their reason.
4. The plan, the exclusion set, the draw, the calibration records and the prediction file are pushed, each with the
   owner's direct approval, so that GitHub timestamps the prediction before any replay runs.
5. Only then are the replays run and the table opened.

## 7. What step 3 will need (prediction in the network). Outline only

- **Arrival ranges before the run.** Each cell's port arrival range must be bounded before the network run (from the
  timing constants skew, dmax_design and delta, and the upstream cells' predicted emissions). The rule then needs a
  worst case over that range: the largest separation and the earliest first arrival in the range.
- **The mean.** Step 1 tested only 11.8, 12.0 and 12.2 µs. Arrival means elsewhere need either their own calibration or
  a stated reason the margin carries over.
- **Other reads.** Only the third read was studied. Every two-port read of every round needs the same treatment, and
  the first symbols, which the cell must keep silent (`s`), need the opposite check: no early F.
- **Coupling.** Step 1 found a negligible cross-cell effect between the two studied cells (≤ 0.001 µs). The network
  deck couples more cells.
- **Noise.** Noisy rounds (K3) shift the margins. The abstention zone would need to grow with the noise budget.
- **Abstentions.** An abstained cell makes its whole word, and the network's prediction, an abstention. How that is
  counted must be preregistered.
- **Preregistration.** As in the campaign: a frozen rule, a drawn seed list, and a pushed prediction before the runs.
