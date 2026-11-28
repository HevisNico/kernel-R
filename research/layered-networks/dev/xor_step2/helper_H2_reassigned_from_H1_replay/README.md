# XOR step 2, helper H2: replays of the seeds reassigned from H1, 69446 and 69132 (PLAN_STEP2.md sections 3 and 8)

- Driver: research/layered-networks/dev/xor_step2/grid_replay3.py at 08c0258b (sha256 45edfa730d66dfaa500967a97b7dbd8d538c1d0dbe8a63d77d6ddb6fb45e55ee), on the freeze 5d02acce.
- Run after the seal: PREDICTION_STEP2.json at 08c0258b, sha256 609973547691910461e2aacfb1b71153002a4a0f891c125b21df5056d0ad2f1d.
- INSTANCE_DIR: the official calibration records, extracted with git archive from research/xor-step2-helper-H2 at 4cc88f30 (folder helper_H2_reassigned_from_H1/), with SHA256SUMS.txt checked.
- Before any run, the dates the driver applies were checked for every reading against dates_p1_p2_us of the seal: 0 mismatches (scripts/runs_step2.py).
- 9 runs per seed (JOBS.txt), at most 4 at a time. Per run: replay.json, run.json (argv, start and end in UTC, rc, status, deck_identical, applied dates, raw sha256), run.log and ngspice's session.log.
- RUNS.json is the table. RAW_SHA256SUMS.txt lists the raws, which are not committed. Nothing is scored here.
