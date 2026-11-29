# XOR step 3: report

Development only. This report describes the analysis of the step-3 replays. Everything in it was made by the sealed
`analyze_step3.py` (ab62437a…) on the sealed `PREDICTION_STEP3.json` (a36253b1…) and the 540 replay files. No threshold,
rule or population was changed after the seal; `PLAN_STEP3.md` (49a9656f…) stays descriptive, with no success criterion.

**Order of events**
1. The seal was pushed first: research/xor-step1 went to 11ef35a9 at 09:57:34Z (GitHub record, "push
   8da07aff..11ef35a9"; the pushing machine's record gives the same time).
2. The first replay run started at 10:03:16Z. All 540 runs started after the push (run metadata and runner logs of every
   batch).
3. The LOG of the H2 deviation was pushed at 13:14:37Z (b44637c4), before any moved run.
4. The last replay branch was public at 14:19:45Z.
5. The tables were opened only after the two blind checks of the five batches (PLAN §8, item 6). The GO was given at
   14:21:46Z.
6. The brief forbade reading any symbol before the tables were opened. The batch notes of H1, H3 and H4 state that no
   symbol or latch was read. Those of H2 and H5 do not say so (not verified; H2's published runner reads only
   deck_identical).

- **Inputs.** The 540 `replay.json` files come from the five replay branches: H1 2fa13d25, H2 d82ab936, H3 42b344e9,
  H4 343915c7, H5 5207ad4e. They hold 20 seeds × 27 runs, each run carrying both cells: 1 080 sealed readings (40 control,
  960 grid, 80 complement), each present exactly once.
- **How the output was made.** `RUN_STEP3.txt` gives the command. The stdout (`ANALYZE_STEP3_STDOUT.txt`) has sha256
  0b12de3c…, and the full output (`RESULTS_STEP3.json`) has sha256 03d04c7f….
- **Usability.** All 540 replays were usable: status done and deck_identical true. None was rejected, and no
  observation fell outside the sealed readings.
- **The reference.** Every tally below is the reference (`reference_all_cells`). The variants without 43683 c1_1, without
  43683 c1_1 and 86904 c1_1, and without control-failed cells are information only. They are in the stdout and give the
  same three criterion inputs.

## 1. Zero-separation control (PLAN §4)

- **The 34 cells with a measurable margin** all pass: symbol F, and latch delay within 0.1 µs of 20 µs − m_cal. The
  largest gap is 8 ns. No cell is flagged.
- **The 6 cells with no prediction** (90554 c1_0, 96594 c1_1, 69315 c1_1, 40160 c1_1, 84377 c1_0, 96590 c1_0) are observed
  only. All six give s at the control. Across their 156 non-zero readings they also give s every time. They are never
  scored.

## 2. Main grid (PLAN §5), 960 non-zero readings at mean 12.0 µs

Columns:
- **s right / verified:** correct s calls out of the s calls that were checked against a replay.
- **cells with s:** distinct cells that received an s call.
- **abst.:** abstentions.
- **coverage:** calls issued out of all targeted readings; the primary analysis has 144 "no prediction" readings, the K0
  analysis 336.
- **F right / verified:** correct F calls out of the F calls that were checked.
- **cells with error:** cells with at least one wrong call, out of the cells that received a call.

**Primary analysis (34 cells)**

| predictor | range | s right / verified | cells with s | abst. | coverage | F right / verified | cells with error | seeds |
|---|---|---|---|---|---|---|---|---|
| always_F | whole grid | 0/0 | 0 | 0 | 816/960 | 331/816 | 34/34 | 20 |
| always_F | main 0.8–1.6 | 0/0 | 0 | 0 | 136/160 | 115/136 | 8/34 | 7 |
| always_F | widened 2.4–9.6 | 0/0 | 0 | 0 | 680/800 | 216/680 | 34/34 | 20 |
| original | whole grid | 390/390 | 30 | 34 | 782/960 | 330/392 | 21/34 | 16 |
| original | main 0.8–1.6 | 16/16 | 7 | 6 | 130/160 | 114/114 | 0/34 | 0 |
| original | widened 2.4–9.6 | 374/374 | 30 | 28 | 652/800 | 216/278 | 21/34 | 16 |
| **variant** | whole grid | 475/482 | 34 | 24 | 792/960 | 310/310 | 4/34 | 4 |
| **variant** | main 0.8–1.6 | 16/16 | 7 | 8 | 128/160 | 112/112 | 0/34 | 0 |
| **variant** | widened 2.4–9.6 | 459/466 | 34 | 16 | 664/800 | 198/198 | 4/34 | 4 |

**K0 secondary analysis (26 cells)**

| predictor | range | s right / verified | cells with s | abst. | coverage | F right / verified | cells with error | seeds |
|---|---|---|---|---|---|---|---|---|
| always_F | whole grid | 0/0 | 0 | 0 | 624/960 | 234/624 | 26/26 | 16 |
| always_F | main 0.8–1.6 | 0/0 | 0 | 0 | 104/160 | 89/104 | 6/26 | 5 |
| always_F | widened 2.4–9.6 | 0/0 | 0 | 0 | 520/800 | 145/520 | 26/26 | 16 |
| original | whole grid | 318/318 | 24 | 30 | 594/960 | 233/276 | 15/26 | 12 |
| original | main 0.8–1.6 | 10/10 | 5 | 6 | 98/160 | 88/88 | 0/26 | 0 |
| original | widened 2.4–9.6 | 308/308 | 24 | 24 | 496/800 | 145/188 | 15/26 | 12 |
| **variant** | whole grid | 381/382 | 26 | 20 | 604/960 | 222/222 | 1/26 | 1 |
| **variant** | main 0.8–1.6 | 10/10 | 5 | 8 | 96/160 | 86/86 | 0/26 | 0 |
| **variant** | widened 2.4–9.6 | 371/372 | 26 | 12 | 508/800 | 136/136 | 1/26 | 1 |

**Abstentions, observed afterwards and never scored**
- Variant, primary: 14 F and 10 s. Variant, K0: 11 F and 9 s.
- Original, primary: 1 F and 33 s. Original, K0: 1 F and 29 s.

## 3. Complement (PLAN §10), 80 readings at 11.2 / 13.2 µs (separation 2.0 µs, mean 12.2 µs)

| analysis | predictor | s right / verified | cells with s | coverage | F right / verified | cells with error |
|---|---|---|---|---|---|---|
| primary | always_F | 0/0 | 0 | 68/80 | 52/68 | 8/34 |
| primary | original | 16/16 | 8 | 68/80 | 52/52 | 0/34 |
| primary | **variant** | 16/16 | 8 | 68/80 | 52/52 | 0/34 |
| K0 | always_F | 0/0 | 0 | 52/80 | 40/52 | 6/26 |
| K0 | original | 12/12 | 6 | 52/80 | 40/40 | 0/26 |
| K0 | **variant** | 12/12 | 6 | 52/80 | 40/40 | 0/26 |

## 4. The owner's table (OWNER_CRITERION_STEP3.md), frozen variant, reference

The "abst. only" column counts cells whose calls in the range were all abstentions.

| analysis | range | readings | cells with F | cells with s | abst. only | cells with error | s right / verified | F right / verified |
|---|---|---|---|---|---|---|---|---|
| primary (34) | 0.8 | 68 | 30 | 1 | 3 | 0 | 2/2 | 60/60 |
| primary (34) | 1.6 | 68 | 26 | 7 | 1 | 0 | 14/14 | 52/52 |
| primary (34) | 2.0 complement | 68 | 26 | 8 | 0 | 0 | 16/16 | 52/52 |
| primary (34) | widened 2.4–9.6 | 680 | 25 | 34 | 0 | 4 | 459/466 | 198/198 |
| K0 (26) | 0.8 | 52 | 23 | 0 | 3 | 0 | 0/0 | 46/46 |
| K0 (26) | 1.6 | 52 | 20 | 5 | 1 | 0 | 10/10 | 40/40 |
| K0 (26) | 2.0 complement | 52 | 20 | 6 | 0 | 0 | 12/12 | 40/40 |
| K0 (26) | widened 2.4–9.6 | 520 | 19 | 26 | 0 | 1 | 371/372 | 136/136 |

No zone call is unverified.

## 5. Findings stated as they are

### (a) The owner's criterion

The three inputs of the owner's personal criterion are: no error in the zone = true; correct silences on at least two seeds = true (8 cells, 7 seeds); confirmed silences only above 2.0 µs = false.

Description only; the decision is the owner's.

- The 32 correct s calls in the zone are on 43683 c1_0, 43683 c1_1, 66072 c1_1, 68616 c1_1, 69315 c1_0, 75187 c1_0,
  84620 c1_0 and 86904 c1_1.
- The three informative variants give the same three inputs.
- The K0 table gives the same three inputs (6 cells, 5 seeds).

### (b) The most exposed reading

88401 c1_1 at the 2.0 µs complement:
- F predicted at +63.55 ns (variant), the call closest to its threshold in the zone;
- observed F at +62 ns with p1 ahead;
- observed F at +17 ns with p2 ahead, which is the network order;
- produced on H3 from H2's official calibration, under the PLAN §7 deviation the owner decided (§6 below).

The other near-threshold zone calls, all observed as called:
- 43683 c1_0 at 0.8 µs: F predicted at +96.69 ns, observed F at +69 and +113 ns.
- 84620 c1_0 at 1.6 µs: s predicted at −236.25 ns, observed s in both orders.

### (c) The direction of the errors

The frozen variant makes 7 errors, all in the widened range and all of one kind: **s called, F observed**, with a late
latch (negative signed margin).

| seed | cell | separation | order | predicted margin (ns) | observed signed margin (ns) | m_cal (ns) | K0 |
|---|---|---|---|---|---|---|---|
| 51105 | c1_0 | 8.8 µs | p1 ahead | −787.7 | −2384 | 5344 | no |
| 51105 | c1_0 | 8.8 µs | p2 ahead | −787.7 | −1931 | 5344 | no |
| 79439 | c1_1 | 8.0 µs | p1 ahead | −314.2 | −450 | 5117 | no |
| 79439 | c1_1 | 8.0 µs | p2 ahead | −314.2 | −74 | 5117 | no |
| 86904 | c1_0 | 7.2 µs | p1 ahead | −252.3 | −898 | 4507 | no |
| 86904 | c1_0 | 7.2 µs | p2 ahead | −252.3 | −191 | 4507 | no |
| 58325 | c1_0 | 6.4 µs | p1 ahead | −196.0 | −65 | 3920 | yes |

- The errors lie between 6.4 and 8.8 µs, on 4 cells whose m_cal runs from 3.9 to 5.3 µs.
- This is the **opposite** of the direction sealed in PLAN §6. There the variant was expected to be too optimistic for
  small margins, saying F where the cell gives s.
- The variant makes no "F called, s observed" error anywhere: not in the main grid, not in the complement, in neither
  analysis.
- The other two predictors do make "F called, s observed" errors (primary analysis). original makes 62 over the whole
  grid, all in the widened range. always_F makes 485 over the whole grid, 21 of them in the main range.
- In all, 11 of the 383 observed F have a negative signed margin. Seven of them are the errors above. The other four are
  96594 c1_0 at 4.0 µs (−2 ns), 52554 c1_1 at 5.6 µs (−29), and 77815 c1_0 at 4.0 µs (−21 and −6).
- All 80 switch-point sequences (40 cells × 2 orders) are complete and monotone.

### (d) Scope

- These are isolated cells, and only their third read (slot 2) is used.
- The transfer to the network remains to be shown.
- The 2.0 µs complement is at mean 12.2 µs and lies outside the range on which k was fitted (≤ 1.6 µs). No reading at
  2.0 µs exists in step 2 or 2b. The frozen variant has now been checked at 2.0 µs only on these 34 cells.
- 43683 c1_1, whose third read is its second F read (need {"0": 1}), stays in the reference, as decided.

### (e) Procedural deviations, machine by machine

- **Chain check (XOR3_88529 case 3)**, from the OPS_NOTE and check folders of the five batches:
  - After the runs, for the own batches of H1 (13:18:13–13:25:24Z) and H3 (12:58:31–13:05:12Z).
  - Alongside the runs, for 88401 on H3 (13:20:14–13:27:30Z). H3's container was recreated at 13:19:31Z.
  - Before the runs, on H2 (10:02:44–10:14:37Z), on H4 (10:02:43–10:09:34Z; 97683 ran in the same container) and on H5
    (case 3 written at 10:10:45Z).
- **Second ps-line proof** of a detached launch is missing for the own batches of H1, H3 and H4. It is present for H2,
  H5 and the two moved seeds.
- **Moved seeds.** 88401 and 97683 were replayed away from their calibration machine (on H3 and H4), by the owner's
  decision. It was published at 13:14:37Z, before any moved run. Timings and conditions are in LOG_STEP3.md.
- **Commits.** H1 and H4 used two commits and H3 three, instead of one (`git log 11ef35a9..` on each branch: H1 639d4c35,
  2fa13d25; H2 d82ab936; H3 9424849d, c0d663ab, 42b344e9; H4 40a9277d, 343915c7; H5 5207ad4e).
- **Container restarts.** Containers were recreated when sessions woke:
  - at 06:33:39/40Z, in the calibration batches of all five machines;
  - at 10:02:04Z, in the OPS_NOTE of all five replay batches;
  - at 13:19:31Z, on H3 only.
- **H2's slowness.** H2 was about 1.8 times slower in the container started at 10:02:04Z.
  - Its chain check took 11 min 53 s, against 6 min 51 s on H4.
  - Its replays took about 14.5 min per group of 4, against about 7.75 min on H5.
  - In the previous container its calibration batch took as long as the others: 1 h 54, against 1 h 48 to 1 h 52.
  - The cause is unknown. There is no effect on the results: the computation is deterministic, deck_identical is true
    and the chain check is byte-identical.
- **H1's replay driver.** H1's lot does not include the driver. Its OPS_NOTE.txt records the sha256 checked at
  10:03:21Z: grid_replay3.py 45edfa73…, the PLAN value. Each argv.txt points at that file (one argv.txt read on the
  H1 branch). The public grid_replay3.py has that sha256.
- **Batch layouts** differed between machines.

### (f) Concordant counts

**Four runs of the sealed script**, in four separate sessions, with byte-identical stdout (sha256 0b12de3c…, 116 lines).

**Two independent codes** that do not use analyze_step3.py:
- one from its own m_cal table;
- one that takes m_cal from the raw D/session.log of the calibrations and reads slot 2 of the 540 replay files
  directly.

**Two blind acceptance checks**, done independently, each matched the 1 080 observation keys to the 1 080 sealed
readings: 0 missing, 0 unmatched, 0 duplicates.

### (g) Residuals of the variant

Residual = observed signed margin − variant predicted margin, over every primary reading observed F (population standard
deviation). The residuals were computed twice, independently, with the same values. The "worst" column is the most
negative residual:

| separation | n | mean (ns) | sd (ns) | worst (ns) |
|---|---|---|---|---|
| 0.8 µs | 63 | −0.9 | 10.7 | −28 (43683 c1_0, p1 ahead) |
| 1.6 µs | 52 | −0.9 | 19.8 | −49.75, a tie between 96590 c1_1 (p2 ahead) and 88401 c1_0 (p1 ahead) |
| 2.0 µs complement | 52 | −1.8 | 25.7 | −65 (88401 c1_0, p1 ahead) |
| 2.4 µs | 50 | −0.6 | 31.4 | −82 (88401 c1_0, p1 ahead) |
| 3.2 µs | 46 | +3.4 | 41.8 | −96 (96590 c1_1, p2 ahead) |
| 4.0 µs | 39 | +14.2 | 53.7 | −119 (96590 c1_1, p2 ahead) |
| 4.8 µs | 30 | +38.1 | 67.0 | −142 (96590 c1_1, p2 ahead) |
| 5.6 µs | 22 | +76.0 | 52.0 | −34 (58325 c1_0, p2 ahead) |
| 6.4 µs | 13 | +121.8 | 38.7 | +55 (86904 c1_0, p1 ahead) |

Beyond about 4 µs the mean residual of the readings still observed F turns positive and grows. These readings are a
selection: cells that switched to s are no longer in them, and n falls from 39 to 13. So this is not an estimate of the
law's bias. Separately, the 7 errors in (c) are F readings whose latch comes after the end of the first input (negative
signed margin, down to −2 384 ns): at large separations a cell can latch with a negative margin, so the s/F boundary is
no longer at zero margin. Their observed margin is below the predicted one in 4 of the 7 (51105 both orders, 79439 p1,
86904 p1) and above it in 3 (79439 p2, 86904 p2, 58325 p1). Both facts point the same way for the symbol (the variant
calls s too early at large separations); neither is explained.

