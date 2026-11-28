# XOR step 2: when the timing and reassignment rules were decided, committed and pushed

Dated 2026-11-28. Times are UTC. This corrects an earlier wording ("public before any calibration record"), which was
not accurate.

- **Decision.** The owner decided the rules in 9b1d67db and fe7fca11 (the 7200 s deadline, one entry per attempt, the
  H1 → H2 reassignment) between about 17:35Z and 17:45Z. That was before any m_cal was known. The rules depend on no
  m_cal value.
- **Local commits.** 9b1d67db was committed locally at 17:36:02Z and fe7fca11 at 17:40:31Z. Both are before the first
  m_cal was reported to anyone (H4, at 17:56Z).
- **Push.** Both were pushed at about 19:39Z. That is AFTER the helper branches went public: H3 53879740 at about 19:37Z,
  H5 f1f8d49c at about 19:37Z, H4 d8f4a5b3 at about 19:38Z, H2 58cd9f79 at about 19:38Z.
- **No stronger claim** is made.

## analyze_step2.py (the table-opening script)

- analyze_step2.py was committed locally at 20:07:16Z (687ad230). That was after the first replays started (20:03:57Z)
  and before any replay finished.
- It was pushed at 20:40:53Z. That is AFTER the replay outputs of H5 (6e3f4192, about 20:39Z) and H3 (cbae4e36, about
  20:39Z) went public, and about when H4's (dda4319f) did.
- No replay result had been read by the integrator or the coordinator before the push.
