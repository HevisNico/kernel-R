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
| D-6 | A.3 | **Decided: adopted.** The rehearsal showed single-port crossings measurable (P-25); single_port = true. |
| D-7 | C.6, E.2 | **Decided**: the calibration session, once per seed and shared by both arms, under noise seed 10 S + 4; exclusion test j = 0 to 4. |
| D-8 | D.1 | **Decided**: per read group of each cell, summarised per gate type and per layer. |
| D-9 | D.2 | **Decided**: the one-unit rounding condition for both cells. |
| D-10 | E.2 | **Decided**: the announce-commit rule. |
| D-11 | §1, §4 | **Decided**: N = 60 paired seeds. |
| D-12 | §4, C.1 | **Decided**: each arm N0 + N1–N3, as in v6. |
| D-13 | §4, C.9 | **Decided: not adopted.** Not tested in the rehearsal; threads = 1. |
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

## Values (filled from the rehearsal's values memo)

All filled in the six frozen files, inside their spans.

| Id | Where | Value |
|---|---|---|
| P-1 (a, b, c, e, f) | D.1, §8 | ε = 0.16325 steps, the sum of the maxima (owner's decision): probe 0.00155, interpolation 0.0177 (a model bound), write 0.025, noise 0.119; reset 0 |
| P-2 | A.5, D.1, §8 | τ_min = 1/64 (measured 1/64); the copy cell realises 0.0073 step at k = 1/64 |
| P-3 | §4, §8 | about 860 CPU-h for 60 seeds and 10 D4 audits; about 13–14 h on 20 machines (the draft's 500 machine-hours was too low) |
| P-11 | C.7 | D4 = 0.0075 (owner's decision) |
| P-12 | C.9 | 3 seeds (75839, 84241, 75691), label REH7, freeze-commit hash; named in the completion commit |
| P-13 | C.9 | text: observed rehearsal results and known deviations |
| P-14 | D.2 | score_per_step "dose"; ln_per_score 1.149e-5 (rough) |
| P-15 | E.1 | not used: dated by the announce commit's GitHub push time (E.1) |
| P-16 | E.2 | branch evidence/campaign-v7-announce, created by the announce commit; file draws/ANNOUNCE_NET7.txt |
| P-19 | E.2 | 20 machines, 3 seeds each; D4 sample 10 seeds on K02 … K20 |
| P-20 | E.4 | the analysis command |
| P-21 | E.5 | aca39b38…, 17 721 integers |
| P-22 | E.5 | feasibility instances and their noise seeds; v7 development seeds |
| P-23 | §5a, C.9 | 3 of 3; one-sided 95 % lower bound 0.37 |
| P-24 | A | research/self-trim-sim at ac82647f |
| P-25 | A.3 | bracket strictly inside [0.1, 8.0] and half-width ≤ 0.002 step; met by all 8 single-port crossings |
| P-26 | D.1, D.4 | η_K3 0.048 step max (0.129 mV) |
| P-27 | D.4 | not used (first option taken) |
| P-28 | B.1 | deck SHA-256 28b8df45…301c9e; both 2, either 1, copy 1 |
| P-29 | §5a, C.9 | 0 of 15 read groups |
| P-35 | §5a, §8 | development result (filled earlier) |
| P-36 | C.5 | `draws/NOMINAL_STAGE_D.json`, d1af6544… |
| P-37 | C.7a | by the amended C.7a formula (600 s floor): deck 600, inverters 740, calibration 25 670, stage D 8 040, V5 600, seal 600, N 8 710, D4 13 280, U 930 s |
| P-38 | E.2 | NET7 |
| P-39 | C.10 | kernel build 95a1b578… |

Retired: P-4 and P-5 (frozen constants of the algorithm: probe range [0.1, 8.0] with 14 reads; dose points k = 1 and
k = 1/4; A.2–A.3), P-6 to P-10 (the network is v6's; no new deck, schedule, patterns or windows), P-17, P-18, P-30 to P-33
(five-layer timing variant and costs), P-34 (closed: other tracks' seeds are excluded as listed at draw time, E.5).

## Owner actions

- **The announce commit** (E.1): one push creating `evidence/campaign-v7-announce`, never force-pushed, deleted or
  pushed again. No OSF registration (amendment 2).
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

1. **C.7a, 600 s floor on the time limits** (owner's decision, after the rehearsal and before the announce commit). The
   formula becomes max(10 × ceil(2 × expected / 10), 600) s, because deck, V5 and seal measured 0.1 s and a timeout
   is never rerun (C.8). This changes the frozen text outside the spans, so frozen_text_commit and frozen_text_sha256
   move to this amendment's commit.
2. **E.1, dating by the announce commit instead of OSF** (owner's decision, after the rehearsal and before the
   announce, as in v6). The completed text is dated by the GitHub-recorded push time of the single-use announce
   commit on `evidence/campaign-v7-announce`; a manual audit of GitHub's activity log for that ref checks it against
   `DRAW_CAMPAIGN.json`'s announce_push_time. Every OSF mention outside the spans (§4, §6, §8, §9, A.3, C.7a, C.8, D.4,
   E.1, E.2) is rewritten. No code reads OSF, P-15, P-16 or the announce file, so there is no code change and no new
   code freeze; frozen_text_commit and frozen_text_sha256 move to this amendment's commit.
