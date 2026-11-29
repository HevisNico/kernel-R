# Campaign v5: preregistration (DRAFT, for review)

Development draft, 2026-11-29. Not frozen, not pushed. Each decision of the plan is quoted here and marked "(decided)". Everything else is the method that implements it, with the file that does so.

## 1. Question and verdict

- For each group (NOT1, ANDOR3, XOR3), the official verdict is at K0, from the N0 run of each counted instance. One differing letter refutes.
- "The official verdict remains K0." (decided)
- **A counted instance** is one that is eligible before N under the frozen eligibility (§4, §5), whose N0 finished, and whose N0 arrivals all lie in their sealed ranges (bound (b), §5). Only counted instances enter the verdict (decision of 2026-11-29).
- **Outcomes per group:**
  - "established": the threshold of held instances is reached (§2) and no counted instance is refuted;
  - "refuted": at least one counted instance has a letter that differs from its sealed word;
  - otherwise "held on n instances, not established".
- The noisy rounds N1–N3 are reported separately and are exploratory.

## 2. Sizes and thresholds

- **Sizes:** NOT1 60, ANDOR3 32, XOR3 53, so 145 instances.
  - The XOR3 size comes from the yield lot under the v5 eligibility: 13 eligible out of 24, L0 = 0.3788 (90 % Wilson, z = 1.6449), ⌈20/L0⌉ = 53.
  - ANDOR3: 19/24 at K0, L0 = 0.6295, ⌈20/L0⌉ = 32.
  - Source: dev/campaign_v5/yield_sizes_v5.py; YIELD_LOT_RULE_2.md:107, :109, :111.
- **NOT1** (decided, exact text): "The sizing rule fixes the NOT1 sample at 60 instances (YIELD_LOT_RULE_2.md, §4). Under PREDICTION.md §4, the K0 verdict is “established” for NOT1 if at least 30 instances hold and none is refuted. For ANDOR3 and XOR3, the corresponding threshold is 20 held instances per group, with no refutation in that group. All eight NOT1 instances in the yield lot were eligible at K0."
- **XOR3** (decided): "Going below 53 XOR3 would reduce the probability of obtaining 20 held instances; it would remain possible."

## 3. Budget

- Decision of 2026-11-29:
  - the sizes stay 145;
  - the indicative budget of 280 core-h REPLACES, for this campaign, the ceiling and its cut rule (YIELD_LOT_RULE_2.md §4);
  - the expected cost is about 300 core-h including controls, an estimate;
  - the duration on 12 machines is about 9–10 h, an estimate to be revised after the rehearsal;
  - no size cut is ever applied.
- Estimates behind it (dev/campaign_v5/cost_v5.py):
  - 304.0 core-h with the yield rule's per-step constants;
  - 270.7 core-h with rehearsal-1 measured times.
  - The XOR3 noisy round is measured on one instance. The ANDOR3 noisy round is not measured.

## 4. XOR3 eligibility (outside the Lean kernel; a declared empirical premise)

Implemented in eligibility_v5.py.

- "This clause bears on the F reads; the s letters of the word remain to be tested in the network." (decided)
- Per both cell c1_0 and c1_1, from stage D's record:
  1. The kept reads are the two-port reads, in lesson and test slots, with arrivals at T + 2 400 / T + 2 400 ns. Any two-port read off that schedule makes the cell not measurable.
  2. A read is F when it has both an emission and a latch. One without the other makes the cell not measurable.
  3. margin = min(arrivals) + 20 000 − latch, in integer ns.
  4. The MINIMUM margin over the kept F reads must be ≥ 1 580 ns (inclusive). A cell with no two-port F read, or with an s after an F in its lesson (the abnormal word, which fails loudly), is ineligible.
  5. Each cell publishes three numbers: the first-F margin, the lesson minimum and the overall minimum.
