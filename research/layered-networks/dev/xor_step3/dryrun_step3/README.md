# XOR step 3: dry run on FABRICATED observations

**Everything named FABRICATED here is made up. None of it is a simulation result or a replay.** It tests analyze_step3.py before the seal and before any replay.

- `make_fabricated.py` builds FABRICATED_OBSERVATIONS.json and the 540 FABRICATED_replays/*.json from PREDICTION_STEP3.json (a36253b1…).
  - Observed = the frozen variant's call everywhere.
  - An abstention is observed F, an arbitrary choice that is recorded in the file.
  - Five plants:
    - P1: F→s at 1.6 µs, 88401 c1_1, p1 ahead.
    - P2: s→F in the widened range, 58325 c1_0, 6.4 µs, p2 ahead.
    - P3: failed zero control, 86904 c1_1.
    - P4: missing zone reading, 58325 c1_1, 0.8 µs, p1 ahead.
    - P5: error on 43683 c1_1, 2.0 µs complement, p1 ahead.
- `EXPECTED.json` was written by hand before the run (sha256 f8b286f0…).
- `ACTUAL_RESULTS_FABRICATED.json` and `ACTUAL_STDOUT_FABRICATED.txt` are the output of analyze_step3.py on the fabricated set.
- `check_dryrun.py EXPECTED.json ACTUAL_RESULTS_FABRICATED.json` compares the two exactly. It compares 482 fields and finds 0 differences.

Rerun from xor_step3/, in an empty directory:

    python3 dryrun_step3/make_fabricated.py PREDICTION_STEP3.json OUT
    python3 analyze_step3.py PREDICTION_STEP3.json OUT/R.json OUT/FABRICATED_replays/*.json
    python3 dryrun_step3/check_dryrun.py dryrun_step3/EXPECTED.json OUT/R.json
