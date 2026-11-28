# XOR step 2: predicting the third-read symbol at IMPOSED times on new development seeds. DRAFT plan

Dated 2026-11-28. First drafted in 03af68e0, then amended per the owner's validation. Nothing in it has been run: not
the seed draw, not stage D, not a replay. It is exploratory development and changes no verdict.

- **Nature of this step.** No success criterion is set. This step is a PROSPECTIVE DESCRIPTIVE EVALUATION: it reports the
  observed counts and pronounces no global "success" verdict.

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
  - No beacon is used: this is development, and the string is fixed in this plan, before any draw.
  - A deterministic draw makes the selection REPRODUCIBLE, not unpredictable. Anyone can recompute the list.
  - What prevents cherry-picking is the order of the public timestamps (§6): the rule, the string, N and the exact
    exclusion file are pushed BEFORE any candidate seed is computed.
- **The exclusion set E.** It is fixed and committed BEFORE the draw. It is the union of:
  1. the frozen EXCLUDED.json of the freeze 5d02acce (15 741 numbers, sha256 d9975dee…), built by draw_seeds.py's scan
     rule over every branch;
  2. a rescan by the same rule (draw_seeds.py's `numbers()` on every line matching its LINE regex) of every
     origin ref that is new, or whose tip differs from the tip recorded in EXCLUDED.json. Text blobs larger than 5 MB
     are skipped and listed, since those are raw traces; this keeps the evidence branches (~23 GB) out of the fetch. The
     refs are fetched by name with `--filter=blob:none`, and the blobs are pulled one by one;
  3. explicitly, the rehearsal-1 XOR3 seeds and every seed named in the rehearsal-1 analysis, the draw, the seals and
     dev/rehearsal1. That includes 27735, 88529, 46230 and 75255, and their noise seeds 10S+0..3.
  - The result is written as EXCLUDED_STEP2.json, with its sha256 and the refs and tips scanned. The branches and
    files skipped by the 5 MB limit are listed in EXCLUDED_STEP2_SKIPPED.txt beside it. Both are pushed before any
    candidate is computed (§6).
  - **Cross-check.** Every candidate is also checked against the already published seed lists, including rehearsal 1's
    seeds AND their noise seeds 10S+0..3. A candidate found there is rejected and listed.
  - **The guarantee holds only for the scope actually checked**: the refs and tips listed, minus the skipped files.
  - **Size of the exclusion (EXCLUDED_STEP2.json, 48 534 numbers).** It rejects 39.6 % of the draw range: a candidate S is
    rejected when S or one of its noise seeds is excluded. Almost all of this comes from the logs of the
    archive/combined-campaign-stop/stage-d branch. This over-exclusion only removes candidates. No cap on the excluded
    fraction is applied in this development step (the owner's decision).
- **Rejection.** S_k is rejected if S_k ∈ E, if any of 10·S_k + n (n = 0..3) ∈ E, or if S_k was already accepted.
- **Count.** The first **N = 10** accepted seeds, in draw order. No seed is added, dropped or replaced afterwards.
  N stays 10 even if few s calls result. There is no automatic extension. Any further search for fragile cells is a
  SEPARATE batch, announced beforehand and reported separately.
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
- **A = 150 ns and B = 50 ns**, unchanged for this batch. The abstention zone is the open interval (−150, +50) ns.
- **Exact values.** The thresholds apply to the UNROUNDED values: m_cal from the latch in integer ns as stage D records
  it, minus exactly s/2. The computed expected margin is published beside every call. The boundaries, in m_cal:

  | Sep | s called iff | F called iff | Abstain iff |
  |---|---|---|---|
  | 0 | m_cal ≤ −150 (cannot occur for an F calibration read) | m_cal ≥ 50 | 0 < m_cal < 50 |
  | 0.8 | m_cal ≤ 250 | m_cal ≥ 450 | 250 < m_cal < 450 |
  | 1.2 | m_cal ≤ 450 | m_cal ≥ 650 | 450 < m_cal < 650 |
  | 1.6 | m_cal ≤ 650 (equality included) | m_cal ≥ 850 | 650 < m_cal < 850 |

  At 1.6 µs the calculation is exact: s is called iff m_cal ≤ 650 ns, equality included.
- **Where these values come from.** They were CHOSEN ON THE FOUR DEVELOPMENT CELLS and are NOT validated.
  - On those cells, F was observed at expected margins −5 ns (observed −35 and −19 ns) and +38 ns (observed −25 to
    +12 ns).
  - `s` was observed at expected margins of −162 ns and below.
  - A puts the `s` boundary just inside the closest observed `s` (−162).
  - B is set above the two F points that came closest to their input's end (−5 and +38). Both of those would be
    abstentions under this rule.
  - Zero is not used as a boundary: step 1 observed an F 35 ns past the end of the first input.
  - **Caveat.** The development case at −162 ns lies only 12 ns from the s boundary.
- **Applies to** two-port reads of `both` cells at the third read only.

## 5. Counting and reports, fixed in advance

- **First number, at the top of the results.** On how many NEW cells was an s called while the simultaneous calibration
  gave F, and how many of those calls were verified? Both are given per cell and per reading.
- **Two reports, both fixed now:**
  - **The full table**: all 180 targeted readings.
  - **The main table for the effect of separation**: the 160 readings at non-zero separation. The 20 simultaneous
    readings are a control, reported in the full table.
- **Decision and execution are kept apart.** Both tables separate the SEALED DECISION from the EXECUTION.
  - The sealed decision is F, s, abstain, or "no prediction". "No prediction" means the seed had no stage-D prediction
    or m_cal is undefined, and the reason is given.
  - The execution is "reading done" or "missing" (the replay failed, status ≠ done, or the deck is not identical).
  - A prediction that was issued but whose replay failed stays visible as "issued, not verified". It never disappears
    and never becomes an abstention.
- **Counts**, each with its denominator, overall and split by separation (0, 0.8, 1.2 at mean ≠ 12.0, 1.6):
  - T = targeted readings (180, or 160 in the main table).
  - N_np = no prediction.
  - P = issued calls (F or s).
  - Ab = abstentions.
  - T = N_np + P + Ab.
  - Of the P calls: V = verified (the reading was done), and P − V = issued, not verified.
  - **Coverage** = P / T, and P / (T − N_np).
  - **Accuracy** = correct / V, given separately for the F calls and the s calls. Every wrong call is listed with its
    expected and observed margins.
  - If there is no s call: "zero s calls; s accuracy not estimable". That is itself a result on the rule's coverage.
  - The number of distinct CELLS and distinct SEEDS that carry the s calls, and the same for the F calls.
  - Every abstention is listed with its expected margin and its observed symbol (reported, not scored).
- **No pooling.** Step 1's four cells are not pooled with step 2. Nothing is dropped after the table is opened.

## 6. Order, with public timestamps

Each push is made with the owner's direct approval, in the worker's session.

- **(a)** Push together: this amended plan (with the draw rule), EXCLUDED_STEP2.json with its sha256, and
  EXCLUDED_STEP2_SKIPPED.txt. This happens BEFORE any candidate seed is computed.
- **(b)** Compute the 10 seeds, and push DRAW_STEP2.json BEFORE stage D.
- **(c)** Calibrate: stage D on the 10 seeds.
- **(d)** Push PREDICTION_STEP2.json, covering all 180 readings, BEFORE the first replay. It has one line per targeted
  reading: seed, cell, separation, mean, order, dates, m_cal, the unrounded expected margin, and the sealed decision
  (F, s, abstain, or no prediction with its reason). The generalised driver, the calibration records and their sha256
  go with it.
- **(e)** Run the replays, then open the tables.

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

## 8. Distribution over machines

There are six machines: the integrator (the XOR step-1 worker) and five helpers, H1 to H5.
- The integrator alone writes and seals the plan, the exclusion set, the draw and PREDICTION_STEP2.json.
- **Seed assignment**, fixed now, before the draw.
  - Draw index k = 0..9 (in DRAW_STEP2.json order) goes to helper H((k mod 5) + 1). Each helper gets 2 seeds: H1 gets
    k = 0 and 5, H2 gets k = 1 and 6, and so on.
  - The integrator keeps no seed. It verifies, integrates and seals.
- **The chain check, before anything runs.** Each machine, the integrator included (already done in step 1), must:
  - pass `envcheck_layered4.py check`;
  - reproduce the published XOR3_88529 case 3 with replay.py of 9618a665. The symbols, the latch (within 0.1 µs), u
    (within 1 µV) and the common max must match REPLAY_TABLE.json. The replay.raw data block must be byte-identical to
    the published raw; only its Date header line may differ.
  - A machine that fails this check runs nothing, and the failure is reported.
- **The hand-off.**
  - Each helper runs the calibration (§2) on its seeds, from the freeze 5d02acce and the pushed plan and draw. It then
    pushes its calibration records to research/xor-step2-helper-Hn, with the owner's direct approval in its own session.
    The records are D/record.json, D/prediction.json, D/fit_d.json and D/input.spice per seed, the commands and run logs,
    the ENVCHECK.json, and a SHA256SUMS.txt of every pushed file. No file over 50 MB.
  - The integrator fetches each helper branch by name and verifies every sha256. It computes m_cal for all 20 cells from
    the D/record.json files, then writes PREDICTION_STEP2.json for all 10 seeds.
  - The prediction is sealed (pushed, §6 (d)) BEFORE ANY replay on ANY machine.
  - The replays are then assigned by the same rule (the helper that calibrated a seed replays it). The replay outputs
    (replay.json files, the raws' sha256, the logs) are pushed to the same helper branch. The integrator fetches them,
    verifies them, and opens the tables.
- **When a machine fails.** A machine fails if it cannot pass the chain check, or does not deliver a seed's records.
  - Its seeds go to the next machine in the cycle: H1 → H2 → H3 → H4 → H5 → H1. Seeds of a failed replacement move on
    the same way.
  - If every helper fails, the integrator runs them.
  - Every reassignment is reported, with its reason and time. No seed is dropped.
  - A seed whose calibration still cannot be obtained is counted as "no prediction" (§5), never replaced.