### (h) The sealed expectations, against the result

| what PLAN_STEP3.md sealed in words | what was observed |
|---|---|
| PLAN §10, complement: "Mostly F calls are expected. The estimate of three or four cells below 1140 ns includes abstentions; the number of s calls could be zero." | 52 F calls and 16 s calls (8 cells); all 68 calls observed as called. |
| PLAN §6: "the variant should be too optimistic for small margins: it would say F where the cell gives s." | Not observed: the variant makes no F→s error. The opposite happens at large separations, see (c). |

## 6. The H2 reassignment

The owner decided, at about 13:10Z, to move the whole seeds 88401 (to H3) and 97683 (to H4) off the slower H2. This
departs from PLAN §7: "Replays go to the machine that holds the official calibration."
- H2 placed its markers at 13:18:43Z and confirmed the hand-over at 13:19:07Z.
- The moved runs ran from 13:19:46Z to 14:11:18Z on H3, and from 13:21:30Z to 14:08:13Z on H4.
- The zero-separation controls of both seeds pass against H2's calibration.
- Full record: LOG_STEP3.md, "Replay reassignment from H2".

## 7. Checks

- The five branch tips were fetched by name and match the announced shas.
- From paths alone, the 540 files cover the 20 drawn seeds × 27 runs (both cells per run, 1 080 sealed readings) exactly
  once. The only seeds outside their drawn helper are 88401 and 97683.
- The rerun on relative paths reproduces the stdout byte for byte. RUN_STEP3.txt gives the recipe.
