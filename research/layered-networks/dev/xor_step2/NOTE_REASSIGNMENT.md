# XOR step 2: machine failures and reassignments (PLAN_STEP2 §8)

A log, kept by the integrator. Times are UTC.

## H1 → H2: seeds 69446 and 69132 (draw indices 0 and 5)

- **The failure.** H1 lost its container at 17:28:59Z, during stage D and before any record.json. Its first attempt is
  closed as `interrupted`, under the resume rule of the frozen driver (campaign.py at 5d02acce, L84–88: a step found
  running, started but never ended, becomes interrupted and is never started again).
- **H1's relaunch.** It started at 17:32Z and is a diagnostic only, kept in second_attempt_diagnostic/ outside the seal.
  It is listed in D_TIMING.json as a non-official attempt.
- **The reassignment**, per §8 (the next machine in the cycle).
  - 69446 and 69132 are officially reassigned to H2, run after H2's own seeds (67303 and 95656). H2 records its own
    stage-D start and end times. Its attempts are the official ones.
  - The owner's decision reached the integrator through the coordinator at 17:38:58Z.
- **The 36 readings** of these two seeds are PENDING, not "no prediction".
  - If H2 also fails to deliver (a machine failure), §8 moves them on to H3, then the next machine, then the integrator.
  - A calibration that is delivered but not admissible falls under §1 and §5 ("no prediction", with its reason).
- **No step-2 replay** runs on any machine before the decisions for all 180 readings are sealed.
