> **SUPERSEDED by ATTEMPTS.md: diagnostic only; not used for any prediction; the official attempt is H2's (§8 reassignment).**

# XOR step 2, helper H1: the calibration (PLAN_STEP2.md §2) of draw indices 0 and 5

Development only; no stage N, no seal push, no replay. Plan and draw: research/xor-step1 at 37e0f03d (DRAW_STEP2.json,
reproduced byte for byte with draw_step2.py and EXCLUDED_STEP2.json 1bf4ef05…9737).

- **Seeds.** 69446 (k=0) and 69132 (k=5).
- **Code.** The freeze 5d02acce (stage_d6.py, indeck_noise4.py). Kit tree d599300d, noise tree 458bc7a6
  (noise4_budget.json 726516c6…). Each tree is clean apart from its research/circuit/pdk link.
- **Chain.** ngspice 42+ds-3build1 (820658317b0b…fc45), Lean 4.35.0 (bf8d54e4714c…eb38), PDK 1232782c,
  Python 3.13.18, numpy 2.3.5.
  - ENVCHECK.json is identical to the archive's.
  - ENV.json static_sha256 eaa2aba9…4021 is equal to rehearsal K01's.
- **Chain check.** XOR3_88529 case 3, with replay.py at 9618a665:
  - symbols, latch, u, and the port and common maxima are identical to REPLAY_TABLE.json;
  - the raw is byte-identical to the published one apart from the Date line.
- **Commands.** The argv are those of campaign.py steps_chain, with solo=1 added, in each XOR3_<seed>/COMMANDS.txt (run_seed.sh, run_D.sh).
  - solo=1 is the owner's decision of 2026-11-28, to match step 1. campaign.py adds solo=1 only for d4_audit seeds.
  - At 5d02acce solo only adds scans after the training and test slots, so the slot-2 read does not depend on it.
- **Interruptions.** Two attempts are not part of these records and were kept outside them on the machine.
  - An attempt without solo was stopped during the inverters step, before stage D.
  - A container restart at 17:28:59Z interrupted stage D during the scans, before record.json was written.
  - Stage D was then rerun from a fresh D/. The deck and inverters were reused; their sha256 are in COMMANDS.txt.
- **m_cal** (mcal.py → MCAL_H1.json): (2.4 + 20 µs) − the stage-D latch of slot 2's read, from T, in integer ns.
  Every slot-2 read below is a two-port read at 2400/2400 ns and gives F.

| Seed | Cell | Latch from T (ns) | m_cal (ns) |
|---|---|---|---|
| 69446 | c1_0 | 19006 | 3394 |
| 69446 | c1_1 | 18024 | 4376 |
| 69132 | c1_0 | 19119 | 3281 |
| 69132 | c1_1 | 20541 | 1859 |

- **Stage D results.** Both runs have status done, eligible_K0 true and the kernel agrees. room_K3 is true for 69446
  and false for 69132. Stage-D wall time was 5821 s for 69446 and 5261 s for 69132, two runs in parallel on 4 vCPU.
