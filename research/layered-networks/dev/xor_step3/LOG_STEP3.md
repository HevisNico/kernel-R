# XOR step 3: operations log (to be pushed with the seal)

Entries as relayed by the coordinator; times UTC, 2026-11-29. Each entry is checked against the helper branches when
they are pushed.

## Rules in force

- **Attempt definition (rule effective 06:52:50Z, all five machines).** An attempt counts from the start of stage D. A
  stop before D for a launch defect documented at the time may be relaunched on the same machine only after the
  coordinator's timestamped OK. Any stop after D started falls under PLAN_STEP3 §7.

## Events

- **06:33:39–40Z.** All five machines restarted, before any step-3 calibration. All chain checks passed after the
  restart.
- **06:42:41Z, H1, 51105 and 86904.** Operator stop during the inverters step; no stage D had started. Relaunched at
  06:42:46Z. Owner decision at 06:52:50Z, taken before any D result of these seeds existed: "operator stop before D, not
  an attempt, not used"; the relaunch is accepted. **Deviation:** the relaunch was made without the coordinator's prior
  OK. Evidence: calib_H1/aborted_launch/.
- **H5, s1/s2.** They run inside a harness background task with a cut at about 2 h (about 08:45:20Z). Nothing was
  stopped. If they are cut, it is a §7 interruption. For s3/s4, chain.sh was replaced atomically with a guard so that
  they launch detached; hashes and diff in calib_H5/OPS_NOTE.txt.

## Verification still to do when the five calibration branches are pushed

- COMMANDS.log argv identical on all machines apart from the seed and local paths.
- static_sha256 of every ENV.json = eaa2aba92cceebf34b38a50c8e3f3ffc9079cbf201c606eaedc2faddaeb14021 (as out_K01/ENV.json);
  LAYERED_ENV_SHA256 is each machine's own ENV.json and differs by machine and boot.
- CHAIN_CHECK.txt on every machine (and after any container loss).
- D_TIMING: every attempt, its start, end and cause; the 7200 s timer; the two-at-a-time load.
- The H1 aborted launch and the H5 OPS_NOTE as described above.
