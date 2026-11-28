# XOR step 1: the port-order grid. Results and reading

Run on 2026-11-28 by the XOR step-1 worker, per PLAN_STEP1.md (committed before any grid run, d506b7f6). This is
exploratory and construction only. It validates nothing and changes no verdict. Under the preregistration, `ssFF`
against `sssFF` stays a full refutation.

## Chain and check

- **The chain.** ngspice 42+ds-3build1 (sha256 820658317b0b…), PDK sky130_fd_pr 1232782c, Python 3.13.18, numpy 2.3.5,
  Lean 4.35.0 (binary bf8d54e4…). The stage-D code is the freeze 5d02acce (a clean local clone). envcheck_layered4.py
  check passes. See env/.
- **The check (case 1 and case 3 of 88529).** Symbols, latch (Δ 0.000 µs), u (Δ 0.0 µV) and the common max
  (Δ 0.000 mV) match REPLAY_TABLE.json. The raw data blocks are byte-identical to the published raws. See
  CHECK_88529_case1_case3.json and runs/RAW_SHA256SUMS.txt.
- **Built-in checks of the grid** (PLAN_STEP1.md):
  - s = 0 reproduces the published case 2 for all four cells: the same symbols, Δ latch 0.000 µs, Δ common max
    0.000 mV.
  - Each cell in its network order at 1.6 µs reproduces the published case 3: the same symbols, |Δ latch| ≤ 0.001 µs,
    |Δ common max| ≤ 0.0005 mV. Only the other studied cell's dates differ in these runs, so the cross-cell effect
    through the shared deck is at most that size. It changes no symbol, and the order reading is not suspended.
  - All 10 runs ended with `status: done` and `deck_identical: true`.

## The grid

Slot 2 only, at a mean arrival of 12.0 µs, as in replay.py.
- **Separations.** The only noise-grid-legal values at this mean up to 1.6 µs are 0, 0.8 and 1.6 µs. The grid step is
  0.4 µs from T, so ±s/2 must be a multiple of 0.4.
- **Orders.**
  - p1first: port 1 at 12 − s/2.
  - p2first: the reverse.
  - "network": the order the cell had in the rehearsal network (c1_0 p1first, c1_1 p2first).
  - "swapped": the other order.

## Table (cell × order × separation)

Times are in µs from slot 2's T. u is in mV, before the read. The port margin is vs − vrefsn and the common margin is
vrefmn − vq. Each column gives its maximum over [T, T+240 µs].
- "↑0 at": the first upward crossing of 0 by the common margin.
- "m pre": the common margin just before the first arrival.

