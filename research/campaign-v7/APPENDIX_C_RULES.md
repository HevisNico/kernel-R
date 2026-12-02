# Appendix C. The rules that fix a count or a verdict (DRAFT)

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). Where a rule says "as in v6", it is the rule of
`research/layered-networks/campaign-v6/PREDICTION.md`, Appendix A, with the number given.

## C.1 "Holds"

An arm holds on a seed iff all of the following:
1. the arm has a seal at K0 and at K3 (eligible and with room at K3, by the v6 gates, Lean kernel as the last word,
   applied to the trimmed cells in the self-trim arm and to the untrimmed cells in the control arm);
2. N0 completed, and every training word, cell bit and output equals the seal, and every arrival at every layer
   boundary lies in its sealed window (B.3);
3. each of N1, N2, N3 completed and conforms in the same way (R1: each round judged alone, v6 A.4);
4. no blocking check of the analysis failed for that arm (C.10).

Anything else is a failure of the arm.

## C.2 Failure categories

Every failure is named with exactly one category, the first that applies:
`not eligible` · `no room at K3` · `trim not applicable` (A.5) · `stage D failed` · `interrupted` · `timeout` ·
`stopped by its own check` · `arrival out of window` (with the boundary and round) · `differs` (with the first
differing letter, bit or output, and the round) · `check failed`.
Interruptions are failures in the primary count unless a restart rule (C.8) allows a deterministic rerun
[OPEN D-5].

## C.3 Primary outcome and test

- The four-cell table of `PREDICTION.md` §5, over the 60 drawn seeds, both levels together ("holds" needs K0 and K3).
- Also reported, as descriptions under it: the same table at K0 alone and at K3 alone.
- **Claim**: established iff the self-trim arm holds on 60 / 60; otherwise not established, with the table.
- **Exact one-sided McNemar test**, H0: P(trim only) = P(control only); H1: P(trim only) > P(control only). With
  b = trim only and c = control only, p = Σ_{k=b}^{b+c} C(b+c, k) / 2^(b+c). Significant at α = 0.05. With c = 0, the
  smallest significant b is 5 (p = 0.031). With b + c = 0 the test is "not defined" and so reported.
- **Bound**: with f self-trim failures in 60, the exact one-sided 95 % (Clopper–Pearson) upper bound on the failure
  rate is reported; for f = 0 it is 1 − 0.05^(1/60) ≈ 4.87 %. It assumes independent, representative seeds.

## C.4 Secondary outcome

- Restricted to the seeds sealed in both arms at the level concerned: the paired table, and per-round agreement
  (per round N0–N3: the share of rounds that conform, per arm).
- It is preregistered and descriptive: selecting on "sealed in both arms" conditions on an effect of the trim, so it
  carries no verdict.

## C.5 Naive predictors

Fixed now, scored per letter (every read of every training word and test) and per cell bit, on the same runs, for
each arm and level:
1. **Nominal writes**: each cell's training word computed from the nominal dose and the nominal threshold, ignoring
   mismatch and trim.
2. **Always F**: every letter F, every cell bit 1.
3. **Untrimmed seal as a predictor of the trimmed arm**: the control arm's seal, scored on the self-trim arm's runs.
   It measures how much the trim changes the trajectory (in step 2 of the margin-trim simulation, 43 of 91 training
   words were one write shorter after the trim).

Outputs from the truth table are not scored as a baseline: every seal predicts the truth-table output on every test
pattern by construction, so a truth-table predictor is right whenever the network is right and cannot separate
predictors; it is reported only as the network's output accuracy.

## C.6 Seals, records and barrier

As in v6 A.12–A.14, adapted:
- one record commit per machine, append-only, listing every seed and arm drawn for it, with status, eligibility,
  room_K3, the controller's sealed commands (A.6) and the SHA-256 of every stage D file;
- **the barrier**: no network run of a seed starts until its record commit is public and its files match their hashes;
- both arms of a seed are sealed in the same record commit, before either arm's first network run;
- the launcher compares nothing; one analysis assigns every verdict;
- noise: the v6 injected model, unchanged; round n of seed S has noise seed 10 S + n, identical in both arms
  [OPEN D-7 for the noise seed of the calibration and trim sessions].

## C.7 D4

v6 sealed with an assumed bound D4 = 0.005 and found 0.005847 on one XOR3 audit. v7 seals with ⟨P-11: the D4 bound,
from the rehearsal⟩, with v6 A.9's audit rule unchanged (the 6th, 12th, … seed, after the record commit; an
exceedance rechecks margins, never refutes).

## C.8 Restart rules

- **A freeze redone**: the old one stays public with the reason; every seed simulated under it joins the exclusion
  list; the drand round is chosen again, later than the new OSF timestamp.
- **The round passes before the timestamp**: the draw is void; a new round is fixed by an amendment, timestamped
  before it.
- **A wrong rule found after the timestamp**: corrected by an amendment, timestamped and pushed alone before what it
  concerns; nothing in the frozen text changes.
- **Interrupted runs** [OPEN D-5]: (a) as in v6, never rerun, the arm fails; or (b) a run interrupted by the platform
  (not by the simulator) is rerun once, from the same sealed inputs and noise seed, and both attempts are published;
  a simulator failure is never rerun.
- **Never extended, never replaced**: no seed is added or substituted.

## C.9 Rehearsal

- Seeds ⟨P-12: number and source; drawn like the campaign but from an earlier round or the freeze commit's hash⟩,
  all added to the campaign's exclusion list.
- It measures ε and τ_min (Appendix D), the costs and the limits, and runs the zero-noise identity on the new deck.
- Criteria ⟨P-13⟩: a difference on a sealed arm leads to a new freeze; too few sealed seeds is "not conclusive".

## C.10 The analysis

As in v6 §6 and A.12: one analysis, frozen with the code, run after the last stage; the per-machine and global checks
(regeneration of every seal to the byte, order, one record, draw, pins, text hash, limits), plus the boundary audit of
A.7. A failed check can only lower a verdict; an observed difference stays a failure. The analysis is rerunnable from
a fresh clone (E.4).
