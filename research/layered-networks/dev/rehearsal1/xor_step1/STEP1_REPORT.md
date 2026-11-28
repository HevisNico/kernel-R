# XOR step 1: the port-order grid. Results and reading (main grid and secondary points)

Run on 2026-11-28 by the XOR step-1 worker. This is exploratory and construction only. It validates nothing and changes
no verdict. Under the preregistration, `ssFF` against `sssFF` stays a full refutation.

## Timeline and plans

- **d506b7f6, PLAN_STEP1.md (the main grid).** The plan was committed locally before the results, with no prior public
  timestamp. The main grid ran from 14:19 to 15:03 UTC. Its first version of this report was committed at eea104de.
- **a944062d, PLAN_STEP1_ADDENDUM.md (the secondary points at 0.4 and 1.2 µs).**
  - The points were requested at 14:18 UTC, before the main grid's results existed.
  - Their reading plan was written after the main grid had been seen in full. The request reached this worker at
    15:07, after the main results had been read and reported.
  - The addendum was committed before any secondary run. The 16 runs went from 15:08 to 15:40.
  - This report replaces eea104de's version.

## Commit identity and signatures

- The first two published commits and the three following local commits carry the owner's identity in the author field
  and the value GitHub in the committer field. This value was taken from the identity configuration used for a merge on
  main. The XOR session created the commits. The plan d506b7f6 was committed locally before the results eea104de; both
  were published after the runs.
- From 9f5c24d4 on, author and committer are both the owner. Each is checked separately before any push.
- SSH signature: every commit is signed automatically by the container's git configuration (commit.gpgsign,
  gpg.format=ssh, the container's signing program), as reported by the session. Its local verification is undetermined,
  because no trusted-key file is configured.

## Chain and the step-2 check

- **The chain.** ngspice 42+ds-3build1 (sha256 820658317b0b…), PDK sky130_fd_pr 1232782c, Python 3.13.18, numpy 2.3.5,
  Lean 4.35.0 (binary bf8d54e4…). The stage-D code is the freeze 5d02acce (a clean local clone).
  envcheck_layered4.py check passes. See env/.
- **The check.** replay.py's cases 1 and 3 on XOR3_88529 match REPLAY_TABLE.json: the symbols, the latch
  (Δ 0.000 µs), u (Δ 0.0 µV) and the common max (Δ 0.000 mV). The raw data blocks are byte-identical to the published
  raws; only the ngspice Date header differs. See CHECK_88529_case1_case3.json and runs/RAW_SHA256SUMS.txt.

## The two controls, cell by cell

The plan fixed the controls on the symbol only. The numbers are compared below against the step-2 criteria (latch
within 0.1 µs, u within 1 µV). Every comparison is published value / this grid.

| Cell | Control | Symbol | Latch (µs from T) | max |Δu| (µV) | Common max (mV) | Common max at (µs) | Δ port max p1 / p2 (mV) |
|---|---|---|---|---|---|---|---|
| 27735 c1_0 | case 2 | F / F | 31.606 / 31.606 | 0.000 | +392.1805 / +392.1805 (Δ +0.0000) | 31.615 / 31.615 | +0.0000 / +0.0000 |
| 27735 c1_1 | case 2 | F / F | 29.245 / 29.245 | 0.000 | +391.6871 / +391.6871 (Δ +0.0000) | 29.255 / 29.255 | +0.0000 / +0.0000 |
| 88529 c1_1 | case 2 | F / F | 31.363 / 31.363 | 0.000 | +405.9912 / +405.9912 (Δ +0.0000) | 31.373 / 31.373 | +0.0000 / +0.0000 |
| 88529 c1_0 | case 2 | F / F | 27.984 / 27.984 | 0.000 | +392.1178 / +392.1178 (Δ +0.0000) | 27.993 / 27.993 | +0.0000 / +0.0000 |
| 27735 c1_0 | case 3 | s / s | none / none | 0.000 | -6.6629 / -6.6634 (Δ -0.0005) | 31.202 / 31.202 | +0.0000 / -0.0012 |
| 27735 c1_1 | case 3 | F / F | 29.340 / 29.341 | 0.000 | +391.6857 / +391.6856 (Δ -0.0000) | 29.350 / 29.350 | -0.0000 / +0.0000 |
| 88529 c1_1 | case 3 | s / s | none / none | 0.000 | +7.9367 / +7.9368 (Δ +0.0002) | 31.202 / 31.202 | -0.0000 / +0.0000 |
| 88529 c1_0 | case 3 | F / F | 28.051 / 28.051 | 0.000 | +392.1158 / +392.1155 (Δ -0.0003) | 28.061 / 28.060 | -0.0000 / +0.0000 |

