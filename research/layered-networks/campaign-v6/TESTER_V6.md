# Campaign v6: what the tester session runs before the freeze

Two runs, on the environment with ngspice 42, Lean 4.35.0 and SKY130 at `1232782c`, from a checkout of
`research/campaign-v6-dev` (paths below are relative to `research/layered-networks/` unless stated). Nothing here
pushes to GitHub: both runs use a local bare repository standing for it.

## 0. Preparation

- The pinned environment: `python -B envcheck_layered4.py check` passes.
- Clean worktrees at the template's kit and noise commits (`campaign.resolve_trees` refuses otherwise), from the
  repository's top folder: `git worktree add --detach <DIR> d599300d51fcf3a1a4c33d103b89827f8ac4da41` and
  `git worktree add --detach <DIR> 458bc7a6d763127ff2fe0214e2cb79a1a6549f9b`.
- The whole suite, without simulation: `python -B tests/run_suite.py --all`. Every test file passes, including the two
  this environment adds (`test_envcheck3.py`, `test_campaign_run17.py`).

## 1. The analysis on the twelve rehearsal-1 roots, with the regeneration

- Export each evidence branch: for n in 01 .. 12,
  `git fetch origin evidence/combined-rehearsal-K<n>` then `git archive FETCH_HEAD out_K<n> | tar -x -C <ROOTS>`.
- Run: `python -B tests/e2e_analysis_v6.py <ROOTS> <WORK>` (no `--no-regen`; the kernel library is built in WORK,
  or given with `kernel_build=<DIR>`).
- Expected: `E2E PASS`. Every regeneration (`analysis_v5.regenerate_v5`) is byte-identical, and every instance's K0
  word agrees with rehearsal 1's `comparison.json`, except the instances v6 classes "observed" (not v5-eligible) or
  "premise violated" (bound (b)), which are listed with their reason. `<WORK>/E2E_ANALYSIS_V6.json` holds the table.

## 2. One real complete pass, two machines, development seeds

- Set up: `python -B tests/devpass_v6.py <WORK>` (machines K01 and K06 by default; `u_deadline_s=1800`). It prints
  the draw, the plans and the commands. The seeds it draws are development seeds: they are written to
  `<WORK>/DEV_SEEDS_USED.txt` and must join rehearsal 2's exclusion list, with 10 S + 0..3.
- Run each machine, one OUTROOT each (the same host is fine; one after the other, or two hosts):
  `python -B campaign.py run test <WORK>/template_test.json <WORK>/plans/PLAN_K01.json <WORK>/out_K01 chaincheck=<DIR>`
  and the same for K06. `<DIR>` is the published instance folder `out_K01/XOR3_88529` of rehearsal 1.
- Then the analysis: the command printed by `devpass_v6.py`,
  `python -B analysis_v6.py test <WORK>/remote.git <WORK>/analysis <WORK>/RESULTS.json seed=<freeze> draw=<draw> freeze=<freeze> times=bare machines=K01,K06`.
- What it exercises: the blocking checks (envcheck and the chain check), every stage D step, the record commit and the
  stage D push, the barrier, N0 on every instance, N1–N3 on the designated ones, the D4 audit (K06), the zero-noise case
  (K01), U (XOR3 on K01; K06 waits for records that never come, then reports "U not designated" after the shortened
  deadline), the extract and retention rule, and every publication; then the whole analysis. Not exercised: ANDOR3,
  whose seeds fall on K07–K12.
- Expected: both machines end with `DONE`; `RESULTS.json` has every per-machine check ok, the zero-noise identity
  "verified", and per-instance words; rehearsal 2's outcome reads "not conclusive" (two machines cannot reach the
  floors), which is expected here.
- Report: the OUTROOTs' `RESULT.json`, `INCIDENTS.json`, `U_STATUS.json`, `CHECKS.json`, the measured wall and CPU times
  per step kind, the peak disk occupation, and `RESULTS.json`.
