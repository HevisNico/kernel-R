# XOR step 2, helper H2: calibration records (PLAN_STEP2.md section 2)

- Seeds from DRAW_STEP2.json at 37e0f03d: index 1, seed 67303; index 6, seed 95656.
- The chain check passed (CHAIN_CHECK.json, ENVCHECK.json). Freeze 5d02acce, kit d599300d, noise 458bc7a6, PDK 1232782c.
- Per seed: deck, inverters (indeck_noise4.py, the kit's gate) and stage D (stage_d6.py run, overlay config_inverter_c5.json,
  rule=one-port, the in-deck inverter gate, solo=1). The argv are campaign.py's steps_chain, and they are logged in COMMANDS.log.
  scripts/run_seed.sh ran them. No stage N, no seal, no seal push.
- solo=1 was added by the owner's decision of 2026-11-28 (see COMMANDS.log, with the correction line). At 5d02acce, solo only adds scans
  after the training and test slots.
- m_cal = 22400 ns - (stage-D latch of the slot-2 read, from slot 2's T), in MCAL.json (scripts/mcal.py). The same code gives
  4017 and 638 ns on XOR3_88529 c1_0 and c1_1 (step 1).
- Both seeds: status done, eligible_K0 false (prediction null). Kernel Cell.Valid false for 67303 c1_1 (K0, K3) and c3_0 (K3),
  and for 95656 c3_0 (K0, K3). PLAN_STEP2.md section 1 counts a seed with eligible_K0 false as having no stage-D prediction.
- D/session.log is ngspice's session log. Raws are not kept. SHA256SUMS.txt lists every file of this folder.
