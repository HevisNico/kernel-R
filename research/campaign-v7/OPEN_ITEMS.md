# Campaign v7 draft: open decisions, placeholders and review notes

Working list for the draft preregistration. It is not part of the text to be frozen; it is removed or emptied at the
freeze.

## Decisions

| Id | Where | Status |
|---|---|---|
| D-1 | B.5, §3 | **Decided**: no XOR3 reference group. |
| D-2 | A.7 | **Decided**: sealed controller commands replayed at the preset in every run. |
| D-3 | A.5 | **Decided**: target (step − τ_min)/2. |
| D-4 | A.5 | **OPEN**, two options only: (a) drop the maxWrites variant; (b) keep it, with E frozen per gate type from the rehearsal as an algorithm constant. One rule for all cells either way. |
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
| P-3 | §8 | compute budget confirmed in rehearsal |
| P-4 | A.2 | bisection range and number of reads (14 in the feasibility study) |
| P-5 | A.3 | whether the dose(k) law uses more than the two points k = 1/4 and k = 1 |
| P-6 | B.1 | network depth (expected 5 R-cell layers) |
| P-7 | B.1 | deck SHA-256 |
| P-8 | B.2 | lesson schedule |
| P-9 | B.2 | order of the 16 test patterns |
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
| P-23 | §5a, C.9 | self-trim arm's per-seed success rate on the five-layer network, from the rehearsal |
| P-24 | A | the feasibility study's branch |
| P-25 | A.3 | measurability criterion for single-port crossings |
| P-26 | D.1, D.4 | η_K3, the replayed trim write's error under one round's noise |
| P-27 | D.4 | the negligibility criterion for η_K3 (fallback) |

## Review notes

Resolved by the owner's decisions and removed: the trim fixed before the seal (now A.7), the McNemar reading (now in
§5), the interruptions (now C.8), the target under the skip rule (now A.5), the noise seeds of the calibration (now
C.6), the feasibility study (procedure now in A.2–A.4). Still open or new:

1. **"Before the freeze" vs. a rehearsal on the frozen code.** The order is now freeze → rehearsal → completed text →
   OSF → announce → draw. Decisions that depend on the rehearsal (single-port crossings, the η_K3 option, E under
   D-4 (b), every measured constant) cannot be taken before the code freeze. The draft resolves this with switches and
   parameter files held by the frozen code, set in the completed text before its OSF timestamp, and a check (C.10)
   that the completed text differs from the frozen one only there. Please confirm that "before the freeze" means
   "before the OSF timestamp of the completed text".
2. **"Acquired their margin" when a write is skipped.** A cell whose computed shift is below τ_min receives no write.
   The report counts skipped writes per network.
3. **Guarded and native units.** The guarded conditions are in the Lean cell's integer scale, the native one in ln
   units, the controller works in steps. One stated conversion is needed (P-14).
4. **The centred target and the guarded exact bound.** At T = (step − τ_min)/2 the guarded condition is
   `2(E + ε) + τ < D` (strict), one unit stronger than `skip_room_iff`'s exact bound at T = E + 1 + ε. The native
   bound is exact at the chosen target. Stated in D.2.
5. **Both cells, one group write.** The equal split cannot use the greedy split; some cells will fail a single-port
   silent clause after the trim (`both_silent_split_iff`). These are failures of the self-trim arm (A.6).
6. **The native model has no closed write gate**, so the sham trim and the probe reads rely on the circuit's gate; the
   rehearsal checks that a closed-gate read writes nothing (D.3).
7. **The interpolation.** s* assumes ln(crossing) is locally linear in the write count over the last step; the
   rehearsal measures its error (ε_interp). The dose(k) law's error enters u directly, not multiplied by steps.
8. **The rehearsal's success-rate estimate (P-23)** comes from few seeds; its uncertainty should be printed beside
   the P(60 / 60) figure.
9. **Mandatory rerun and lost files.** A platform restart in v6 restored machines from a snapshot and lost local
   files. "Both attempts published" may then mean the first attempt's status alone; C.8 publishes what exists.
10. **OSF registration** is an external publication; registering may require an account name, in tension with "no
    names" in the files. The text records only the registration identifier and time.
11. **D4.** v6's assumed bound was exceeded (0.005847 > 0.005); v7 needs its own sealed value (P-11).
12. **Secondary C.4.1 and arrival windows.** "Conforms to the K0 seal" includes the arrival windows sealed at K0,
    applied to the noisy rounds as v6 did. Confirm this is intended.
