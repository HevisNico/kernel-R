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
  OK. Evidence: calib_H1/aborted_launch_not_used/ (research/xor-step3-helper-H1 at 452b6d79).
  - **The owner's ruling time is 2026-11-29T06:52:50Z.** It is not in H1's batch: H1 probably never received the
    coordinator's 06:53Z conditions, given the delivery lag (below).
  - **Gap (a), the label.** aborted_launch_not_used/XOR3_51105/D_TIMING and XOR3_86904/D_TIMING are labelled "attempt
    1". Under the owner's rule of 06:52:50Z this launch is NOT an attempt: "operator stop before D, not an attempt, not
    used". The official attempt for 51105 and 86904 is the relaunch of 06:42:46Z.
  - **Gap (b), the delay.** aborted_launch_not_used/WHY.txt says the stop came "9 s after launch". The correct figure is
    20 s (launch 06:42:21Z, stop 06:42:41Z), as calib_H1/README.md says.
- **H5, s1/s2.** They run inside a harness background task with a cut at about 2 h (about 08:45:20Z). Nothing was
  stopped. If they are cut, it is a §7 interruption. For s3/s4, chain.sh was replaced atomically with a guard so that
  they launch detached; hashes and diff in calib_H5/OPS_NOTE.txt.

- **Message delivery to helpers lagged by up to about 1.5 h.** H4 received the coordinator's 06:4x messages only at
  08:32Z.
- **Stage-D durations, final.** All 20 official D attempts finished with rc 0 and status done, in 2733.9–3654 s (the
  coordinator's 08:36Z figure, 2734–3333 s, was partial; H5's 84377 and 75187 took 3587 and 3654 s). No timeout, no
  interruption, no reassignment. uptime -s on every COMMANDS.log is the 06:33:39–40Z restart, so no container was lost
  during the calibrations.
- **H1 branch.** research/xor-step3-helper-H1 = 452b6d79, verified by the coordinator: 1 commit on 8da07aff, 109 files
  in calib_H1/, SHA256SUMS 5571002f…, static_sha256 eaa2aba9…, CHAIN_CHECK PASS; 51105, 86904, 58325, 96590 all done,
  no solo, D under the timeout. The aborted launch shows START inverters and no START D, no inverter_gate.json, no D/,
  and uptime -s unchanged.

## Integrator's verification of the five calibration branches (done before the seal)

Each branch fetched by name; H1 452b6d79, H2 86e2fdfa, H3 1e7804f8, H4 343f4f9d, H5 3eb828dc.
- One commit each on 8da07aff, author and committer the owner, one-line subject, no body; the diff touches only
  xor_step3/calib_Hn/ (109, 107, 103, 97, 99 files).
- `sha256sum -c SHA256SUMS.txt` passes on all five, no unlisted file, no e-mail in any file.
- The three command lines (deck, inverters, D) of all 20 COMMANDS.log are identical once the seed and the local path
  prefixes are normalised (one distinct form each); D runs under `timeout -k 10 7200`; no solo argument anywhere.
- static_sha256 = eaa2aba92cceebf34b38a50c8e3f3ffc9079cbf201c606eaedc2faddaeb14021 in all 5 ENV.json and all 20 COMMANDS.log.
- CHAIN_CHECK: XOR3_88529 case 3 reproduced on all five (replay.json identical to the published one; raw data identical
  apart from the Date line); explicit PASS lines on H1, H3, H4.
- The H1 aborted launch (aborted_launch_not_used/) and H5's OPS_NOTE.txt match the entries above: H5 killed nothing
  (06:50Z "NOT SAFE, nothing killed"); chain.sh was swapped at 07:02:55Z with the coordinator's OK of 06:50:51Z.
- D_TIMING_STEP3.json is built from the 20 COMMANDS.log by build_timing_step3.py (one official attempt per seed).

## Checklist used for the verification

- COMMANDS.log argv identical on all machines apart from the seed and local paths.
- static_sha256 of every ENV.json = eaa2aba92cceebf34b38a50c8e3f3ffc9079cbf201c606eaedc2faddaeb14021 (as out_K01/ENV.json);
  LAYERED_ENV_SHA256 is each machine's own ENV.json and differs by machine and boot.
- CHAIN_CHECK.txt on every machine (and after any container loss).
- D_TIMING: every attempt, its start, end and cause; the 7200 s timer; the two-at-a-time load.
- The H1 aborted launch and the H5 OPS_NOTE as described above.
