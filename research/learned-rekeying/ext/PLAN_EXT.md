# Learned re-keying, extension: plan (development, not preregistered)

Written before any counted run of the extension. It extends the first 25 runs of this folder
([REPORT](../REPORT.md)) in two phases, run on 16 four-core cloud sessions (workers) with one coordinator.
Nothing here is a preregistered campaign: the 17 instances already have v6 calibrations, and the quantity a key
would need (entropy per cell in the population, independence, reliability over supply and ageing) is not yet a
claim to test on fresh draws.

## 1. Instances

The 17 XOR3 instances held at K0 in campaign v6 for which a mask is predicted, from the v6 calibration, to flip a
bit (`predict.py`): 14328, 15273, 15785, 32449, 36320, 37912, 39913, 42193, 44147, 57347, 58940, 63563, 68226, 77665,
80993, 87342, 94875. No new seed is drawn. None is one of the seeds reserved for campaign v7 (56047, 84439, 91132).
Of the 17, only XOR3_63563 had room at K3 in campaign v6. XOR3_42193 was also used by an earlier, closed crypto track
(preset phase and temperature); that track's noise seeds are not used here.

## 2. Phase 1: noise seeds at 27 °C, corner tt

17 instances × 4 variants (`mask_or_g1`, `mask_out`, `rr`, `xnor`) × (one noiseless run + 3 noisy runs) = 272 runs.

- **Noise seeds.** Noisy round j = 1, 2, 3 of instance S uses FAKEPID = 100·S + 49 + j (`variant_run.py ns=`).
  - Same FAKEPID, same record, bit for bit; another FAKEPID, other noise (checked on NOT1_18167 before this plan:
    two runs at 1816750 identical, one at 1816751 different by up to 81 µV).
  - This range is disjoint from v6 (10·S + 1..3), from the self-trim EPSILON study (10·S + 4..8 and 9-digit trim
    seeds) and from the first 25 runs of this folder (10·S + 4).
- **Predictions:** [`PREDICTIONS_P1.json`](PREDICTIONS_P1.json), from the v6 calibration only, written and hashed
  before any run (`PREDICTIONS_P1.sha256`, `PREDICTIONS_P1.written_at`). 18 flips predicted; 22 of the 272
  cell-variants have a predicted |final gap| ≤ 0.5 mV.
- **Verdicts** ([`compare_ext.py`](compare_ext.py)):
  - mismatch: a noiseless run's first-slot memories equal v6's N0 bit for bit; a noisy run's differ by < 1 mV.
  - without noise: every word and every final sign is judged, held or refuted.
  - with noise, on instances with room at K3 (XOR3_63563 only): every sign is judged where the predicted
    |final gap| > 0.5 mV, otherwise the prediction abstains.
  - with noise, on the other 16 instances: as in v6, nothing is judged. The noisy runs are reported, with every
    word or sign that differs, and the cells whose predicted |final gap| > 3.2 mV (one dose plus 0.5 mV, which one
    write more or less cannot flip) are counted apart.

## 3. Phase 2: temperature and process corner, no noise

17 instances × 10 conditions:
- corner tt at −40, 0, 60 and 85 °C;
- 27 °C at corners ss, ff, sf and fs;
- ss at −40 °C and ff at 85 °C.

Per (instance, condition), one group of jobs on one worker:
1. **stage D at the condition** ([`condchain.py`](condchain.py)): the v6 steps from the frozen trees, through
   [`condwrap.py`](condwrap.py) for temperature and corner. Every deck simulated is checked to carry one
   `.option temp=` line and one `.lib … <corner>_mm` line (`COND_CHECK.json`).
2. **predictions from that stage D only** ([`predict_cond.py`](predict_cond.py)). Their sha256 is recorded in the
   worker's `STATUS.json` before any run of the group starts.
3. **runs `ref`, `mask_or_g1` and `mask_out` at the condition** (`condwrap.py` around `variant_run.py`).

- **Same chip in every condition.** The mismatch draw does not depend on temperature (temperature study,
  `mmcheck.py`). It does not depend on the corner either, as checked before this plan ([`cornercheck.py`](cornercheck.py),
  XOR3_10738, 6 transistors): vth0 mismatch is additive and toxe mismatch proportional to the corner value, and both
  are equal in the five corners to the printed precision.
