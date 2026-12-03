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
| D-11 | §1, §4, §5, C.3, E.2 | **Decided**: N = 60 paired seeds (self-trim and sham arms on the same seed, same mismatch and noise). |
| D-12 | §4, C.1, C.6 | **Decided**: each arm N0 + three noisy rounds N1–N3, as in v6. |
| D-13 | §4, C.9 | **OPEN, to be verified in the rehearsal**: 2×2-thread scheduling (two 2-thread runs side by side), only if the rehearsal shows it byte-identical. |

## Placeholders

| Id | Where | Value needed |
|---|---|---|
| P-1 (a–f) | D.1, §8 | ε and its components; the combination rule |
| P-2 | D.1, §8 | τ_min |
| P-3 | §4, §8 | compute budget: estimated about 4 000 machine-hours, about 5 days on 20 machines with 2×2 scheduling; confirm in rehearsal |
| P-4 | A.2 | bisection range and number of reads (14 in the feasibility study) |
| P-5 | A.3 | whether the dose(k) law uses more than the two points k = 1/4 and k = 1 |
| P-6 | — | retired (depth fixed: five R-cell layers) |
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
| P-23 | §5a, C.9 | self-trim arm's per-seed success rate on the five-layer network, from the rehearsal, with its uncertainty |
| P-24 | A | the feasibility study's branch |
| P-25 | A.3 | measurability criterion for single-port crossings |
| P-26 | D.1, D.4 | η_K3, the replayed trim write's error under one round's noise |
| P-27 | D.4 | the negligibility criterion for η_K3 (fallback) |
| P-28 | §3, B.1, §8 | DEEP5A: count of the 13 R cells by gate type, and the deck SHA-256 |
| P-29 | §5a, C.9 | rehearsal estimate of the share of cells (or seeds) with a stop above maxWrites at the centred target |
| P-30 | §3, B.1 | timing variant A or A′ (A default), decided from the design runs before the freeze; A′'s definition |
| P-31 | §8a | the rehearsal's measured costs, replacing the development figures |
| P-32 | §8a | cost of a noisy round |
| P-33 | §8a | cost of the calibration and trim sessions |
| P-34 | E.5 | how the v7 and crypto/PUF draws and exclusion lists are ordered |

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
8. **Per-cell rate.** With 13 trainable cells, p = 0.98 needs a per-cell failure rate q ≈ 0.16 % (p = 0.99:
   q ≈ 0.08 %), now stated in §5a.
9. **Timing variant A vs. the validated separation** (answered). 2.4 µs is the largest port separation at which the
   coincidence cell was validated, a maximum: A (2.0 µs on seed 56047) is inside it, A′ (3.2 µs) outside. Written in
   B.1; P-30 is still decided from the design runs.
10. **Budget and 2×2 scheduling** (the earlier note on one noisy round is dropped: three rounds are decided, so
    the v6 comparison is round for round). The 4 000 machine-hour estimate assumes 2×2-thread scheduling (D-13); if the
    rehearsal does not show it byte-identical, the duration estimate must be redone for 4-thread runs only.