- **Control 1 (zero separation against case 2).** The four cells reproduce case 2 exactly: the same symbol, Δ latch
  0.000 µs, Δu 0.000 µV, and Δ common max 0.0000 mV.
- **Control 2 (1.6 µs in the network order against case 3).** In this condition, changing the neighbour cell's dates
  did not change the symbol read, for any of the four cells.
  - The latch agrees within 0.001 µs (27735 c1_1: 29.340 against 29.341), well inside 0.1 µs.
  - u agrees to 0.000 µV.
  - The common max moves by at most 0.0005 mV, and one port max moves by 0.0012 mV (27735 c1_0, port 2).
  - The latch and u are therefore stable within the step-2 criteria. The plan set no criterion for the margins, so for
    them only the differences above are reported.
- **The runs.** All 10 main runs and 16 secondary runs ended with `status: done` and `deck_identical: true`.

## Main grid (mean 12.0 µs): one row per cell

Each entry is the symbol, then the latch in µs from T (when the cell fired), then the common max vrefmn − vq in mV.
- Port 1 ahead means port 1 at 12.0 − s/2.
- 0.4 and 1.2 µs are not legal at this mean: the noise grid step is 0.4 µs from T.
- Network order: c1_0 had port 1 ahead and c1_1 had port 2 ahead.

| Cell | Role | Port 1 ahead by 1.6 | Port 1 ahead by 0.8 | Simultaneous | Port 2 ahead by 0.8 | Port 2 ahead by 1.6 |
|---|---|---|---|---|---|---|
| 27735 c1_0 | refuted | **s** (-6.7) | **F** 31.635 (+391.9) | **F** 31.606 (+392.2) | **F** 31.619 (+392.0) | **s** (-6.6) |
| 88529 c1_1 | refuted | **s** (+8.2) | **F** 31.370 (+406.0) | **F** 31.363 (+406.0) | **F** 31.395 (+406.0) | **s** (+7.9) |
| 27735 c1_1 | witness | **F** 29.268 (+391.7) | **F** 29.243 (+391.7) | **F** 29.245 (+391.7) | **F** 29.278 (+391.7) | **F** 29.341 (+391.7) |
| 88529 c1_0 | witness | **F** 28.051 (+392.1) | **F** 28.004 (+392.1) | **F** 27.984 (+392.1) | **F** 27.990 (+392.1) | **F** 28.022 (+392.1) |

### Main grid, every recorded quantity

Times are in µs from T and u in mV before the read.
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
- The port maxima are +603.2 to +603.4 mV in every run.
- "m pre" is about −450 mV in every run.

## Secondary points: mean ≠ 12.0, never pooled with the main grid

There are two runs per (instance, mean, separation):
- "net": each cell in its network order;
- "swap": each cell in the swapped order.

The dates are those each cell actually received. u before the read is identical to the main grid, for each cell, in
every run. The port maxima lie between +603.1 and +603.4 mV.

### Summary: symbol (replay margin, ns)

| Cell | Role | 0.4 µs, mean 11.8, p1 ahead | 0.4 µs, mean 11.8, p2 ahead | 0.4 µs, mean 12.2, p1 ahead | 0.4 µs, mean 12.2, p2 ahead | 1.2 µs, mean 11.8, p1 ahead | 1.2 µs, mean 11.8, p2 ahead | 1.2 µs, mean 12.2, p1 ahead | 1.2 µs, mean 12.2, p2 ahead |
|---|---|---|---|---|---|---|---|---|---|
| 27735 c1_0 | refuted | F (+187) | F (+191) | F (+187) | F (+191) | s (undefined) | s (undefined) | s (undefined) | s (undefined) |
| 88529 c1_1 | refuted | F (+438) | F (+430) | F (+438) | F (+426) | F (+11) | F (-25) | F (+12) | F (-25) |
| 27735 c1_1 | witness | F (+2560) | F (+2542) | F (+2560) | F (+2542) | F (+2148) | F (+2094) | F (+2149) | F (+2094) |
| 88529 c1_0 | witness | F (+3812) | F (+3816) | F (+3809) | F (+3816) | F (+3376) | F (+3397) | F (+3376) | F (+3398) |

### The two refuted cells side by side at 1.2 µs, where they first differ in symbol

