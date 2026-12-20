# Campaign v7 draft: open decisions, code to write, values to fill, owner actions

Working list for the draft preregistration. It is not part of the text to be frozen; it is removed or emptied at the
freeze.

## Decisions

| Id | Where | Status |
|---|---|---|
| D-1 | §3 | **Decided**: no separate reference group; the network is v6's XOR3 itself. |
| D-2 | A.7 | **Decided**: sealed controller commands replayed at the preset in every run. |
| D-3 | A.5 | **Decided**: target (step − τ_min)/2. |
| D-4 | A.5, §5a | **Decided**: no maxWrites variant; no algorithm constant beyond terminal measurements, gate type and declared schedule. |
| D-5 | C.8 | **Decided**: up to three automatic, mandatory deterministic reruns per step of a mechanically defined platform interruption, each checked by the prefix audit. |
| D-6 | A.3 | **Decided as a rule**: single-port crossings for both cells iff the rehearsal shows them measurable (P-25). |
| D-7 | C.6, E.2 | **Decided**: the calibration session, once per seed and shared by both arms, under noise seed 10 S + 4; exclusion test j = 0 to 4. |
| D-8 | D.1 | **Decided**: per read group of each cell, summarised per gate type and per layer. |
| D-9 | D.2 | **Decided**: the one-unit rounding condition for both cells. |
| D-10 | E.2 | **Decided**: the announce-commit rule. |
| D-11 | §1, §4 | **Decided**: N = 60 paired seeds. |
| D-12 | §4, C.1 | **Decided**: each arm N0 + N1–N3, as in v6. |
| D-13 | §4, C.9 | **OPEN, decided by the rehearsal check**: 2×2-thread scheduling, only if byte-identical. |
| D-14 | §3, B.3 | **Decided by the owner: no.** There is no five-layer annex in v7. |

## Code still to write

Each is frozen with the rest before the rehearsal (§9).
1. **The controller**, from the feasibility study's validated terminal-only code (A.1–A.6), with the single-port
   switch (A.3) and the η_K3 parameter (D.4).
2. **The replay of sealed commands** at the preset at the start of stage D, N0 and N1–N3 (A.7), with its equality
   check (A.8).
3. **The sham arm**: the shared calibration session and the same sealed plan, with every trim write gate closed (A.4, A.7).
4. **The two-arm analysis**: the paired tables, the exact McNemar tests, the Clopper–Pearson bound, the conformity
   secondary, the letters-against-outputs classes and tables (C.4.3), the naive predictors (with the nominal
   stage D table, P-36), the proof-budget report
   (C.3–C.5, D.2), and the text check of C.10.
5. **The controller-boundary check** (A.8).
6. **The public-beacon draw**: the announce-commit rule, the drand quicknet verification and the seed formula with
   j = 0 to 4 (E.2), reusing `beacon_chain.py` and `beacon_verify.py`.
7. **The driver changes** for the blocking preflight (with the fixed OUTROOT), the mandatory reruns and their prefix
   audit (C.8), and the calibration noise seed
   (C.6).

## Values to fill (about 20)

