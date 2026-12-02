# Campaign v7 draft: open decisions, placeholders and review notes

Working list for the draft preregistration. It is not part of the text to be frozen; it is removed or emptied at the
freeze.

## Open decisions

| Id | Where | Question |
|---|---|---|
| D-1 | B.5, §3 | Keep XOR3 alone as a reference group (two arms, same controller)? |
| D-2 | A.6 | How the trim reaches the network runs: sealed commands replayed at the preset in every run (proposed), the trimmed state carried, or a fresh calibration per run. |
| D-3 | A.4, §2 | The target: skip-rule optimum (guarded `E + 1 + ε`, native `(d − τ)/2`), plain centre, or `trainError + 1 + ε`. |
| D-4 | A.4 | Adopt the maxWrites target variant before the freeze, or not. |
| D-5 | C.2, C.8 | Interruptions: never rerun (v6), or one deterministic rerun of a platform interruption. |
| D-6 | A.2 | Both cells: group crossing only, or also single-port crossings. |
| D-7 | C.6 | Noise during the calibration and trim sessions: none, or a dedicated noise seed (which then joins the exclusion test). |
| D-8 | D.1 | What "per group" means for ε and τ_min: per gate type, per layer, or per training group. |
| D-9 | D.2 | Which guarded condition applies to both cells trimmed by one group write (rounding adds one unit). |
| D-10 | E.2 | A fixed drand round number in the frozen text, or the announce-commit rule of the combined campaign. |

## Placeholders

| Id | Where | Value needed |
|---|---|---|
| P-1 (a–f) | D.1, §8 | ε and its components; the combination rule |
| P-2 | D.1, §8 | τ_min |
| P-3 | §8 | compute budget confirmed in rehearsal |
| P-4 | A.2 | bisection range and number of steps |
| P-5 | A.2 | number of nominal writes in the dose measurement |
| P-6 | B.1 | network depth (expected 5 R-cell layers) |
| P-7 | B.1 | deck SHA-256 |
| P-8 | B.2 | lesson schedule |
| P-9 | B.2 | order of the 16 test patterns |
| P-10 | B.3 | arrival windows or the derived timing condition |
| P-11 | C.7 | sealed D4 bound |
| P-12 | C.9 | rehearsal seeds: number and source |
| P-13 | C.9 | rehearsal criteria |
| P-14 | D.2 | unit conversion between guarded scores and ln units |
| P-15 | E.1 | OSF registration identifier and time |
| P-16 | E.2 | drand round number |
| P-17 | E.2 | minimum margin between OSF time and round time |
| P-18 | E.2 | range of noise seeds 10 S + j in the exclusion test |
| P-19 | E.2 | split of seeds and arms over machines |
| P-20 | E.4 | the rerun command |
| P-21 | E.5 | exclusion file name and count |
| P-22 | E.5 | instances added to the exclusion list later |

## Review notes: points found contradictory or under-specified in the decisions

1. **Calibration in each run vs. a sealed trajectory.** The trained word depends on the measured crossing: the
   self-trimmed stop `(ĉ − T)/D + 1` can change by one when `ĉ` moves across a multiple of D. A trajectory "announced
   before the first network run" therefore needs the trim to be fixed before the seal (D-2). A fresh calibration in
   each noisy round would make the sealed word depend on that round's noise.
2. **The primary comparison is largely fixed by the room rule.** "Unpredictable counts as failure" means the control
   arm fails wherever it has no room at K3. In v6, only 6 of 69 XOR3 networks (two both cells, three layers) had room
   at K3; a five-layer network with more cells will have fewer. The McNemar test will then be significant almost
   by construction, and the informative comparison is the secondary one (does the trim harm where both arms are
   sealed). The text says this; the owner may want it stated more prominently or a different primary.
3. **60 / 60 and interruptions.** v6 lost 4 of 168 instances at K0 and 2 at K3 to a platform restart. With two arms
   and four runs each per seed, one interruption makes "each of the N" impossible under the "never rerun" rule. D-5
   decides whether a deterministic rerun is allowed.
4. **"Their own reads and writes" vs. an external controller.** The reads and writes are the cell's own; the
   computation is not. The claim's wording should be read with section 2; the text says so in §1.
5. **"Acquired their margin" when a write is skipped.** A cell whose computed shift is below τ_min receives no write:
   its margin was not acquired by a write. The report should count skipped writes per network.
6. **The dose estimate is not exact.** The theorems take the step D exactly; the controller estimates it (`d̂`), and
   its error enters `t` multiplied by the number of whole steps in `ĉ − T`. It must be in ε (D.1, ε_dose) or bounded
   separately.
7. **Guarded and native units.** `2(E + ε) + τ ≤ D` is in the guarded integer scale of the Lean cell record; the
   native bound is in ln units. A stated conversion is needed (P-14).
8. **"Centre of the window" under the skip rule.** With skip, the phase lies in `[T − ε, T + ε + τ]`; the centred
   target is then `(d − τ)/2`, not `d/2`. Which "centre" is meant is D-3.
9. **Both cells, one group write.** The equal split cannot use the greedy split; some cells will fail a single-port
   silent clause after the trim (`both_silent_split_iff`). These are counted as failures of the self-trim arm (A.5).
10. **The native model has no closed write gate**, so the sham trim and the probe reads rely on the circuit's gate,
    not on a theorem; the rehearsal checks that a closed-gate read writes nothing (D.3).
11. **Noise seeds of the calibration.** If the calibration and trim sessions run under noise, they need seeds that
    do not collide with 10 S + 0..3 (D-7, P-18).
12. **Secondary outcome selects on a post-treatment variable**, so it can only be descriptive (C.4).
13. **The feasibility study** that defines the procedure is not on any branch this draft could read; Appendix A
    follows the decisions' text, and its constants are placeholders.
14. **OSF registration** is an external publication; registering may require an account name, in tension with "no
    names" in the files. The text records only the registration identifier and time.
15. **D4.** v6's assumed bound was exceeded (0.005847 > 0.005); v7 needs its own sealed value (P-11).
