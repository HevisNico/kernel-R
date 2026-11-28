# XOR step 2: predicting the third-read symbol at imposed times on ten new seeds. Report

At non-zero separation, all 104 sealed F calls were verified and correct (104/104). The rule issued a prediction for 104 of 160 targeted readings (65%), across 13 cells from 7 seeds. An always-`F` baseline would have made the same calls on those 104 readings. No s call was issued, so s accuracy could not be estimated.

Dated 2026-11-28. This is a prospective descriptive evaluation (PLAN_STEP2.md, as amended). No success criterion was set,
and no global "success" verdict is given. It changes no verdict.

## The first figure

**At non-zero separation: 104 F calls confirmed out of 104 issued.**
- Verified: V = 104.
- Issued but not verified: P − V = 0.
- Wrong: 0.

**Zero s calls; s accuracy not estimable.** No new cell whose simultaneous calibration gave F was called s. That is
0 cells and 0 readings.

The other 56 non-zero readings are "no prediction", each with its reason:
- 48 because the seed is eligible_K0 false (67303, 95656, 96067);
- 8 because 76876 c1_1's slot-2 read is not F.

## The sealed file

§6(d) announced one line per reading. The sealed JSON is serialised on a single line and holds 180 entries, one for each targeted reading.

- **The file.** PREDICTION_STEP2.json, sha256 609973547691910461e2aacfb1b71153002a4a0f891c125b21df5056d0ad2f1d. It was
  sealed in 08c0258b and pushed to research/xor-step1 at 20:00:59Z, by the owner's direct approval.
- **The rule.** The frozen rule: expected margin = m_cal − sep/2. s if ≤ −150 ns, F if ≥ +50 ns, abstain in between.
  It was applied to unrounded values.

## The tables (analyze_step2.py at 687ad230, unchanged, on the 90 replays)

### Full table, 180 readings

| Sep | n | F (confirmed / issued) | s | abstain | no prediction (reason) | missing |
|---|---|---|---|---|---|---|
| 0, the control | 20 | 13 / 13 | 0 | 0 | 7 (6 eligible_K0 false, 1 slot-2 not F) | 0 |
| 0.8 | 40 | 26 / 26 | 0 | 0 | 14 (12 eligible_K0 false, 2 slot-2 not F) | 0 |
| 1.2, mean ≠ 12.0 | 80 | 52 / 52 | 0 | 0 | 28 (24 eligible_K0 false, 4 slot-2 not F) | 0 |
| 1.6 | 40 | 26 / 26 | 0 | 0 | 14 (12 eligible_K0 false, 2 slot-2 not F) | 0 |
| **all** | **180** | **117 / 117** | **0** | **0** | **63** | **0** |

- Coverage P/T = 117/180. P/(T − N_np) = 117/117.
- The F calls are carried by 13 distinct cells on 7 distinct seeds.
- The s calls are carried by 0 cells.

### Main table, the 160 readings at non-zero separation

F 104 (104 confirmed, V = 104, P − V = 0), s 0, abstain 0, no prediction 56. Coverage P/T = 104/160.
P/(T − N_np) = 104/104.

### Wrong calls

None. No s was observed where an F was sealed.

### Descriptive, not scored

- **Observed against expected margins.** Over the 117 F calls, the observed margin minus the expected margin ranges from
  −95 to +15 ns.
- **The tightest call.** 50009 c1_0 at 1.6 µs, p1 ahead: expected +329 ns, observed +234 ns, F.
- **The "no prediction" readings**, as observed. These never enter a count.
  - **67303 c1_1** (eligible_K0 false, diagnostic m_cal 119 ns): s at all 8 non-zero separations, and F at 0. Had the
    seed been admissible, the frozen rule would have called s at those 8 points and F at 0. This is a diagnostic only.
    The seed is inadmissible under §1, and it is not counted.
  - **76876 c1_1** (slot-2 not F): s at all 9 points.
  - **96067 c1_0** (eligible_K0 false, m_cal undefined): s at all 9 points.
  - **The others** (67303 c1_0, 95656 c1_0 and c1_1, 96067 c1_1): F at all 9 points each.

## The replays

There were 90 runs, 9 per seed, 0 rejected, all with status done and deck_identical true.
- **Who ran them.** H2 ran 36 (its own two seeds, plus 69446 and 69132 under the §8 reassignment). H3, H4 and H5 ran 18
  each.
