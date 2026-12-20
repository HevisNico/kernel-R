# Campaign v7: values memo for the text

From the code session. The values are in the completion commit c0c751d7502ed2f8a3fedaa7c253a3c920242e69 (branch
research/campaign-v7-completion: 0872fded → 6c77ba88 → c0c751d7). freeze_ok is True and no placeholder is null.
The frozen text is pinned at 54ac24ee (frozen_text_sha256 9a3e579a…); the completed text 367fc7c6 passes the C.10 text
check against it.

Sources: the rehearsal OUTROOT $OUTROOT (local), record commit a0beee94, RECORD.json sha256
4dc21eaeb923d2839f7b722088ba967c0190cc7b9a8682ac3f388cc0a0982e25. Code at the freeze commit 0872fded plus the
completion commits 6c77ba88 and c0c751d7. Follow-up scratch outputs are in $SCRATCH/scratch-{eps-noise,u,tau,nominal,single-port}. The harnesses are
in harness/ next to this memo; the scratch runs' summaries in summaries/. Units are steps (one nominal dose = 1) unless stated.

| P | Value | Method | Source |
|---|---|---|---|
| P-1a ε_probe | 0.00155 (max), 0.00147 (median) | half the final bisection bracket in ln X, divided by the group's last local dose ln(X_{n-1}/X_n); 61 crossings, 15 groups | rehearsal calib/CALIB.json, 3 seeds |
| P-1b ε_interp | 0.0177 (max), 0.0034 (median) | **model bound**, not ground truth: curvature c = abs(d_n − d_{n−1}) of ln X against the step count, giving an error of at most c/(8·d_n) for linear interpolation over one step; 30 groups (n ≥ 2); a dense re-probe was not run (it needs a new harness and about 2.5 h per port) | rehearsal plus the 4 extra calibrations of 75839; followup/eps_interp.py |
| P-1c ε_write | 0.025 (max), 0.0019 (median) | realised against commanded dose: the trim slot's stored-voltage change divided by the port's first nominal-write change; 15 stage-D trim writes (k from 0.096 to 0.99), plus 6 sweep writes at k = 1/64, 1/32, 1/16 (all ≤ 0.0098) | selftrim/D/TRIM_VERIFY.json and calib/CALIB_VERIFY.json; followup/tau_min.py; scratch-tau |
| P-1d ε_reset | 0 | by construction (separate session from the preset) | text A.3 |
| P-1e ε_noise | 0.119 (max), 0.081 (median) | spread (max − min) of s* per read group over 5 calibrations of 75839 (the rehearsal seed 758394 and 758395–758398); deviation from the rehearsal calibration: 0.081 (max), 0.022 (median). Note: c3_0/g0 has n = 2 in the rehearsal but n = 3 under all 4 other seeds | scratch-eps-noise; followup/eps_noise.py |
| P-1f rule | **sum** of the component maxima (decided by the owner) | conservative | PLACEHOLDERS P-1f_rule "sum" |
| P-1 ε | **0.16325** (= 653/4000, the sum; decided); RSS for comparison 0.12289 | — | PLACEHOLDERS P-1_total |
| P-2 τ_min | measured **1/64**; campaign value max(1/64, 1/64) = **1/64** | D.1's rule: the smallest k realised within ε_write (0.025). The sweep at k = 1/64, 1/32, 1/16 on c2_0/2 (either) and c3_0/1 (copy), under noise seed 758399, gave every write within ε_write. Caveat: at 1/64 the copy cell realises 0.0073 for 0.0156 commanded (B clamped to 0) | scratch-tau |
| P-3 budget | per arm (D + N0 + N1–N3) about 5.1 CPU-h; calibration about 2.5 CPU-h per seed; D4 about 3.6 CPU-h per audited seed (both arms); 14.1 CPU-h per seed; **about 860 CPU-h** for 60 seeds plus 10 D4 audits, with single-port probes (+about 1 h of calibration per seed; about 800 without); on 20 machines (3 seeds each, 4 cores) about 13–14 h of wall time; the draft's "about 4 h per arm, about 500 machine-hours" is too low | status.json cpu_s and wall_s, 3 seeds, and the single_port=1 calibration; PLACEHOLDERS budget_P3: cost_calib_cpu_s 12800, cost_D_cpu_s 3820, cost_N_cpu_s 3645, budget_cpu_h 860 | rehearsal |
| P-11 D4 bound | **0.0075** (decided by the owner) | v6 campaign XOR3 D4 audits (RESULTS.json d4, branch evidence/campaign-v6-analysis): 10 instances, 50 cells. Per-instance maxima: 0.00103, 0.00166, 0.00207, 0.00226, 0.00255, 0.00283, 0.00286, 0.00295, 0.00461, 0.00585. Per-cell quantiles: median 0.00071, p90 0.00283, p95 0.00426, max 0.005847. Rehearsal: self-trim 0.00409, sham 0.0028. 0.0075 covers every one of the 12 observed XOR3 audit maxima with 28 % headroom over the largest (v6 exceeded its 0.005, and 0.005 is tight against 0.0041); a larger bound costs room at K0/K3 | v6 RESULTS.json; rehearsal analysis d4 |
| P-12 rehearsal seeds | 3; label REH7; source: the freeze commit's hash (v6 rule) | — | draws/DRAW_REHEARSAL.json: 75839, 84241, 75691 |
| P-13 rehearsal criteria | text only. Observed: no interruption, no rerun, job_errors empty; every step done; seal regeneration reproduces; control S held in both arms; U held | — | rehearsal |
| P-14 | score_per_step = "dose" (exact per group); ln_per_score = 1.149e-5 (median of d_ln / D_score over 15 groups; range 1.7e-6 to 1.44e-5, one outlier: a single number is a rough conversion) | d_ln = the last local dose ln(X_{n-1}/X_n); D_score = the sealed lean_cell K0 dose | calib/CALIB.json, selftrim/D/prediction.json |
| P-15, P-16, P-20 | text only, at the freeze or announce (P-20: `analysis_v7.py published REMOTE campaign OUT kernel_build=… text_commit=…`) | — | — |
| P-19 | 20 machines, 3 seeds each; split K01…K20 dealt in draw order; the D4 sample (the 6th, 12th, … 60th seed) is 10 seeds on K02, K04, …, K20 (one each), checked with draw_v7.split and d4_audit on 60 seeds | — | draw_v7 |
| P-21 | aca39b385aaaa1014634c9e2f9bcc678aa2e32c1f3709c9b162977081e4e2964 (17 721 integers), with the dev seeds below; rebuilt by the committed code and equal | excluded_v7.build(final) | commit c0c751d7 |
| P-22 | feasibility instances 29811, 32449, 33202, 34461, 36892, 42193, 60616, 99597; noise seeds 421931–421938, 332024, 606164, 421934004–421934008 | research/self-trim-sim files (ac82647f) | completion commit 6c77ba88 |
| v7 dev seeds | 36892, 75839, 84241, 75691, 758395, 758396, 758397, 758398, 758399 | e2e, the rehearsal, the follow-up calibrations and the τ_min sweep | — |
| P-23 p | 3/3 self-trim networks held N0 and N1–N3; Clopper–Pearson 95 %: two-sided [0.29, 1], one-sided lower bound 0.37 | — | analysis held selftrim 3, sham 0 |
| P-24 | research/self-trim-sim (ac82647f6d2ebe934e1a95b0f8cc0ce21202d9af) | — | — |
| P-25 | **single_port = true** (D-6). Criterion: a single-port crossing is measurable when its bisection bracket lies strictly inside [0.1, 8.0] (silent at X_lo, fires at X_hi) and its half-width in steps is ≤ 0.002. All 8 single-port crossings of the both cells (c1_0, c1_1, ports 1 and 2, at X0 and Xq) of a single_port=1 calibration of 75839 meet it: half-width 0.00140 to 0.00142 steps, brackets 0.89 to 1.26. Cost: that calibration took 3.56 h against 2.58 h without (+38 %, about +1 h per seed); P-3 moves to about 860 CPU-h | the rehearsal noise seed 10 S + 4 = 758394 reused (no new seed) | $SCRATCH/scratch-single-port |
| P-26 η_K3 | 0.048 steps (max), 0.009 (median); 0.129 mV (max), 0.024 (median); D.4's first option (an explicit term). The code and the plan take η_K3 **in steps** (eta.k3 converts per port to mV: ceil(sum eta_steps · D_mV · sens)) | the replayed trim's stored voltage in N1–N3 against stage D, every trimmed port (63 comparisons) | selftrim/N*/TRIM_VERIFY.json against selftrim/D |
| P-27 | not used (first option taken) | — | — |
| P-28 | deck sha256 28b8df4502b93e7a… (identical on all 3 seeds); cells by gate: both 2, either 1, copy 1 (5 read groups) | — | deck.spice, calib/CELLS.json |
| P-29 | 0 of 15 read groups: no stop above maxWrites, either untrimmed (s*) or at the centred target (s* + u), against the untrimmed (sham) record's maxWrites | — | calib/PLAN.json, sham/D/prediction.json |
| P-35 | filled earlier (development result) | — | — |
| P-36 | file research/campaign-v7/draws/NOMINAL_STAGE_D.json, sha256 d1af6544e1dd6c633439e322d854f241442db4d46bf2c7e5c7e8204a0e609f68 (the only location that keeps freeze_ok without a code change). Nominal lean_cell K0: c1_0 and c1_1 dose 7900, trainError 314; c2_0 dose 27981, trainError 510; c3_0 dose 8048, trainError 148; maxWrites 3; nominal words ssFF for all 5 groups. Eligible K0, room K3, kernel agrees (110 theorems); 2300 s on one core | one stage D (the frozen arms.py stage_d, sham arm, untrimmed) of seed 75839's deck with the PDK's nominal corner "tt" instead of the mismatch section "tt_mm"; everything else as in the rehearsal's stage D; harness harness/nominal_stage_d.py | $SCRATCH/scratch-nominal |
| P-37 time limits | C.7a: limit = max(10·ceil(2·expected/10), 600) s, expected = the largest wall time of the kind measured in the rehearsal: deck 600, inverters 740, calib 25670, D 8040, v5 600, seal 600, N 8710, D4 13280, U 930 (s). Measured maxima: deck, v5 and seal 0.1 s (recorded at 0.1 s resolution); inverters 366.7; calib 12833.1 (the single_port=1 calibration of 75839, since the campaign runs with single_port true; single_port=0 maximum 9364.5); D 4015.6; N 4353.8; D4 6636.9; U 465.0 | — | status.json wall_s, scratch runs |
| P-38 | NET7 | — | PLACEHOLDERS |
| P-39 | 95a1b57831fc52831dd2aa7d1a061a5fcb5c7cd98d843ddef987b2cf306b375a (kernel_build_sha of the rehearsal's kernel build; seal regeneration reproduced) | — | rehearsal analysis |

Other plan values: threads_D13 = 1 (D-13 not tested, not adopted); cores = 4; disk_guard_gb = 30. The rehearsal used
13.3 GB for 3 seeds (4.2–4.7 GB per seed) plus 5.6 MB of kernel build. 30 GB is about 2× one machine's 3 seeds.

## Control U (B.1)
Every run held, with 0 fires (rules_v6.u_verdict): self-trim on 75839, 84241 and 75691, and sham on 84241, 75839 and
75691. The code's designations (the first eligible seed in draw order) are self-trim 75839 and sham 84241, run by
`campaign_v7.py u` and published as "U" on the local results branch (22aeac65). The other 4 were run by a scratch
harness, not published; the sham runs on 75839 and 75691 are on ineligible arms, so they are informational only.
Time per run: 286–465 s on one core.

## Rehearsal results
Self-trim held on 3 of 3, sham on 0 of 3. Sham failures: not eligible on 75839 and 75691, no room at K3 on 84241.
McNemar p = 1/8. Claim "not established", lowered only by the draw check. D4* = 0.004086, below 0.005. Control S held
in both arms.

## Known deviations
1. The draw check fails with "the plan's D4 sample is not the draw's": d4_audit = [75691] was set deliberately in a
   3-seed draw, to measure P-11.
2. Dry-run pollution: `campaign_v7.py steps` wrote pair status files (env "steps") into OUTROOT. The first run was
   refused, nothing was computed, and the folder was moved to out.dryrun-polluted and relaunched. The code was not
   changed; the procedure is to run `steps` only against a scratch OUTROOT.
3. Local remote: plan mode "rehearsal" published to $REMOTE (a bare repository in the container,
   with receive.shallowUpdate), not to GitHub.
4. Control U: 4 of the 6 runs were not designated by the code; they ran in a scratch harness and were not published.
5. Measurement harnesses (not committed): the 4 extra calibrations patch noise2.noise_seed; the τ_min sweep re-hashes
   a modified plan and stops each run after the trim slots.
6. Not checked in the rehearsal: limits (P-37 null), text (frozen_text_sha256 null); seal regeneration ran with P-39
   unpinned.
7. single_port = true shifts the noise stream: the extra single-port probes change the injected-noise realisation, so
   with the same noise seed the commanded fractions differ from a single_port=0 calibration by noise-level amounts (up
   to 0.018 in k for 75839, c2_0/g1: 0.114 against 0.096; within ε_noise). The rehearsal's plans (single_port=0) are not
   reproducible with single_port=1; the campaign runs with true throughout.
8. The single-port code path has seen real data once: boundary_check.py on the single_port=1 calibration of 75839 is
   ok (form, imports, replay to the bit, plan sha256 b1dcc5de…), and the replayed calibration equals CALIB.json
   entirely, its 8 single-port entries included. Replaying the same log with the switch off fails (slot 15), as it
   must. No other code (analysis_v7, checks_v7) reads the "single_port" entries.
9. The test suites read the live PLACEHOLDERS.json: with the values filled, 4 of the 10 suites fail on tests that
   assume null placeholders (test_campaign_v7, test_checks_v7, test_draw_v7, test_preflight). All 10 pass on the same
   code with the frozen nulls. The completion commits may not change code (freeze_ok), so the tests stay as they are.
10. The rehearsal's records and results were not published. records_v7 committed them with the container's default
    git identity instead of the owner's, and re-authoring them would change the record commit that every N and U run
    names (seal_log). They are kept intact in the rehearsal container: records branch
    evidence/campaign-v7-rehearsal-records-K01 at a0beee948a8780172d0c7b9d87c8e79c7791bfcb, results branch
    evidence/campaign-v7-rehearsal-K01 at 22aeac65950e3f8637183fc610835d747577d573, RECORD.json sha256
    4dc21eaeb923d2839f7b722088ba967c0190cc7b9a8682ac3f388cc0a0982e25. For the campaign, the git identity
    (user.name and user.email) must be set in each machine's checkout before `run`.
