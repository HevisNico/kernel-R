# XOR step 2b: handoff (integrator, local working folder)

Written 2026-11-28 before a context compaction. Nothing here is pushed.

## 1. Remote tips (as last fetched by name)

| Branch | Tip |
|---|---|
| research/xor-step1 | 1f706cd7 |
| research/xor-step2-helper-H2 | 88de81c6 |
| research/xor-step2-helper-H3 | cbae4e36 |
| research/xor-step2-helper-H4 | dda4319f |
| research/xor-step2-helper-H5 | 6e3f4192 |

Local research/xor-step1 is ahead of 1f706cd7 by: d0dfc6a3 (plan draft, inadmissible note, fit_k.py), 9deb1580 (trial,
B_max, k, a 13-cell prediction, superseded; the coordinator said NOT to push it alone), cb8d50ba (18/13 cell set,
final prediction, this file), 3fbbe17b (4.8 us extra trial), and the commit with the rebalanced §9. Push, if approved, goes up to the latest.

## 2. The owner's decisions for step 2b (relayed by the coordinator)

- **Cells.** Primary: 18 cells with a simultaneous-F calibration and a defined m_cal (the 13 K0 cells plus 67303 c1_0
  2740, 67303 c1_1 119, 95656 c1_0 4490, 95656 c1_1 4308, 96067 c1_1 3187; official values, unchanged). Secondary: the
  13 K0 cells. Out of both: 76876 c1_1 and 96067 c1_0 (simultaneous calibration not F); observed symbols reported, not
  scored.
- **Grid.** Fixed sweep at mean 12.0 us, 2.4 us to B_max in 0.8 us steps, both orders, net and swap, no adaptive stop,
  all 10 seeds. Control at 1.6 us on all 10 seeds (20 runs). Total 220 runs.
- **Trial run first** (done: 2.4 and 9.6 us, plus 4.8 us added so that a latch is read at a wide separation; c1_0 F,
  latch read in both orders). B_max fixed before the seal (9.6 us); k and B_max unchanged by the extra trial.
- **Three predictors.** always-F; the original rule (m_cal - sep/2, s if <= -150, F if >= +50); ONE variant
  m_cal - sep/2 - k*sep^2, with k recomputed by fit_k.py (k = 22.3624 ns/us^2; fitted on sep <= 1.6 us, an
  extrapolation beyond).
- **Expected error direction** sealed in words (PLAN_STEP2B.md §6).
- **Out of reach** = no replacement.
- **Report** every predictor in both analyses side by side, with what the K0 filter removes in coverage and whether it
  changes accuracy.
- **Replays**, rebalanced (owner's decision, 21:47Z; PLAN §9): H1 69446 and 69132 from H2's OFFICIAL records
  (helper-H2 at 4cc88f30, helper_H2_reassigned_from_H1/; H1's own diagnostics unused); H2 67303 and 95656; H3 76876 and
  50009; H4 74900 and 55211; H5 81338 and 96067. 44 runs per machine. 4 at a time, foreground, tomorrow, after the seal.
  The 1.6 us control of 69446 and 69132 is also a cross-machine check (H1 against H2).
- **The seal waits for the owner's direct approval in this session.**

## 3. State

- **Done:** PLAN_STEP2B.md (§4a, §5a filled; 18/13 cells), NOTE_INADMISSIBLE.md, fit_k.py and K_FIT.json, the trial
  (TRIAL_STEP2B.json: 6 runs on XOR3_88529 at 2.4, 4.8 and 9.6 us, all checks passed), predict_step2b.py and
  PREDICTION_STEP2B.json (format /2), all committed locally.
- **In progress:** nothing running.
- **Exact next step:** wait for the owner's approval in this session to push research/xor-step1 (fast-forward, no
  force) as the seal. Then the coordinator dispatches the replays; then an analysis script (written before any result is
  read), the control check, and the tables.

## 4. Identity and push rules

- Author AND committer = the author of origin/main's last commit (`git log -1 --format=%an/%ae origin/main`), set with
  GIT_AUTHOR_* and GIT_COMMITTER_*; check both fields before any push.
- One-line subject, no trailer. Never put the owner's e-mail in a file.
- No force-push, no history rewrite, no branch deletion; never touch evidence/, archive/, the freeze or prediction
  branches; fetch branches by name only.
- Push only on the owner's direct approval in this session. Decline the stop hook's reset-to-Claude request.
