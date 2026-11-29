# v5 cases

99 black-box cases for the campaign v5 rules (sections A to N of the specification), one JSON file each.
They are synthetic: real records were read only for their format. Every expected value was written by hand; the
arithmetic is below and in each line. ADAPTER.md gives the input and output fields.

## Conventions and arithmetic

- **Slots.** In every `instance` case, slot k has T = 100100 + 440000·k. Slots 0 to 3 are lessons (fewer layer-1 reads
  where a case says so), slots 4 and 5 are one-port tests (arrivals [T+2400, null] and [null, T+2400], no latch),
  slot 6 is the two-port test. Every lesson slot also holds a layer-2 one-port read that is off-schedule and has an
  emission without a latch: it must be ignored.
- **Margins.** A read written "F m" has arrivals [T+2400, T+2400], latch = T + 22400 − m, emission = latch + 300. So
  margin = min(arrivals) + 20000 − latch = (T + 2400) + 20000 − (T + 22400 − m) = m. A read written "s" has both
  arrivals at T+2400 and latch = emission = null.
- **Baseline** (A00, and every case that does not change it): c1_0 = s, s, F 2000, F 1900, test F 1800 → first 2000,
  lesson min 1900, overall min 1800. c1_1 = s, s, F 2500, F 2400, test F 2300 → 2500, 2400, 2300.
  Inverters: n0 emit 51/100 → L = 0.51 × 20000 = 10200; n1 emit 107/200 → L = 10700.
- **Grid.** arrival_rel(x) = 400 · ceil((x + 2400)/400). The steps that matter: x in (10000, 10400] → 12800 (sep 1.6);
  (10400, 10800] → 13200 (sep 2.0); (10800, 11200] → 13600 (sep 2.4); (9600, 10000] → 12400 (sep 1.2).
  - Baseline n1 (→ c1_0): L − 50 = 10650 → 13050/400 = 32.625 → 33 → 13200; L + 50 = 10750 → 32.875 → 33 → 13200.
    Range {13200}, sep 2.0.
  - Baseline n0 (→ c1_1): 10150 → 31.375 → 32 → 12800; 10250 → 31.625 → 32 → 12800. Range {12800}, sep 1.6.
- **Letter rule.** e = m − 500·sep − K·sep², K = 22.362415809996453.
  - sep 1.6: 500·1.6 + K·2.56 = 800 + 57.2477844736 = 857.2477844736. F iff m ≥ 907.25; s iff m ≤ 707.25.
  - sep 2.0: 1000 + K·4 = 1089.4496632400. F iff m ≥ 1139.45; s iff m ≤ 939.45.
  - sep 2.4: 1200 + K·5.76 = 1328.8075150656. F iff m ≥ 1378.81; s iff m ≤ 1178.81.
  - sep 1.2: 600 + K·1.44 = 632.2018787664.
  - The baseline gives e = 1800 − 1089.4497 = 710.55 (c1_0, 2.0) and 2300 − 857.2478 = 1442.75 (c1_1, 1.6): F, F.
    The announced words equal the D words.

## A finding: clause C cannot fire on an eligible instance

- The timing bound keeps L ≤ 10750, so L + 50 ≤ 10800 and arrival_rel(L + 50) ≤ 13200: every eligible separation is
  ≤ 2.0 µs. Sep 2.4 and the uncovered > 2.4 never occur once B holds.
- The margin clause keeps m ≥ 1580, and at sep ≤ 2.0, e ≥ 1580 − 1089.4497 = 490.55 > 50.
- So every F position of an instance that passes A and B is announced F, at every separation of its range. The
  abstention and "different answers" branches of C are reachable only when the rule is evaluated as a function. They
  are tested in the `letter` suite (C01 to C11), not end to end. B11 shows the one end-to-end way to reach sep 2.8: an
  instance already ineligible by the timing bound.

## Interpretations the cases rely on