| Inst. | Cell | Role | Sep | Order | Arrivals p1 / p2 | Sym | Latch | u1 / u2 | u1 − u2 | Port max p1 / p2 (mV) | Common max (mV) @ µs | ↑0 at | m pre (mV) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 27735 | c1_0 | refuted | 0.0 | (both) (—) | 12.0 / 12.0 | **F** | 31.606 | -15.2227 / -15.4168 | +0.1941 | +603.3 / +603.3 | +392.180 @ 31.62 | 31.61 | -450.0 |
| 27735 | c1_0 | refuted | 0.8 | p1first (network) | 11.6 / 12.4 | **F** | 31.635 | -15.2227 / -15.4168 | +0.1941 | +603.3 / +603.2 | +391.946 @ 31.64 | 31.63 | -450.0 |
| 27735 | c1_0 | refuted | 0.8 | p2first (swapped) | 12.4 / 11.6 | **F** | 31.619 | -15.2227 / -15.4168 | +0.1941 | +603.3 / +603.3 | +392.030 @ 31.63 | 31.62 | -450.0 |
| 27735 | c1_0 | refuted | 1.6 | p1first (network) | 11.2 / 12.8 | **s** | — | -15.2227 / -15.4168 | +0.1941 | +603.3 / +603.3 | -6.663 @ 31.20 | — | -450.0 |
| 27735 | c1_0 | refuted | 1.6 | p2first (swapped) | 12.8 / 11.2 | **s** | — | -15.2227 / -15.4168 | +0.1941 | +603.3 / +603.3 | -6.596 @ 31.20 | — | -450.0 |
| 27735 | c1_1 | witness | 0.0 | (both) (—) | 12.0 / 12.0 | **F** | 29.245 | -13.6730 / -24.1380 | +10.4650 | +603.4 / +603.4 | +391.687 @ 29.25 | 29.25 | -450.0 |
| 27735 | c1_1 | witness | 0.8 | p1first (swapped) | 11.6 / 12.4 | **F** | 29.243 | -13.6730 / -24.1380 | +10.4650 | +603.4 / +603.4 | +391.687 @ 29.25 | 29.24 | -450.0 |
| 27735 | c1_1 | witness | 0.8 | p2first (network) | 12.4 / 11.6 | **F** | 29.278 | -13.6730 / -24.1380 | +10.4650 | +603.4 / +603.4 | +391.687 @ 29.29 | 29.28 | -450.0 |
| 27735 | c1_1 | witness | 1.6 | p1first (swapped) | 11.2 / 12.8 | **F** | 29.268 | -13.6730 / -24.1380 | +10.4650 | +603.4 / +603.4 | +391.686 @ 29.28 | 29.27 | -450.0 |
| 27735 | c1_1 | witness | 1.6 | p2first (network) | 12.8 / 11.2 | **F** | 29.341 | -13.6730 / -24.1380 | +10.4650 | +603.4 / +603.4 | +391.686 @ 29.35 | 29.34 | -450.0 |
| 88529 | c1_1 | refuted | 0.0 | (both) (—) | 12.0 / 12.0 | **F** | 31.363 | -14.3883 / -16.6999 | +2.3116 | +603.3 / +603.3 | +405.991 @ 31.37 | 29.85 | -450.0 |
| 88529 | c1_1 | refuted | 0.8 | p1first (swapped) | 11.6 / 12.4 | **F** | 31.370 | -14.3883 / -16.6999 | +2.3116 | +603.3 / +603.3 | +405.991 @ 31.38 | 29.69 | -450.0 |
| 88529 | c1_1 | refuted | 0.8 | p2first (network) | 12.4 / 11.6 | **F** | 31.395 | -14.3883 / -16.6999 | +2.3116 | +603.3 / +603.3 | +405.991 @ 31.40 | 29.85 | -450.0 |
| 88529 | c1_1 | refuted | 1.6 | p1first (swapped) | 11.2 / 12.8 | **s** | — | -14.3883 / -16.6999 | +2.3116 | +603.3 / +603.3 | +8.163 @ 31.20 | 29.88 | -450.0 |
| 88529 | c1_1 | refuted | 1.6 | p2first (network) | 12.8 / 11.2 | **s** | — | -14.3883 / -16.6999 | +2.3116 | +603.3 / +603.3 | +7.937 @ 31.20 | 29.81 | -450.0 |
| 88529 | c1_0 | witness | 0.0 | (both) (—) | 12.0 / 12.0 | **F** | 27.984 | -14.8891 / -13.3062 | -1.5829 | +603.3 / +603.3 | +392.118 @ 27.99 | 27.98 | -450.0 |
| 88529 | c1_0 | witness | 0.8 | p1first (network) | 11.6 / 12.4 | **F** | 28.004 | -14.8891 / -13.3062 | -1.5829 | +603.3 / +603.3 | +392.117 @ 28.01 | 28.00 | -450.0 |
| 88529 | c1_0 | witness | 0.8 | p2first (swapped) | 12.4 / 11.6 | **F** | 27.990 | -14.8891 / -13.3062 | -1.5829 | +603.3 / +603.3 | +392.118 @ 28.00 | 27.99 | -450.0 |
| 88529 | c1_0 | witness | 1.6 | p1first (network) | 11.2 / 12.8 | **F** | 28.051 | -14.8891 / -13.3062 | -1.5829 | +603.3 / +603.3 | +392.116 @ 28.06 | 28.05 | -450.0 |
| 88529 | c1_0 | witness | 1.6 | p2first (swapped) | 12.8 / 11.2 | **F** | 28.022 | -14.8891 / -13.3062 | -1.5829 | +603.3 / +603.3 | +392.116 @ 28.03 | 28.02 | -450.0 |

