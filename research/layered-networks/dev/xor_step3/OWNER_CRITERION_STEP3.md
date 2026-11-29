# XOR step 3: the owner's criterion

The owner's personal decision rule for what comes after step 3. Written on 2026-11-29 after the calibrations and with knowledge of the per-range prediction totals, before any replay. It is not part of PLAN_STEP3.md, which stays descriptive with no success criterion.

## (i) The owner's text, written 2026-11-29T09:13:28Z (verbatim)

« Je relancerais une campagne en réseau si, sur les cellules neuves, aucune cellule ne présente d’erreur à 0,8 ou 1,6 µs, ni au point réseau de 2,0 µs, et si, parmi ces lectures, la règle prédit correctement un silence sur au moins deux cellules de graines différentes.

Je regarderai, pour chacune de ces plages, combien de cellules ont reçu un appel F, un appel s ou seulement des abstentions, et combien ont eu au moins une erreur. Si les silences confirmés viennent tous des écarts supérieurs à 2,0 µs, je poursuivrai les essais ciblés avant de relancer la campagne, même si les 466 annonces de silence de la plage élargie sont toutes justes. »

The owner's precisions, confirmed 2026-11-29T09:16:18Z:

- (a) The predictor is the frozen variant, on the 34 measurable cells, including the 4 non-K0 seeds.
- (b) An abstention is not an error.
- (c) The readings of 43683 c1_1 and 86904 c1_1 count, and the tally is also given without them.

## (ii) Reading adopted by the two auditors

- **The reference.** The all-cells tally (`reference_all_cells` in analyze_step3.py) is the REFERENCE. Every "without …" variant (`informative_without_…`) is information only and can neither rescue nor create a failure. There are three informative variants:
  - without 43683 c1_1;
  - without 43683 c1_1 and 86904 c1_1 (the owner's precision c);
  - without the cells whose zero control failed, computed from the control results. Only a control result "FAIL" excludes a cell from this variant. A cell whose control reading is missing stays flagged (PLAN §4) and stays in this variant.
- **43683 c1_1 stays in.** The tally with it is the reference; the tally without it is information only. The same applies to the K0 secondary.
- **Zero control as in PLAN §4.** A cell whose control fails stays in the reference tally and its errors count. The tally without it is informative.
- **Predictor and population.** The predictor is the frozen variant. The reference population is the 34 cells, non-K0 included, with the K0 table (26 cells) beside it.
- **Zone.** 0.8 and 1.6 µs of the main grid plus the two 2.0 µs complement schedules.
- **Error.** F called and s observed, or s called and F observed. Each port order counts separately. An abstention is not an error, and no call means no error. Latch delay does not enter.
- **Unverified readings.** A reading "issued, not verified" is neither right nor wrong. The criterion cannot be declared met while a zone call is unverified.

## (iii) What was known at that moment

The calibrations and the per-range prediction totals were known. No replay was known. From PREDICTION_STEP3.json:

- in the zone (0.8, 1.6, 2.0 µs), 204 readings: 164 F, 32 s, 8 abstentions;
- s calls on 8 cells of 7 seeds.
- At 0.8, 1.6 and 2.0 µs no cell receives both an F and an s call, because the two orders share one predicted margin. In the widened range one cell can count under both.
- Near-threshold calls in the zone: every variant call within 100 ns of its threshold, that is F with a predicted margin below 150 ns, or s above −250 ns. They are listed below whatever the outcome; analyze_step3.py reports each one with its observed symbol and observed margin.

  | seed | cell | reading | order | call | predicted margin (ns) | K0 |
  |---|---|---|---|---|---|---|
  | 43683 | c1_0 | main 0.8 µs | p1 ahead | F | +96.69 | yes |
  | 43683 | c1_0 | main 0.8 µs | p2 ahead | F | +96.69 | yes |
  | 84620 | c1_0 | main 1.6 µs | p1 ahead | s | −236.25 | no |
  | 84620 | c1_0 | main 1.6 µs | p2 ahead | s | −236.25 | no |
  | 88401 | c1_1 | complement 2.0 µs | p1 ahead | F | +63.55 | yes |
  | 88401 | c1_1 | complement 2.0 µs | p2 ahead | F | +63.55 | yes |

analyze_step3.py reports the owner's table per range (0.8 / 1.6 / 2.0 complement / widened 2.4–9.6) and the criterion's inputs:

- for the primary analysis (34 cells) and the K0 secondary (26 cells);
- for the reference (all cells) and three informative variants: without 43683 c1_1; without 43683 c1_1 and 86904 c1_1; without the cells whose zero control failed.

It only describes. The decision is the owner's.