| 1.2 µs condition | 27735 c1_0 (refuted) | 88529 c1_1 (refuted) |
|---|---|---|
| mean 11.8, p1 ahead | s (undefined), dates 11.2 / 12.4 | F (+11), dates 11.2 / 12.4 |
| mean 11.8, p2 ahead | s (undefined), dates 12.4 / 11.2 | F (-25), dates 12.4 / 11.2 |
| mean 12.2, p1 ahead | s (undefined), dates 11.6 / 12.8 | F (+12), dates 11.6 / 12.8 |
| mean 12.2, p2 ahead | s (undefined), dates 12.8 / 11.6 | F (-25), dates 12.8 / 11.6 |

- **Timeline.** The points were requested at 14:18 UTC, before any result. Their reading plan, a944062d, was written
  after the main grid had been seen in full and before these runs.

### Every secondary run

| Cell | Role | Mean | Sep | Dates p1 / p2 (µs) | Order | Sym | Latch | Common max (mV) @ µs | ↑0 at |
|---|---|---|---|---|---|---|---|---|---|
| 27735 c1_0 | refuted | 11.8 | 0.4 | 11.6 / 12.0 | p1 ahead (network) | **F** | 31.413 | +392.180 @ 31.42 | 31.41 |
| 27735 c1_0 | refuted | 11.8 | 0.4 | 12.0 / 11.6 | p2 ahead (swapped) | **F** | 31.409 | +392.180 @ 31.42 | 31.41 |
| 27735 c1_0 | refuted | 11.8 | 1.2 | 11.2 / 12.4 | p1 ahead (network) | **s** | — | -5.657 @ 31.20 | — |
| 27735 c1_0 | refuted | 11.8 | 1.2 | 12.4 / 11.2 | p2 ahead (swapped) | **s** | — | -5.614 @ 31.20 | — |
| 27735 c1_0 | refuted | 12.2 | 0.4 | 12.0 / 12.4 | p1 ahead (network) | **F** | 31.813 | +392.180 @ 31.82 | 31.81 |
| 27735 c1_0 | refuted | 12.2 | 0.4 | 12.4 / 12.0 | p2 ahead (swapped) | **F** | 31.809 | +392.180 @ 31.82 | 31.81 |
| 27735 c1_0 | refuted | 12.2 | 1.2 | 11.6 / 12.8 | p1 ahead (network) | **s** | — | -5.657 @ 31.60 | — |
| 27735 c1_0 | refuted | 12.2 | 1.2 | 12.8 / 11.6 | p2 ahead (swapped) | **s** | — | -5.607 @ 31.60 | — |
| 88529 c1_1 | refuted | 11.8 | 0.4 | 12.0 / 11.6 | p2 ahead (network) | **F** | 31.170 | +405.991 @ 31.18 | 29.54 |
| 88529 c1_1 | refuted | 11.8 | 0.4 | 11.6 / 12.0 | p1 ahead (swapped) | **F** | 31.162 | +405.991 @ 31.17 | 29.62 |
| 88529 c1_1 | refuted | 11.8 | 1.2 | 12.4 / 11.2 | p2 ahead (network) | **F** | 31.225 | +405.809 @ 31.23 | 29.54 |
| 88529 c1_1 | refuted | 11.8 | 1.2 | 11.2 / 12.4 | p1 ahead (swapped) | **F** | 31.189 | +405.990 @ 31.20 | 29.51 |
| 88529 c1_1 | refuted | 12.2 | 0.4 | 12.4 / 12.0 | p2 ahead (network) | **F** | 31.574 | +405.991 @ 31.58 | 29.97 |
| 88529 c1_1 | refuted | 12.2 | 0.4 | 12.0 / 12.4 | p1 ahead (swapped) | **F** | 31.562 | +405.991 @ 31.57 | 29.92 |
| 88529 c1_1 | refuted | 12.2 | 1.2 | 12.8 / 11.6 | p2 ahead (network) | **F** | 31.625 | +405.809 @ 31.63 | 29.96 |
| 88529 c1_1 | refuted | 12.2 | 1.2 | 11.6 / 12.8 | p1 ahead (swapped) | **F** | 31.588 | +405.990 @ 31.60 | 29.93 |
| 27735 c1_1 | witness | 11.8 | 0.4 | 12.0 / 11.6 | p2 ahead (network) | **F** | 29.058 | +391.687 @ 29.07 | 29.06 |
| 27735 c1_1 | witness | 11.8 | 0.4 | 11.6 / 12.0 | p1 ahead (swapped) | **F** | 29.040 | +391.687 @ 29.05 | 29.04 |
| 27735 c1_1 | witness | 11.8 | 1.2 | 12.4 / 11.2 | p2 ahead (network) | **F** | 29.106 | +391.686 @ 29.12 | 29.11 |
| 27735 c1_1 | witness | 11.8 | 1.2 | 11.2 / 12.4 | p1 ahead (swapped) | **F** | 29.052 | +391.686 @ 29.06 | 29.05 |
| 27735 c1_1 | witness | 12.2 | 0.4 | 12.4 / 12.0 | p2 ahead (network) | **F** | 29.458 | +391.687 @ 29.47 | 29.46 |
| 27735 c1_1 | witness | 12.2 | 0.4 | 12.0 / 12.4 | p1 ahead (swapped) | **F** | 29.440 | +391.687 @ 29.45 | 29.44 |
| 27735 c1_1 | witness | 12.2 | 1.2 | 12.8 / 11.6 | p2 ahead (network) | **F** | 29.506 | +391.686 @ 29.52 | 29.51 |
| 27735 c1_1 | witness | 12.2 | 1.2 | 11.6 / 12.8 | p1 ahead (swapped) | **F** | 29.451 | +391.686 @ 29.46 | 29.45 |
| 88529 c1_0 | witness | 11.8 | 0.4 | 11.6 / 12.0 | p1 ahead (network) | **F** | 27.788 | +392.118 @ 27.80 | 27.79 |
| 88529 c1_0 | witness | 11.8 | 0.4 | 12.0 / 11.6 | p2 ahead (swapped) | **F** | 27.784 | +392.117 @ 27.79 | 27.78 |
| 88529 c1_0 | witness | 11.8 | 1.2 | 11.2 / 12.4 | p1 ahead (network) | **F** | 27.824 | +392.117 @ 27.83 | 27.82 |
| 88529 c1_0 | witness | 11.8 | 1.2 | 12.4 / 11.2 | p2 ahead (swapped) | **F** | 27.803 | +392.117 @ 27.81 | 27.80 |
| 88529 c1_0 | witness | 12.2 | 0.4 | 12.0 / 12.4 | p1 ahead (network) | **F** | 28.191 | +392.117 @ 28.20 | 28.19 |
| 88529 c1_0 | witness | 12.2 | 0.4 | 12.4 / 12.0 | p2 ahead (swapped) | **F** | 28.184 | +392.117 @ 28.19 | 28.18 |
| 88529 c1_0 | witness | 12.2 | 1.2 | 11.6 / 12.8 | p1 ahead (network) | **F** | 28.224 | +392.117 @ 28.23 | 28.22 |
| 88529 c1_0 | witness | 12.2 | 1.2 | 12.8 / 11.6 | p2 ahead (swapped) | **F** | 28.202 | +392.117 @ 28.21 | 28.20 |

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