- **Verdicts:**
  - each run's first-slot memories equal the condition's stage-D u0 bit for bit;
  - every word and final sign is judged against the condition's prediction;
  - for the key, the sign of the gap before writing and of the end gap (`ref`) at each condition is compared with
    the same sign at 27 °C, tt (v6 calibration).
- **Known risks** (temperature study, PR #208): the simulator often fails to converge at −40, −20, 70 and 85 °C,
  in stage D, in the inverter gate or later. A group whose chain fails is "not completed" at that condition, with its
  log. It is never rerun with changed options, and no condition is dropped. 125 °C is left out: there the leak of
  the floating node (about 440 mV/s on NOT1_47121) moves the memory by a sizeable fraction of a dose within one run.

## 4. Running

- **Jobs:** [`jobs.py`](jobs.py) writes [`JOBS.json`](JOBS.json): 272 phase-1 jobs and 170 phase-2 groups, split
  longest-first over W01 to W16 by estimated core-hours.
- **Runner** ([`runner.py`](runner.py)):
  - runs a worker's jobs, 4 cores at a time, and returns before 6300 s (the platform stops background commands at
    7200 s); the worker calls it again until all have ended;
  - deletes each run's 1.6 GB `trace.raw` after the run (its sha256 stays in `trace.digest.json`).
- **Interruptions.** A job found running after a container restart is recorded "interrupted", its folder kept, and
  it is run once more from scratch. The simulation is deterministic given its seeds, so a second attempt cannot
  select an outcome. A second interruption leaves it "not completed". A failed job is never retried.
- **Transfer of results.**
  - Each worker packs its finished jobs ([`bundle.py`](bundle.py): records, logs, manifest of sha256) and pushes
    each archive as one commit onto its own branch `transfer/W<nn>` of a private transfer repository
    (HevisNico/Kernel-R-Cryptography). The commits are authored as the repository owner with no trailer, which the
    owner confirms in each worker's thread.
  - Workers commit nothing else, and nothing in kernel-R.
  - The coordinator pulls the archives, checks each against its manifest ([`ingest.py`](ingest.py) `pull`), and
    commits their contents to kernel-R.
  - Draft-release assets, the first channel considered, are not permitted from Claude sessions.
- **Set-up:** [`setup_worker.sh`](setup_worker.sh) (about 1.5 min and 7.3 GB on a fresh clone), as an environment
  set-up script or run by the worker.
- **Roles:** one coordinator (protocol owner), 16 workers ([`WORKER_BRIEF.md`](WORKER_BRIEF.md)), and an
  independent audit at the end by a fresh session given the code and the data.

## 5. Estimates

- **Measured.**
  - One run at 27 °C: 0.56 to 0.70 h without noise, 0.71 to 0.90 h with noise.
  - Pilot stage D on XOR3_63563 at 60 °C and at corner ss: inverter gate 6 min on 2 cores, then stage D 52 and
    57 min on one core.
- **Phase 1:** 204 core-hours, 3.2 h per worker.
- **Phase 2:** 545 core-hours, 8.8 h per worker.
- **Not included:** set-up, restarts and the slower convergence at extreme temperatures.

## 5b. Pilot (tooling check, not counted)

Before any counted run, on this coordinator's machine:
- one phase-1 job, XOR3_63563 `mask_out`, noise seed 6356350, went through runner, bundle, ingest and comparison:
  held, with the predicted flip of c3_0 (+2.679 mV predicted, +2.673 mV observed);
- two phase-2 chains on XOR3_63563, at 60 °C tt and at 27 °C ss: every step done, and the 13 decks of each carry
  the requested temperature and corner.
- The pilot found two defects in `runner.py`, both fixed before this plan was committed:
  - a phase-2 group name was cut at the last underscore, which broke `mask_or_g1` and `mask_out`;
  - a job still alive from an earlier call of the runner was not followed.
- Predictions at 60 °C come from that condition's own stage D: there the words need one write more in three units
  (for instance `sssFF` for `ssFF`), while the predicted signs equal those at 27 °C.

## 6. Not tested