| Id | Where | Value |
|---|---|---|
| P-1 (a–f) | D.1, §8 | **calibration error ε**: probe (a), interpolation (b), write (c) and noise (e) components, and the combination rule (f); P-1d retired, ε_reset is the constant 0 |
| P-2 | A.5, D.1, §8 | **minimum dose τ_min**: a controller parameter; default 1/64 (T = 63/128) in the rehearsal; in the campaign max(measured, k_min = 1/64), both values printed |
| P-3 | §4, §8 | compute budget: about 4 h per XOR3 arm, about 500 machine-hours, about 1 day on 20 machines; confirm in rehearsal |
| P-11 | C.7 | sealed D4 bound |
| P-12 | C.9 | rehearsal seeds: number, draw label and source (drand round, or the freeze commit's hash) |
| P-13 | C.9 | rehearsal criteria *(text only, not a code value)* |
| P-14 | D.2 | unit conversion: score_per_step ("dose", one step = the group's nominal dose D, or a number) and ln_per_score |
| P-15 | E.1 | OSF registration identifier and time *(text only, not a code value)* |
| P-16 | E.2 | announce branch and file name *(text only, not a code value)* |
| P-19 | E.2 | split of seeds and arms over machines |
| P-20 | E.4 | the rerun command *(text only, not a code value)* |
| P-21 | E.5 | SHA-256 of the canonical exclusion list built by the frozen code |
| P-22 | E.5 | feasibility-study instances and later additions |
| P-23 | §5a | p, the probability that a network holds N0 and N1–N3 in the self-trim arm, from the rehearsal, with its uncertainty *(text only, not a code value)* |
| P-24 | A | the feasibility study's branch *(text only, not a code value)* |
| P-25 | A.3 | measurability criterion for single-port crossings |
| P-26 | D.1, D.4 | η_K3, the replayed trim write's error under one round's noise |
| P-27 | D.4 | negligibility criterion for η_K3 (fallback) *(text only, not a code value)* |
| P-28 | B.1 | v6 XOR3 deck SHA-256 (4 trainable cells: c1_0 both, c1_1 both, c2_0 either, c3_0 copy; 5 read groups) |
| P-29 | §5a, C.9 | share of cells with a stop above maxWrites at the centred target, from the rehearsal *(text only, not a code value)* |
| P-35 | §5a, §8 | **filled** with the development result on XOR3_60616, XOR3_29811 and XOR3_33202 (not a test; N1–N3 not run) |
| P-36 | C.5, C.9 | pinned lean_cell table of the nominal (zero-mismatch) stage D: file name and SHA-256 |
| P-37 | C.7a | time limits per step kind (deck, inverters, calibration, stage D, V5, seal, N0–N3, D4, U), in the code's `PLACEHOLDERS.json` |
| P-38 | E.2 | the campaign draw label ("NET7"), confirmed at the freeze |
| P-39 | C.10, E.4 | pin of the Lean kernel build used for seal regeneration |

Retired: P-4 and P-5 (frozen constants of the algorithm: probe range [0.1, 8.0] with 14 reads; dose points k = 1 and
k = 1/4; A.2–A.3), P-6 to P-10 (the network is v6's; no new deck, schedule, patterns or windows), P-17, P-18, P-30 to P-33
(five-layer timing variant and costs), P-34 (closed: other tracks' seeds are excluded as listed at draw time, E.5).

## Owner actions

- **The OSF timestamp** of the completed text, before the announce commit (E.1). It is an external publication made
  by the owner; registering may require an account name, while the files carry only the registration identifier and
  time.
- The approval, in the owner's own words, of the exact commit to push.

## Review notes

1. **"Acquired their margin" when a write is skipped.** A cell whose computed shift is below τ_min receives no write.
   The report counts skipped writes per network; a skipped write is not an A.6 condition and does not fail the arm.
2. **Guarded and native units.** One stated conversion is needed (P-14).
3. **Both cells, one group write.** The equal split cannot use the greedy split; some cells may fail a single-port
   silent clause after the trim (`both_silent_split_iff`): failures of the self-trim arm (A.6).
4. **The native model has no closed write gate**; the rehearsal checks that a closed-gate read writes nothing (D.3).
5. **The interpolation** s* assumes ln(crossing) locally linear over the last step; ε_interp measures it.
6. **D4.** v6's assumed bound was exceeded (0.005847 > 0.005); v7 needs its own sealed value (P-11).
7. **The sham arm and v6** (resolved by the code). The calibration is a separate simulator session; stage D and every
   run start a new session from the same preset, so the sham arm's runs start from v6's state and ε_reset = 0 by
   construction.
8. **Expected sham count.** 6/69 × 60 ≈ 5.2; a binomial at rate 6/69 gives roughly 1 to 10 for a central 95 % range
   on 60 seeds. Only the point value is stated in §5a; the range could be added.
9. **The timing family and 60 / 60.** The development result (§5a) rescued all 3 tested instances (noise-off), 2 of
   them also with noise-on calibration, with N0 only. It is three of ten instances and no noisy round; the rehearsal's
   p (P-23) is the estimate that counts.
10. **C.4.3 classes** (approved by the owner). The order makes the classes exclusive; the reviewer reproduced v6's split
    with it (with room 166 class 1; without room 200 / 21 / 0 / 4 / 1). Terms confirmed against the v6 record:
    letters are training letters; cell bits and outputs come from the test slots, the output being the top cell's bit.
11. **A.6 made strict** (decided by the owner). Any A.6 condition on any group
    fails the self-trim arm (`trim not applicable`), even with a seal and conforming runs; C.1 gains condition 5.

## Post-rehearsal amendments of the frozen text

1. **C.7a, 600 s floor on the time limits** (owner's decision, after the rehearsal and before the OSF timestamp). The
   formula becomes max(10 × ceil(2 × expected / 10), 600) s, because deck, V5 and seal measured 0.1 s and a timeout
   is never rerun (C.8). This changes the frozen text outside the spans, so frozen_text_commit and frozen_text_sha256
   move to this amendment's commit.