- **A12_need3_fourth_read_judged_pass**: 'need = 3' is read as the round index of the first F (as in fit.py): three s, then the F at the 4th lesson read.
- **A16_one_port_s_after_F_not_abnormal**: A one-port lesson read without a latch is not a 'two-port s read', so it cannot make the word abnormal. The 1/0/0 word is set to 'ssF'; the announced word is not asserted.
- **A17_test_two_port_s_after_lesson_F**: Reads 'in slot order within the lesson' literally: a two-port s in a TEST slot after lesson F reads is not an abnormal word.
- **B10_sep_1_2_covered**: Spec C says only separations > 2.4 us are uncovered, so 1.2 us is taken as covered by the frozen formula.
- **C03_s_boundary_1_6**: All separations give s: the announced letter is taken to be s (the spec only says F needs unanimity; this branch is unreachable for an eligible cell, m >= 1580).
- **D05_direct_port_off**: The direct port's sealed range is taken to be {11200}.
- **E03_report_counts_and_K0_verdict**: 'Distinct seed' is read as the instance seed; here all seeds differ, so the distinct-seed counts equal the instance counts.
- **F05_undocumented_failure_blocks**: A final status counts as documented only with a non-empty cause.
- **G03_free_equal_soft_margin**: 'Below' is strict.
- **G05_free_equal_hard_floor**: 'Below' is strict.
- **H07_fixed_order_target**: 'The first machine that has finished its batch, in a fixed order' is read as: the first machine in the fixed order among those finished, not the earliest to finish.
- **J02_premise_violated_in_measures**: The observed letters of a premise-violated instance count as verified in the measures.
- **L03_probe_refuses_without_cap**: 'Bounded (cap given)' is read as: a probe without a cap refuses.
- **N01_failed_machine_keeps_denominator**: A network with issued letters and none verified is 'incompletely verified' (every verified letter, vacuously, is correct). Networks without a prediction are split by cause like the reads.
- **K10_stopped_by_own_check_out_of_range**: 'Listed at the top of the published results' is read as: the premise-violated instances come first in the returned `published` list.

## The cases