Silicon; supply voltage; ageing; transistor noise (the injected model only); temperatures above 85 °C; a network
trained at one temperature and read at another (the temperature study's arm B); the security of a key.

## 7. Changes during phase 2 (written as they were decided)

- **Chains declared as 2 cores** ([`JOBS_P2C2.json`](JOBS_P2C2.json), from about 11:35 UTC).
  - The cause: a chain's inverter step runs two ngspice jobs at once, with a 1800 s limit each. Declared as one core,
    a worker ran four chains, eight ngspice processes on four cores.
  - The effect: W01's first runner call was the only call run this way. One chain there,
    P2_XOR3_14328_Tm40_tt, failed at the inverter step by timeout.
  - Every other worker started phase 2 with the corrected list.
- **End of phase.** A group whose chain failed leaves its predict and runs pending forever. A worker has ended when no
  job runs and every pending job depends on a failed chain ([`p2end.py`](p2end.py)).
- **Runner launched detached** (`setsid nohup`, no deadline): proposed at about 13:57 UTC, **withdrawn at about 14:35**, because the workers' brief forbids detached processes and only the owner can lift that rule. Workers
  keep the background runner with its deadline guard. A worker that had already launched a detached runner lets
  it end, without starting a second one.
  - The cause: a background task that reaches the platform's time limit has its whole process tree killed, jobs
    included. A -40 °C chain that passes takes about 1 h 50. The deadline guard that avoided this also left half the
    cores idle.
  - Simulations, seeds and stop points are unchanged.
- **Chain failures at step D are results, never rerun.** At the condition, ngspice stops converging, or the cell
  output `xc1_0.p` has no rising edge. A control at 27 °C, tt through the same wrapper reproduces campaign v6
  exactly ([`diag_cond/`](diag_cond/README.md)), and such a failure reproduces on another machine. Such a group is
  reported "not completed (simulator failure at the condition)".
- **One rerun, decided by the repository owner on 2026-12-04 at about 14:00 UTC, before it ran.**
  - The rule: every chain that failed by timeout during an overloaded runner call, and only those, is rerun once at
    the end of phase 2, with whatever outcome.
  - The rerun set: P2_XOR3_14328_Tm40_tt. It is the only chain failed for that cause; the 14 other failed chains
    failed at step D.
  - Both attempts are kept and reported.
- **Adversary test 2 on the 17 instances** ([`ADV_PLAN.md`](ADV_PLAN.md)) runs after phase 2 on the same workers, as
  a phase 3: 51 runs without noise. The owner decided this at the same time.
- **Diagnostic of the step-D failures (owner's request, 2026-12-04 about 14:15 UTC; coordinator's machine, not
  counted, [`diag_solver/`](diag_solver/README.md)).** Both failure classes come from how ngspice finds the
  starting point of the transient away from 27 °C, tt, not from the cell:
  - "fatal simulator message": ngspice prints "singular matrix" on the way, then finds its starting point; the frozen
    session aborts on the words alone;
  - "failed: xc1_0.p": every operating-point method fails; ngspice's transient-op fallback (10 us) is too short for vq
    (40 us), and cell c1_0 starts fired. With a 400 us fallback it starts at rest.
- **Supplementary run with the corrected start: the owner agreed on 2026-12-04 at about 15:20 UTC, provided it is
  rigorous ("si c'est rigoureux quand même on relance"). It is launched only once the diagnostic runs have reached
  the end of step D.** The safeguards, fixed before any of it runs:
  - every group whose chain failed in step D is rerun, none chosen by hand (the list is made by `jobs_p2f.py` at the
    end of phase 2);
  - the fix is shown to change nothing on a simulation that starts normally: by ngspice's source code and by a
    bit-for-bit test ([`diag_solver/README.md`](diag_solver/README.md), "Is the fix neutral?");
  - controls: per condition with a failure, one group that passed in phase 2 is rerun with the fix, and must give
    exactly the same records;
  - each rerun group makes its own predictions before its network runs, as in phase 2;
  - results are reported apart ("with the corrected start"), next to phase 2 as it ran; a phase-2 failure stays one.

  The tools:
  - [`fixchain.py`](fixchain.py), [`jobs_p2f.py`](jobs_p2f.py) and the `"wrap": "fix"` switch in
    [`runner.py`](runner.py).
  - Each group whose chain failed in step D would be run again as <group>_F1, chain and runs through
    `diag_solver/optranwrap.py`. That wrapper acts only where the start needs it, and it logs each use.
  - Reported apart from phase 2, as "with the corrected start": a phase-2 failure stays a phase-2 failure.
- **Re-keying test added to phase 3 (owner's go, 2026-12-04 about 15:45 UTC).** 17 runs without noise of the new
  variant `mask_or_g0` (the `or` cell trained only on its port 2), one per instance, dealt with the adversary runs in
  [`JOBS_P3.json`](JOBS_P3.json). The predictions were committed before any run
  ([`REKEY_TEST.md`](REKEY_TEST.md)); [`compare_p4.py`](compare_p4.py) judges the runs.
- **Dealing in waves (2026-12-04 about 18:00 UTC, before any of it runs).** Phase 2 ends at very different times on
  the workers. Measured at 17:50 UTC: W13 and W15 in under an hour, W08 in about 10 h.
  - So phase 3 and the supplementary run are dealt in waves. A worker gets its share when its own phase 2 has ended
    (p2end.py): phase-3 jobs first, then supplementary groups.
  - [`JOBS_P3.json`](JOBS_P3.json) becomes a pool, dealt by `jobs_p3.py deal`.
  - [`JOBS_P2F.json`](JOBS_P2F.json) is cumulative, built by `jobs_p2f.py`. Each wave adds every step-D failure seen
    since and a control for any new condition. Controls go first.
  - A worker's list only grows, and nothing it has started is moved.
  - Every rule of the supplementary run is unchanged: every step-D failure, none chosen by hand; controls by the same
    fixed rule; reported apart.
  - The rerun of P2_XOR3_14328_Tm40_tt (the overload victim, run plain as declared) stays with W01. If that rerun fails
    in step D, its group joins the supplementary run like any other step-D failure.
- **Supplementary run trimmed (owner's choice, 2026-12-04 about 18:30 UTC, "option 2"), before any of its fix groups
  ran.** It keeps:
  - every step-D failure at -40 °C (both corners), the condition with the least data;
  - for each other condition, one failed group by a fixed rule: the smallest instance number among the failures known
    when the condition first enters the list;
  - the 7 controls.
  That is 30 fix groups and 7 controls, instead of 48 and 7. The other failures are listed under `not_selected` in
  [`JOBS_P2F.json`](JOBS_P2F.json). Dealing order: controls, then -40 °C, then the others. The three controls already
  dealt to W13 are unchanged.
- **Compute cut to what the new-key direction needs (owner's decision, 2026-12-04 about 18:40 UTC).** The owner opened
  a separate direction: a key decided by noise, explored in its own session. This campaign now finishes cleanly with
  the least compute.
  - **Phase 2** stops gracefully. Runner calls already running end by themselves; no new call starts. Jobs not run are
    reported as "not run (stopped by decision)", never as failures.
  - **The supplementary run is cancelled** before any of its groups ran. The diagnostic already shows that the fix
    works (4 cases) and changes nothing on a normal start. The tools stay in the repository.
  - **The re-keying test (`mask_or_g0`) is not run.** Its predictions (`PREDICTIONS_P4.json`, committed before any
    run) stay as written.
  - **Phase 3** keeps the adversary variant that actually writes (`adv_off_a`) on the 17 instances. The jobs already
    dealt to W13 and W15 run as dealt (they include some `adv_off_b`). `adv_replay` (0 writes in the pilot) and the
    other `adv_off_b` runs are cancelled.
  - The declared rerun of P2_XOR3_14328_Tm40_tt (W01) is cancelled too.
- **End of the campaign (2026-12-04, about 21:00 UTC).** Phase 3 ended on its five workers (W01, W11, W12, W13, W15):
  22 runs, none failed or interrupted. All 16 workers have stopped. The records are committed in
  [`records/`](records/README.md), every number of the report in [`RESULTS_EXT.json`](RESULTS_EXT.json), and the results
  in the [REPORT](../REPORT.md), Part 4.
