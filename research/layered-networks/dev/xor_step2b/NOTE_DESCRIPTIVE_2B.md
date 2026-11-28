# XOR step 2b: descriptive addition (model stop margin against m_cal)

Dated 2026-11-28. Written after the seal (29d1ec4b, public 22:02:08Z) and before the first step-2b replay, by the
owner's approval relayed by the coordinator. It is DESCRIPTIVE only: it changes no prediction, adds no run, is never
scored, and sets no threshold and no verdict.

## 1. The 18 primary cells

The stop margin is the K0 clause "g0: stop margin" (min_slack in verdicts.K0 of D/fit_d.json, score units,
THETA = 100 000), read from the official helper records. m_cal is the sealed value (PREDICTION_STEP2B.json). The last
column is filled from the step-2b replays, as the smallest separation of the sweep where s is observed, per order.

| Seed | Cell | K0 | Record (fit_d.json) | g0: stop margin | m_cal (ns) | First sep with s observed (µs): p1 ahead / p2 ahead |
|---|---|---|---|---|---|---|
| 50009 | c1_0 | admitted | helper_H3/XOR3_50009 | 1850 | 1129 | |
| 50009 | c1_1 | admitted | helper_H3/XOR3_50009 | 8888 | 3870 | |
| 55211 | c1_0 | admitted | helper_H4/XOR3_55211 | 5559 | 2692 | |
| 55211 | c1_1 | admitted | helper_H4/XOR3_55211 | 7697 | 3461 | |
| 69132 | c1_0 | admitted | helper_H2_reassigned_from_H1/XOR3_69132 | 7154 | 3281 | |
| 69132 | c1_1 | admitted | helper_H2_reassigned_from_H1/XOR3_69132 | 3413 | 1859 | |
| 69446 | c1_0 | admitted | helper_H2_reassigned_from_H1/XOR3_69446 | 7481 | 3394 | |
| 69446 | c1_1 | admitted | helper_H2_reassigned_from_H1/XOR3_69446 | 10505 | 4376 | |
| 74900 | c1_0 | admitted | helper_H4/XOR3_74900 | 10254 | 4277 | |
| 74900 | c1_1 | admitted | helper_H4/XOR3_74900 | 6247 | 2981 | |
| 76876 | c1_0 | admitted | helper_H3/XOR3_76876 | 5009 | 2514 | |
| 81338 | c1_0 | admitted | helper_H5/XOR3_81338 | 9118 | 3931 | |
| 81338 | c1_1 | admitted | helper_H5/XOR3_81338 | 10253 | 4291 | |
| 67303 | c1_0 | eligible_K0 false | helper_H2/XOR3_67303 | 5662 | 2740 | |
| 67303 | c1_1 | eligible_K0 false | helper_H2/XOR3_67303 | −9 (failing) | 119 | |
| 95656 | c1_0 | eligible_K0 false | helper_H2/XOR3_95656 | 10859 | 4490 | |
| 95656 | c1_1 | eligible_K0 false | helper_H2/XOR3_95656 | 10353 | 4308 | |
| 96067 | c1_1 | eligible_K0 false | helper_H5/XOR3_96067 | 6878 | 3187 | |

The records are those of the official attempts on research/xor-step2-helper-H2 (88de81c6; the reassigned folder was
added at 4cc88f30), -H3 (cbae4e36), -H4 (dda4319f) and -H5 (6e3f4192). 67303 c1_1 is the only one of the 18 whose stop
margin fails at K0 (slack −9, also "anchor (1, 2)"; NOTE_INADMISSIBLE.md).

Cross-check against the audit: partial. The audit's message gave the extremes only (−9, 376, 893, 1850, 3413, then
5009 to 10859 for m_cal 2514 to 4490), and these match the values above exactly. It gave no full list of the 18.

## 2. The 4 step-1 development cells, kept apart

Development only: they are not in the 18, not in any rank correlation, and not in any count.

| Seed | Cell | g0: stop margin (K0) | m_cal (ns) | Source |
|---|---|---|---|---|
| 27735 | c1_0 | 376 | 395 | margin: published D/fit_d.json; m_cal: recomputed by predict_step2.py (273195ed test) |
| 88529 | c1_1 | 893 | 638 | margin: published D/fit_d.json; m_cal: recomputed by predict_step2.py (273195ed test) |
| 27735 | c1_1 | 5600 | 2755 | margin: published D/fit_d.json; m_cal: recomputed by predict_step2.py (273195ed test) |
| 88529 | c1_0 | 9368 | 4017 | margin: published D/fit_d.json; m_cal: recomputed by predict_step2.py (273195ed test) |

The four stop margins read from fit_d.json agree exactly with NOTE_XOR_K0 (376, 893, 5600, 9368). The four m_cal (395, 638,
2755, 4017) were recomputed by predict_step2.py on the published step-1 records (the 273195ed test), matching the
published values.

## 3. The question, stated in advance

Does the model stop margin rank the cells by the separation of s onset as well as m_cal does?

- It is reported as two Spearman rank correlations on the 18 primary cells: stop margin against the observed first
  separation with s, and m_cal against the same. Per order and with the two orders pooled (the smaller of the two).
- A cell with no observed s up to 9.6 µs is ranked last (tied), and the count of such cells is stated.
- These are descriptive only, with no threshold and no verdict. They are also given on the 13 secondary cells.

## 4. Caveat: the two are not independent

The stop margin comes from fit.py L144 (the freeze, 5d02acce): model_score at the stop round − (THETA + trainError) + 1,
in score units, THETA = 100 000. It is fitted on training rows that include the very slot-2 read that m_cal comes from.
So the stop margin and m_cal are NOT independent: they are an amplitude summary and a time summary of the same read,
and their correlation is expected if the model is good. A good rank correlation of either with the s-onset separation
would not show that the other adds anything.

## 5. Wording fix for the report

76876 c1_1 and 96067 c1_0 have need = 3 in fit_d.json (need {"0": 3}): the first F is predicted at the fourth read, so
they are silent at the third read by construction. This replaces "simultaneous calibration is not F" in the report.
For those two cells, step 2b observes and reports their third-read symbols without scoring them.

## 6. Two notes on form, for the report

- **The seal and the order.** 29d1ec4b is the sealed commit (public 22:02:08Z). The plan, the trial and the predictions
  came in one push, so "plan before trial" rests on local commit times only (d0dfc6a3, then 9deb1580, cb8d50ba,
  3fbbe17b, 29d1ec4b).
- **The trial was known before the seal.** The 2.4 µs and 4.8 µs trial results on XOR3_88529 c1_0 were known before the
  seal, and they agree with the variant: 2676 and 2719 ns observed against 2688 expected at 2.4 µs; 1099 and 1182 ns
  against 1102 at 4.8 µs. k was taken from step 2 only and was not retouched after the trial.