### instance (A, B, C, D: XOR3 eligibility, timing, announced words, bound (b)): 37 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| A00_baseline_eligible | A,B,C | Baseline: both cells ssFF, all margins >= 1800, timing in bound. |
| A01_margin_1580_passes | A | c1_0 lesson F margins 1580, 1700; test F 1650: minimum 1580 is inclusive, eligible. |
| A02_margin_1579_fails | A | c1_0 lesson F margins 1579, 1700; test F 1650: minimum 1579 < 1580, ineligible. |
| A03_straddle_first_above_second_below | A | c1_0 first F 1600 (passes alone), second F 1579: the clause is on the minimum, ineligible. |
| A04_test_slot_F_below | A | c1_1 lesson F 1900, 1800 but its two-port test F is 1500: test reads are kept, ineligible. |
| A05_off_schedule_F_read | A | c1_0 4th lesson F read arrives [T+2400, T+2800]: not measurable, ineligible. |
| A06_off_schedule_s_read | A | c1_0 1st lesson read is s but arrives [T+2000, T+2000]: every kept read (s included) must be on schedule, ineligible. |
| A07_off_schedule_one_port_ignored | A | Off-schedule and mismatched reads that are NOT kept are ignored: a one-port layer-1 test read with arrival T+3000 and a latch without emission; layer-2 reads; a scan slot with an off-schedule layer-1 read. Eligible. |
| A08_emission_without_latch | A | c1_0 3rd lesson read has emission but latch null: not measurable, ineligible. |
| A09_latch_without_emission | A | c1_1 4th lesson read has latch but emission null: not measurable, ineligible. |
| A10_no_F | A | c1_0 word ssss, test two-port read also s: no two-port F read, ineligible. |
| A11_sFF_word | A | c1_0 word sFF (three lesson reads; the 4th lesson slot has no c1_0 read): F 1700, 1650, test F 1600: eligible. |
| A12_need3_fourth_read_judged_pass | A | c1_0 need = 3, word sssF: the only lesson F is the 4th read (1590), test F 1600: eligible; first = lesson min = overall = 1590. *(interpretation)* |
| A13_need1_fourth_read_judged_fail | A | c1_0 need = 1, word sFFF: F 2000, 2000, then the 4th read 1579: the 4th read is judged, ineligible. |
| A14_abnormal_word_sFsF | A | c1_1 word sFsF: a two-port s after a two-port F within the lesson. Margins all >= 2000, still ineligible, flagged loudly. |
| A15_abnormal_word_FFs_trailing | A | c1_0 word sFFs: the trailing two-port s after F is abnormal although the minimum margin (1900) passes. |
| A16_one_port_s_after_F_not_abnormal | A | c1_0 lesson reads s, s, F 2000, then a ONE-port read without latch: not a two-port s, not abnormal, not kept. Kept F: 2000 and test 1800: eligible. *(interpretation)* |
| A17_test_two_port_s_after_lesson_F | A | c1_0 lessons ssFF fine, but its two-port TEST read is s. Abnormal word is defined within the lesson, so not abnormal; kept F: 2000, 1900: eligible. *(interpretation)* |
| A18_eligible_K0_false | A | Both cells and timing fine but inverter_gate K0 is false: XOR3 ineligible. |
| A19_both_cells_fail_independently | A | c1_0 straddles (1600 then 1579) and c1_1 is off-schedule: both reasons reported. |
| B01_L_10750_in | B,C | n1 emit 43/80 -> L = 10750 exactly: L + 50 = 10800 is not > 10800, in. c1_0 range {13200}, sep 2.0. |
| B02_L_10750_plus_eps_out | B | n1 emit 1075001/2000000 -> L = 10750.01 > 10750: timing bound fails, ineligible. |
| B03_n0_out_n1_in | B | n0 emit 1075001/2000000 (L = 10750.01), n1 fine: the bound applies to every inverter, ineligible. |
| B04_mapping_n1_c1_0_n0_c1_1 | B,C | n0 L = 10200 -> {12800}; n1 L = 10700 -> {13200}. n1 feeds c1_0 and n0 feeds c1_1 (a swap gives the wrong ranges). |
| B05_L_on_grid_step | B,C | n1 L = 10400 (emit 13/25), L itself on a grid step: range {arrival_rel(10350), arrival_rel(10450)} = {12800, 13200}; seps 1.6, 2.0; m 1800 gives F at both. |
| B06_L_plus_guard_exactly_on_step | B,C | n1 L = 10350 (emit 207/400): L + 50 = 10400, exactly on a step, maps to 12800 (inclusive). Range {12800}. |
| B07_two_instant_just_above_step_unrounded | B,C | n1 L = 10350.2 (emit 51751/100000): L + 50 = 10400.2 just above a step -> 13200; L - 50 -> 12800. Range {12800, 13200}. Rounding L to 10350 would wrongly give {12800}. |
| B08_two_instant_just_below_step_unrounded | B,C | n1 L = 10449.6 (emit 6531/12500): L - 50 = 10399.6 just below a step -> 12800; L + 50 = 10499.6 -> 13200. Range {12800, 13200}. |
| B09_single_instant_just_above_step_unrounded | B,C | n1 L = 10450.4 (emit 13063/25000): L - 50 = 10400.4 just above a step -> 13200; L + 50 = 10500.4 -> 13200. Range {13200}. Rounding L to 10450 would wrongly give {12800, 13200}. |
| B10_sep_1_2_covered | B,C | n0 L = 9800 (emit 49/100): range {12400}, sep 1.2 for c1_1. e = 2300 - 600 - K*1.44 = 1667.80 -> F. Eligible. *(interpretation)* |
| B11_out_of_bound_range_reaches_uncovered | B | n1 L = 11160 (emit 279/500): out of bound, ineligible. (Its range would be {13600, 14000}, reaching the uncovered 2.8 us; only the timing reason is required.) |
| D01_all_in_range_held | D | Baseline ranges (c1_0 {13200}, c1_1 {12800}); all observed arrivals in range, words equal: held. |
| D02_out_of_range_correct_symbol | D | c1_0 read 2 inverter arrival observed at 12800 (c1_1's range, not c1_0's {13200}); words all correct. Premise violated, not counted, still published. |
| D03_in_range_divergent_refuted | D | All arrivals in range, observed c1_0 word sssFF against announced ssFF: refuted (counted). |
| D04_out_of_range_and_divergent | D | c1_1 read 3 inverter arrival 13200 (out of {12800}) AND c1_1 word diverges: bound (b) is judged before letters -> premise violated, NOT refuted. |
| D05_direct_port_off | D | c1_0 read 1 direct-port arrival 11600 instead of 11200, inverter in range: premise violated. *(interpretation)* |
| D06_two_instant_range_both_used | D | n1 L = 10400 -> c1_0 range {12800, 13200}; observed 12800 and 13200 on different reads: all in range, held. |

