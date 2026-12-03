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
| `campaign_v7.py` | the runner: v6's step machinery reused, the pair graph, D-5 (one rerun after an interruption), D-13 (2x2 option) |
| `analysis_v7.py` | the two-arm analysis: four-cell table, held counts, exact one-sided McNemar; secondary K0-seal conformity |
| `draw_v7.py`, `excluded_v7.py` | the drand quicknet draw (600 s announce rule) and the exclusion list (10 S + 0..4) |
| `PLACEHOLDERS.json` | the values the rehearsal fixes (null until then; campaign mode refuses while any is null) |

Tests: `python -B tests/run_suite.py` (no simulation).

Still open until the draft text arrives: the HELD rule (here: all four runs held), where the D-9 guard applies, the v7
record commit and barrier (campaign mode refuses until they exist), the 5- and 7-layer and crypto exclusion lines.
