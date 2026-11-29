# XOR step 3, helper H1: the calibrations (PLAN_STEP3.md 49a9656f…, DRAW_STEP3.json f9c5ba43…)

No m_cal, prediction or replay is computed here.

## Seeds

The seeds are 51105, 86904, 58325 and 96590, at draw indices 0, 5, 10 and 15. Their noise seeds are 10·S + 0..3, as in
the draw.

## Chain check (§7)

The check passes; see CHAIN_CHECK.txt.

- `uptime -s` was 2026-11-29 06:33:39, and it did not change during the batch.
- The freeze is at 5d02acce, clean apart from the pdk link (HEAD_AND_STATUS.txt).

## Environment

- **LAYERED_ENV_SHA256.** 4aa66967…056f, the sha256 of this machine's ENV.json, as campaign.py set_env computes it.
- **static_sha256.** eaa2aba9…4021.
- **LAYERED_KERNEL_BUILD.** A local kernel build, rebuilt after the container restart.

## Commands

The three commands are the coordinator's, verbatim: deck, inverters, then D under `timeout -k 10 7200`, with no solo.
They are in each XOR3_<seed>/COMMANDS.log, with START and END rc/wall_s lines. tools/chain.sh and tools/batch.sh are the
scripts that ran them.

## Load

- At most two chains ran at a time. s1 and s2 started at 06:42:46.949Z.
- s3 took the first free slot at 07:33:06Z, after a 3019 s wait.
- s4 took the next free slot at 07:37:30Z, after a 3284 s wait.

## Outcomes

| Seed | Inverters | D start | D wall | Outcome |
|---|---|---|---|---|
| 51105 | 285 s | 06:47:32Z | 2734 s | done (rc 0, status done) |
| 86904 | 326 s | 06:48:13Z | 2957 s | done (rc 0, status done) |
| 58325 | 300 s | 07:38:07Z | 2988 s | done (rc 0, status done) |
| 96590 | 316 s | 07:42:47Z | 3120 s | done (rc 0, status done) |

There was no timeout, no interruption and no seed-specific failure.

## aborted_launch_not_used/

The first launch started at 06:42:21Z. H1 stopped it 20 s later, at 06:42:41Z, during the inverters step and before
any stage D. It had been started under a tool time cap of 2 h. That stop was H1's own decision, not an interruption,
and nothing from it is used. The batch was relaunched in fresh folders at 06:42:46Z.

## What each seed folder holds

- COMMANDS.log, D_TIMING, and the deck, inverters and D logs;
- deck.spice;
- inv/inverter_gate.json, inv/K3_BUDGET.json and inv/SHA256SUMS;
- the whole of D/, without the pdk link.