## Reading

### Main grid (mean 12.0 µs, per PLAN_STEP1.md)

1. **The order does not change the symbol** of any of the four cells, at 0.8 µs or at 1.6 µs. The port order is
   therefore not needed in a future rule at these points. Its effects stay small and get no causal reading:
   - on the latch, at most 0.073 µs;
   - on the common max of the `s` cells, at most 0.23 mV.
2. **Conclusion (main grid).** At the third read, at a mean arrival of 12.0 µs, the two previously refuted cells give F
   at 0 and at 0.8 µs separation, then s at 1.6 µs. The two witnesses give F in all five conditions. At a fixed
   separation, reversing the port order keeps the symbol in all four cells.
3. **The refuted cells change between 0.8 and 1.6 µs.** Both refuted cells give F at 0.8 µs and `s` at 1.6 µs, in each
   order. These are two measured points that bracket an observed change. A single threshold over the interval is NOT
   established.
4. **The witnesses give F at every point.**
5. **Candidate separators, EMPIRICAL (main grid, 1.6 µs, 2 refuted cells against 2 witnesses).**
   - Several pre-network per-cell quantities each put both refuted cells on one side and both witnesses on the other:
     the K0 and K3 stop margins, the stage-D latch time (or latency L), the dose, the gain, H, the sensitivity, the
     early-silence slacks, and the silent-mask (1,) slack.
     - They move together, and two cells against two cannot rank them.
     - Each has a zone of abstention between its closest refuted and witness values (the table above).
     - Both refuted cells are K3-invalid in stage D's own fit_d, and both witnesses are valid. This is an observation on
       four cells, not a rule.
   - u before the read does not separate the cells.

### Secondary points (mean ≠ 12.0; per PLAN_STEP1_ADDENDUM.md)

