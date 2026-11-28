# XOR step 2: the integrator's verification of the helper records (PLAN_STEP2 §8)

Dated 2026-11-28. This is read-only; nothing was pushed. Each branch was fetched by name. Each helper branch is based on
37e0f03d, the published draw.

## The branches and their checksums

| Branch | Tip | Files in SHA256SUMS.txt | sha256 -c | Files not listed |
|---|---|---|---|---|
| research/xor-step2-helper-H2 | 58cd9f79 | 54 | all OK | 0 |
| research/xor-step2-helper-H3 | 53879740 | 49 | all OK | 0 |
| research/xor-step2-helper-H4 | d8f4a5b3 | 54 | all OK | 0 |
| research/xor-step2-helper-H5 | f1f8d49c | 48 | all OK | 0 |
| research/xor-step2-H1-second-attempt-diagnostic (DIAGNOSTIC) | 7f885e30 | 65 | all OK | 0 |

## m_cal, recomputed from each D/record.json

m_cal = (T + 2400 + 20000) − latch, in ns, from the slot-2 read. The read must be two-port at T+2.4/2.4 µs and F.

| Machine | Seed | record / prediction status | eligible_K0 | Cell | Latch (ns from T) | My m_cal | Helper's m_cal | Agree |
|---|---|---|---|---|---|---|---|---|
| H2 | 67303 | done / done | **false** | c1_0 | 19660 | 2740 | 2740 | yes |
| H2 | 67303 | done / done | **false** | c1_1 | 22281 | 119 | 119 | yes |
| H2 | 95656 | done / done | **false** | c1_0 | 17910 | 4490 | 4490 | yes |
| H2 | 95656 | done / done | **false** | c1_1 | 18092 | 4308 | 4308 | yes |
| H3 | 76876 | done / done | true | c1_0 | 19886 | 2514 | 2514 | yes |
| H3 | 76876 | done / done | true | c1_1 | none (s) | undefined | undefined | yes |
| H3 | 50009 | done / done | true | c1_0 | 21271 | 1129 | 1129 | yes |
| H3 | 50009 | done / done | true | c1_1 | 18530 | 3870 | 3870 | yes |
| H4 | 74900 | done / done | true | c1_0 | 18123 | 4277 | 4277 | yes |
| H4 | 74900 | done / done | true | c1_1 | 19419 | 2981 | 2981 | yes |
| H4 | 55211 | done / done | true | c1_0 | 19708 | 2692 | 2692 | yes |
| H4 | 55211 | done / done | true | c1_1 | 18939 | 3461 | 3461 | yes |
| H5 | 81338 | done / done | true | c1_0 | 18469 | 3931 | 3931 | yes |
| H5 | 81338 | done / done | true | c1_1 | 18109 | 4291 | 4291 | yes |
| H5 | 96067 | done / done | **false** | c1_0 | none (s) | undefined | undefined | yes |
| H5 | 96067 | done / done | **false** | c1_1 | 19213 | 3187 | 3187 | yes |

All 16 cells agree. The record and prediction statuses agree for every seed. H3's and H4's m_cal files do not repeat
eligible_K0; it was read here from prediction.json.

Under the published rule (§1, §2, predict_step2.py at fe7fca11), these lead to the following:
- **eligible_K0 false (67303, 95656, 96067).** The seed gives "no prediction", reason "eligible_K0 false", for its 18
  readings. Its m_cal stays as a diagnostic only, and the undefined cell of 96067 has none.
- **76876 c1_1.** The slot-2 read is not F, so this cell gives "no prediction", reason "slot-2 read is not F (no latch)",
  for its 9 readings.

## H1, diagnostic only

| Seed | Attempt | Start | End | Cause | Official |
|---|---|---|---|---|---|
| 69446 | 1 | 16:32:00.77Z | 17:28:59Z | interrupted (container lost, no record.json) | no |
| 69132 | 1 | 16:31:58.39Z | 17:28:59Z | interrupted (container lost, no record.json) | no |
| 69446 | 2 | 17:29:57.59Z | 19:06:58.96Z | done (relaunch) | no |
| 69132 | 2 | 17:29:57.58Z | 18:57:38.61Z | done (relaunch) | no |

- **The relaunch start.** H1's chronology gives 17:29:57Z, not the 17:32Z relayed earlier. The relaunch began before the
  coordinator's instructions reached H1 (at 19:08Z).
- **Diagnostic m_cal, recomputed.** It agrees with MCAL_DIAGNOSTIC.json: 69446 c1_0 3394, c1_1 4376; 69132 c1_0 3281,
  c1_1 1859 (eligible_K0 true, status done). These values are not used.

## H2's second push: the official attempt for the reassigned seeds

- **The branch.** research/xor-step2-helper-H2 moved to 4cc88f30, a fast-forward from 58cd9f79. It touches only
  helper_H2_reassigned_from_H1/ (53 files).
- **The checksums.** Its SHA256SUMS.txt (sha256 8df28215...) lists 52 files, all OK, and no file is unlisted. The 53rd
  file is the checksum list itself.
- **The timing**, from REASSIGNMENT.txt and COMMANDS.log. GNU timeout 7200 was in place and did not fire.
  - 69446: D 18:19:54Z → 19:55:45Z, 5751 s, done.
  - 69132: D 18:19:59Z → 19:44:16Z, 5057 s, done.

| Machine | Seed | record / prediction status | eligible_K0 | Cell | Latch (ns from T) | My m_cal | H2's m_cal | Agree |
|---|---|---|---|---|---|---|---|---|
| H2 | 69446 | done / done | true | c1_0 | 19006 | 3394 | 3394 | yes |
| H2 | 69446 | done / done | true | c1_1 | 18024 | 4376 | 4376 | yes |
| H2 | 69132 | done / done | true | c1_0 | 19119 | 3281 | 3281 | yes |
| H2 | 69132 | done / done | true | c1_1 | 20541 | 1859 | 1859 | yes |

These values are identical to H1's diagnostic relaunch (the same frozen code and seed, on another machine). H1's values
stay diagnostic only.

## Timing

- **D_TIMING.json** (xor-step2-timing/2) was assembled from the helpers' D_TIMING files, with 14 attempts.
- **The ten official attempts** all ended with cause done, within 7200 s:
  - 69446 (H2): 5751 s; 69132 (H2): 5057 s;
  - 67303: 5663 s; 95656: 5892 s;
  - 76876: 6174 s; 50009: 4530 s;
  - 74900: 5072 s; 55211: 4452 s;
  - 81338: 5567 s; 96067: 4824 s.
- **H1's four attempts** are not official.
- **No seed is pending.** PREDICTION_STEP2.json was written by predict_step2.py (fe7fca11) from these records.
