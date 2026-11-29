# XOR step 3: dry run on SYNTHETIC, FABRICATED observations (NOT replays)

**Everything here is made up. Nothing in this folder is a simulation result or a replay.** It tests analyze_step3.py on
the sealed PREDICTION_STEP3.json (a36253b1…) before the seal is pushed and before any replay.

- `make_fabricated.py PREDICTION_STEP3.json OUT SCENARIO` builds FABRICATED_OBSERVATIONS.json and the 540
  FABRICATED_replays/*.json files.
  - Observed = the frozen variant's call everywhere. An abstention is observed F; a no-prediction cell is observed s.
    Both choices are arbitrary and recorded.
  - Readings are keyed by the separation in integer tenths of a microsecond.
- The plants:
  - P1: F→s at 1.6 µs, 88401 c1_1, p1 ahead.
  - P2: s→F in the widened range, 58325 c1_0, 6.4 µs, p2 ahead.
  - P3: failed zero control, 86904 c1_1.
  - P4: missing zone reading, 58325 c1_1, 0.8 µs, p1 ahead.
  - P5: zone error on 43683 c1_1, 2.0 µs complement, p1 ahead.
  - P6: unverified call outside the zone, 58325 c1_1, 4.0 µs, p1 ahead, left out.
  - P7, a rule rather than one reading: every zone reading with a variant s call (32 readings) is observed F.
- The scenarios, one folder each:
  - `S1_planted`: P1–P5.
  - `S2_widened_error_only`: P2. Expected: no_error stays true, and the error shows in the widened column.
  - `S3_zone_error_43683_only`: P5. Expected: the reference is false, and the variants without 43683 c1_1 are true;
    the reference cannot be rescued.
  - `S4_unverified_outside_zone`: P6. Expected: no_error stays true, not null.
  - `S5_missing_zone_reading_only`: P4. Expected: no_error null, issued_not_verified 1, no error cell.
  - `S6_all_zone_s_observed_F`: P7. Expected: no_error false, no correct s in the zone, and confirmed silences only
    above 2.0 µs. Error cells per range: 1 / 7 / 8 / 0, and 0 / 5 / 6 / 0 for K0.
  - The coordinator's "scenario 0" (all plants in one set) is `S1_planted`.
- Every scenario also has `EXPECTED_unmatched.json`: unmatched_replay_observations must be 0.
- The EXPECTED*.json files were written by hand before each run.
  - S1_planted/EXPECTED.json (f8b286f0…) predates the folder's first name, dryrun_step3/, and is unchanged.
  - S1's replays are byte-identical to that first run.
- `run_dryrun.sh` does three things:
  - rebuilds each scenario in a scratch directory and checks the rebuild equals the committed inputs;
  - runs analyze_step3.py, writing ACTUAL_RESULTS_FABRICATED.json and ACTUAL_STDOUT_FABRICATED.txt;
  - compares the output with the EXPECTED files (check_dryrun.py), writing CHECK.txt.
- Result: S1 486 fields, S2 56, S3 61, S4 38, S5 82, S6 103, all with 0 differences on the first run.
- When S5 and S6 were added, the recorded "rule" text in S1–S4's FABRICATED_OBSERVATIONS.json changed, because the
  generator's docstring grew. Their replays and every observation are byte-identical.