Their reading was defined after the main grid had been seen in full, and before these runs' results. They were launched
at 15:08, before the addendum is public, so the addendum cannot be published before them. Only 1.2 µs lies inside the
0.8–1.6 µs interval: it tells whether the two refuted cells still agree inside it. 0.4 µs explores 0–0.8 µs, where both
ends give F.

6. **The order does not change the symbol** of any cell, at either mean, at 0.4 µs or at 1.2 µs.
7. **The mean** (11.8 against 12.2 µs) does not change the symbol of any cell at either separation.
8. **At 0.4 µs every cell gives F.**
9. **At 1.2 µs the two refuted cells differ.**
   - 27735 c1_0 gives `s` at both means and in both orders.
   - 88529 c1_1 gives F at both means and in both orders.
   - The witnesses give F.
   - Two refuted cells with the same training-word deviation therefore behave differently at this separation. The
     result is kept as it is (the 2026-11-27 addendum rule).
10. **No bracket with the main grid.** The means differ, so these points do not bracket anything with the main grid.
    Only as an indication, without pooling:
    - 27735 c1_0 already gives `s` at 1.2 µs (means 11.8 and 12.2);
    - 88529 c1_1 still gives F there.
11. **Order in a future rule.** Nothing in the secondary points calls for port order in a future rule at these points.

### Time margin, descriptive only (not a rule)

