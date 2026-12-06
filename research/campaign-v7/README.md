# Campaign v7 code (development, not frozen)

Campaign v7 is the v6 XOR3 campaign (same topology, depth and pipeline, `research/layered-networks/`, v6 files
imported unchanged) with one change: a terminal-only self-trim of each network before its runs. Each of the 60 seeds
runs as a pair on the same mismatch and noise: a self-trim arm and a sham arm (same commands, gates closed).

| file | what |
|---|---|
| `controller.py` | the frozen terminal-only controller (bisection, climb, s*, the k = 1/4 point, D-3, the sealed plan); the `Terminal` it is limited to |
| `sim_terminal.py` | the Terminal on a simulated network; internal voltages go to verification records only |
| `arms.py` | the calibration session (noise seed 10 S + 4) and the trim session of each arm in stage D, N0 and N1-N3 (sealed commands replayed, D-2) |
| `boundary_check.py` | the mechanical controller-boundary check over the action logs (form, then a replay on the latch bits alone) |
| `preflight.py` | the blocking preflight (C.8), the driver's first step on each machine: envcheck_layered4, the kit and noise worktrees at their pinned commits and clean, their pdk links at the pinned model commit, the files the steps read at their pinned sha256, the v7 code at the pinned freeze commit, the fixed OUTROOT `/srv/campaign-v7/out` in campaign mode, disk; a failure runs and publishes nothing; the first passing result goes into the record commit |
| `campaign_v7.py` | the runner: v6's step machinery reused, the pair graph, D-5 (up to three reruns after interruptions, with a prefix audit; every attempt published), D-13 (2x2 option), the D4 audit (C.7), control U (`u`, B.1) |
| `analysis_v7.py` | the two-arm analysis (draft C.1-C.5, C.7, C.10, D.2): holds, failure categories, paired tables, exact one-sided McNemar, Clopper-Pearson bound, conformity, restricted comparison, letters against outputs, A.6 checks from the sealed Lean record, the D4 rule, the controls U and S, the calibration cost, the budget and the nominal predictor from the placeholders; `published` runs it from a fresh clone (E.4) |
| `checks_v7.py` | what the analysis reads (an OUTROOT, or the published branches from a fresh clone: E.4) and the global and per-arm checks of C.10 (one record, draw, pins, limits, text, seal regeneration, order, reruns) |
| `naive.py` | the naive predictors (C.5) and the proof-budget report (D.2) |
| `eta.py` | the trim write's noise term eta_K3 in the K3 budget (D.4), a wrapper of v6's budget, byte-identical at 0 |
| `records_v7.py` | the record commit, the barrier and the results publications (C.6) |
| `draw_v7.py`, `excluded_v7.py` | the drand quicknet draw (600 s announce rule, the label P-38, N = 60), the rehearsal's second source (the freeze commit's hash, v6's rule), the published draw's place (`draws/DRAW_<MODE>.json`), and the exclusion list (E.5, 10 S + 0..4; other tracks: 56047; `build final` refuses while the feasibility (P-22) or v7 development lines are unset) |
| `PLACEHOLDERS.json`, `placeholders.py` | the values the rehearsal or the freeze fixes, keyed by the text's placeholder ids (P-1a-f with P-1d = 0, P-2, P-11, P-12, P-14, P-19, P-25, P-26, P-28, P-36, P-37 limits, P-38, P-39 kernel build, the tree pins, the freeze commit, the frozen text's commit and sha256); null until then; campaign mode refuses while any is null or differs from the plan |

Tests: `python -B tests/run_suite.py` (no simulation).

Still open: every value of `PLACEHOLDERS.json`, and the feasibility (P-22) and v7 development lines of the
exclusion list.
