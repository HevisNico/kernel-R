# XOR step 2: the stage-D wall-time limit, and the extra cost of solo=1

Dated 2026-11-28. Written before any m_cal of the new seeds was known.

**The owner's decision (2026-11-28).**
- **The limit.** Each seed has 7200 s of wall time from the start of its stage D, as in campaign_template.json
  ("D": 7200) at 5d02acce. It is applied on H1–H5 and is not raised.
- **On expiry.** The cause is `timeout`, and normally there is no record.json. The seed's 18 readings stay in the
  denominator as "no prediction" (§5, readings that did not occur), with no replacement.
- **A record completed after the deadline** is a diagnostic only: m_cal_diagnostic_ns. It issues no F or s call and
  enters no count.

**How predict_step2.py applies it.** D/ alone does not show the deadline.
- **The timing file.** The integrator assembles D_TIMING.json from the helpers' reports: per seed, the real stage-D start
  and end (UTC), the cause, and the source of the report.
- **Past the deadline.** A seed is past its deadline if its cause is `timeout`, its end is missing, or end − start
  exceeds 7200 s. Exactly 7200 s is within the limit.
  - Such a seed gives "no prediction", reason "timeout", before any other reason. Its diagnostic m_cal is kept if a
    record exists.
  - Missing files with a reported timeout also give reason "timeout", not "stage-D records missing".
- **A missing entry.** A seed whose records exist but which has no timing entry stops the script.

**The extra cost of solo=1.** The wall time of each seed's stage D (end − start, from D_TIMING.json) is published per
seed in PREDICTION_STEP2.json (`stage_d_wall_s`) and in the integration report. This is the measured cost of running
with solo=1 (NOTE_SOLO1.md). The runs started without solo=1 were stopped before stage D, so no matched duration
without solo=1 exists for these seeds. The comparison can only be against other runs, and it is labelled so.
