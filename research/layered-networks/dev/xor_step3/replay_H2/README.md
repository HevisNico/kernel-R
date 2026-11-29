# XOR step 3, helper H2: replays (PLAN_STEP3.md, seal at research/xor-step1 11ef35a9)

- Driver: grid_replay3.py at 08c0258b (sha256 45edfa73...), freeze 5d02acce. Instances: D/record.json and D/input.spice from
  research/xor-step3-helper-H2 at 86e2fdfa (calib_H2/XOR3_<seed>/), checked against calib_H2/SHA256SUMS.txt.
- Seal checked: PREDICTION_STEP3.json a36253b1..., PLAN_STEP3.md 49a9656f..., analyze_step3.py ab62437a.... Before the launch,
  the 216 entries of H2's four seeds were each covered by exactly one run, with 0 date mismatches in integer ns (scripts/runs_step3.py).
- 54 runs were done here: 79439 and 66072, 27 each (JOBS.txt order), all rc 0, status done, deck_identical true. Each run in
  runs/<case>/ has replay.json, session.log, run.log, argv.txt and END.txt (start and end in UTC, rc, wall_s, deck_identical, raw sha256).
- 54 runs were moved by owner decision (about 13:10Z): 88401 to H3 and 97683 to H4. Their 27 + 27 markers are in moved/. They are not runs,
  and runner.log's final "END lines: 108" includes them (see OPS_NOTE.txt).
- RUNS.json is the table, and RAW_SHA256SUMS.txt lists the raws (not committed). Nothing is scored, and analyze_step3.py was not run.
