# XOR step 2b: widened separations on the step-2 cells. Report

Dated 2026-11-29. This is exploratory development: a prospective descriptive evaluation with no success criterion
(PLAN_STEP2B.md, sealed at 29d1ec4b). It changes no verdict.

**Every number below is at separations of 2.4 to 9.6 µs, which are NOT the network's regime (in the network, inputs
are spaced by 1.6 µs in most observed rounds, and by 2.0 µs on one seed of rehearsal 1: 29179 c1_1, and once on
75255 N2).** The variant's k was fitted on separations up to 1.6 µs; here it is an extrapolation up to
6 times that range.

## The reading

**The variant gets 352 of its 354 decided calls right on the 18 cells, with 6 abstentions. On the K0 subset (13 cells)
it gets 254 of 254.**

- **Both rules predict s.** The original rule's 142 s calls are all right (142/142). Its fault is that it keeps calling
  F on 49 readings that are already silent: 145 of its 194 F calls are right.
- **What the sep² term adds is a better placement of the switch to silence:**
  - 140 of 140 F calls right;
  - 212 of 214 s calls confirmed, on the grid up to 9.6 µs;
  - abstentions down from 24 to 6.
- **The variant's two errors are the two orders of a single cell**, 95656 c1_0, at the same separation, 7.2 µs. It
  called s and the cell fired.
- **What gives this weight.** k ≈ 22.36 ns/µs² was fitted on 104 readings that were all F, at separations up to
  1.6 µs. It then correctly called 212 silences out to 9.6 µs.
- **Scope.** These are new timings on cells that were already calibrated, at separations beyond those seen inside the
  network. They are not fresh cells.

## The control first

The 40 control readings at 1.6 µs (20 runs, all 10 seeds) reproduce step 2 exactly: 40/40, the same symbol and the same
latch time to the nanosecond (RESULTS_STEP2.json). That includes 69446 and 69132, now replayed on H1 from H2's records,
so it is also a cross-machine check. The tables were therefore opened.

## The first figures

Observed over the 360 primary readings: 145 F and 215 s. No reading is missing; all 220 runs were used.

| Analysis | Predictor | Coverage | F calls correct | s calls correct | Abstentions (observed) |
|---|---|---|---|---|---|
| PRIMARY, 18 cells, 10 seeds | original | 336/360 | 145/194 | 142/142 | 24 (all s) |
| | variant | 354/360 | 140/140 | 212/214 | 6 (3 F, 3 s) |
| | always-F | 360/360 | 145/360 | — | 0 |
| SECONDARY, 13 cells, 7 seeds | original | 242/260 | 105/142 | 100/100 | 18 (all s) |
| | variant | 254/260 | 102/102 | 152/152 | 6 (3 F, 3 s) |
| | always-F | 260/260 | 105/260 | — | 0 |

- **Carried by.** In both analyses, the s calls of each rule are carried by every cell (18 cells on 10 seeds; 13 on 7).
  The F calls are carried by 16 cells on 10 seeds (primary) and 12 on 7 (secondary).
- **Out of reach.** None, under either rule, in either analysis (sealed reach). No cell was replaced.
- **Monotone.** No cell shows an F after an s at a larger separation, in either order.

## Wrong calls

- **The original rule: 49 wrong in the primary analysis, 37 in the secondary. All are F calls where s was observed.**
  They lie at 3.2 µs (1), 4.8 (6), 5.6 (8), 6.4 (10), 7.2 (12), 8.0 (10) and 8.8 µs (2), with expected margins from
  +81 to +776 ns. Its s calls are all correct.
- **The variant: 2 wrong in the primary analysis, 0 in the secondary.** Both are 95656 c1_0 at 7.2 µs, an s call where
  F was observed:

  | Seed | Cell | Sep | Order | Expected margin (variant) | Observed |
  |---|---|---|---|---|---|
  | 95656 | c1_0 | 7.2 µs | p1 ahead | −269 ns | F, margin −679 ns |
  | 95656 | c1_0 | 7.2 µs | p2 ahead | −269 ns | F, margin −792 ns |

  This cell (m_cal 4490 ns, the largest) is on a seed that is eligible_K0 false. Its first s is at 8.0 µs.
- **always-F** is wrong on every s observed: 215 in the primary analysis, 155 in the secondary.

## By separation (primary analysis)

