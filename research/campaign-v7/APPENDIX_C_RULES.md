# Appendix C. The rules that fix a count or a verdict [SET (completed text)]

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). Where a rule says "as in v6", it is the rule of
`research/layered-networks/campaign-v6/PREDICTION.md`, Appendix A, with the number given.

## C.1 "Holds"

An arm holds on a seed iff all of the following:
1. the arm has a seal at K0 and at K3 (eligible and with room at K3, by the v6 gates, Lean kernel as the last word,
   applied to the trimmed cells in the self-trim arm and to the untrimmed cells in the sham arm; the K3 budget
   includes the trim write's noise term, D.4);
2. N0 completed, and every training word, cell bit, output and skew slot equals the seal, and every arrival lies in
   its sealed range (v6 A.3; B.1–B.2);
3. each of the three noisy rounds N1, N2, N3 completed and conforms in the same way (R1: each round judged alone,
   v6 A.4);
4. no blocking check of the analysis failed for that arm (C.10), and no premise of the arm is flagged by the D4
   audit (C.7);
5. for the self-trim arm: no condition of A.6 on any group (a controller refusal, or an analysis-side condition from
   the sealed Lean record); otherwise it fails with `trim not applicable`, whatever its seal and runs.

Anything else is a failure of the arm. "Completed" is judged after the mandatory reruns of C.8, where they apply.
**Skew slots count**, as in v6's verdict rule (compare_d2 compares the skew slots too): a difference in a skew slot
(control S) is a difference. This is stricter than the list of training words, cell bits and outputs, and can only
lower a verdict.

## C.2 Failure categories

Every failure is named with exactly one category, the first that applies:
`not eligible` · `no room at K3` · `trim not applicable` (self-trim arm only: any condition of A.6 on any group, including a stop above maxWrites,
even with a seal and conforming runs) · `stage D failed` · `interrupted beyond the D-5 limit` (C.8) · `rerun audit failed` (C.8) ·
`simulator failure` · `timeout` · `stopped by its own check` · `arrival out of range` (with the port and round) ·
`differs` (with the first differing letter, bit, output or skew slot, and the round) · `check failed` (including
"premise flagged (D4)", C.7).
The order applies literally: if the calibration session or stage D ends `interrupted beyond the D-5 limit` or
`rerun audit failed`, the arm's category is `stage D failed`, with that status kept in the detail.

## C.3 Primary outcome and test

- The four-cell table of `PREDICTION.md` §5, over the 60 drawn seeds, both levels together ("holds" needs K0 and K3).
- Also reported, as descriptions under it: the same table at K0 alone and at K3 alone.
- **Claim**: established iff the self-trim arm holds on 60 / 60; otherwise not established, with the table.
- **Exact one-sided McNemar test**, H0: P(trim only) = P(sham only); H1: P(trim only) > P(sham only). With
  b = trim only and c = sham only, p = Σ_{k=b}^{b+c} C(b+c, k) / 2^(b+c). Significant at α = 0.05. With c = 0, the
  smallest significant b is 5 (p = 0.031). With b + c = 0 the test is "not defined" and so reported.
- **Reading**: the sham arm fails partly by construction (no room at K3 means no K3 seal, a failure), so this test
  mostly reflects "the trim gives room" (`PREDICTION.md` §5). It is reported with that sentence next to it.
- **Bound**: with f self-trim failures in N, the exact one-sided 95 % (Clopper–Pearson) upper bound on the failure
  rate is reported; for f = 0 it is 1 − 0.05^(1/N) (≈ 4.87 % for N = 60). It assumes independent, representative seeds.

## C.4 Secondary outcomes

**C.4.1 Conformity to the noiseless seal** (preregistered secondary, with a test).
- For each arm and each of the 60 seeds: **conforms** iff the arm has a K0 seal, and N0 and every noisy round
  completed, and in each of these runs every training word, cell bit, output and skew slot equals the **K0 seal**
  (skew slots count, as in C.1), and every arrival lies in its sealed range. Room at K3 is not required. No K0 seal means "does not conform".
- The paired table (both conform / trim only / sham only / neither) over all 60 seeds, and the **exact one-sided
  McNemar test** of C.3 on its discordant cells, α = 0.05.
- It is not selected on a post-treatment variable: every seed is in the denominator in both arms. It is the measure
  behind v6's 26 of 226 noisy rounds without room that differed from the word sealed without noise.
- Reported beside it: per run (N0 and each noisy round), the share of seeds conforming, per arm.

**C.4.2 Restricted comparison** (descriptive, no test). Restricted to the seeds sealed in both arms at the level
concerned: the paired table, and per-round agreement. Selecting on "sealed in both arms" conditions on an effect of
the trim, so it carries no verdict.

**C.4.3 Letters against outputs** (descriptive, no new simulation, no verdict).
- **Terms**, as in the v6 record. A **letter** is a training letter: one letter per lesson of a group, the letters of a
  group forming its training word. A **cell bit** is whether that cell's read has an emission at a test pattern, in a
  test slot. The **output** is the top-layer cell's bit. So a wrong output is always also a wrong cell bit (the top
  cell's). Skew slots (control S) are outside these classes.
- **Runs**: every completed run (N0 and each of N1–N3) of both arms, on every seed that has a K0 seal in that arm,
  compared with that arm's sealed noiseless (K0) trajectory.
- **Classes**, one per run, exclusive, assigned in this order:
  1. all agree;
  2. training letters differ only (every cell bit, so every output, right);
  3. a lower-layer cell bit is wrong while the top cell's bit (the output) is right;
  4. an output is wrong and a training letter differs;
  5. an output is wrong and no training letter differs.
- **For each deviating run**:
  - classes 2 and 4: the first differing letter (cell, layer, lesson slot index) and its **direction**: "sealed F,
    observed s" (one write more) or "sealed s, observed F" (one write fewer);
  - classes 3 and 5: the first wrong cell bit (test slot, pattern, cell);
  - whether a wrong output occurs in that run.
  The direction is descriptive and recorded per deviating run only.
- **Tabulated separately** per arm for runs **with room at K3**, where the noisy round is a prediction, and **without
  room**, where the K0 trajectory is only a reference and a deviation refutes nothing.
- **Expected, stated now**: deviations in the sham arm; none in the self-trim arm. In v6, post hoc, on the published
  record and results branches (recounted by an independent reviewer):
  - with room: 166 noisy rounds, all class 1;
  - without room: 226 noisy rounds, 200 class 1, 21 class 2, 0 class 3, 4 class 4, 1 class 5;
  - direction of the first differing letter in the 25 rounds of classes 2 and 4: "F → s" in 16 rounds, 1 of them with
    a wrong output; "s → F" in 9 rounds, 3 of them with a wrong output. These are small numbers found after the fact.
- **Limits, written with it**:
  - letters are training-phase events, so this is not an early warning in operation unless lessons continue in
    service;
  - as an alarm for wrong outputs it is weak on v6: 21 of 25 letter alarms had no consequence on the outputs, and 1
    of 5 wrong outputs had no letter alarm;
  - it measures departure from the predicted execution, which an output test cannot see;
  - letters are read by the trace analysis, not by a checker circuit;
  - v6's 26 rounds come from instances without room, identified after the fact.

## C.5 Naive predictors

Fixed now, scored per letter (every read of every training word and test) and per cell bit, on the same runs, for
each arm and level:
1. **Nominal writes**: each cell's training word predicted from the nominal model, ignoring mismatch and trim. The
   nominal model is the v6 XOR3 deck's mismatch-free instance: one stage D on that zero-mismatch instance runs in the
   rehearsal on the frozen code, and its fitted lean_cell table (nominal dose, threshold and initial state per cell
   and group) is written to a pinned file named in the completed text ⟨P-36: research/campaign-v7/draws/NOMINAL_STAGE_D.json, SHA-256 d1af6544e1dd6c633439e322d854f241442db4d46bf2c7e5c7e8204a0e609f68; one stage D (the frozen sham-arm stage D, untrimmed) of seed 75839's deck with the PDK's nominal corner instead of its mismatch section, everything else as in the rehearsal's stage D; nominal K0 cells: c1_0 and c1_1 dose 7900, trainError 314; c2_0 dose 27981, trainError 510; c3_0 dose 8048, trainError 148; maxWrites 3; nominal words ssFF for all 5 groups; eligible at K0, room at K3, kernel agreeing; its harness is published with the records⟩. Each cell's predicted
   word is computed from that table with the same lean_cell machinery as the seals.
2. **Always F**: every letter F, every cell bit 1.
3. **Untrimmed seal as a predictor of the trimmed arm**: the sham arm's seal, scored on the self-trim arm's runs.
   It measures how much the trim changes the trajectory (in step 2 of the margin-trim simulation, 43 of 91 training
   words were one write shorter after the trim).

Outputs from the truth table are not scored as a baseline: every seal predicts the truth-table output on every test
pattern by construction, so a truth-table predictor is right whenever the network is right and cannot separate
predictors; it is reported only as the network's output accuracy.

## C.6 Seals, records, barrier and noise seeds

As in v6 A.12–A.14, adapted:
- one record commit per machine, append-only, listing every seed and arm drawn for it, with status, eligibility,
  room_K3, the controller's sealed commands (A.7) and the SHA-256 of every stage D file, the passed preflight record,
  the reruns block of stage D and of the calibration session (in `RECORD.json`) and the ENV_RESUMES entries up to
  that point (C.8). The record commit is written once, after stage D; reruns in N0–N3 are recorded on the results
  branch, in `status/<stage>.json` (C.8);
- **the barrier**: no network run of a seed starts until its record commit is public and its files match their hashes;
- both arms of a seed are sealed in the same record commit, before either arm's first network run;
- the launcher compares nothing; one analysis assigns every verdict;
- **noise**: the v6 injected model, unchanged. Noise seeds of seed S, identical in both arms:
  - 10 S + n for round Nn, n = 1, 2, 3 (v6); stage D and N0 are noiseless (10 S + 0 stays reserved, as in v6);
  - **10 S + 4 for the calibration session**, shared by both arms; the replayed trim write takes the noise of the run
    it is replayed in (none in stage D and N0, 10 S + n in Nn);
  - the exclusion test covers 10 S + j for **j = 0 to 4** (E.2).

## C.7 D4

v6 sealed with an assumed bound D4 = 0.005 and found 0.005847 on one XOR3 audit. v7 seals with ⟨P-11: D4 = 0.0075,
decided by the owner: it covers all 12 observed XOR3 audit maxima (v6's 10 instances, largest 0.005847; the rehearsal's self-trim 0.00409 and sham 0.0028) with 28 % headroom over the largest; a larger bound costs room at K0 and K3⟩, with v6 A.9's audit rule, adapted to two arms:
- the audit runs on **both arms** of the 6th, 12th, … seed in draw order (each arm has its own stage D and seal),
  after the record commit, alongside N0, and is published as "D4";
- **D4\*** is the maximum over all audited arms (both arms, all audited seeds). An exceedance of the sealed bound
  regates **every arm of every seed** at D4\*, each with its own η_K3 (0 for the sham arm), with the plan's test-error
  rule; this is the conservative reading of v6 A.9's "the group's instances". An arm whose premise is flagged (it loses its margin there) **does not hold**: its category is `check failed`, with the detail
  "premise flagged (D4)". An arm already failing keeps its category and gets the mark. The sealed predictions are
  unchanged;
- the D4 regate of the self-trim arm includes the η_K3 term (D.4), like its K3 budget; at η_K3 = 0 it is identical to
  v6's;
- the campaign plan carries d4_bound (P-11) and d4_audit (the 6th, 12th, … seeds, from the draw).

## C.7a Limits

Per step kind, the time limit is `max(10 × ceil(2 × expected / 10), 600)` seconds, with "expected" the largest wall
time of the kind measured in the rehearsal (v6 A.14). The 600 s floor was added after the rehearsal and before the announce
commit: deck, V5 and seal measured 0.1 s, a timeout is never rerun (C.8) and fails the arm, and the rehearsal ran
these kinds under limits of 600 s (deck, seal) and 1800 s (V5) without incident. The values ⟨P-37: in seconds, by the formula above: deck 600, inverters 740, calibration 25 670, stage D 8 040, V5 600, seal 600, N0–N3 8 710, D4 13 280, U 930; from the measured maxima deck 0.1, inverters 366.7, calibration 12 833.1 (the single-port calibration of seed 75839, since the campaign runs with single-port crossings on; the rehearsal's maximum without them was 9 364.5), stage D 4 015.6, V5 0.1, seal 0.1, N 4 353.8, D4 6 636.9, U 465.0; deck, V5 and seal are recorded at 0.1 s resolution, so their limits are the 600 s floor; the rehearsal ran under the plan's generous test limits (deck 600, inverters 7 200, calibration 21 600, stage D 21 600, V5 1 800, seal 600, N 21 600, D4 21 600, U 21 600), so the campaign values above were not themselves exercised, and the C.10 limits check did not run because P-37 was null. Inside `run`, steps are capped at plan.cores = 4 by v6's Budget, and the rehearsal maxima were measured at that same load (peak 4 of 4); the single-port calibration was measured alone and is expected about 6 % slower under load, far below its limit. `u` is outside the budget: it is started on a machine only after that machine's `run` has written DONE; started earlier, U and the running steps slow by about 25 %, still within 2×. Machines must have 4 physical cores of hardware comparable to the rehearsal's; no limit protects against slower hardware.⟩ live in the code's `PLACEHOLDERS.json`, keyed by the
driver's step kinds: deck, inverters, calibration, stage D, V5, seal, N0–N3, D4, U. There is no separate
`LIMITS.json`.

## C.8 Restart rules

- **Preflight, blocking, before any seed.** The driver's first step on each machine, before any seed's first step, is
  a preflight check: the environment check, and the completeness of the pinned kit and noise trees (model links, deck
  and model files with their pinned SHA-256, simulator version, dependencies, disk).
  - **Fixed output root.** In campaign mode OUTROOT is the fixed neutral path `/srv/campaign-v7/out` on every machine,
    and the preflight refuses any other path. Files written by the frozen v6 steps embed OUTROOT inside hashed bytes;
    a fixed neutral prefix keeps machine-specific paths out of the published evidence.
  - A machine that fails it runs nothing and publishes nothing; it is fixed and relaunched. This is neither a rerun
    nor a result.
  - The passed preflight record is part of the machine's record commit (C.6).
  - After a passed preflight, every failure is a result, as written below; the only reruns are those of platform
    interruptions.
  - Reason: in the end-to-end test, a setup fault (a missing model link) would otherwise have been sealed as the
    seed's failure.
- **Platform interruption: up to three deterministic reruns, automatic and mandatory.**
  - *Definition, mechanical*: at a driver resume, a step whose status is "running" and which has no completed record.
    Nothing else is a platform interruption: not a timeout, not a simulator failure, not a stop by the run's own check.
  - Each platform interruption of a step adds rerun k, **k = 1, 2, 3**: the driver reruns the step automatically, from
    the same sealed inputs and the same noise seed; it is never optional and never skipped. A fourth interruption of
    the same step is a result: `interrupted beyond the D-5 limit`.
  - **Prefix audit**, when a step with reruns finishes:
    - every file an interrupted attempt wrote is byte-identical to the completed attempt's file of the same name, the
      session log excepted;
    - the session log, with ngspice's wall-clock progress lines removed, line endings normalised and trailing blanks
      dropped, is an exact line prefix of the completed attempt's; a cut last line (no final line end) passes if it
      is a prefix of the corresponding completed line.
    The audit runs whenever the final attempt finished, whether done, failed or timed out. Each step's own interrupted
    log file is published but not audited. A failed audit is a result:
    `rerun audit failed`. A completed or failed step is never rerun.
  - Rationale: every step is byte-deterministic (the end-to-end test showed it across two interruptions), so a rerun
    cannot change a result, and the audit checks this each time.
  - Every attempt is published (each interrupted one with its partial files and status). The completed attempt's
    record is the one judged.
  - **Where a rerun is recorded.** A stage D (or calibration) rerun is in the reruns block of `RECORD.json`, in the
    record commit (C.6). A rerun in N0–N3 happens after the record commit; it is recorded in `status/<stage>.json` and
    in its `*.interrupted<k>` files on the results branch. Every results publication (N0–N3 and the result) also carries a
    snapshot of the resume log, `env/ENV_RESUMES.<kind>.json`, so a later ENV_RESUMES entry is published there.
  - **A simulator failure is never rerun.** A timeout is never rerun.
  - **Environment on resume.** On a resume after a platform interruption, a difference in the static environment
    limited to the os/kernel field is accepted and recorded in ENV_RESUMES (old and new kernel, time, the static
    SHA-256 values, the stale steps). Any other environment difference is refused. Outside a resume, the environment
    check is unchanged. Reason: in the end-to-end test a container restart moved the run to a host with another kernel
    build string, and the inherited v6 check refused to resume, so the rerun could never be reached.
- **Compute sessions stay in the foreground.** While a step runs, every compute session stays active: it never ends
  its turn idle, and chains waits shorter than the tool limit until the driver exits. Idle sessions' containers are
  reclaimed, which caused both platform interruptions in the end-to-end test.
- **A difference in the rehearsal that requires a code change**: a new freeze and a new rehearsal. The old freeze
  stays public with the reason; every seed simulated under it joins the exclusion list.
- **The announce rule is broken** (E.1: a push time that differs from the draw's announce_push_time, a force push or
  a deletion of the announce branch, or another push to it): the draw is void; a new announce commit is pushed on a
  new single-use branch.
- **A wrong rule found after the announce**: corrected by an amendment, pushed alone before what it concerns; nothing
  in the frozen text changes.
- **Never extended, never replaced**: no seed is added or substituted.

## C.9 Rehearsal

- **On the frozen code** (`PREDICTION.md` §9, step 3). The frozen code may later differ only by a **completion
  commit** touching `research/campaign-v7/PLACEHOLDERS.json` (values, rehearsal seeds, feasibility instances, pins)
  and `research/campaign-v7/draws/` (the published draw, `DRAW_<MODE>.json`, committed after the announce); every
  machine runs at the same such commit. Any other change means a new freeze and a
  new rehearsal (C.8).
- **Seeds**: ⟨P-12: 3 seeds, draw label REH7, source the freeze commit's hash with the v6 rule;
  the seeds, 75839, 84241 and 75691, are named in the completion commit (`draws/DRAW_REHEARSAL.json`), not in the freeze commit⟩. The freeze-commit-hash source is for the
  rehearsal only; in campaign mode the draw source must be drand quicknet (E.2). The draw check pins the label and the
  size; all of them, with 10 S + 0..4, join the campaign's exclusion list.
- **It runs** the nominal (zero-mismatch) stage D of C.5 and pins its lean_cell table (P-36).
- **It measures**: ε and its components, τ_min, the trim write's noise term in the K3 budget (D.4), the
  measurability of single-port crossings in both cells (A.3), the share of cells whose stop exceeds maxWrites at the
  centred target (⟨P-29: 0 of 15 read groups⟩), the self-trim arm's per-seed success rate with its uncertainty (⟨P-23: 3 of 3; Clopper–Pearson 95 % one-sided lower bound 0.37⟩,
  `PREDICTION.md` §5a), the costs and the limits, and, if D-13 is adopted, that two 2-thread runs side by side give
  byte-identical records to the 4-thread runs. It runs the
  zero-noise identity (v6 A.11) on the new deck.
- **Criteria** ⟨P-13: none beyond the two stated here were fixed. Observed in the rehearsal: no interruption, no rerun, no job error; every step done; seal regeneration reproduced; control S held in both arms; control U held (self-trim on 75839, sham on 84241, the designated seeds); self-trim held on 3 of 3 seeds, sham on 0 of 3 (not eligible on 75839 and 75691, no room at K3 on 84241); McNemar p = 1/8; D4* = 0.004086. Known deviations: the draw check failed by design (a 3-seed draw with d4_audit set to 75691 to measure P-11), so the rehearsal's claim was "not established"; the rehearsal published to a local bare repository, not to GitHub; four further U runs and the ε and τ_min follow-up measurements used uncommitted harnesses; limits and the text check were not exercised; seal regeneration ran before P-39 was pinned⟩: a difference on a sealed arm that traces to the code means a new freeze; too few sealed seeds
  is "not conclusive".

## C.10 The analysis

As in v6 §6 and A.12: one analysis, frozen with the code, run after the last stage; the per-machine and global checks
(regeneration of every seal to the byte, order, one record, draw, pins, limits), plus the boundary audit of A.8, and:
- **text**: the frozen text is pinned by `frozen_text_commit` (the `research/campaign-v7-plan` commit at the freeze)
  and `frozen_text_sha256`, both in the code's `PLACEHOLDERS`. `frozen_text_sha256` is the SHA-256 of the
  `sha256sum` manifest of the six files `PREDICTION.md`, `APPENDIX_A_CALIBRATION.md`, `APPENDIX_B_NETWORK.md`,
  `APPENDIX_C_RULES.md`, `APPENDIX_D_BUDGET.md`, `APPENDIX_E_DRAW.md`, in that order, with bare file names;
  `OPEN_ITEMS.md` is not frozen. The analysis compares it with the completed text at a commit it
  is given (the final text, merged after the rehearsal). **The completed text may differ from the frozen text only
  inside `⟨P-n …⟩`, `[OPEN D-n …]` and `[SET …]` spans**: `⟨P-n⟩` for values, `[OPEN D-n]` for open decisions,
  `[SET …]` for decision switches and table cells completed from the rehearsal. Any other difference is a failed
  global check;
- **reruns**: every rerun matches the definition of C.8, at most three per step, every attempt is published, and
  each completed step with reruns passed the prefix audit;
- **seal regeneration** needs the pinned Lean kernel build ⟨P-39: kernel_build_sha 95a1b57831fc52831dd2aa7d1a061a5fcb5c7cd98d843ddef987b2cf306b375a, the rehearsal's kernel build, with which seal regeneration reproduced⟩. In campaign mode, a check that cannot be
  run lowers the claim to "not established", as in v6.
A failed check can only lower a verdict; an observed difference stays a failure. The analysis is rerunnable from a
fresh clone (E.4).
