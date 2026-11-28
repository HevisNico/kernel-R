# XOR step 2b, helper H1: the replays of seeds 69446 and 69132 (PLAN_STEP2B.md §9)

This folder holds the runs only. Nothing is scored and nothing is compared with the predictions here.

## Inputs

- **Plan and seal.** research/xor-step1 at 29d1ec4b: PLAN_STEP2B.md sha256 f5ec363a…773d and
  PREDICTION_STEP2B.json sha256 0419c3ea…d7dc. Both are unchanged at the tip 0145f2ef.
- **Driver.** grid_replay3.py at 08c0258b, sha256 45edfa73…5ee. Each run checks this sha256 before it starts. The code is
  the freeze 5d02acce.
- **Instances.** H2's OFFICIAL records: research/xor-step2-helper-H2 at 4cc88f30,
  helper_H2_reassigned_from_H1/XOR3_<seed>/D/{record.json,input.spice}. They were extracted with git show and verified
  against that folder's SHA256SUMS.txt:
  - 69446 record.json 4c0ee5c7…dd01;
  - 69132 record.json a166a598…2d58;
  - input.spice 28b8df45…9e for both.
  H1's own diagnostic stage-D attempts were not used.
- **Chain.** envcheck_layered4.py passed after the container restart of 22:15:26Z (ENVCHECK.json). The freeze tree
  is clean apart from the research/circuit/pdk link.

## Runs

- **The 22 runs per seed (44 in all).** All at mean 12.0 µs.
  - Grid: 2.4 … 9.6 µs in 0.8 µs steps, each separation run twice, as net (c1_0 p1first, c1_1 p2first) and as swap.
  - Control: 1.6 µs, net and swap.
  - The list is in RUNS.jsonl (tools/runs.py).
- **Date check.** Before any run, the dates the driver applies were checked against dates_p1_p2_us in
  PREDICTION_STEP2B.json. All 80 grid readings and all 8 control readings match, with 0 mismatches. The calls were not read.
- **How they ran.** 4 at a time (xargs -P 4, tools/one_run.sh), from 22:17:13Z to 23:34:26Z.
- **Results.** Every run has rc 0, replay status done and deck_identical true. No run was rerun.
- **Contents.** Each run folder holds argv.txt (the exact argv), status.json (start and end in UTC, rc), run.log and
  replay.json.
- **The raws.** They are not committed. Their sha256 and size are in RAW_SHA256SUMS.txt and RUNS_TABLE.json/.txt.