### grid (B): 5 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| B12_grid_zero | B | x = 0: (0+2400)/400 = 6 exactly -> 2400. |
| B13_grid_on_step | B | x = 10400: 12800/400 = 32 exactly -> 12800 (inclusive). |
| B14_grid_just_above_step | B | x = 10400.2: 12800.2/400 = 32.0005 -> ceil 33 -> 13200. |
| B15_grid_just_below_step | B | x = 10399.6: 12799.6/400 = 31.999 -> 32 -> 12800. |
| B16_grid_high | B | x = 11210: 13610/400 = 34.025 -> 35 -> 14000. |

### letter (C, the rule as a function): 11 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| C01_F_boundary_1_6 | C | sep 1.6: m 908 -> e = 50.752 -> F. |
| C02_abstain_just_below_F_1_6 | C | sep 1.6: m 907 -> e = 49.752 -> abstain. |
| C03_s_boundary_1_6 | C | sep 1.6: m 707 -> e = -150.248 -> s (unanimous s). *(interpretation)* |
| C04_abstain_just_above_s_1_6 | C | sep 1.6: m 708 -> e = -149.248 -> abstain. |
| C05_F_boundary_2_0 | C | sep 2.0: m 1140 -> e = 50.550 -> F; m 1139 would abstain. |
| C06_F_boundary_2_4 | C | sep 2.4: m 1379 -> e = 50.192 -> F. |
| C07_abstain_just_below_F_2_4 | C | sep 2.4: m 1378 -> e = 49.192 -> abstain. |
| C08_range_spans_F_and_abstain | C | seps {1.6, 2.0}, m 1000: F at 1.6 (142.75), abstain at 2.0 (-89.45): different answers -> abstain. |
| C09_range_spans_abstain_and_s | C | seps {1.6, 2.0}, m 800: abstain at 1.6 (-57.25), s at 2.0 (-289.45) -> abstain. |
| C10_uncovered_sep_2_8 | C | seps {2.4, 2.8}, m 100000: F at 2.4, 2.8 is not covered -> abstain. |
| C11_two_F | C | seps {1.6, 2.0}, m 1580 (the smallest eligible margin): F at both (722.75, 490.55) -> F. |

### noise (E): 3 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| E01_designation_independent_of_N0 | E | Seal designates every eligible instance for N1-N3: XOR3_A (N0 diverges), NOT1_B (eligible_K0, N0 failed to finish), XOR3_C (N0 premise violated). ANDOR3_D (eligible_K0 false) and XOR3_E (frozen ineligible) are not designated. |
| E02_sealed_ranges_reused | E | N2 of XOR3_A reports a noisy inverter emit giving L = 10300 (range {12800} if recomputed), observed c1_0 inverter 13200: compared against the SEALED range {13200}, held. N3 observed 12800 for c1_0: out of the sealed range. |
| E03_report_counts_and_K0_verdict | E | Three eligible instances. N1: XOR3_A diverges. N2: NOT1_B fails to start (session lost). N3: ANDOR3_C fails to finish (timeout). Counts designated/finished/compared per round with N0 alongside; failed rounds stay in the report with their cause; official verdict is N0 (K0) only. *(interpretation)* |

### launch (F): 7 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| F01_noisy_wait_own_N0 | F | K01: XOR3_1 D and N0 done, but NOT1_2's N0 still running on K01: no noisy round of K01 starts. |
| F02_dup_first_on_cores | F | K01's own D/N0 are final (one failed with documented cause). A pending duplicate from K02 does not block the noisy rounds but takes the cores first: 2 free cores -> the duplicate and one noisy round. Each 'before' pair binds only if its noisy round is started; whichever noisy round starts, the duplicate starts no later. |
| F03_running_dup_not_blocking | F | K01's own steps all done; a duplicate from K03 is still RUNNING on K01: the noisy rounds start anyway. |
| F04_other_machine_not_blocking | F | Ordering is per machine: K02's N0 still running does not block K01's noisy rounds. |
| F05_undocumented_failure_blocks | F | K01's N0 is 'failed' with no cause: not a documented final status, so the noisy rounds do not start. *(interpretation)* |
| F06_xor3_cap_two_in_flight | F | Two XOR3 instances already in flight (D running): the third XOR3's D does not start; NOT1's D does. |
| F07_xor3_cap_one_slot_left | F | One XOR3 in flight, two XOR3 D pending, 4 free cores: exactly one more XOR3 starts. |

