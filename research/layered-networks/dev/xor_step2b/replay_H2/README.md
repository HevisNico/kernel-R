# XOR step 2b, helper H2: replays of 67303 and 95656 (PLAN_STEP2B.md sections 2, 3 and 9)

- Seal: PLAN_STEP2B.md (sha256 f5ec363a...) and PREDICTION_STEP2B.json (sha256 0419c3eaa0245cde9c520fbf228e6e453d6e9cd18314b0f6a6af20540f32d7dc), at research/xor-step1 29d1ec4b. The branch tip was 0145f2ef when the runs started.
- Driver: research/layered-networks/dev/xor_step2/grid_replay3.py at 08c0258b (sha256 45edfa730d66dfaa500967a97b7dbd8d538c1d0dbe8a63d77d6ddb6fb45e55ee), on the freeze 5d02acce. envcheck_layered4.py check passed (ENVCHECK.json).
- INSTANCE_DIR: H2's own official records, D/record.json and D/input.spice extracted with git show from research/xor-step2-helper-H2 at 58cd9f79 (helper_H2/XOR3_<seed>/), checked against that folder's SHA256SUMS.txt.
- 22 runs per seed at mean 12.0 µs (JOBS.txt): the sweep 2.4 to 9.6 µs in steps of 0.8, net (p1first p2first) and swap (p2first p1first), plus the control at 1.6 µs, both orders.
- Before any run, every date the driver applies was checked against dates_p1_p2_us in "readings" and "control": 88 of 88 equal (scripts/runs_step2b.py).
- Runs went 4 at a time, 2026-11-28T22:16:39Z to 23:42:26Z. Each run has replay.json, run.json (argv, start and end in UTC, rc, status, deck_identical, applied dates, raw sha256), run.log and ngspice's session.log.
- RUNS.json is the table. RAW_SHA256SUMS.txt lists the raws, which are not committed. Nothing is scored here.
- This container restarted at about 22:15Z, before the runs. The disk and installs survived, and envcheck was re-run.
