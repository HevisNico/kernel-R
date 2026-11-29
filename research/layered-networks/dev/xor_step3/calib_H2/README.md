# XOR step 3, helper H2: calibration records (PLAN_STEP3.md section 2, at 8da07aff)

- Seeds from DRAW_STEP3.json (f9c5ba43...), in draw order: 79439, 66072, 97683, 88401 (indices 1, 6, 11, 16), with their noise seeds.
- Chain check passed after the container restart at 2026-11-29 06:33:39 (CHAIN_CHECK.txt, ENVCHECK.json, HEAD_AND_STATUS.txt).
- Per seed: deck, inverters and stage D, with the coordinator's three argv (campaign.py steps_chain at 5d02acce, non-audited, no solo).
  D ran under timeout -k 10 7200. The argv, the env values and the END lines are in COMMANDS.log, and the times in D_TIMING.txt.
- LAYERED_ENV_SHA256 = sha256 of ENV.json (cf00f8d4...). static_sha256 = eaa2aba9.... LAYERED_KERNEL_BUILD is a local build (KERNEL_BUILD.json).
- Launch method: OPS_NOTE.txt. The scheduler log is SCHEDULER.log.
- Outcomes: all four done, with no interruption and uptime -s unchanged. No m_cal, prediction or replay is computed here.
- Not committed: inv/ subfolders other than inverter_gate.json, K3_BUDGET.json, SHA256SUMS and NETWORK_FINGERPRINT.json (inverter
  simulation work, about 14 MB per seed), and the pdk symlink in D/.