### disk (G): 6 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| G01_batch_peak_equal_limit | G | Peak 80 = allowance 100 - 20: not exceeding, the batch starts; free 60 >= soft margin 45: everything starts. |
| G02_batch_peak_over_limit | G | Peak 80.5 > 100 - 20: the batch is refused, nothing starts, nothing is deleted. |
| G03_free_equal_soft_margin | G | Soft margin 20 + 25 = 45; free 45 is not below it: everything starts. *(interpretation)* |
| G04_free_below_soft_margin | G | Free 44 < 45: noisy rounds deferred; N0 and the duplicate start. |
| G05_free_equal_hard_floor | G | Free 20 is not below 20: still the soft zone, noisy deferred, N0 and duplicate start. *(interpretation)* |
| G06_free_below_hard_floor | G | Free 19.5 < 20: nothing starts. Every N0 candidate, own and duplicate, becomes held_for_disk with its cause; the noisy rounds are deferred_for_disk with their cause; nothing deleted. |

### seed_move (H): 9 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| H01_not_a_check_time | H | t = 45 min is not a check time (every 30 min): no move although K02's session is lost. |
| H02_session_lost_move | H | t = 60, K02 session lost. Seed 81 untouched -> moves to K01 (the only finished machine). Seed 82 has its deck started, seed 83 a status entry: neither moves. Move published before its first run. |
| H03_progress_trigger | H | t = 90, K02 progress 4; other machines 10, 10, 12 -> median 10, half 5; 4 < 5 triggers. Seed 84 moves to K04 (finished). |
| H04_progress_exactly_half_no_trigger | H | Same as H03 but K02 progress 5 = half the median: not below, no trigger, no move. |
| H05_moved_once_never_again | H | Seed 85 was already moved once (to K03); K03 now loses its session: it does not move again. |
| H06_no_finished_machine | H | K02 session lost, seed 86 untouched, but no machine has finished its batch: no move. |
| H07_fixed_order_target | H | Two finished machines: K03 finished at 20 min, K01 at 50 min. Target is the first in the fixed order K01..K04: K01. *(interpretation)* |
| H08_status_entry_never_moves | H | Seed 88 has nothing started but one status entry (N0 held_for_disk): it never moves, even with K02 lost and K01 finished. |
| H09_inverters_started_no_move | H | Seed 89 has its inverters started (deck not): part of the chain started, it does not move. |

### duplicate (I): 3 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| I01_dup_after_branch_advanced | I | Seal introduced at C1; the branch advanced to C3 before the duplicate fetched it. Content equal and the introducing commit (C1, not the tip C3) equal the original log: equal. |
| I02_seal_content_changed | I | A later commit rewrote the seal file (sha b...): the duplicate fetches b... at the tip: not equal (seal content). |
| I03_commit_field_still_compared | I | The original log records commit C2 although the seal was introduced at C1: the commit field is compared, not equal. |

## Additions J to N

- **Measures arithmetic.** Every measures instance has 10 targeted reads: per cell, 4 lesson reads (sealed s, s, F, F)
  and the two-port test (F). So each sealed eligible instance issues 10 letters: F 6, s 4.
- Not targeted: the 2 one-port tests per cell, the 4 layer-2 reads and the 1 scan read.