Two columns carry no information:
- The port margins peak at the arrival of each input, at +603.2 to +603.4 mV, in every run.
- The common margin before the first arrival is about −450 mV in every run.

## Pre-network quantities of the four cells

These come from D/fit_d.json and D/record.json on each instance's evidence root, unchanged. The full set is in
CELL_PARAMS.json.

| Quantity | 27735 c1_0 (refuted) | 88529 c1_1 (refuted) | 27735 c1_1 (witness) | 88529 c1_0 (witness) | Separates refuted from witness? |
|---|---|---|---|---|---|
| K0 stop margin (= anchor (1,2) slack) | 376 | 893 | 5 600 | 9 368 | yes; abstain in (893, 5 600) |
| K3 stop margin (fit_d K3 verdict) | −2 120 (K3 invalid) | −1 582 (K3 invalid) | 3 232 (valid) | 7 101 (valid) | yes; abstain in (−1 582, 3 232) |
| Stage-D slot-2 latch, 2.4/2.4 µs | 22.005 | 21.762 | 19.645 | 18.383 | yes; abstain in (19.645, 21.762) |
| … as latency L = latch − 2.4; 20 µs − L | 0.395 | 0.638 | 2.755 | 4.017 | yes (the same quantity) |
| dose d | 8 276 | 8 240 | 7 843 | 7 535 | yes; abstain in (7 843, 8 240) |
| gain g (both ports) | 33 786 | 34 082 | 37 256 | 39 722 | yes; abstain in (34 082, 37 256) |
| H | 33 | 31 | 30 | 29 | yes (integers; no value between) |
| sensitivity p1 / p2 | 3 047.9 / 3 069.6 | 3 034.5 / 3 033.5 | 2 898.0 / 2 906.4 | 2 772.6 / 2 783.7 | yes |
| K0 early silence k=0 / k=1 slack | 32 127 / 15 575 | 31 604 / 15 124 | 25 203 / 9 517 | 20 339 / 5 269 | yes |
| K0 silent mask (1,) = (2,) slack | 49 361 | 49 206 | 46 773 | 44 991 | yes |
| K0 silent mask () slack | 99 699 | 99 768 | 99 715 | 99 783 | no (interleaved) |
| u before the read, u1 − u2 (mV) | +0.194 | +2.312 | +10.465 | −1.583 | no |
| u before the read, mean (mV) | −15.32 | −15.54 | −18.91 | −14.10 | no |
| D_mV p1 / p2 | 2.715 / 2.696 | 2.715 / 2.716 | 2.706 / 2.699 | 2.718 / 2.707 | no |
| drift_V | 0.1 µV | 0.2 µV | 0.1 µV | 0.2 µV | no (it follows the instance) |
| K0 trainError | 301 | 232 | 285 | 217 | no |
| settled_writes, maxWrites, gate | 2/2, 3, both | the same | the same | the same | no (identical) |

Class (b) quantities are measured on the isolated deck but need the arrival dates:
- The latch at s = 0 (31.606 and 31.363 against 29.245 and 27.984) separates the cells. It is the stage-D latch
  shifted by 9.6 µs, so it adds nothing.
- The common max at s = 0 (392.180 and 405.991 against 391.687 and 392.118) does not separate them.
- The port maxima do not separate them.
- The first 0-crossing of the common margin does not separate them. Only 88529 c1_1 crosses 0 about 1.5 µs before its
  latch, and it also crosses 0 in its two `s` runs without firing. In the three other cells the crossing coincides with
  the latch.

## Reading (per PLAN_STEP1.md)

1. **The pattern.** At 1.6 µs, the refuted cell gives `s` in both orders and the witness gives F in both orders. This
   holds in each instance, read separately. It is the first pattern of the plan: at the tested points the `s` goes with
   the cell, not with the port order.
2. **Order does not change the symbol** of any of the four cells at 0.8 or 1.6 µs. Its effects stay small and get no
   causal reading:
   - on the latch, at most 0.073 µs (27735 c1_1 at 1.6: 29.268 against 29.341);
   - on the common max of the `s` cells, at most 0.23 mV (88529 c1_1: +8.163 against +7.937 mV; 27735 c1_0: −6.663
     against −6.596 mV).