These were looked at only after both grids were seen.
- **The convention.** Margin = (end of the first input) − (latch time). The end of the first input is the earlier
  arrival + tu, with tu = 20 µs (the vks pulse width in run.py's pulse(), stimulus.tu_s 2e-5).
  - A positive margin means the latch came before the earlier input stopped driving.
  - For an `s` there is no latch in the window, and the margin is undefined.
- **Two kinds of latch, kept apart.**
  - The latch measured in ISOLATED calibration (stage D, inputs 2.4/2.4 µs) is available before any network. It is a
    candidate predictor.
  - The latch observed in the replay explains the result after the fact.
- **In the `s` runs**, the common margin of the refuted cell peaks at the end of the first input and falls after it
  (fig_step1_common_margin.png).
- **What the data show.** At the tested points, an F was observed up to 35 ns after the end of the first input. For an
  s, no latch was observed in the window, so its margin is undefined. The data rule out a strict deadline at zero. They
  leave open the width of any transition zone, and therefore of a future abstention zone.

#### Comparison calculation: calibration and imposed separation only; no threshold chosen

- At a fixed mean, a separation s moves the end of the first input s/2 earlier: 400 ns for 0.8 µs.
- If the latch kept the same instant relative to the mean as in the simultaneous read, the expected margin would be the
  calibration margin minus s/2.
  - For 27735 c1_0 at 0.8 µs: 395 − 400 = −5 ns.
  - Observed: −35 and −19 ns, both F, one in each order.
- For the secondary points, the mean differs from 12.0. The calibration margin is used unchanged, because the latch
  relative to the mean is unchanged at s = 0. That assumption is only a convention of this calculation.

| Cell | Grid | Sep (µs) | Calibration margin (ns) | Shift of the end of the first input (ns) | Expected margin (ns) | Observed: symbol (margin, ns) per condition |
|---|---|---|---|---|---|---|
| 27735 c1_0 (refuted) | main | 0.8 | +395 | −400 | -5 | p1 ahead: F (-35); p2 ahead: F (-19) |
| 27735 c1_0 (refuted) | main | 1.6 | +395 | −800 | -405 | p1 ahead: s (undefined); p2 ahead: s (undefined) |
| 27735 c1_0 (refuted) | secondary (mean ≠ 12.0) | 0.4 | +395 | −200 | +195 | mean 11.8 p1 ahead: F (+187); mean 11.8 p2 ahead: F (+191); mean 12.2 p1 ahead: F (+187); mean 12.2 p2 ahead: F (+191) |
| 27735 c1_0 (refuted) | secondary (mean ≠ 12.0) | 1.2 | +395 | −600 | -205 | mean 11.8 p1 ahead: s (undefined); mean 11.8 p2 ahead: s (undefined); mean 12.2 p1 ahead: s (undefined); mean 12.2 p2 ahead: s (undefined) |
| 88529 c1_1 (refuted) | main | 0.8 | +638 | −400 | +238 | p1 ahead: F (+230); p2 ahead: F (+205) |
| 88529 c1_1 (refuted) | main | 1.6 | +638 | −800 | -162 | p1 ahead: s (undefined); p2 ahead: s (undefined) |
| 88529 c1_1 (refuted) | secondary (mean ≠ 12.0) | 0.4 | +638 | −200 | +438 | mean 11.8 p2 ahead: F (+430); mean 11.8 p1 ahead: F (+438); mean 12.2 p2 ahead: F (+426); mean 12.2 p1 ahead: F (+438) |
| 88529 c1_1 (refuted) | secondary (mean ≠ 12.0) | 1.2 | +638 | −600 | +38 | mean 11.8 p2 ahead: F (-25); mean 11.8 p1 ahead: F (+11); mean 12.2 p2 ahead: F (-25); mean 12.2 p1 ahead: F (+12) |
| 27735 c1_1 (witness) | main | 0.8 | +2755 | −400 | +2355 | p1 ahead: F (+2357); p2 ahead: F (+2322) |
| 27735 c1_1 (witness) | main | 1.6 | +2755 | −800 | +1955 | p1 ahead: F (+1932); p2 ahead: F (+1859) |
| 27735 c1_1 (witness) | secondary (mean ≠ 12.0) | 0.4 | +2755 | −200 | +2555 | mean 11.8 p2 ahead: F (+2542); mean 11.8 p1 ahead: F (+2560); mean 12.2 p2 ahead: F (+2542); mean 12.2 p1 ahead: F (+2560) |
| 27735 c1_1 (witness) | secondary (mean ≠ 12.0) | 1.2 | +2755 | −600 | +2155 | mean 11.8 p2 ahead: F (+2094); mean 11.8 p1 ahead: F (+2148); mean 12.2 p2 ahead: F (+2094); mean 12.2 p1 ahead: F (+2149) |
| 88529 c1_0 (witness) | main | 0.8 | +4017 | −400 | +3617 | p1 ahead: F (+3596); p2 ahead: F (+3610) |
| 88529 c1_0 (witness) | main | 1.6 | +4017 | −800 | +3217 | p1 ahead: F (+3149); p2 ahead: F (+3178) |
| 88529 c1_0 (witness) | secondary (mean ≠ 12.0) | 0.4 | +4017 | −200 | +3817 | mean 11.8 p1 ahead: F (+3812); mean 11.8 p2 ahead: F (+3816); mean 12.2 p1 ahead: F (+3809); mean 12.2 p2 ahead: F (+3816) |
| 88529 c1_0 (witness) | secondary (mean ≠ 12.0) | 1.2 | +4017 | −600 | +3417 | mean 11.8 p1 ahead: F (+3376); mean 11.8 p2 ahead: F (+3397); mean 12.2 p1 ahead: F (+3376); mean 12.2 p2 ahead: F (+3398) |

### Isolated calibration (stage D, slot 2, inputs 2.4 / 2.4 µs): available before any network

| Cell | Role | Stage-D latch (µs from T) | Latch − first arrival (µs) | End of first input (µs) | Margin (ns) |
|---|---|---|---|---|---|
| 27735 c1_0 | refuted | 22.005 | 19.605 | 22.400 | +395 |
| 88529 c1_1 | refuted | 21.762 | 19.362 | 22.400 | +638 |
| 27735 c1_1 | witness | 19.645 | 17.245 | 22.400 | +2755 |
| 88529 c1_0 | witness | 18.383 | 15.983 | 22.400 | +4017 |

### Replay (main grid, mean 12.0 µs): explains the result

| Cell | Condition | Dates p1 / p2 | Sym | Latch | Latch − first arrival (µs) | End of first input | Margin (ns) |
|---|---|---|---|---|---|---|---|
| 27735 c1_0 | p1 ahead 1.6 | 11.2 / 12.8 | s | — | — | 31.2 | no latch in the window (undefined) |
| 27735 c1_0 | p1 ahead 0.8 | 11.6 / 12.4 | F | 31.635 | 20.035 | 31.6 | -35 |
| 27735 c1_0 | simultaneous | 12.0 / 12.0 | F | 31.606 | 19.606 | 32.0 | +394 |
| 27735 c1_0 | p2 ahead 0.8 | 12.4 / 11.6 | F | 31.619 | 20.019 | 31.6 | -19 |
| 27735 c1_0 | p2 ahead 1.6 | 12.8 / 11.2 | s | — | — | 31.2 | no latch in the window (undefined) |
| 88529 c1_1 | p1 ahead 1.6 | 11.2 / 12.8 | s | — | — | 31.2 | no latch in the window (undefined) |
| 88529 c1_1 | p1 ahead 0.8 | 11.6 / 12.4 | F | 31.370 | 19.770 | 31.6 | +230 |
| 88529 c1_1 | simultaneous | 12.0 / 12.0 | F | 31.363 | 19.363 | 32.0 | +637 |
| 88529 c1_1 | p2 ahead 0.8 | 12.4 / 11.6 | F | 31.395 | 19.795 | 31.6 | +205 |
| 88529 c1_1 | p2 ahead 1.6 | 12.8 / 11.2 | s | — | — | 31.2 | no latch in the window (undefined) |
| 27735 c1_1 | p1 ahead 1.6 | 11.2 / 12.8 | F | 29.268 | 18.068 | 31.2 | +1932 |
| 27735 c1_1 | p1 ahead 0.8 | 11.6 / 12.4 | F | 29.243 | 17.643 | 31.6 | +2357 |
| 27735 c1_1 | simultaneous | 12.0 / 12.0 | F | 29.245 | 17.245 | 32.0 | +2755 |
| 27735 c1_1 | p2 ahead 0.8 | 12.4 / 11.6 | F | 29.278 | 17.678 | 31.6 | +2322 |
| 27735 c1_1 | p2 ahead 1.6 | 12.8 / 11.2 | F | 29.341 | 18.141 | 31.2 | +1859 |
| 88529 c1_0 | p1 ahead 1.6 | 11.2 / 12.8 | F | 28.051 | 16.851 | 31.2 | +3149 |
| 88529 c1_0 | p1 ahead 0.8 | 11.6 / 12.4 | F | 28.004 | 16.404 | 31.6 | +3596 |
| 88529 c1_0 | simultaneous | 12.0 / 12.0 | F | 27.984 | 15.984 | 32.0 | +4016 |
| 88529 c1_0 | p2 ahead 0.8 | 12.4 / 11.6 | F | 27.990 | 16.390 | 31.6 | +3610 |
| 88529 c1_0 | p2 ahead 1.6 | 12.8 / 11.2 | F | 28.022 | 16.822 | 31.2 | +3178 |

### Replay, secondary points (mean ≠ 12.0, never pooled with the main grid)

| Cell | Condition | Dates p1 / p2 | Sym | Latch | Latch − first arrival (µs) | End of first input | Margin (ns) |
|---|---|---|---|---|---|---|---|
| 27735 c1_0 | mean 11.8, sep 0.4, net | 11.6 / 12.0 | F | 31.413 | 19.813 | 31.6 | +187 |
| 27735 c1_0 | mean 11.8, sep 0.4, swap | 12.0 / 11.6 | F | 31.409 | 19.809 | 31.6 | +191 |
| 27735 c1_0 | mean 11.8, sep 1.2, net | 11.2 / 12.4 | s | — | — | 31.2 | no latch in the window (undefined) |
| 27735 c1_0 | mean 11.8, sep 1.2, swap | 12.4 / 11.2 | s | — | — | 31.2 | no latch in the window (undefined) |
| 27735 c1_0 | mean 12.2, sep 0.4, net | 12.0 / 12.4 | F | 31.813 | 19.813 | 32.0 | +187 |
| 27735 c1_0 | mean 12.2, sep 0.4, swap | 12.4 / 12.0 | F | 31.809 | 19.809 | 32.0 | +191 |
| 27735 c1_0 | mean 12.2, sep 1.2, net | 11.6 / 12.8 | s | — | — | 31.6 | no latch in the window (undefined) |
| 27735 c1_0 | mean 12.2, sep 1.2, swap | 12.8 / 11.6 | s | — | — | 31.6 | no latch in the window (undefined) |
| 88529 c1_1 | mean 11.8, sep 0.4, net | 12.0 / 11.6 | F | 31.170 | 19.570 | 31.6 | +430 |
| 88529 c1_1 | mean 11.8, sep 0.4, swap | 11.6 / 12.0 | F | 31.162 | 19.562 | 31.6 | +438 |
| 88529 c1_1 | mean 11.8, sep 1.2, net | 12.4 / 11.2 | F | 31.225 | 20.025 | 31.2 | -25 |
| 88529 c1_1 | mean 11.8, sep 1.2, swap | 11.2 / 12.4 | F | 31.189 | 19.989 | 31.2 | +11 |
| 88529 c1_1 | mean 12.2, sep 0.4, net | 12.4 / 12.0 | F | 31.574 | 19.574 | 32.0 | +426 |
| 88529 c1_1 | mean 12.2, sep 0.4, swap | 12.0 / 12.4 | F | 31.562 | 19.562 | 32.0 | +438 |
| 88529 c1_1 | mean 12.2, sep 1.2, net | 12.8 / 11.6 | F | 31.625 | 20.025 | 31.6 | -25 |
| 88529 c1_1 | mean 12.2, sep 1.2, swap | 11.6 / 12.8 | F | 31.588 | 19.988 | 31.6 | +12 |
| 27735 c1_1 | mean 11.8, sep 0.4, net | 12.0 / 11.6 | F | 29.058 | 17.458 | 31.6 | +2542 |
| 27735 c1_1 | mean 11.8, sep 0.4, swap | 11.6 / 12.0 | F | 29.040 | 17.440 | 31.6 | +2560 |
| 27735 c1_1 | mean 11.8, sep 1.2, net | 12.4 / 11.2 | F | 29.106 | 17.906 | 31.2 | +2094 |
| 27735 c1_1 | mean 11.8, sep 1.2, swap | 11.2 / 12.4 | F | 29.052 | 17.852 | 31.2 | +2148 |
| 27735 c1_1 | mean 12.2, sep 0.4, net | 12.4 / 12.0 | F | 29.458 | 17.458 | 32.0 | +2542 |
| 27735 c1_1 | mean 12.2, sep 0.4, swap | 12.0 / 12.4 | F | 29.440 | 17.440 | 32.0 | +2560 |
| 27735 c1_1 | mean 12.2, sep 1.2, net | 12.8 / 11.6 | F | 29.506 | 17.906 | 31.6 | +2094 |
| 27735 c1_1 | mean 12.2, sep 1.2, swap | 11.6 / 12.8 | F | 29.451 | 17.851 | 31.6 | +2149 |
| 88529 c1_0 | mean 11.8, sep 0.4, net | 11.6 / 12.0 | F | 27.788 | 16.188 | 31.6 | +3812 |
| 88529 c1_0 | mean 11.8, sep 0.4, swap | 12.0 / 11.6 | F | 27.784 | 16.184 | 31.6 | +3816 |
| 88529 c1_0 | mean 11.8, sep 1.2, net | 11.2 / 12.4 | F | 27.824 | 16.624 | 31.2 | +3376 |
| 88529 c1_0 | mean 11.8, sep 1.2, swap | 12.4 / 11.2 | F | 27.803 | 16.603 | 31.2 | +3397 |
| 88529 c1_0 | mean 12.2, sep 0.4, net | 12.0 / 12.4 | F | 28.191 | 16.191 | 32.0 | +3809 |
| 88529 c1_0 | mean 12.2, sep 0.4, swap | 12.4 / 12.0 | F | 28.184 | 16.184 | 32.0 | +3816 |
| 88529 c1_0 | mean 12.2, sep 1.2, net | 11.6 / 12.8 | F | 28.224 | 16.624 | 31.6 | +3376 |
| 88529 c1_0 | mean 12.2, sep 1.2, swap | 12.8 / 11.6 | F | 28.202 | 16.602 | 31.6 | +3398 |

## What this step cannot establish

- **The cells and the points.** It shows which pre-network quantities co-vary with the `s` on four cells, two of them
  `s`, at the tested points only. It sets no threshold that predicts a new network.
- **A future rule.** A rule would have to bound each cell's arrival range before its run and justify the symbol across
  that range. It would then be frozen and tested on new development seeds.
- **The verdict.** No verdict changes.

## Files

- **The plans.**
  - PLAN_STEP1.md (d506b7f6).
  - PLAN_STEP1_ADDENDUM.md (a944062d).
- **The scripts.**
  - grid_replay.py: the main grid.
  - grid_replay2.py: the secondary points, with the order chosen per cell and a free mean.
  - grid_analyze.py: the reading.
  - cell_params.py: the pre-network quantities.
  - grid_fig.py: the figure.
- **The tables.**
  - GRID_TABLE.json: the main grid.
  - GRID2_TABLE.json: the secondary points.
  - CELL_PARAMS.json: the pre-network quantities.
  - CHECK_88529_case1_case3.json: the step-2 check.
- **The figure.** fig_step1_common_margin.png: the common margin of the four cells in the main grid.
- **The runs.**
  - runs/g_*/replay.json: the main grid.
  - runs/h_*/replay.json: the secondary points.
  - runs/RAW_SHA256SUMS.txt, with RAW_SHA256SUMS_2.txt for the secondary points. The raws are about 16 MB each, are not
    published, and are kept on the worker's machine.
- **env/.** The install log, ENVCHECK.json and KERNEL_BUILD.json.
