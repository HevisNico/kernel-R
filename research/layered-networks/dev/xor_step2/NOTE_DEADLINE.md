# XOR step 2: the stage-D wall-time limit, and the extra cost of solo=1

Dated 2026-11-28. Written before any m_cal of the new seeds was known.

**The owner's decision (2026-11-28).**
- **The limit.** Each seed has 7200 s of wall time from the start of its stage D, as in campaign_template.json
  ("D": 7200) at 5d02acce. It is applied on H1–H5 and is not raised.
- **On expiry.** The cause is `timeout`, and normally there is no record.json. The seed's 18 readings stay in the
  denominator as "no prediction" (§5, readings that did not occur), with no replacement.
- **A record completed after the deadline** is a diagnostic only: m_cal_diagnostic_ns. It issues no F or s call and
  enters no count.

**How predict_step2.py applies it** (corrected 2026-11-28 by the owner's decision: one entry per attempt).
- **The timing file.** D_TIMING.json (format xor-step2-timing/2) has one entry per stage-D ATTEMPT: seed, machine,
  attempt number, official (true/false), d_start_utc, d_end_utc, the observed cause, and the source. The integrator
  assembles it from the helpers' reports.
- **Which attempt counts.** Every attempt is published in PREDICTION_STEP2.json. Only the official attempt of a seed is
  used.
- **Only one official attempt.** A seed with more than one stops the script. A seed with none is PENDING, so the script
  stops and writes nothing: every decision must be sealed.
- **The 7200 s check** covers the official attempt alone. The times of different machines or attempts are never added.
- **The reason**, for the official attempt, in this order. Each gives "no prediction" for the seed's 18 readings, with
  its diagnostic m_cal kept if a record exists:
  - `timeout`: end − start > 7200 s, or the helper reported `timeout`. Exactly 7200 s is within.
  - `interrupted`: a documented cut.
  - `deadline unverifiable`: the end time is unknown and nothing else applies. An unknown end alone does not prove a
    timeout.
- **Records with no attempt.** Records present for a seed with no attempt at all stop the script.

**The extra cost of solo=1.** The wall time of each seed's stage D (end − start, from D_TIMING.json) is published per
seed in PREDICTION_STEP2.json (`stage_d_wall_s`) and in the integration report. This is the measured cost of running
with solo=1 (NOTE_SOLO1.md). The runs started without solo=1 were stopped before stage D, so no matched duration
without solo=1 exists for these seeds. The comparison can only be against other runs, and it is labelled so.