3. **Separation.** Both refuted cells give F at 0 and 0.8 µs, in both orders, and `s` at 1.6 µs. The witnesses give F
   at every tested point.
   - For the refuted cells, the change from F to `s` lies somewhere between 0.8 and 1.6 µs. It is not located more
     finely, because no legal point exists between them at mean 12.0. That interval is a zone of abstention.
   - Nothing is claimed beyond 1.6 µs.
4. **Candidate separators, EMPIRICAL.** These hold at the tested points only. There are 4 `s` points (2 cells × 2
   orders at 1.6 µs) against 4 F points at 1.6 µs, plus 12 F points at 0 and 0.8 µs.
   - **Separation alone does not separate.** At 1.6 µs both `s` and F occur, so the separation needs a cell quantity
     beside it.
   - **A per-cell quantity can separate at 1.6 µs,** since order does not matter there. In the table above, the K0 and
     K3 stop margins, the stage-D latch time (or L), the dose, the gain, H, the sensitivity, the early-silence slacks and
     the silent-mask (1,) slack each put both refuted cells on one side and both witnesses on the other.
     - These quantities are not independent. They move together (a higher dose and a lower gain go with a smaller stop
       margin and a later latch).
     - Two cells against two cannot rank them, so no single one is preferred.
     - For each, the interval between the closest refuted and witness values is a zone of abstention (the table above).
     - The K3 stop margin is the only one whose existing boundary (0, the fit's own K3 validity) falls inside its gap.
       Both refuted cells are K3-invalid in stage D's own fit, and both witnesses are valid. This is an observation on
       four cells, not a rule.
   - **u before the read does not separate:** neither u1 − u2, nor u1 − u2 signed by the first port, nor the mean.
     The order does not matter at these points, so the signed version adds nothing.
   - **At 0 and 0.8 µs no quantity is needed:** every point is F.
5. **A descriptive timing observation, not a rule.**
   - Each input drives its cell for tu = 20 µs: the vks pulse width in run.py's pulse(), with stimulus.tu_s 2e-5.
   - In the `s` runs, the common margin of the refuted cell peaks at T+31.20 µs, which is the first arrival
     (11.2) + 20.0 µs. It falls from there, more steeply after T+32.8 µs (12.8 + 20.0).
   - The stage-D latency of the refuted cells (19.6 and 19.4 µs) is close to these 20 µs, and the witnesses' latency
     (17.2 and 16.0 µs) is further from them. This is consistent with the gap in the table.
   - A hard rule ("the latch must come before the earlier input's drive ends") is contradicted at a tested point:
     27735 c1_0 at 0.8 µs latched at T+31.635, after its earlier input's drive ended at T+31.6, and it gave F.
   - No bound on the margin between tested points was established.

## What this step cannot establish

- **Four cells, two of them `s`.** It shows which pre-network quantities co-vary with the `s` on these cells, at these
  points. It does not set a threshold that predicts a new network.
- **The rule's own range.** A rule would have to bound each cell's arrival range before its run and justify the symbol
  across that range. It would then be frozen and tested on new development seeds.
- **The separation range.** Between 0.8 and 1.6 µs nothing is known. Above 1.6 µs nothing was run.
- **The verdict.** No verdict changes.

## Files

- PLAN_STEP1.md: the plan, committed before the grid.
- The scripts:
  - grid_replay.py: replay.py of 9618a665 with the slot-2 dates taken from the command line.
  - grid_analyze.py: the reading.
  - cell_params.py: the pre-network quantities.
  - grid_fig.py: the figure.
- GRID_TABLE.json: every number of the table.
- CELL_PARAMS.json: the pre-network quantities, with stage D's three slots per cell.
- CHECK_88529_case1_case3.json: the step-2 check.
- fig_step1_common_margin.png: the common margin of the four cells over T+25 to T+40 µs, in the five runs each.
- runs/g_<inst>_<order>_<sep>/replay.json: one per grid run.
- runs/RAW_SHA256SUMS.txt: the raws, about 16 MB each. They are not published and are kept on the worker's machine.
- env/: the install log, ENVCHECK.json and KERNEL_BUILD.json of this container.
