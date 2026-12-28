# Campaign v7: report

The report on campaign v7, whose preregistration is `research/campaign-v7/PREDICTION.md` with its appendices A to E,
in the completed text `896bc60c` (branch `research/campaign-v7-plan`, PR #219). Every number below names its source.
Times are UTC.

- **Completed text**: `896bc60c`; frozen text `d00fbdf4` (C.10's text check against it is ok).
- **Announce**: `43903319` on the single-use branch `evidence/campaign-v7-announce`, pushed at 2026-12-22T17:07:59Z
  (E.1). The drand quicknet round is 35052172, the first at least 600 s after that push (E.2).
- **Draw**: `draws/DRAW_CAMPAIGN.json` in `71504f0a` (head of `research/campaign-v7-completion`): 60 XOR3 seeds on
  K01 to K20, 3 per machine; 62 candidates tried, 17 721 excluded numbers (SHA-256 `aca39b38…2964`, as P-21); D4
  audits on 12085, 78939, 98354, 61644, 80736, 11335, 25743, 14910, 70607 and 48696.
- **Lean kernel build** (P-39): `research/campaign-v7/kernel-build-P39` on `evidence/campaign-v7-kernel-build`
  (`215bd806`), kernel_build_sha `95a1b578…375a`.
- **Evidence**: the record branches `evidence/campaign-v7-records-K01` … `K20` and the results branches
  `evidence/campaign-v7-K01` … `K20`; control U on `evidence/campaign-v7-K01` (`85a716b3`).
- **Analysis**: `RESULTS.json`, SHA-256 `a125d7e40117b2f37a926b6643b5325659e23b4f724d6b13b731bdb66074186d`, produced
  twice from two fresh clones of the published branches, byte-identical, with (E.4, P-20):

  ```
  python -B analysis_v7.py published https://github.com/HevisNico/kernel-R.git campaign OUT/RESULTS.json \
    kernel_build=<kernel-build-P39> text_commit=896bc60c4b7ff4d3aa256df9d13d9a6ae02cd3ee
  ```

  It is published on `evidence/campaign-v7-analysis`, at `research/campaign-v7/analysis/RESULTS.json`, commit
  `09091ecb`.

---

## 1. One seed, end to end: XOR3_23288

The first seed in draw order, run on K01; it is also the seed of control U. Paths are relative to
`research/campaign-v7/results/K01/XOR3_23288/` on `evidence/campaign-v7-K01`; the record is `5a490af5`.

**The calibration session** (`calib/`; one session, noise seed 232 884, shared by both arms; 204 probe slots and one
reset, `CALIB_ACTIONS.json`). Each crossing is found by 14 bisection probes in log amplitude over [0.1, 8.0]; F is a
fire, − none. For c1_0 (a both cell, its two ports at the same amplitude):

`0.8944F 0.2991− 0.5172− 0.6801F 0.5931F 0.5539− 0.5731F 0.5634− 0.5683− 0.5707− 0.5719F 0.5713F 0.5710− 0.5712F`

giving X0 = 0.57108, the geometric middle of [0.57100, 0.57115]. Then nominal writes (sub-threshold, none fired) until
the crossing is at or below the training amplitude, and one write at k = 1/4 for the fractional dose (`CALIB.json`,
`PLAN.json`):

| Read group | X0 | Nominal writes | Crossings after them | After k = 1/4 | s* | Trim k |
|---|---|---|---|---|---|---|
| c1_0 (both) | 0.5711 | 2 | 0.5214, 0.4738 | 0.4627 | 1.6494 | 0.1588 |
| c1_1 (both) | 0.5563 | 2 | 0.5051, 0.4595 | 0.4506 | 1.3206 | 0.8379 |
| c2_0 g0 (either) | 1.2041 | 3 | 1.0974, 1.0033, 0.9176 | 0.8984 | 2.0370 | 0.5528 |
| c2_0 g1 (either) | 1.2463 | 3 | 1.1401, 1.0394, 0.9518 | 0.9264 | 2.4387 | 0.9465 |
| c3_0 (copy) | 1.1570 | 2 | 1.0556, 0.9644 | 0.9404 | 1.5986 | 0.1065 |

The target phase is T = (1 − 1/64)/2 = 0.4921875 of a step (A.5). No write was skipped and the controller refused
nothing.

**The trim and the dose obtained** (`selftrim/D/TRIM_ACTIONS.json`, `TRIM_VERIFY.json`). One reset, then one write per
read group at half its initial crossing, with the two dose levels set to k and only that group's gates open; no latch
fired. The stored-voltage change of each written port, against the port's first nominal write in the calibration
session, gives the dose obtained (a ratio computed for this report from the recorded voltages, which the controller
never read): c1_0 0.156 and 0.155 for 0.157 planned, c1_1 0.838 and 0.835 for 0.828, c2_0 port 1 0.553 for 0.545,
port 2 0.945 for 0.947, c3_0 0.103 for 0.106. The sham arm received the same command stream with every gate closed:
no gate applied, no stored voltage moved (within 1e-7).

**The two seals** (`selftrim/seal/`, `sham/seal/`; both stage D done, kernel agrees).

| | Self-trim | Sham |
|---|---|---|
| eligible at K0 | yes | yes |
| A.2 first-F margin, c1_0 / c1_1 (rule ≥ 1 580 ns) | 3 513 / 3 289 ns | 2 716 / 4 033 ns |
| room at K3 | **yes** | **no**: c2_0 g0 "early silence k=2 (slack −2791)" |
| sealed training words (c1_0, c1_1, c2_0 g0, c2_0 g1, c3_0) | ssFF, sFF, ssFF, ssFF, ssFF | ssFF, ssFF, sssFF, sssFF, ssFF |
| outputs on patterns 0–3 | F T T F | F T T F |

The trim shortened the training of c1_1 and of both groups of c2_0 by one write, and gave c2_0 the room at K3 that
the untrimmed cell lacks. Both seals carry the same four first-layer arrival ranges (c1_0 ports 1 and 2 at 11 200 and
12 800 ns, c1_1 at 12 800–13 200 and 11 200 ns); layers 2 and 3 have no sealed range.

**The runs.** Both arms ran N0 and the three noisy rounds N1–N3 to completion (wall 2 819 to 4 392 s per run). In all
eight runs the observed training words, cell bits and outputs equal the arm's seal (diffs empty), and no checked
arrival is outside its range (46 checked arrivals per self-trim run, 52 per sham run). The self-trim arm **holds**
(K0 and K3). The sham arm conforms to its K0 seal in every round, but it has no K3 seal, so it counts as a failure at
K3 (category "no room at K3"). The same seed's control U held in both arms (section 2).

## 2. The result

**The claim is not established.** The self-trim arm holds on **53 of 60** seeds; the claim of section 1 needed 60 of
60. Source: `RESULTS.json`, `primary`.

| | sham holds | sham fails |
|---|---|---|
| **self-trim holds** | 5 | 48 |
| **self-trim fails** | 0 | 7 |

- **Held**: self-trim 53, sham 5 (`primary.held`). `lowered_by` is empty: no global check lowered the verdict.
- **Every sealed self-trim run realised its seal.** The self-trim arm has a K0 seal on 54 seeds; on all 54, N0 and
  N1–N3 conform to it, with no differing word, cell bit or output and no arrival out of range (`conformity.per_run`,
  `letters_vs_outputs`). Its seven failures are seeds with no seal (six) or with a seal but a refused trim (one).
- **Paired comparison** (exact one-sided McNemar, α = 1/20): b = 48, c = 0, p = 1/281 474 976 710 656 (2⁻⁴⁸,
  ≈ 3.6 × 10⁻¹⁵), significant (`primary.mcnemar_one_sided`).
- **Clopper–Pearson** one-sided 95 % upper bound on the self-trim failure rate: 0.208
  (`primary.clopper_pearson_upper_95`). With 0 failures it would have been 0.049.
- **What the test shows** (PREDICTION §5, and `primary.reading`, verbatim): "the sham arm fails partly by
  construction (no room at K3 means no K3 seal, a failure), so this test mostly reflects that the trim gives room".
- **By level** (`primary.k0_alone`, `primary.k3_alone`):

| Level | both | trim only | sham only | neither |
|---|---|---|---|---|
| K0 alone | 31 | 22 | 2 | 5 |
| K3 alone | 5 | 48 | 0 | 7 |

  The two "sham only" seeds at K0 are 23673 and 54533 (section 3).
- **The sham arm against §5a**: §5a expected the sham arm to hold on about 5 of 60 (6/69 × 60 ≈ 5.2), from v6. It held
  on 5.
- **C.10 global checks**: one record, record modes, code, draw, exclusion list, pins, limits, text and seal
  regeneration are all ok, with no problem listed (`global_checks`). No per-arm check failed ("check failed" is 0 in
  both arms).
- **Controls**: U held in both arms, on the designated seed XOR3_23288, run on K01, no emission (`controls.U`); S held
  in both arms, no emission on 440 skew slots, none unfinished (`controls.S`).

## 3. Every failure, by name

Source: `RESULTS.json`, `rows` and `categories`. Every category not listed is 0 in both arms (arrival out of range,
differs, timeout of a network run, simulator failure, stopped by its own check, interrupted beyond the D-5 limit,
rerun audit failed, check failed).

**Self-trim arm: 7 failures.**

| Seed | Machine | Category | Detail |
|---|---|---|---|
| 84456 | K11 | stage D failed | inverters timeout (740 s) |
| 82714 | K11 | stage D failed | inverters timeout (740 s) |
| 41982 | K11 | stage D failed | inverters timeout (740 s) |
| 42363 | K06 | stage D failed | D_selftrim failed (ngspice: no convergence) |
| 42899 | K16 | stage D failed | D_selftrim timeout (8 040 s) |
| 23673 | K19 | not eligible | c2_0 g0: stop 3 above maxWrites 2 at the centred target |
| 54533 | K01 | trim not applicable | "c3_0/g0: the trim would cross the threshold: s* 0.372747 < T 0.492188" |

- **Five are failures of the shared chain, in both arms.** The inverters step runs once per seed, before either arm;
  on K11 it timed out on all three seeds, so neither arm of 84456, 82714 or 41982 has a calibration, a stage D or a
  seal. On 42363 and 42899, stage D failed (resp. timed out) in both arms. Timeouts and failures are final (C.8); they
  count as failures of the arm, never as exclusions (§5). They are failures of the platform or of the simulator, not
  of the trim, but the preregistered rule counts them, and so does this report.
- **Two are failures of the self-trim arm itself.**
  - **54533**: the controller refused to trim c3_0, group 0: its stop s* = 0.372747 is already below the target
    T = 0.492188, so a trim would have crossed the threshold (the A.6 refusal); the other read groups were trimmed.
    The arm's stage D still sealed it eligible with room at K3, and all four runs conform to that seal; it fails by
    the preregistered rule that any A.6 condition makes the self-trim arm "trim not applicable", not by its runs.
    The sham arm of the seed is eligible at K0 with no room at K3 (c2_0 g1, slack −607).
  - **23673**: after the trim, c2_0 group 0 needs 3 writes to reach its centred target, one more than its maxWrites
    of 2 ("g0: 0 < stop ≤ maxWrites (stop 3, maxWrites 2)"), so the self-trim arm is not eligible at K0 and has no
    seal. This is the maxWrites risk named in §5a (no maxWrites variant). The arm's four runs were still made: their
    outputs are correct and their words equal the stage-D observation, but with no seal there is nothing to conform
    to. The sham arm of the seed is eligible at K0, with no room at K3.
- **Without the five chain failures**, the self-trim arm would have held on 53 of 55, not 55 of 55: the claim fails
  on the trim's own record as well as on the platform's. This is arithmetic on the table, not a verdict.

**Sham arm: 55 failures**: no room at K3 28, not eligible 22, stage D failed 5 (the same five seeds).

- no room at K3: 11335 14414 14910 23288 23673 24635 24841 26047 26555 28660 28869 39456 42149 44843 54533 58643
  63258 65140 72963 74079 76679 80736 85433 86005 86170 87931 98354 99174;
- not eligible: 12085 15956 22912 25743 29365 30093 35395 39871 48100 48696 52773 60418 60607 68086 70607 74070 78939
  79403 82424 87494 92107 92321.

## 4. Secondary outcomes

**Conformity to the K0 seal** (C.4.1; `conformity`): over all 60 seeds, every run N0–N3 against the arm's own K0
seal, room or not.

| | sham conforms | sham does not |
|---|---|---|
| **self-trim conforms** | 26 | 28 |
| **self-trim does not** | 1 | 5 |

- Exact one-sided McNemar: b = 28, c = 1, p = 15/268 435 456 (≈ 5.6 × 10⁻⁸), significant.
- Per run, conforming seeds: self-trim N0 54, N1 54, N2 54, N3 54; sham N0 33, N1 30, N2 31, N3 31.

**Restricted comparison** (C.4.2; descriptive, selected on "sealed in both arms"; `restricted`):
- K0: 32 seeds; both 31, sham only 1; at N0, 32 agree and 32 conform in both arms.
- K3: 5 seeds; both 5; at N1, N2 and N3, 5 agree and 5 conform in both arms.

**Letters against outputs** (C.4.3; descriptive; `letters_vs_outputs`):
- **Self-trim**: 216 runs with room at K3 (54 seeds × N0–N3), all agree with the arm's K0 trajectory; none deviates.
- **Sham, room at K3**: 20 runs, all agree.
- **Sham, no room at K3**: 112 runs: 105 all agree; 4 differ in training letters only (39456 N1 and N2, 63258 N3:
  c3_0, sealed F observed s; 80736 N1: c2_0, sealed F observed s); 2 have a wrong output and a differing letter
  (24635 N2 and 98354 N1: c3_0, sealed s observed F); 1 has a wrong output and no differing letter (14910 N3: first
  differing cell bit c3_0, pattern 2, slot 22).
- In both arms, every wrong output is on a sham run without room at K3; no self-trim run has a wrong output.

## 5. Naive predictors (C.5)

Source: `naive_predictors`. Scored per letter and per cell bit on the same runs (K0: N0; K3: N1–N3).

| Predictor | Arm | Level | Letters right | Cell bits right |
|---|---|---|---|---|
| always F | self-trim | K0 | 880 / 1 912 (0.460) | 330 / 880 (0.375) |
| always F | sham | K0 | 878 / 2 055 (0.427) | 328 / 880 (0.373) |
| nominal writes | self-trim | K0 | 934 / 1 912 (0.488) | 0 / 880 |
| nominal writes | sham | K0 | 1 004 / 2 055 (0.489) | 0 / 880 |
| untrimmed (sham) seal | self-trim | K0 | 1 419 / 1 528 (0.929) | 704 / 704 (1.0) |
| untrimmed (sham) seal | self-trim | K3 | 4 257 / 4 584 (0.929) | 2 112 / 2 112 (1.0) |

The K3 rows of "always F" and "nominal writes" have the same rates as K0 within 0.01 (`naive_predictors`). The sealed
self-trim trajectory was right on every letter and cell bit of its 216 runs with room (section 4); the untrimmed seal
gets the cell bits right but misses about 7 % of the training letters.

## 6. The proof budget (Appendix D)

Source: `budget`, per read group of each sealed arm (55 seeds per arm, 5 read groups each, 275 rows per arm). The
budget is reported, not a gate (D.3).

- **Guarded form** (with the both-cell group-write form for c1_0 and c1_1): met on all 275 rows in both arms.
- **Native form**: met on every either (c2_0, 110 rows) and copy (c3_0, 55 rows) group, and **on none of the 110 both
  groups (c1_0, c1_1), in either arm**. Every held self-trim seed therefore has two read groups outside the native
  condition; no failure has all its groups inside it. On a both group, the sealed K3 error E (in ln units) is close
  to half the converted dose d/2, which leaves less than ε + τ/2: for example XOR3_23288, self-trim c1_0, d = 0.0881,
  E = 0.0385, so d/2 − E − 1/8000 ≈ 0.0054 against ε + τ/2 ≈ 0.0151 (`budget`). Both d and E are converted with P-14's
  single number, which the completed text calls rough. Stated as found; the runs count either way (D.3).
- **Cross-check of d** (D.2): the dose measured by the calibration in ln units differs from the converted sealed dose
  by more than ε on 160 of 275 self-trim rows and 117 of 275 sham rows. The conversion uses P-14, which the completed
  text calls "a rough conversion" (one median ln_per_score, range 1.7e-6 to 1.44e-5).

## 7. D4 (C.7)

Source: `d4`. 10 seeds audited in both arms (the draw's list); the largest audited value over both arms and every
audited seed is D4* = 421536925121/97425470018980 ≈ 0.00433 (sham arm of 70607), below the sealed 3/400 = 0.0075.
Nothing exceeds; no arm is regated or flagged.

## 8. Incidents, limits and costs

Source: the machines' statuses and `RESULT.json` on the results branches; wall times as reported by the machines.

- **No interruption, relaunch or rerun** on any machine; no refused push; every machine's `job_errors` is empty and its
  core budget peaked at 4 of 4.
- **Slow hosts.** K11's inverters step exceeded 740 s on all three seeds, where every other machine took 238 to 444 s
  (the K11 driver reported the five ngspice runs reached, then about 2.3 min without progress before the kill; seed
  41982 also had an ngspice "timestep too small" failure). K16 ran about twice as slow as the others: calibration
  21 178 to 24 810 s against 9 265 to 12 756 s on the typical machines (K20, also slower, 14 587 to 15 537 s), and stage D of 42899 timed out in both arms at
  8 040 s. The limits are 2 × the rehearsal maxima (C.7a); the text notes that no limit protects against slower
  hardware.
- **Largest wall time per step kind, against its limit (P-37):**

| Kind | Largest wall (s) | Where | Limit (s) | Share |
|---|---|---|---|---|
| inverters | 443.8 (done); 740 timeouts | K16, 35395; K11 | 740 | 60 % |
| calibration | 24 810 | K16 | 25 670 | 97 % |
| stage D | 7 867 (done); 8 040 timeouts | K16 | 8 040 | 98 % |
| N | 5 884 | K16 | 8 710 | 68 % |
| D4 | 10 771 | K16 | 13 280 | 81 % |
| U | CPU 353.8 (self-trim), 224.7 (sham) | K01, 23288 | 930 | |

- **Duration per machine** (launch to DONE): about 9.7 h (K13) to 14 h (K09) on the typical machines; 16.7 h on K20
  and 18.9 h on K16; K11 stopped after 0.5 h. PREDICTION §4 (P-3) estimated 13–14 h.
- **Calibration cost** (A.9; `calibration_cost.total`), over the 57 seeds with a calibration: 23 226 probe reads, 633
  nominal writes, 285 fractional writes, 2 skipped writes, 10 773 slots, 4.75 ms of simulated time, 676 769 s of wall
  time (about 188 h).

## 9. The record, as found

- **Before the announce**, completion commit 4 (`a559ca0c`) replaced the kit tree pin: the rehearsal's pin had hashed
  an ignored `__pycache__` folder, which no clean checkout reproduces. It changed that pin only, before the announce
  commit, and C.10's code and pins checks pass at the draw commit.
- **Between the draw and the runs.** The draw commit is dated 2026-12-22T17:18Z; the machines were launched on
  2026-12-27 from 07:54Z to 08:17Z, on the draw commit, after the cloud environment had been fixed and checked. The
  seeds were public during that interval; no code, text or value changed after the announce (C.10).
- Nothing else is amended; the report states what was found.

## 10. What this campaign cannot show

PREDICTION.md section 7 applies unchanged: simulation only (ngspice, SKY130 models), v6's injected noise model, an
ideal router for test access during calibration, 27 °C, typical corner, v6's XOR3 depth only, an external controller,
no claim on energy, area or speed.