- XOR3 eligible = eligible_K0 (the kernel's) AND the clause on both cells AND timing bound (a).
- No silence is ever announced.
- Checked on the 44 known statuses: yield lot 13/24, step-3 calibrations 10/20. In rehearsal 1, 27735 and 88529 are ineligible. There were 0 off-schedule reads and 0 anomalies.
- Under the full rule (possible schedules and the frozen variant), the 13 retained yield-lot seeds all stay eligible. The smallest rule margin is 758.55 ns (6181 c1_0, 2.0 µs).

## 5. Timing (arrival_bound.py)

- **Bound (a), ex ante.** The inverter stage's measured latch is inverter_gate.json `measures.K0.emit` × 20 µs, unrounded. The instance is ineligible if latch + 50 ns > 10 800 ns.
- **Sealed ranges.** Per port, the grid instants of (latch − 50) and (latch + 50), by the network's own rule: the arrival after T is 400 · ⌈(x + 2 400)/400⌉ ns, an inclusive integer ceiling (run.py:70-72, :182). The direct port is at T + 11 200 ns.
- **Abstention.** A read abstains only if the combinations of its sealed instants give different answers. Two instants with the same answer stay eligible, and both are sealed.
- **The guard** (decided): "The 50 ns guard is computed on N0 and applied as is to N1–N3." Justification: dev/campaign_v5/GUARD_NOTE.md.
  - The largest N0 gap is 5.94 ns, so guard = max(50, 29.7) = 50 ns.
  - Guard set without noise; 13.96 ns gap observed under noise on one instance (75255 N1), for information.
- **Bound (b), after the fact.** It uses the network ARRIVAL DATES only and is computed before any letter comparison. An arrival outside its sealed range makes the instance "premise violated, not counted". It is still published, with its observed and announced words.

## 6. Noise

- (decided) "The seal made before N0 designates all K0-eligible instances for the three rounds N1–N3. Each round is compared with the same sealed word as N0. An out-of-range arrival or a divergent symbol at N0 does not remove the instance from the noisy set. If a failure prevents a round from starting or finishing, it stays in the report with its cause. The report gives, per round and per distinct seed, arrivals in range and symbol agreement, with N0 alongside. The official verdict remains K0."
- "K0-eligible" means the frozen eligibility: for XOR3, §4 and bound (a); for NOT1 and ANDOR3, K0. room_K3 plays no part, and no K3 condition stops the K0 chain.
- The report publishes the counts of designated, finished and compared rounds (report_v5.py).

## 7. Launch rule (launch_v5.py; LAUNCHER_DESIGN.md §10)

- (decided) "No N0 will be sacrificed to run a noisy round. A failure can still prevent an N0 from finishing."
- The instances designated for N1–N3 stay designated from the seal on.
- The noisy rounds start only when every instance planned for D and N0 has finished or received a documented final status. **Per machine:** each launcher knows only its own plan. This precision was adopted after review; it may still be revised before the freeze.
- Cross-machine duplicates do not block the noisy rounds. They run as soon as their seal is available, with priority over noisy rounds for cores.
- Every noisy round not executed stays visible in the report with its cause.
- Disk (a requirement of the plan):
  - the free disk margin is logged before and after every step;
  - the writable space is proven by a BOUNDED probe (45 GB), run only on the environment test session and never on a machine carrying a batch; it states "at least X GB writable, proven at <time>", and is not read from df;
  - a batch whose estimated peak + guard exceeds X refuses to start;
  - under the guard, noisy rounds are deferred first;
  - nothing is deleted beyond the frozen chain's own deletions (LAUNCHER_DESIGN.md §11).

## 8. Measures (PREDICTION_NOTE_2.md, "Next question — XOR"): the decisions, 2026-11-29

- **What the measures describe, and what the verdict counts.** The measures describe the rule. The verdict is counted separately, on counted instances only (§1). A "premise violated" instance appears in the measures, with its observed times and symbols, but not in the verdict.
- **The reads measured.** On N0: the two-port reads of the layer-1 both cells, in lessons AND tests.
- **The announced letter of a test-slot read**, sealed before N0 (stage_d7.py, `announced.tests`). It uses the same sealed ranges and the same frozen variant as the lessons.
  - For each test pattern x at which a both cell receives both its inputs, the cell's expected letter is the sealed prediction's cell bit at that pattern. That bit is stage D's composed table at the simultaneous mask (1, 2).
  - A bit F gets the cell's variant call at the sealed schedules. A bit s stays s.
  - A missing bit stops the seal loudly; no letter is invented.
- **The letters.** The sealed s letters COUNT as predictions issued. The headline measure is over ALL sealed letters. The F-only and s-only measures are given alongside.
- **The measures and their denominators**, as in PREDICTION_NOTE_2.md:
  - **Coverage** = reads that received a prediction / targeted two-port reads of ALL drawn XOR3 instances, eligible or not. An ineligible instance announces nothing, so all its reads are abstentions.
  - **Accuracy** = correct / predictions issued AND verified. Issued-but-unverified predictions are reported separately (an instance whose N0 gave no record).
  - **Per-network agreement** = networks in which every announced and verified letter is correct / networks that received at least one prediction. The number of networks entirely in abstention is given too.
  - The eligible-only denominator is kept as an extra, labelled line, not as a headline.
- **Rehearsal 1, for information** (dev/campaign_v5/regress_report_v5.py on the 6 XOR3 instances): coverage 21/65, accuracy 21/21, per-network agreement 2/2, 4 networks entirely in abstention. Every test-slot letter of the two eligible instances was announced F and observed F.

## 9. Open before the freeze

- **Advance approvals for pushes.** The plan's written approval, in advance, naming branch and folder, for the automatic seal pushes (one per instance) and for any seed-move record (LAUNCHER_DESIGN.md §9.1).
- **Seed moves.** The rule must be written, and the plan derived for a moved seed shown to pass `check` unchanged, before the freeze. If not: no moves, and a lost machine's seed is "not executed" (decision of 2026-11-29).
- **Tests on the step-3 test session.** The byte-identity diff and the end-to-end tests (LAUNCHER_DESIGN.md §3.3 and §8), and the bounded writable-space probe (§11.4).
- **The 11 review points of 2026-11-29**, still to be made:
  - a standalone document, or a table of what is kept from PREDICTION.md;
  - the draw rule, the exclusion register, the freeze, the hashes, the machines, the D4 solo-scan checks, U and the duplicates, and the publication order;
  - bound (b)'s scope written out;
  - the known limits;
  - NOT1 and ANDOR3;
  - a rehearsal-2 section;
  - the losses at size 53;
  - the French originals with their times.
- **Draw sizes.** analysis.py's check_draw still pins DRAW_SIZES = 60/32/37. The v5 draw check must use 60/32/53.
- **Step-5 measurements.** The noisy-round cost and the unpublished disk parts: kernel build, PDK, logs.
