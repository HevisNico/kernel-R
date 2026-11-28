# H1, XOR step 2: the attempts on seeds 69446 (k=0) and 69132 (k=5)

**diagnostic only; not used for any prediction; the official attempt is H2's (§8 reassignment)**

Times are UTC, taken from file birth times (stat %w) and COMMANDS.txt. No timer or time limit was applied by H1's
scripts (run_seed.sh, run_D.sh): no timeout, no Timer, no signal.

## First attempt of stage D: interrupted

| Seed | Start of stage_d6.py run | Cut | Cause | 7200 s deadline |
|---|---|---|---|---|
| 69446 | 2026-11-28T16:32:00.77Z | 2026-11-28T17:28:59Z | interrupted (container lost) | 18:32:00.77Z |
| 69132 | 2026-11-28T16:31:58.39Z | 2026-11-28T17:28:59Z | interrupted (container lost) | 18:31:58.39Z |

- **When the cut came.** The cut came during the scans, before record.json was written.
- **Last writes.** session.log was last written at 17:27:49Z (69446) and 17:28:01Z (69132).
- **The cut time.** 17:28:59Z is `uptime -s` of the new container.
- **What the first attempt produced.** It is in first_attempt_interrupted/XOR3_<seed>/: D/ (partial, no record.json) and D.log.
- **Its argv and the inverter step.** They are in XOR3_<seed>/COMMANDS.txt.
- **What it reused.** The deck and the inverters ran before stage D, with rc 0.

## Second attempt (relaunch): diagnostic only

| Seed | Start | End (record.json / D.log) | Wall | rc |
|---|---|---|---|---|
| 69446 | 17:29:57.59Z | 19:06:57.42Z / 19:06:58.96Z | 5821 s | 0 |
| 69132 | 17:29:57.58Z | 18:56:19.84Z / 18:57:38.61Z | 5261 s | 0 |

- **Who started it and when.** H1 relaunched on its own initiative. The relaunch BEGAN BEFORE THE COMMON INSTRUCTION
  ARRIVED: the coordinator's first message on the time limit was queued 17:31:28Z, and the decisions 17:34:25Z and
  later. These reached H1 only at 19:08Z, after both runs had ended.
- **The deadline.** Both runs ended after the first attempt's 7200 s deadline.
- **Inputs.** The argv were the same, with solo=1, and each run started from a fresh D/. The first attempt's deck and inverters
  were reused; their sha256 are in COMMANDS.txt.
- **Outputs.** The outputs are in XOR3_<seed>/D/. The diagnostic m_cal values are in MCAL_DIAGNOSTIC.json and are listed below,
  in ns.
  - 69446: c1_0 3394, c1_1 4376.
  - 69132: c1_0 3281, c1_1 1859.
  - These values are not used.
- **README.md.** It was written when these were believed to be the calibration records. It is superseded by this file.

These files were first staged in an unpushed local commit (91fd3408, then 876087b5) that is not published.
This branch holds them in a single commit, under second_attempt_diagnostic/ only.
