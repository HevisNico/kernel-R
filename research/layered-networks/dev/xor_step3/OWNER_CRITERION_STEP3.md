# XOR step 3: the owner's criterion

The owner's personal decision rule for what comes after step 3. Written on 2026-11-29 after the calibrations and with knowledge of the per-range prediction totals, before any replay. It is not part of PLAN_STEP3.md, which stays descriptive with no success criterion.

## The owner's text (verbatim)

« Je relancerais une campagne en réseau si, sur les cellules neuves, aucune cellule ne présente d'erreur à 0,8 ou 1,6 µs, ni au point réseau de 2,0 µs, et si, parmi ces lectures, la règle prédit correctement un silence sur au moins deux cellules de graines différentes.

Je regarderai, pour chacune de ces plages, combien de cellules ont reçu un appel F, un appel s ou seulement des abstentions, et combien ont eu au moins une erreur. Si les silences confirmés viennent tous des écarts supérieurs à 2,0 µs, je poursuivrai les essais ciblés avant de relancer la campagne, même si les 466 annonces de silence de la plage élargie sont toutes justes. »

## The owner's precisions (confirmed 2026-11-29T09:16:18Z)

- (a) The predictor is the frozen variant, on the 34 measurable cells, including the 4 non-K0 seeds.
- (b) An abstention is not an error.
- (c) The readings of 43683 c1_1 and 86904 c1_1 count, and the tally is also given without them.

## The expectation known at the seal (PREDICTION_STEP3.json)

- In the zone (0.8, 1.6, 2.0 µs), 204 readings: 164 F, 32 s, 8 abstentions.
- s calls on 8 cells of 7 seeds.

analyze_step3.py reports the owner's table per range (0.8 / 1.6 / 2.0 complement / widened 2.4–9.6) and the criterion's inputs, with all cells and without 43683 c1_1 and 86904 c1_1. It only describes; the decision is the owner's.