| Sep (µs) | original: F correct / s correct / abstain | variant: F correct / s correct / abstain | always-F correct |
|---|---|---|---|
| 2.4 | 32/32 / 2/2 / 2 | 32/32 / 4/4 / 0 | 32/36 |
| 3.2 | 31/32 / 4/4 / 0 | 30/30 / 4/4 / 2 | 31/36 |
| 4.0 | 30/30 / 4/4 / 2 | 30/30 / 6/6 / 0 | 30/36 |
| 4.8 | 24/30 / 6/6 / 0 | 24/24 / 12/12 / 0 | 24/36 |
| 5.6 | 16/24 / 8/8 / 4 | 14/14 / 18/18 / 4 | 16/36 |
| 6.4 | 10/20 / 14/14 / 2 | 10/10 / 26/26 / 0 | 10/36 |
| 7.2 | 2/14 / 20/20 / 2 | — / 34/36 / 0 | 2/36 |
| 8.0 | 0/10 / 22/22 / 4 | — / 36/36 / 0 | 0/36 |
| 8.8 | 0/2 / 26/26 / 8 | — / 36/36 / 0 | 0/36 |
| 9.6 | — / 36/36 / 0 | — / 36/36 / 0 | 0/36 |

## What the K0 filter removes

The 5 cells of the primary analysis that are not secondary (67303 c1_0 and c1_1, 95656 c1_0 and c1_1, 96067 c1_1; 3
seeds; 100 readings):

| Predictor | Coverage | F correct | s correct | Abstentions |
|---|---|---|---|---|
| original | 94/100 | 40/52 | 42/42 | 6 (all s) |
| variant | 100/100 | 38/38 | 60/62 | 0 |
| always-F | 100/100 | 40/100 | — | 0 |

- **Coverage.** The filter removes 100 of 360 readings (28 %), 5 of 18 cells and 3 of 10 seeds.
- **Accuracy.** For the original rule and always-F, the removed cells behave like the kept ones. For the variant, the
  removed cells carry its only 2 wrong calls (95656 c1_0 at 7.2 µs). On the 13 secondary cells the variant is 254/254
  on its calls.

## Descriptive, never scored

### The expected direction (sealed in words, PLAN §6)

- **"The original rule's errors should fall on its last F calls, where it said F and s is observed."** Observed: all 49
  of its wrong calls are of that kind.
- **"The variant should still be slightly optimistic for small m_cal and for p1 ahead."** Over the 145 observed F
  readings, observed minus the variant's expected margin averages +16.6 ns (range −523 to +179).
  - **By m_cal.** Per cell, among the 16 cells with an observed F, the mean is negative (the variant optimistic) for
    the seven cells with m_cal up to 3187 ns (−1 to −15 ns). It is positive (the variant pessimistic) from 3281 ns
    upward (+4 to +48 ns), except 95656 c1_0 (−20 ns, pulled down by −523 ns at 7.2 µs). 50009 c1_0 and 67303 c1_1 show
    no F at any swept separation.
  - **By order.** The mean is +10.7 ns for p1 ahead against +22.4 ns for p2 ahead: p1 ahead is the less pessimistic of
    the two, in the expected direction.

### s onset, stop margin and m_cal (NOTE_DESCRIPTIVE_2B.md)

| Seed | Cell | g0: stop margin | m_cal (ns) | First sep with s observed (µs): p1 ahead / p2 ahead |
|---|---|---|---|---|
| 50009 | c1_0 | 1850 | 1129 | 2.4 / 2.4 |
| 50009 | c1_1 | 8888 | 3870 | 6.4 / 6.4 |
| 55211 | c1_0 | 5559 | 2692 | 4.8 / 4.8 |
| 55211 | c1_1 | 7697 | 3461 | 5.6 / 6.4 |
| 69132 | c1_0 | 7154 | 3281 | 5.6 / 5.6 |
| 69132 | c1_1 | 3413 | 1859 | 4.0 / 3.2 |
| 69446 | c1_0 | 7481 | 3394 | 5.6 / 6.4 |
| 69446 | c1_1 | 10505 | 4376 | 7.2 / 7.2 |
| 74900 | c1_0 | 10254 | 4277 | 7.2 / 7.2 |
| 74900 | c1_1 | 6247 | 2981 | 5.6 / 5.6 |
| 76876 | c1_0 | 5009 | 2514 | 4.8 / 4.8 |
| 81338 | c1_0 | 9118 | 3931 | 6.4 / 6.4 |
| 81338 | c1_1 | 10253 | 4291 | 7.2 / 7.2 |
| 67303 | c1_0 | 5662 | 2740 | 4.8 / 4.8 |
| 67303 | c1_1 | −9 | 119 | 2.4 / 2.4 |
| 95656 | c1_0 | 10859 | 4490 | 8.0 / 8.0 |
| 95656 | c1_1 | 10353 | 4308 | 7.2 / 7.2 |
| 96067 | c1_1 | 6878 | 3187 | 5.6 / 5.6 |