- **When.** Every run started after the seal: the first at 20:03:57Z, the last at 21:06:31Z.
- **The driver.** grid_replay3.py at 08c0258b, sha256 45edfa73…, on the freeze 5d02acce.
- **The branches**, each fetched by name and verified with sha256 -c, all OK and none unlisted:

  | Branch | Tip | Folder | SHA256SUMS |
  |---|---|---|---|
  | research/xor-step2-helper-H2 | 88de81c6 | helper_H2_replay/ | 41ffac76… |
  | research/xor-step2-helper-H2 | 88de81c6 | helper_H2_reassigned_from_H1_replay/ | b1d2fa67… |
  | research/xor-step2-helper-H3 | cbae4e36 | helper_H3_replay/ | 666cdf90… |
  | research/xor-step2-helper-H4 | dda4319f | helper_H4_replay/ | ce2da6ec… |
  | research/xor-step2-helper-H5 | 6e3f4192 | helper_H5_replay/ | 9a220fd8… |

- **The results file.** RESULTS_STEP2.json, sha256 1fa533a351a39d2ebd28be941a60f4ca859ffc3290484f102073a75be62268a9.

## Timeline

| What | Commit | When (UTC) |
|---|---|---|
| Plan, with the exclusion set | cc9db43c | pushed 16:11:43Z |
| Draw | 37e0f03d | pushed 16:16:39Z |
| Driver and prediction writer | 273195ed / 483924cf | 273195ed committed locally 16:28:57Z and pushed with 483924cf at 16:33:39Z: after the calibration chains had started (deck and inverters from 16:25:46Z; first aborted no-solo chains from 16:23Z), before any stage-D run started (first at 16:30:47Z), and before any calibration record existed |
| Deadline and attempt rules | 9b1d67db / fe7fca11 | decided 17:35–17:45Z; committed locally 17:36:02Z and 17:40:31Z, before any m_cal was known; pushed about 19:39Z, after the helper calibration branches went public (NOTE_TIMELINE.md) |
| Calibrations (stage D, solo=1) | — | 16:30Z to 19:56Z |
| Seal | 08c0258b | pushed 20:00:59Z |
| analyze_step2.py | 687ad230 | committed locally 20:07:16Z, after the first replays started (20:03:57Z) and before any finished; pushed 20:40:53Z, after H5's and H3's replay outputs went public and about when H4's did |
| Replays | — | 20:03:57Z (first start) to 21:14:21Z (last end, H2) |
| Tables | — | opened after all four replay branches were pushed and verified |

No replay result had been read by the integrator or the coordinator before analyze_step2.py was pushed.

**Sources for the push times.** They come from the integrator's own push log (the reflog of origin/research/xor-step1).
- They agree with GitHub's push activity, as read by the audit session, which gives 16:11:43Z for the plan and
  16:16:38Z for the draw.
- The local log gives 16:16:39Z for the draw.
- The last replay end time comes from the helpers' run records: run.json, RUN.json, times.txt and RUN_META.json.

## Departures from the plan, all decided before the data they could affect

- **solo=1 for all calibrations.** See NOTE_SOLO1.md.
- **The 7200 s deadline and the per-attempt timing.** Commits 9b1d67db and fe7fca11; see NOTE_DEADLINE.md.
- **The H1 → H2 reassignment under §8.** See NOTE_REASSIGNMENT.md.
- **The §6(d) single-line JSON.** See the sentence under "The sealed file".
- **analyze_step2.py was made public after some replay outputs.** See the timeline.

## H1, kept apart and never counted

- **The first attempt.** H1's first stage-D attempt on 69446 and 69132 was interrupted at 17:28:59Z (container lost).
- **The relaunch.** It began at 17:29:57Z and gave m_cal 3394 / 4376 and 3281 / 1859. These are identical to H2's
  official values, but they are a diagnostic only.
- **What is used.** The official attempts are H2's, under the §8 reassignment. No H1 value enters the seal or any count.

## What this step does not establish

- **No s call was issued**, so the rule's s side is untested on new cells. The tightest admitted margin (+329 ns) stays
  far from the s boundary.
- **Observed against expected margins.** 107 of the 117 observed margins sit below their expected margin, 6 equal it
  and 4 exceed it (−95 to +15 ns). The 10 that are not below are all at 0 µs except one (76876 c1_0 at 0.8 µs, +5 ns).
  This is reported, not modelled, and is the subject of a separate, preregistered follow-up.
- **Coverage.** It is limited by the seeds' admissibility (3 of 10 seeds are eligible_K0 false), not by abstentions.
- **Scope.** The results hold at the tested points only. No verdict changes.
