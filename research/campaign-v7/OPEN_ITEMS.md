# Campaign v7 draft: open decisions, placeholders and review notes

Working list for the draft preregistration. It is not part of the text to be frozen; it is removed or emptied at the
freeze.

## Decisions

| Id | Where | Status |
|---|---|---|
| D-1 | B.5, §3 | **Decided**: no XOR3 reference group. |
| D-2 | A.7 | **Decided**: sealed controller commands replayed at the preset in every run. |
| D-3 | A.5 | **Decided**: target (step − τ_min)/2. |
| D-4 | A.5, §5a | **Decided**: (a), no maxWrites variant; the algorithm holds no constant beyond terminal measurements, the gate type and the declared schedule; a stop above maxWrites at the centred target is a self-trim failure. |
| D-5 | C.8 | **Decided**: one automatic, mandatory deterministic rerun of a mechanically defined platform interruption; never for a timeout or a simulator failure; a second interruption is a failure. |
| D-6 | A.3 | **Decided as a rule**: single-port crossings for both cells iff the rehearsal shows them measurable (criterion P-25); switch set in the completed text before its OSF timestamp. |
| D-7 | C.6, E.2 | **Decided**: calibration and trim sessions under noise seed 10 S + 4; exclusion test j = 0 to 4. |
| D-8 | D.1 | **Decided**: per read group of each cell, summarised per gate type and per layer. |
| D-9 | D.2 | **Decided**: the one-unit rounding condition (`self_both_group_window`) for both cells. |
| D-10 | E.2 | **Decided**: the announce-commit rule (first round ≥ 600 s after the announce push). |

## Placeholders

| Id | Where | Value needed |
|---|---|---|
| P-1 (a–f) | D.1, §8 | ε and its components; the combination rule |
| P-2 | D.1, §8 | τ_min |
| P-3 | §4, §8 | compute budget, from the design study and the rehearsal (expected well above 1 000–1 500 core-hours) |
| P-4 | A.2 | bisection range and number of reads (14 in the feasibility study) |
| P-5 | A.3 | whether the dose(k) law uses more than the two points k = 1/4 and k = 1 |
| P-6 | B.1 | network depth (seven R-cell layers, to be confirmed by the design study) |
| P-7 | B.1 | deck SHA-256 |
| P-8 | B.2 | lesson schedule |
| P-9 | B.2 | order of the 64 test patterns |
| P-10 | B.3 | arrival windows or the derived timing condition |
| P-11 | C.7 | sealed D4 bound |
| P-12 | C.9 | rehearsal seeds: number, and source (drand round by the announce rule, or the freeze commit's hash) |
| P-13 | C.9 | rehearsal criteria |
| P-14 | D.2 | unit conversion between steps, guarded scores and ln units |
| P-15 | E.1 | OSF registration identifier and time |
| P-16 | E.2 | announce branch and file name |
| P-17 | — | retired (the round margin is now the announce rule's 600 s) |
| P-18 | — | retired (noise-seed range fixed: j = 0 to 4) |
| P-19 | E.2 | split of seeds and arms over machines |
| P-20 | E.4 | the rerun command |
| P-21 | E.5 | exclusion file name and count |
| P-22 | E.5 | feasibility-study instances and later additions to the exclusion list |
| P-23 | §5a, C.9 | self-trim arm's per-seed success rate on the seven-layer network, from the rehearsal, with its uncertainty |
| P-24 | A | the feasibility study's branch |
| P-25 | A.3 | measurability criterion for single-port crossings |
| P-26 | D.1, D.4 | η_K3, the replayed trim write's error under one round's noise |
| P-27 | D.4 | the negligibility criterion for η_K3 (fallback) |
| P-28 | §3, B.1, §8 | cell count by gate type (expected 26 R cells: 4 both, 3 either, 19 copy), from the deep-network design study |
| P-29 | §5a, C.9 | rehearsal estimate of the share of cells (or seeds) with a stop above maxWrites at the centred target |

## Review notes

Resolved and removed: the trim fixed before the seal (A.7), the McNemar reading (§5), the interruptions (C.8), the
target (A.5), the calibration noise seeds (C.6), the feasibility study (A.2–A.4), and the five confirmations accepted
by the owner (switches in the frozen code set before the OSF timestamp; the strict guarded condition at
(step − τ_min)/2; C.4.1 conformity including the K0 arrival windows applied to noisy rounds; publish what exists for
reruns after snapshot restores; P-23 printed with its uncertainty). Still open:

1. **"Acquired their margin" when a write is skipped.** A cell whose computed shift is below τ_min receives no write.
   The report counts skipped writes per network.
2. **Guarded and native units.** The guarded conditions are in the Lean cell's integer scale, the native one in ln
   units, the controller works in steps. One stated conversion is needed (P-14).
3. **Both cells, one group write.** The equal split cannot use the greedy split; some cells will fail a single-port
   silent clause after the trim (`both_silent_split_iff`). These are failures of the self-trim arm (A.6).
4. **The native model has no closed write gate**, so the sham trim and the probe reads rely on the circuit's gate; the
   rehearsal checks that a closed-gate read writes nothing (D.3).
5. **The interpolation.** s* assumes ln(crossing) is locally linear in the write count over the last step; the
   rehearsal measures its error (ε_interp).
6. **OSF registration** is an external publication; registering may require an account name, in tension with "no
   names" in the files. The text records only the registration identifier and time.
7. **D4.** v6's assumed bound was exceeded (0.005847 > 0.005); v7 needs its own sealed value (P-11).
8. **Depth and the all-or-nothing criterion.** With about 26 trainable cells per network (against 2 to 7 in v6), a
   per-cell failure rate q gives a per-seed success rate of about (1 − q)^26 before any network effect; the 60 / 60
   criterion then needs q well below 0.1 %. §5a states the per-seed figures; the per-cell view may be worth adding.
9. **Copy-chain arithmetic.** Chains of one copy cell per layer crossed give 3 + 4 + 5 + 6 = 18 copy cells for c, d,
   e, f; the expected 19 (P-28) presumably includes a copy cell inside the XOR3 block or a different chain layout.
   Left to the design study.