Spearman rank correlations against the first separation with s observed (no cell lacks an s up to 9.6 µs):

| Cells | Against | p1 ahead | p2 ahead | pooled |
|---|---|---|---|---|
| 18 primary | stop margin | +0.981 | +0.985 | +0.981 |
| 18 primary | m_cal | +0.981 | +0.985 | +0.981 |
| 13 secondary | stop margin | +0.978 | +0.978 | +0.978 |
| 13 secondary | m_cal | +0.978 | +0.978 | +0.978 |

- The two rank the 18 cells almost identically: the only swap is 74900 c1_0 against 81338 c1_1 (stop margins 10254 and
  10253), which tie on onset. So the correlations are equal.
- As NOTE_DESCRIPTIVE_2B §4 states in advance, the two are not independent: both summarise the same slot-2 read. These
  figures show no added value of either over the other. No threshold, no verdict.

### The observed-only cells

76876 c1_1 and 96067 c1_0 have need = 3 (their first F is predicted at the fourth read; they are silent at the third by
construction). Observed: s at all 20 grid readings each (40/40), never scored.

## The replays

220 runs, 44 per machine, 0 rejected, all status done and deck_identical true, driver grid_replay3.py at 08c0258b
(sha256 45edfa73…). The earliest start is 22:16:27Z, after the seal (22:02:08Z); the last run ended at 23:42:26Z.

Each branch was fetched by name and checked independently: a single commit on 0145f2ef, author and committer the owner,
a one-line subject and no trailer, a diff confined to xor_step2b/replay_Hn/, `sha256sum -c` of SHA256SUMS.txt passing
with no unlisted file, no e-mail in any file, 44 distinct runs. The times_us of every reading equal dates_p1_p2_us in
PREDICTION_STEP2B.json: 440 of 440 (400 readings and 40 control), none duplicated, none unmatched.

| Helper | Branch tip | Seeds | SHA256SUMS.txt |
|---|---|---|---|
| H1 | 404305c3 | 69446, 69132 | cf93bf5a… |
| H2 | ff47d27e | 67303, 95656 | e57a4b8e… |
| H3 | 1a36fd62 | 76876, 50009 | 845a713f… |
| H4 | e5dcecb6 | 74900, 55211 | ace6a898… |
| H5 | 29e9ee28 | 81338, 96067 | ec0ade01… |

The tables: analyze_step2b.py at da47a478 (sha256 861cd521…), unchanged, on PREDICTION_STEP2B.json (0419c3ea…) and
NOTE_DESCRIPTIVE_2B.md (d2bba2b3…), giving RESULTS_STEP2B.json.

## Form notes

- **The analysis script.** analyze_step2b.py was committed locally at 22:17:14Z on 2026-11-28, before any 2b replay
  result existed. It became public at 05:31:37Z on 2026-11-29, by the owner's approval, before any helper branch was
  pushed. Its public timestamp is therefore later than the replays themselves.
- **H5's paths (replay_H5/PATH_NOTE.txt).** H5's runs read the driver and the instance records from its step-2 scratch
  copies, because a sed substitution in run_one.sh did not apply. Checked: the driver copy is 45edfa73… (= 08c0258b),
  the records are 0d498e7a… (81338) and adf5210b… (96067), input.spice is 28b8df45…, and the run deck matches it. This
  does not affect the content.
- **H2's start time.** H2's runs began at 22:16:39Z (its corrected start time, per its README and run.json), after the
  seal. Its container restarted at about 22:15Z, before the runs.
- **H1's records.** H1 replayed 69446 and 69132 from H2's official records (research/xor-step2-helper-H2 at 4cc88f30,
  helper_H2_reassigned_from_H1/). This is not a second attempt; the control reproduces step 2 exactly on those seeds.
- **Plan before trial.** The plan, the trial and the predictions came in one push (29d1ec4b, public 22:02:08Z), so
  "plan before trial" rests on local commit times only. The 2.4 and 4.8 µs trial results on XOR3_88529 were known
  before the seal, and k was not retouched after the trial.

## What this step does not establish

- **The regime.** The separations tested are 1.5 to 6 times the 1.6 µs seen in most network rounds, and 1.2 to 4.8
  times the largest separation observed in the network (2.0 µs, on one seed of rehearsal 1). Nothing here says the
  network's cells
  behave this way at their own spacings.
- **The variant's success is an extrapolation.** Its k comes from separations up to 1.6 µs. It made 2 wrong calls (one
  cell, one separation) out of 354, and 6 abstentions. This is a description at the tested points, not a validated
  rule; any use of it would need its own prospective test.
- **No verdict changes.**
