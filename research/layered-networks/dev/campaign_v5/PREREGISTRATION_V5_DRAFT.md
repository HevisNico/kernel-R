# Campaign v5: inverter cells and layered networks, preregistration (DRAFT 2)

**Status.** Development draft, 2026-11-29, for review. It is not frozen and not pushed. It is written and reviewed before the freeze. It becomes the preregistration when it is pushed alone, after the v5 freeze commit and after rehearsal 2, and before the v5 seed draw. Rehearsal 2 can fail in two different ways (§14):
- **A differing letter, cell bit or output on a counted instance, in any group, at K0 or at K3.** The chain is wrong somewhere. There is a new freeze and a new rehearsal, and nothing is pushed: not this file, and not this file minus one group.
- **"Not conclusive for XOR3"** (fewer than 8 counted eligible XOR3 instances after the complementary wave), or **"not conclusive for XOR3 under noise"** (fewer than 3 XOR3 K3 candidates after it, §14). Nothing is refuted. Whether to run another rehearsal, or a campaign on NOT1 and ANDOR3 alone, is decided then and recorded with its date. This file does not decide it in advance. A campaign whose verdict "all three groups together" is defined in §1 never silently becomes a two-group campaign: a two-group campaign needs its own text, frozen and pushed.

**How a file completed after the rehearsal stays honest.**
- The sha256 of this text as it stands before rehearsal 2 is recorded in FREEZE.txt at the freeze.
- The pushed file may differ from that text only in three places: §14 (the rehearsal's result), the values marked "fixed at the freeze", and the exact times of the decisions marked "≈".
- That diff is published with the file.

**Notation.**
- The decisions of the plan are quoted, marked "(decided …)", with their date and time in UTC.
  - A time marked "≈" is the decision log, to about 5 minutes. A time without "≈" is exact, from the session events. The exact times of the "≈" items will be set from the event log before the freeze.
- Numbers are marked [K] measured, [I] inferred or [G] estimated.
- "Fixed at the freeze" marks a value that only the freeze commit can give. It is written into FREEZE.txt and copied here before this file is pushed.

## 0. Relation to the previous preregistration

This document stands alone. The previous preregistration, research/layered-networks/PREDICTION.md at 321284af (sha256 17700ab7fa12d17b8bdaca60b2be805d1632ba0c795bf440abc39157adc42ab9), was withdrawn before its campaign's draw. Its sections are handled as follows. "Kept" means restated here, with only the v5 changes named.

| PREDICTION.md section | In v5 |
|---|---|
| §1 What is tested (three groups, one function each, mismatch draw, 27 °C, typical corner, the family design point) | kept, §1 |
| §2 The primary claim: stage D, the kernel as the last word, the inverter gate, sealing (a)–(c), the direct comparison | kept, §2, with the v5 seal fields, the XOR3 eligibility (§4) and the timing bounds (§5) |
| §2 "No prediction, no claim" | kept, §2 |
| §2 complementary analysis (can only flag, two versions of every count) | kept, §9 |
| §3 sizes from the yield lot | replaced, §3 (XOR3 53 under the v5 eligibility; what these sizes give at K3 declared, not used to size) |
| §4 "established" and its thresholds | replaced, §1 and §3 (K0: NOT1 30, ANDOR3 and XOR3 20; K3: 5 per group, as before) |
| §4 the K3 rows | kept, §1 and §3: K3 is an official level, counted apart from K0, on the instances with room_K3 (and, for XOR3, the v5 eligibility), with the v5 rule R1 per noisy round |
| §4 the P(not established) table | replaced, §3 |
| §5 machines, budget, fallback, moves of whole plans | replaced, §7 (the launcher; v5 moves no seed) and §11 |
| §5a noise, in one place | kept for the injected model and the noise seeds, §6; the selection rule is replaced |
| §6 controls U, S, duplicate | kept, §9 |
| §7 seeds, beacon, exclusion, template, FREEZE_PINS, blinding, data kept | kept, §10, with the v5 sizes, branches and pins |
| §8 premises, decisions, failure rules, D4, zero-noise identity, known limits | kept, §9 and §12, with the v5 premise (bound (b)) and the v5 known limits |
| §9 order of steps | replaced, §13 |

## 1. What is tested, and the verdict

- **The groups.** Three drawn groups, one function each. Every instance is an independent SKY130 mismatch draw (setseed S on the whole deck), at 27 °C, typical corner, at the family design point:
  - G1 NOT1, y = ¬x;
  - G2 ANDOR3, (x0 ∧ x1) ∨ x2;
  - G3 XOR3, y = x0 ⊕ x1.
- **Two official levels, K0 and K3, counted separately** (decided 2026-11-29T21:10:38Z):
  - K0, from the N0 run of each counted instance;
  - K3, from the three noisy rounds N1–N3 of each instance whose seal certifies the margin (room_K3, fixed by stage D before any network run), as in PREDICTION.md at 321284af (§2 l.27–28, §4 l.48–64, §8 l.119). XOR3 is official at K3 too: an XOR3 instance counts at K3 when it has the frozen v5 eligibility (§4) AND room_K3. An instance without room is published as observed, with no claim (the counted set at K3, those with room, and XOR3 official at K3: decided 2026-11-29T21:13:07Z);
  - one differing letter, cell bit or output in a completed comparison refutes, at either level;
  - a premise violation at K0 does not remove the instance from K3: the two levels are judged separately (PREDICTION.md at 321284af, §8 l.119).
- **A counted instance at K0** must meet three conditions:
  - it is eligible before N under the frozen eligibility (§4 for XOR3; the kernel's K0 eligibility for NOT1 and ANDOR3);
  - its N0 completed: it finished, or it was stopped by its own check because of what the circuit did, which is a completed comparison and counts refuted (§9). A simulator crash, a timeout, a failure to start or an interruption is "not completed" and is not counted;
  - its N0 arrivals all lie in their sealed ranges (bound (b), §5).
  Only counted instances enter the verdict. The analysis decides it with v5_rules.verdict_table. A premise-violated instance stopped by its own check is not counted either; it is published first, flagged at the top of the results, like a premise-violated instance with a differing word. "The measures describe the rule. The verdict is counted separately, on counted instances." (decided 2026-11-29T15:51:01Z)
- **A K3 candidate, judged by R1** (decided 2026-11-29T21:16:05Z), round by round (v5_rules.verdict_table_k3, which the analysis runs):
  - each noisy round N1, N2, N3 is judged on its own, dates first, against the SAME sealed ranges as N0, with the 50 ns guard as is. If a recorded arrival of a round is out of its range, that round's letters are not judged;
  - the instance is REFUTED at K3 as soon as a round with its dates in range shows a different letter, or is stopped by its own check with no arrival out of range, even if another round is out of range. A premise violation in one round never erases a refutation observed in another;
  - otherwise it is "premise violated, not counted" at K3 if at least one round is out of range. It is published at the top of the results;
  - otherwise it is held if the three rounds are complete and conforming. A missing round means "not completed", as in analysis.py.
- **Outcomes, per group and level:**
  - "established": at least the threshold of held instances (§3: at K0 30 for NOT1 and 20 for ANDOR3 and XOR3; at K3 5 for every group), and no counted instance refuted;
  - "refuted": at least one counted instance has a letter, cell bit or output that differs from its seal. A refutation prevails over every count;
  - otherwise "held on n instances, not established" (or "held on one instance", or "not established" when none holds).
- **All three groups together, per level:** "refuted" if any group is refuted; "established" only if each group is; otherwise worded per group.
- **The noise report** (§6) gives, beside the K3 verdict, every designated instance's rounds, room or not.

## 2. The primary claim: a direct test

- **Stage D, before any network run, on the same deck and seed:**
  - every R cell is measured alone, fitted and gated at K0. The Lean kernel has the last word on Cell.Valid (stage_d6, leancell.py);
  - every inverter is gated in the network deck (invinst.indeck);
  - the prediction is written: every training word, every output on all 2^m patterns, every cell bit, the skew slots' silence and eligibility.
- **The v5 fields.** stage_d7.py then writes V5/prediction.json, which is the prediction plus:
  - the XOR3 eligibility (§4);
  - the sealed arrival ranges (§5);
  - the announced letter of every targeted read (§8);
  - the noise designation (§6).
  It never writes D/.
- **Sealing**, as in PREDICTION.md §2 (a)–(c), unchanged:
  - (a) V5/ is sealed before its own N0 starts;
  - (b) the seal leaves the machine first, in one append-only commit on the machine's seal-log branch, pushed plainly, subject to the advance approval of §15. Its time is the one GitHub records;
  - (c) the one analysis regenerates every prediction on another machine and checks it byte-identical to its seal.
  - **New in v5:** before N0, the launcher also checks, by a read-only fetch by name, that the seal commit is public. It makes at most four attempts, 15, 30 and 60 s apart, each one journaled, whatever the instance; after the fourth failure the N0 is refused, as before.
- **No prediction, no claim.** A run on an instance that is not eligible is reported as observed. It counts for no claim and no refutation.

## 3. Sizes and thresholds

- **Sizes:** NOT1 60, ANDOR3 32, XOR3 53; 145 instances.
  - The rule is YIELD_LOT_RULE_2.md §4: N = ⌈20 / L0⌉, with L0 the lower end of the 90 % Wilson interval, z = 1.6449 (:107, :111). NOT1 is fixed at 60 (:109).
  - The yield lot (evidence/yield-lot-K01…K12, 56 dev seeds, all stage D "done") [K]:
    - ANDOR3: 19/24 at K0, L0 0.6295, N = 32;
    - XOR3: 13/24 under the v5 eligibility, L0 0.3788, N = 53;
    - NOT1: 8/8, L0 0.7473; ⌈20/L0⌉ would be 27, and it is fixed at 60.
  - Source: dev/campaign_v5/yield_sizes_v5.py.
- "Confirmed: XOR3 size = 53 for the campaign." (decided 2026-11-29T15:25:40Z)
- (decided ≈ 16:00Z, wording as given) "The sizing rule fixes the NOT1 sample at 60 instances (YIELD_LOT_RULE_2.md, §4). Under PREDICTION.md §4, the K0 verdict is “established” for NOT1 if at least 30 instances hold and none is refuted. For ANDOR3 and XOR3, the corresponding threshold is 20 held instances per group, with no refutation in that group. All eight NOT1 instances in the yield lot were eligible at K0."
- "Going below 53 XOR3 would reduce the probability of obtaining 20 held instances; it would remain possible." (decided 2026-11-29T15:33:35Z)
- **What the margin at 53 means.** At the lower Wilson bound the expected number of eligible XOR3 is 53 × 0.3788 = 20.08, for a threshold of 20. In that unfavourable case, any eligible instance lost to an interruption, or found "premise violated", leaves the group "held, not established". The same effect applies at 53 as below 53, as soon as one eligible instance is lost.
- **P(not established | every prediction right)** [I, binomial on the number of eligible instances, at the lot's point rate / at its lower 90 % bound]:

| | NOT1 (30 of 60) | ANDOR3 (20 of 32) | XOR3 (20 of 53) |
|---|---|---|---|
| no instance lost | ≈ 0 / ≈ 0 | ≈ 0.9 % / ≈ 40 % | ≈ 0.6 % / ≈ 44 % |
| one eligible XOR3 lost | | | ≈ 0.8 % / ≈ 48 % |
| three eligible XOR3 lost | | | ≈ 1.6 % / ≈ 57 % |

Stated plainly: at the lower bounds, ANDOR3 and XOR3 may well end "held, not established" even if every prediction is right.

- **K3: the sizes are kept, with no cut** (sizes decided 2026-11-29T15:33:35Z; kept under noise, decided 2026-11-29T21:13:07Z). The K3 threshold is 5 held instances and no refutation, for every group (thresholds.json, read and checked by the analysis). What 60 / 32 / 53 give at K3 is declared here, before any campaign data [I, binomial on the number of K3 candidates, from the yield lot; dev/campaign_v5/k3_sizes_v5.py, at the lot's point rate / at its lower 90 % Wilson bound L3]:

| | NOT1 (60) | ANDOR3 (32) | XOR3 (53) |
|---|---|---|---|
| K3 candidates in the lot [K] | 5/8, L3 0.348 | 3/24, L3 0.051 | 6/24 with room, all six v5-eligible, L3 0.135 |
| N3 = ⌈5 / L3⌉ (PREDICTION.md's rule, for information) | 15 | 98 | 37 |
| expected K3 count | 37.5 / 20.9 | 4.0 / 1.6 | 13.2 / 7.2 |
| P(fewer than 5 K3 candidates) | ≈ 0 / ≈ 0 | ≈ 63 % / ≈ 98 % | ≈ 0.1 % / ≈ 13.9 % |

- **Declared before the campaign, by the rule: "ANDOR3: K3 not expected to be established (N3 = 98 > 80)."** So "all three groups together" at K3 is not expected to be established either.
- A K3 candidate lost to an interruption, to a missing round or to a round out of range lowers the K3 count further; the figures above assume none is lost.

## 4. XOR3 eligibility: a declared empirical premise, outside the Lean kernel (eligibility_v5.py)

- "This clause bears on the F reads; the s letters of the word remain to be tested in the network." (decided 2026-11-29T15:15:16Z)
- "The minimum of the margins over the F reads of the lesson is kept. Since the whole word is committed, a cell whose first F passes the 1 580 ns threshold but whose second falls below it must be set aside." (decided 2026-11-29T15:15:16Z)
- The review later extended the minimum to the test-slot F reads. That is stricter, and it changes none of the 44 known statuses.
- **Per both cell c1_0 and c1_1, from stage D's record:**
  1. The kept reads are the two-port reads, in lesson and test slots, with arrivals at T + 2 400 / T + 2 400 ns. Any two-port read off that schedule makes the cell not measurable.
  2. A read is F when it has both an emission and a latch. One without the other makes the cell not measurable.
  3. margin = min(arrivals) + 20 000 − latch, in integer ns.
  4. The minimum margin over the kept F reads must be ≥ 1 580 ns (inclusive; 1 579 fails). A cell with no two-port F read is ineligible. An s after an F in the cell's lesson is the abnormal word: ineligible, reported loudly.
  5. Each cell publishes three numbers: the first-F margin, the lesson minimum and the overall minimum.
- **XOR3 eligible** = the kernel's K0 eligibility AND the clause on both cells AND timing bound (a) (§5).
- No silence is ever announced from it.
- **When each constant was fixed.** This is what makes the clause a prediction and not a fit to the result.
  - The frozen variant's k = 22.362415809996453 ns/µs², with thresholds −150 / +50 ns, comes from the step-2b seal (29d1ec4b).
  - The 1 580 ns threshold was fixed on 2026-11-29 at 09:44Z, before any step-3 replay. It was not revised after step 3 (worst residual −82 ns at 2.4 µs, against a 250 ns guard).
  - The guard rule max(50 ns, 5 × the largest gap) was written before the 12 inverters were looked at for that purpose.
  - The amendment to the minimum over F reads, and its extension to test reads, were decided before the freeze. No status changed among the 44 known.
- **Checked on the 44 known statuses** [K]:
  - yield lot 13/24, step-3 calibrations 10/20;
  - in rehearsal 1, 27735 and 88529 are ineligible, 46230 and 75255 eligible. The other two, 29179 and 70285, pass the margin clause on both cells and bound (a), and fail only the kernel's K0 eligibility;
  - 0 off-schedule reads, 0 anomalies.
- **Under the full rule** (every possible schedule and the frozen variant), the 13 retained yield-lot seeds all stay eligible. The smallest rule margin is 758.55 ns (6181 c1_0, at 2.0 µs).
- **NOT1 and ANDOR3:** their eligibility is the kernel's K0 alone. What is asserted for them is their sealed words, outputs and cell bits, as in PREDICTION.md. In rehearsal 1:
  - ANDOR3's both cell received simultaneous arrivals in the network;
  - NOT1 has no two-port read.

## 5. Timing (arrival_bound.py)

- **Bound (a), ex ante.** The inverter stage's measured latch is inverter_gate.json `measures.K0.emit` × 20 µs, unrounded. The instance is ineligible if latch + 50 ns > 10 800 ns, that is latch > 10 750 ns.
  - The field is the same quantity as MEASURE.json's emit_absent_tu, to 0.01 ns on the 12 rehearsal-1 inverters (cross-checked against the step-0 data).
- **Sealed ranges.** Per port, the grid instants of (latch − 50) and (latch + 50), by the network's own rule: the arrival after T is 400 · ⌈(x + 2 400) / 400⌉ ns, an inclusive integer ceiling (run.py:70-72, :182). The direct port is at T + 11 200 ns.
  - (decided 2026-11-29T15:15:16Z) "If the uncertainty on the latch allows two arrival schedules, the seal must cover both. If the rule gives F at both schedules, F may be announced. If it gives different answers, or does not cover one of the schedules, the read abstains."
- **The guard.** "The 50 ns guard is computed on N0 and applied as is to N1–N3." (decided 2026-11-29T15:19:47Z) Justification: dev/campaign_v5/GUARD_NOTE.md.
  - The largest N0 gap is 5.94 ns, so guard = max(50, 29.7) = 50 ns.
  - Guard set without noise; 13.96 ns gap observed under noise on one instance (75255 N1), for information.
- **Bound (b), after the fact, the definition of "counted".**
  - It covers EVERY two-port read of the layer-1 cells in N0, lessons and tests. The skew slots are excluded, since their dates are set by design.
  - It uses the arrival dates only, computed before any letter comparison.
  - An arrival outside its sealed range makes the instance "premise violated, not counted".
  - Such an instance is still published, with its observed times, observed word and announced word.
  - A premise-violated instance whose observed word differs from its sealed word, or whose N0 was stopped by its own check, is flagged at the TOP of the results as such, and published first. It is not a refutation, but it must not be lost in a table.
  - **An N0 stopped by its own check leaves a partial record.** Its dates are judged on the arrivals that record holds: one recorded arrival outside its sealed range is enough to make the instance premise violated. If every recorded arrival is in range, its dates are "not verified", and the report lists the arrivals observed and the targeted reads with no recorded arrival. Reading a time verifies no letter: the letters of a round that did not finish enter the measures as issued, not verified.
  - **A stop by its own check with an arrival already recorded out of range.** Both facts are reported: the N0 was stopped by its own check, and the instance is premise violated, with its out-of-range arrival(s). The dates come first: the instance does NOT enter the group's refutation count. It is not counted, it is published first and it is flagged at the top. The row, the top line, the counts, the group verdict and the verdict table all say so.
  - The report gives, for such a round, "k reads judged out of n planned". A reservation, stated plainly: an N0 stopped by its own check with every observed date in range stays counted refuted, although the stop may have come from a date not yet recorded.
- **The two columns, for N0 and for every noisy round** (the commitment of PREDICTION_NOTE_2.md): for each targeted read and each network, "arrivals within the sealed ranges?" (with the observed time) and "symbol as announced?" are reported SEPARATELY. An arrival outside its range stays visible even when the symbol is right.

## 6. Noise: the K3 level

- (decided 2026-11-29T15:11:29Z) "The seal made before N0 designates all K0-eligible instances for the three rounds N1–N3. Each round is compared with the same sealed word as N0. An out-of-range arrival or a divergent symbol at N0 does not remove the instance from the noisy set. If a failure prevents a round from starting or finishing, it stays in the report with its cause. The report gives, per round and per distinct seed, arrivals in range and symbol agreement, with N0 alongside." That decision's last sentence, on the official verdict, is replaced by the two official levels of §1.
- **"K0-eligible" means the frozen eligibility:** for XOR3, §4 with bound (a); for NOT1 and ANDOR3, K0. room_K3 plays no part in the designation. An allowance mismatch fails the inverters step (indeck_noise4.py exits 1), so the instance has no stage D and no seal; no other K3 condition stops the K0 chain. The designated set contains every K3 candidate (room_K3 implies K0 eligibility in stage D), so the launcher runs N1–N3 on all of them unchanged.
- **Injected model:** as PREDICTION.md §5a, unchanged:
  - campaign (a)'s model on every R cell;
  - noise3's two sources on every C5 inverter;
  - rounds 1–3 with noise seeds 10 S + n;
  - noise off in stage D and N0.
- **The report:** the counts of designated, finished and compared rounds, and every round not executed with its cause (report_v5.py).
- **The noise result is official at K3** (decided 2026-11-29T21:10:38Z; the counted set, those with room, and XOR3 official under noise: decided 2026-11-29T21:13:07Z). On every K3 candidate (§1), the comparison.json of each round N1–N3, written by the frozen chain (which compares a round only when the instance has room), gives the letters; report_v5 gives the round's arrival dates against the sealed ranges; R1 (§1) combines them. On a designated instance without room, the comparison files read "observed only": it is published as observed, with no claim.
- **The noise report** stays published beside the K3 verdict, for every designated instance: its rounds, their dates and their symbols.

## 7. Launch (launch_v5.py; dev/campaign_v5/LAUNCHER_DESIGN.md)

- "No N0 will be sacrificed to run a noisy round. A failure can still prevent an N0 from finishing." (decided 2026-11-29T15:33:35Z)
- **No moves.** v5 moves no seed; a lost machine's unstarted seeds are "not executed" and stay in the report with their cause.
- The instances designated for N1–N3 stay designated from the seal on.
- (decided 2026-11-29T15:33:35Z) "The noisy rounds start when every instance planned for D and N0 has either finished or received a documented final status."
- **Per machine**, a precision adopted after review: each launcher knows only its own plan, so "every instance planned" means every instance of that machine's own plan.
  - **What it means in operation.** Machines do not wait for each other. K01 may start its first N1 as soon as its own D and N0 steps are final, while K12 is still running stage D. Not all 145 instances need a final status before the first noisy round anywhere.
  - This protects the official result on each machine: no N0 of that machine is ever delayed by its own noisy rounds. A slow or lost machine does not hold back the others.
- Cross-machine duplicates do not block the noisy rounds. They run as soon as their seal is available, with priority over noisy rounds for cores.
- At most 2 XOR3 instances are in flight at once on a machine.
- **Before the first run, and again after any container recreation**, both are blocking:
  - envcheck;
  - the chain check XOR3_88529 case 3.
- **Disk:**
  - the free disk margin is logged before and after every step;
  - the writable space is proven by a BOUNDED probe (45 GB), run only on the environment test session, never on a machine carrying a batch. It states "at least X GB writable, proven at <time>";
  - a batch whose estimated peak + guard exceeds X refuses to start;
  - under the guard, noisy rounds are deferred first;
  - nothing is deleted beyond the frozen chain's own deletions.
- **Resume:** "nothing is rerun". A step found running becomes "interrupted"; its instance is "not completed", never relaunched and never replaced. RESULT publishes, per machine, the instances lost by interruption.

## 8. Measures (PREDICTION_NOTE_2.md, "Next question — XOR"; decisions of 2026-11-29T15:51:01Z and 15:52:40Z)

- **The reads.** The targeted reads are the two-port reads of the layer-1 both cells, in lessons AND tests, on N0.
  - The list is fixed from the PROTOCOL (the plan, the seal and the design), independently of the traces received.
  - If a machine goes down, its planned reads stay in the denominator. Without a stage-D word, the design minimum applies: `hold` lesson reads per cell, plus the test read.
- **The announced letter of a test-slot read**, sealed before N0 (stage_d7.py, `announced.tests`). It uses the same sealed ranges and the same frozen variant.
  - At each test pattern where a both cell receives both inputs, the cell's expected letter is the sealed prediction's cell bit at that pattern, which is stage D's composed table at the simultaneous mask (1, 2).
  - A bit F gets the cell's variant call at the sealed schedules. A bit s stays s.
  - A missing bit stops the seal loudly; no letter is invented.
- **The letters.** "The sealed s letters count as predictions issued." (decided 2026-11-29T15:51:01Z) The headline is over ALL sealed letters. F only and s only are given alongside. A targeted read with no sealed letter (an instance that failed before its seal, counted at the design minimum) has no letter, so it is in neither the F-only nor the s-only denominator; it is in the headline's, with the cause "no prediction produced because of a failure".
- **Coverage** = targeted reads that received a prediction / targeted reads of ALL drawn XOR3 instances, eligible or not. The detail keeps two causes apart; both reduce coverage, for different reasons:
  - "abstention by the rule";
  - "no prediction produced because of a failure".
- **Accuracy** = correct / predictions issued AND verified. Issued but unverified predictions are reported separately.
- **Per-network agreement**: three categories over ONE denominator, the networks that received at least one prediction (decided 2026-11-29T15:52:40Z):
  - AGREEING: every issued letter verified and correct;
  - DISAGREEING: at least one verified letter wrong; a single one is enough;
  - INCOMPLETELY VERIFIED: every verified letter correct, but at least one issued letter unverified.
  - The number of networks entirely in abstention is also given.
- **Extra line:** the eligible-only denominator, labelled, never as a headline.
- **The two uses of an instance, stated once.** An instance found "premise violated" by bound (b) stays in the measures: its issued predictions count, with its timing column at "no". It is out of the verdict count (§1, §5).
- **Rehearsal 1, for information** [K] (dev/campaign_v5/regress_report_v5.py on its 6 XOR3 instances):
  - coverage 21/63, with 42 abstentions by the rule and 0 failures;
  - accuracy 21/21;
  - agreeing 2 of 2;
  - 4 networks entirely in abstention.

## 9. Controls, premises, D4, the complementary analysis

- **Kept, as PREDICTION.md §6:**
  - U: untrained, one per group on its first eligible instance; no R-cell output fires;
  - S: one skew slot per both cell in every stage-N run; the cell stays silent;
  - the cross-machine duplicate: one instance per group, judged by check_duplicate.py. It records and verifies the seal at its introducing commit, the fix of the NOT1_18985 defect of rehearsal 1.
- **Kept, as PREDICTION.md §8:**
  - the open premises (the leak along the trajectory, the measured real hypotheses, the latch delay, the routed walk);
  - D4 on every 6th instance of each group in draw order, with the regate rule;
  - the zero-noise identity check;
  - the failure rules (not completed, a completed comparison that differs counts refuted, a run stopped by its own check is refuted, a defective seal never removes a refutation).
- **A defective seal and the v5 fields** (decided 2026-11-29T17:38:30Z). For an instance whose seal has any defect, whatever its N0 gave:
  - the v5 seal regenerates IDENTICAL, byte for byte, v5 fields included, from stage-D records under a verified manifest (the defect is then in the seal log alone): the v5 status is the seal's, which is the frozen code's. Ineligible: not_eligible_v5, not counted. An arrival out of its range: premise violated. Eligible and in range: a refutation stays refuted, flagged seal_defect, and an agreement counts for nothing (not sealed). The recomputation establishes what the rule would have announced; the log only establishes when the seal was published;
  - the regeneration fails, or differs from the seal, whatever eligibility is written or regenerated: the v5 status is not established. A refutation already observed stays, counted; an agreement counts for nothing (not sealed); nothing else is reclassified. The sealed and the regenerated v5 fields are published beside it for information only, and the instance enters the measures and the noise report as "no prediction produced because of a failure". A failed regeneration keeps a refutation already observed; on its own it creates none;
  - in every case the seal defect is published with the seal defects and flagged at the top of the results;
  - the analysis checks this itself and refuses on any breach: every instance's v5 status, its K0, the counts row it is filed in, the group lists, and the report the measures and the noise report read must agree.
- **The complementary check of an instance set aside under a defective seal log.** For every instance classed not eligible, or premise violated, with a defective seal log, the complementary analysis replays stage D for that seed on another machine and publishes the comparison of the record and of the v5 fields. This check can only flag: if it differs, the instance is flagged at the top and the report says its status is not established. It never changes the verdict.
  - A sealed prediction is not byte-reproducible from one run of stage D to the next: it carries the environment's hash (/env_sha256) and the inverter gate's source hash (/inverter_gate/source/sha256), which differ between runs. The replay therefore compares the scientific projection, not the bytes: the record's core (record_core), and the prediction without those two pointers. (Regenerating a prediction from its own sealed records, (c) of §2, stays byte for byte.)
- **New premise in v5: bound (b)** (§5), checked by the analysis on every counted instance.
- **The complementary analysis**, kept as PREDICTION.md §2: it can only flag, so it can only lower a count, and every count is given in two versions.

## 10. Seeds, freeze, blinding

- **Kept, as PREDICTION.md §7:**
  - the draw by draw_seeds.py from the drand quicknet beacon, at the first round at least 600 s after GitHub's push time of the commit that creates the announcement branch;
  - one canonical value; the fixed group order; the signature verified (beacon_verify.py);
  - the draw range 10000–99999; noise seeds 10 S + n excluded and checked;
  - blinding, with progress counts only;
  - one analysis, run twice and byte-identical;
  - every stage-N record and trace extract kept for the complementary analysis;
  - any fix after the freeze means a new freeze commit, an amendment pushed alone, and a new rehearsal.
- **Changed for v5:**
  - sizes NOT1 = 60, ANDOR3 = 32, XOR3 = 53. analysis_v5.py pins them, and the v5 draw check must use them;
  - analysis_v5.py calls analysis.py's check_draw unchanged, with its own size pins: 60/32/53 in campaign mode, and 6/6/32 (NOT1/ANDOR3/XOR3) in rehearsal mode. In rehearsal mode the plans are those of the first 20 XOR3 indices, plus, if the wave runs, those of indices 21–32 alone; every group is checked against its expected size (20 XOR3, or 32 with the wave).
- **The freeze branch** (decided 2026-11-29T17:38:30Z): the v5 freeze commit is a fast-forward of research/layered-campaign-freeze from 5d02acce, the earlier freeze, which is an ancestor of the v5 code; pushed history is never rewritten. The analysis's pin (FREEZE_BRANCH) is unchanged.
- **The seal branches** (decided 2026-11-29T17:38:30Z): the v5 seals go on evidence/combined-seals-K01..K12, append-only, with rehearsal 1's lines kept. A rehearsal seed is excluded from the draw, so no drawn instance can share a name with a rehearsal-1 seal; a second seal of one instance is refused at its push, and the analysis refuses a drawn instance sealed before the draw (N3). Push approvals stay per branch and per folder.
- **Fixed at the freeze:**
  - the freeze commit and branch;
  - FREEZE_PINS.json and its sha256 (with launch_v5.py, analysis_v5.py, stage_d7.py, arrival_bound.py, eligibility_v5.py, report_v5.py and v5_rules.py added);
  - the Lean kernel sources' sha256;
  - each machine's ENV.json static_sha256;
  - the announcement and result branches.
- **Exclusion register, fixed at the freeze.** The register is the reference: one versioned file, whose sha256 the announcement carries. It lists:
  - rehearsal 1's 18 seeds and 72 noise seeds;
  - every seed of the XOR study, steps 1 to 3, with their noise seeds (development seeds, among them the 30 step-3 calibration and helper seeds);
  - rehearsal 2's seeds, all 32 XOR3 included whether or not the complementary wave runs, with their noise seeds.
- **The campaign announce (format layered-draw-announce/3)** (decided 2026-11-29T17:04:06Z). It names the sha256 of the campaign's exclusion list and the sha256 of the register (the freeze's EXCLUDED.json); a second scan's sha256 is optional. The analysis, at the announce's exact commit:
  - re-reads the list and the register and checks both sha256 values; the register must be the freeze's EXCLUDED.json;
  - rebuilds the list from the register and both rehearsals' verified seeds with their noise seeds, and requires byte equality. A list with a seed added or missing is refused, even with its sha256 recomputed in the announce;
  - checks a cited second scan against its sha256; the scan is a cross-check only, never a source of seeds.
  - The earlier formats (/1 for the rehearsals, /2 of the withdrawn campaign) are read for the historical records only.
- **The scan is a cross-check only.** The scan of every branch runs once at the freeze. It reports file and line for every difference from the register, and never adds a seed automatically. A seed it finds that the register lacks is reviewed and added by hand before the freeze.
- **Machines:** 12, with plans by the pinned splitter from the draw in the fixed group order.

## 11. Budget

- "Budget, N0 first. The 145 planned instances are kept: 60 NOT1, 32 ANDOR3 and 53 XOR3. The indicative budget of 280 core-hours replaces the ceiling and its cut rule for this campaign. The expected cost is about 300 core-hours, controls included." (decided 2026-11-29T15:33:35Z)
- **The duration** on 12 machines is about 9–10 h, an estimate to be revised after rehearsal 2. No size cut is ever applied.
- **Estimates** (dev/campaign_v5/cost_v5.py):
  - 304.0 core-h with the yield rule's per-step constants;
  - 270.7 core-h with rehearsal-1 measured times.
  - The XOR3 noisy round is measured on one instance. The ANDOR3 noisy round is not measured [G].

## 12. Known limits

- **The fitted law.** The clause and the announced letters rest on a fitted law: the frozen variant, k = 22.362415809996453 ns/µs², thresholds −150 / +50 ns.
  - It was validated on isolated cells in step 3 (primary analysis, 34 cells). Over the whole grid, 0.8 to 9.6 µs, plus the 2.0 µs complement, its 362 F calls (310 + 52) were all observed F. The worst residual at 2.4 µs is −82 ns.
  - At the separations that matter for the campaign, 0.8, 1.6 and 2.0 µs, its 164 F calls and 32 s calls were all observed as called.
  - Beyond about 4 µs, late latches remain unexplained.
- **The evidence for the transfer to the network is retrospective.** It comes from six XOR3 networks of rehearsal 1:
  - twelve cells;
  - one schedule at 2.0 µs;
  - no network cell seen between 640 and 2 090 ns of margin.
  Rehearsal 2 is the first sealed test in a fresh network.
- **Under noise,** the gap between the law and the network ranged from −201 to +338 ns on one instance. The XOR3 evidence under noise is one network over three rounds.
- **What room_K3 certifies.** It certifies each cell's and each inverter's noise margin alone. It does not certify the effect of noise on the latch time, nor on the gap between the law and the network: a K3 candidate's round can leave its sealed range, and is then premise violated at K3.
- **The K3 allowance of the inverters is an estimate** (PREDICTION.md at 321284af, §5a l.89). It is the injected level as measured in a trace (noise4_budget.json: σ_δ 417.6 µV, ×1.25 over noise.json, and σ_η 8.653e-4 x, ×1.10), an estimate from two noise-seed draws (98011 and 98014), the larger of each taken. The injected model it measures is described there as pessimistic (l.116: 262 µV injected against 66 µV for the device model on a read of the stored voltage, and 1.7 to 1.8 times the drift of a read).
- **ANDOR3's either cell** has one two-port test read with a real separation in the network of 0.8 or 2.4 µs. Five rehearsal-1 networks gave 2.4, 2.4, 0.8, 0.8 and 2.4 µs, all F. It is calibrated at zero separation, a limit already declared. ANDOR3's both cell and all of NOT1 see no arrival gap.
- **A limit of the per-instance report (report_v5.py), stated and not changed:** "k reads judged out of n planned" counts the planned targeted two-port reads only. The other test reads of a round that did not finish are in neither k nor n.
- **The limits of PREDICTION.md §8 are carried.**
- **Simulation only:** one simulator, one corner, injected noise, no parasitics, no silicon.
- **Declared facts about the environment.** None of them is changed:
  - the 12 Python wheels are pinned by trust on first use: their hashes were taken from PyPI on 2026-11-29;
  - the transitive package versions of rehearsal 1 are not known;
  - the ngspice binary is pinned, but its apt dependencies are not pinned one by one.
  - What protects the result against them is the blocking chain check (§7): before the first run and after any container recreation, a replay must be byte-identical to the published one, or nothing starts.

## 13. Order of steps

1. The v5 code on research/campaign-v5-dev, with its tests.
2. The environment test session:
   - the bounded writable-space probe;
   - envcheck and the chain check;
   - the byte-identity diff and the end-to-end tests.
3. The freeze commit, with the sha256 of this text as it stands.
4. Rehearsal 2, its plan published before its own draw.
5. This file, pushed alone, with §14 filled, only if rehearsal 2 holds. After a differing letter on a counted instance: a new freeze and a new rehearsal, and nothing is pushed. After "not conclusive for XOR3": a decision taken then and recorded with its date (see Status).
6. The draw announcement, pushed alone.
7. The seed draw.
8. The campaign, blinded, each seal pushed before its N0.
9. One analysis.
10. The report.

## 14. Rehearsal 2 (its section, filled after it runs, before the campaign's announcement)

- **Composition** (decided): XOR3 20, ANDOR3 6, NOT1 6, in the campaign's configuration, N1–N3 included.
- **Criterion, per group:**
  - NOT1 and ANDOR3: zero differing letter, cell bit or output on the counted instances. One differing letter, in any group, means a new freeze, and nothing is pushed (see Status);
  - XOR3: zero differing letter on the counted instances, and at least 8 counted eligible XOR3 instances (eligible, N0 finished, arrivals in their sealed ranges) with no divergent word;
  - at K3, every group: zero differing letter on the K3-counted instances. "One different letter on a counted instance means a new freeze" includes K3;
  - for every group: the rate of instances lost by interruption, per machine.
- **The complementary wave, fixed in advance** (decided):
  - rehearsal 2 has ONE draw and ONE announce, of 6/6/32 (NOT1/ANDOR3/XOR3). Its plans use the first 20 XOR3 indices;
  - if fewer than 8 eligible XOR3 instances are counted, one further wave of 12 XOR3 seeds runs: indices 21–32 of that same draw;
  - the wave is a self-contained split: the frozen splitter, unchanged, applied to those 12 seeds alone, with its own cross-machine duplicate and its own D4 solo scans (decided);
  - the wave is decided on the NUMBER of counted eligible instances, from the arrival dates, before any letter is compared, and never on letters;
  - if the total is still under 8, rehearsal 2 is "not conclusive for XOR3": nothing is refuted, and what follows is decided then (see Status).
- **The wave under noise, R2, fixed in advance** (decided 2026-11-29T21:16:05Z):
  - the same wave of 12 (indices 21–32) also runs if fewer than 3 of the first 20 XOR3 are sealed "v5-eligible AND room_K3". This trigger is read from the seals, before any network run and without any letter; it adds to the K0 trigger and never removes it;
  - if the total over the 32 stays under 3, the result is "not conclusive for XOR3 under noise", decided then, like the K0 minimum of 8;
  - written in advance: the wave will run often under this rule, about 9 % of the time at the lot's rate and about 48 % at its lower bound (dev/campaign_v5/k3_sizes_v5.py; "not conclusive under noise" about 0.7 % and 17 %). This is not an anomaly;
  - the analysis publishes R2's count from the seals (v5_rules.rehearsal2_k3), and, for each XOR3 counted at K3, its minimum F margin and its dates per round.
- **What the minimum of 8 is.** It is a floor of readability, so that the rehearsal says something about XOR3 in a fresh network. It is not statistical power.
- **The result**, and whether the sizes or the duration were revised because of it, with the reason.

## 15. Open before the freeze

- **Advance approvals for pushes:** a written approval, in advance, per branch and per folder, given for the automatic seal pushes (one per instance).
- **The environment test session:** the byte-identity diff, the end-to-end tests and the bounded probe.
- **Step-5 measurements:** the noisy-round cost (XOR3 on more than one instance, ANDOR3 at all) and the unpublished disk parts (kernel build, PDK, logs).
- **The exact times of the decisions** marked "≈".
- **The values "fixed at the freeze"** of §10.
- **The chain check's frozen reference** (decided): CHAIN_CHECK_REFERENCE.json, frozen with the code. It gives:
  - replay.json's sha256, 468b166c4309fb25c2785daa1cff16178869227d0e34365491e9e37055aeead2;
  - the rule for the raw, "delete the single line starting with 'Date:', that line and its newline only", and the raw under that rule: sha256 f308736c97528434c58226645117534c3377c4d4e07a7230aadbe3a4c6ad086d, 16 170 817 bytes. The raw itself was never published; that value was computed by the environment test session on its reproduced raws, and it is the same on each;
  - beside them, as a cross-reference, the published full-file sha256 f7ae92bc901204a5f78ca15aaae367c74af2e0b34bcf6b67d869300337c09949 and the published Date line "Date: Fri Nov 27 18:48:45  2026" (two spaces before the year).
  The blocking chain check of launch_v5.py reads that file and compares, deterministically, with no search.
- **The environment setup script.** A copy of its approved final text goes into the freeze, with its sha256. Before the rehearsal, the stored text is read back from the environment and its sha256 compared.