### measures (J, M, N): 4 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| J01_s_letters_counted_headline_F_s | J,M,N | XOR3_A all correct; XOR3_E eligible with one sealed s (c1_0/L0) observed F; XOR3_D ineligible. Targeted reads = 10 per instance (4 lesson + 1 two-port test per cell; one-port tests, layer 2 and scan excluded). Issued 20 = F 12 + s 8. Coverage 20/30. Accuracy all 19/20, F 12/12, s 7/8. Networks with a prediction 2: agreeing 1 (A), disagreeing 1 (E); all-abstention 1 (D). |
| J02_premise_violated_in_measures | J,K | XOR3_P eligible, sealed, its N0 c1_0 read 2 inverter arrival at 12800 is outside its range; all letters observed correct. It appears in the measures with its observed time and symbols: issued 20, verified 20, correct 20 (A + P). *(interpretation)* |
| M01_three_agreement_categories | J,M | XOR3_A all verified correct -> AGREEING. XOR3_B c1_0/L2 (F) observed s and c1_1/T6 unverified -> DISAGREEING (one verified wrong wins). XOR3_C c1_1/T6 unverified, rest correct -> INCOMPLETELY VERIFIED. XOR3_D ineligible. Issued 30 = F 18 + s 12; coverage 30/40. Verified 10 + 9 + 9 = 28, correct 10 + 8 + 9 = 27. F verified 6 + 5 + 5 = 16, correct 6 + 4 + 5 = 15. s 12/12. Unverified 2 (both F). |
| N01_failed_machine_keeps_denominator | N,J,M | Machine K02 failed. XOR3_F (K02) failed before its seal: no prediction, cause failure, its 10 planned reads stay in the denominator. XOR3_G (K02) was sealed (10 issued) but N0 never produced a trace: all 10 unverified. XOR3_A (K01) all correct; XOR3_D ineligible. Coverage (10 + 10)/40. Causes: abstention by the rule 10 (D), failure 10 (F). Accuracy 10/10. Unverified 10 = F 6 + s 4. G has no verified letter and 10 unverified -> incompletely verified. *(interpretation)* |

### verdict (K): 11 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| K01_xor3_20_counted_held | K | XOR3: 20 counted held; also 3 premise violated, 2 ineligible, 1 N0 failed to finish. Counted = 20 >= 20: held. |
| K02_xor3_19_counted_below | K | XOR3: 19 counted held plus 5 premise violated (they would make 24): counted 19 < 20, below threshold. |
| K03_one_refutation_prevails | K | XOR3: 24 counted held and 1 counted refuted: refuted, whatever the count. |
| K04_refutation_below_threshold | K | XOR3: a single counted instance, refuted: refuted (a refutation does not need the threshold). |
| K05_uncounted_refutations_ignored | K | XOR3: 20 counted held; a premise-violated instance with a divergent symbol and an ineligible one that diverged: neither counts. Held. |
| K06_thresholds_per_tag | K | NOT1 30 held -> held (>= 30); ANDOR3 19 held -> below threshold (< 20). Separately counted per tag. |
| K07_thresholds_edges | K | NOT1 29 held -> below threshold; ANDOR3 20 held -> held. |
| K08_N0_failed_not_counted | K | XOR3: 19 counted held and 1 eligible instance whose N0 failed to start: counted 19, below threshold; the failed one is excluded. |
| K09_stopped_by_own_check_refutes | K | XOR3: 20 counted held, plus XOR3_s00, K0-eligible, every recorded arrival inside its sealed range, whose N0 was stopped by its own check because of what the circuit did. A stopped run is a completed comparison: XOR3_s00 is counted and refuted, so the group is refuted. Counted 21 = 20 held + 1 refuted. |
| K10_stopped_by_own_check_out_of_range | K | Same as K09, but one of XOR3_s00's recorded arrivals is outside its sealed range: premise violated, not counted, listed first in the published results. The group stays held: counted 20 >= 20, no refutation. *(interpretation)* |
| K11_crash_or_timeout_not_completed | K | Contrast to K09: XOR3_c00's N0 was interrupted by a simulator crash and XOR3_t00's by a timeout. Neither is a completed comparison: not counted, excluded as N0_not_finished with its cause. 20 counted held: held. |

### probe (L): 3 cases

| Case | Spec | What it checks, with the arithmetic |
|---|---|---|
| L01_probe_refuses_without_flag | L | No test-session flag: the probe refuses and writes nothing. |
| L02_probe_bounded_by_cap | L | Flag set, cap 30 GB, 100 GB free: the probe runs and never writes more than 30 GB. |
| L03_probe_refuses_without_cap | L | Flag set but no cap given: the probe refuses. *(interpretation)* |

