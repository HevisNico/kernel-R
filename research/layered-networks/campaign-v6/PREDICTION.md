# Campaign v6: NOT1, ANDOR3 and XOR3 on layered networks, predictions

**Campaign v6's preregistration**, `research/layered-networks/campaign-v6/PREDICTION.md`. Code:
`research/campaign-v6-dev`, frozen on `research/campaign-v6-freeze`. Its text up to Appendix B is recorded by SHA-256
in the freeze commit (A.12). Appendix B is filled after rehearsal 2; the file is then pushed alone, with the exclusion
list as a separate file, and that commit's hash gives the campaign's seeds. Nothing in the text up to Appendix B ever
changes: a wrong rule is corrected by an amendment, pushed alone before what it concerns.

**Earlier attempts.** The withdrawn preregistration,
[`research/layered-networks/PREDICTION.md` at `321284af`](https://github.com/HevisNico/kernel-R/blob/321284af/research/layered-networks/PREDICTION.md),
and the abandoned v5 design,
[`CAMPAIGN_V5_ABORTED.md`](https://github.com/HevisNico/kernel-R/blob/docs/campaign-v5-aborted/research/layered-networks/CAMPAIGN_V5_ABORTED.md).
This file stands alone. It keeps v5's science. Its launcher is the layered chain's driver at the freeze `5d02acce`;
from the function-family campaign (`research/function-family-campaign/`) it takes the record published once and the
single analysis.

**Words.**
- **K0, K3**: the cell gate without noise, and with the noise allowance; "room_K3" means the gate holds at K3.
- **F, s**: a cell's letter in a read: F it fires (emission and latch), s it stays silent.
- **Both cell**: a layer-1 cell that receives two inputs (two ports) in the same read.
- **Stage D**: the per-cell measures, gates and prediction, before any network run.
- **Stage N**: the network runs, N0 without noise, N1–N3 the noisy rounds.

---

## In one page

**The goal.** Simulated SKY130 cells, each with its own mismatch draw, are joined in small layered networks. Three
groups, one function each, at 27 °C, typical corner, the family design point:
- NOT1, y = ¬x;
- ANDOR3, y = (x0 ∧ x1) ∨ x2;
- XOR3, y = x0 ⊕ x1.

Every cell is measured alone, the network's answers are **predicted before any network run**, with Lean's kernel as
the last word on each cell, and the network runs test the prediction.

**The instances.** 168 fresh instances: **60 NOT1, 39 ANDOR3, 69 XOR3**, sized from the yield lot by a written rule
(Appendix A.1).
Seeds from the hash of the commit that publishes this file (section 1); never extended, replaced or rerun.

**What is predicted.**
- **Eligible**: stage D holds at K0 under the kernel; for XOR3, also the 1 580 ns margin rule and bound (a)
  (A.2). On an eligible instance, the noiseless run N0 is predicted to the letter: every training word, cell bit and
  output.
- **Room** (room_K3): stage D holds at K3. On an eligible instance with room, each noisy round N1–N3 is predicted to
  give the same letters.
- **Without eligibility or room, there is no prediction.** N0 still runs on every instance whose stage D is done;
  on an ineligible one it is reported as "observed" and counts for no verdict (§3).

**What counts.** Two levels, judged separately: **K0** from N0, and **K3** from N1–N3, each round judged alone (rule
R1, Appendix A.4). An instance is counted only when its run completed and, for XOR3, every arrival lies in its
sealed range (Appendix A.3).
- **Established** for a group: at least 30 held for NOT1, 20 for ANDOR3, 20 for XOR3 at K0; 5 for every group at K3;
  and no counted instance refuted.
- **Refuted**: one letter, cell bit or output that differs on one counted instance.
- Otherwise: "held on n instances, not established".

**The barrier.** Each machine runs all its stage D work, then pushes **one** prediction record commit. No network run
starts on that machine until the commit is public and its files match their hashes on disk.

**Known in advance** (A.6). Even if every prediction is right, ANDOR3 and XOR3 may end "held, not established" at
K0. ANDOR3 is not expected to be established at K3.

**The scope.** Simulation only: one simulator, one corner, injected noise, no parasitics, no silicon.

---

## 1. The instances and the seeds

- **Seeds** are derived from the full 40-hex hash of a commit, with a label, by the rule of Appendix A.7.
  - **Rehearsal 2**: from the freeze commit's hash, label `kernel-R campaign v6 rehearsal 2`.
  - **The campaign**: from the hash of the commit that publishes this file, label `kernel-R campaign v6`. That
    commit touches no pinned file; the analysis checks this against the freeze's pin list.
- **The exclusion list** is a file inside the commit whose hash is used. It is built by hand from the seeds known to
  be used, each with its noise seeds `10 S + n` (Appendix A.7). There is no scan of every branch.
- **The draw result** (each seed, its group and its machine) is published in the commit that follows.
- **Fifteen machines**, K01 to K15, split by the draw alone (A.7).
- **One freeze commit, pushed once.** If a freeze must be redone, the old one stays public with the reason. Any
  rehearsal seed simulated under it joins the exclusion list.
- **Never extended, never rerun.** An incomplete run makes its instance "not completed", with its cause.

## 2. Stage D and the prediction record

- **Stage D**, per instance, on the same deck and seed, as at `321284af` §2: every R cell measured alone, fitted
  and gated at K0 and K3, with the Lean kernel as the last word (`Cell.Valid`); every inverter gated in the network
  deck; the prediction written (words, cell bits, outputs, skew slots, eligibility, room_K3). For XOR3, also the
  margin rule (A.2), the sealed arrival ranges (A.3) and the announced letter of every targeted read.
- **D4** is a pure audit: every instance is gated with the assumed bound 0.005; a separate solo-scan measurement on
  a sample fixed by the draw checks the bound, after the record commit (A.9).
- **Fail closed.** When the inverters' K3 budget is not ok, stage D is refused and the instance has no prediction.
- **One record commit per machine**, append-only, once every stage D job of the machine has a final status. It
  lists every instance drawn for the machine, failed ones included, with its status and cause, its eligibility,
  room_K3 and designation for N1–N3, its prediction files and the SHA-256 of every stage D file (A.14).
- **The barrier.** No network stage starts on a machine until its record commit is public, its stage D files are
  pushed, and every file on disk matches its hash in the record commit (A.14).
- **Nothing changes between D and N**: no size, threshold, instance list or limit. No per-instance seals, no
  duplicates.

## 3. The network runs

On each machine, after its barrier, in a fixed sequence whatever the results:
- **stage N0**: one noiseless run on **every** instance whose stage D is done. On an instance the record commit fixed as
  ineligible, N0 is "observed": it shows what such a network does where the rule abstains, and enters no verdict;
- **stages N1, N2, N3**: one noisy round each, only on the instances the record designates for noise (every eligible
  instance); room_K3 decides only what counts at K3;
- **control S**: one skew slot per both cell in every network run;
- **control U**, the final step: one untrained run per group, on the group's first eligible seed in draw order, once
  every machine's record commit is public (A.10); the analysis checks the seed and judges it.
- **The launcher compares nothing.** It records each run and its status; the one analysis compares the observations
  with the sealed predictions and assigns every verdict. Machines go at their own pace.
- **Noise**: the injected model of `321284af` §5a, unchanged; noise off in stage D and N0. Round `n` of seed `S` has
  noise seed `10 S + n`.
- **Nothing is rerun.** A run found interrupted makes its instance "not completed", never relaunched.
- The publications, the raw traces and their retention, the limits and the blocking checks: A.14.

## 4. The claims

Separate verdicts, per group and level (Appendix A.5): **K0** on N0 (counted by A.3); **K3** on N1–N3, by R1 (A.4);
**all three groups together**, per level, refuted if any group is and established only if each is; **U** and **S**.
The **XOR3 measures** (coverage, accuracy, per-network agreement) are reported, not verdicts. A premise violation at
K0 does not remove an instance from K3.

## 5. Rehearsal 2

- **Composition**: 6 NOT1, 6 ANDOR3 and **32 XOR3**, in the campaign's configuration, N1–N3, U, S and the D4
  audit included, with no conditional wave. The two small groups exercise their own chain end to end; the 32 XOR3
  put the effort on the part that changed.
- **Criteria** (A.8), applied when its analysis ends:
  - a different letter, cell bit or output on a counted instance, at K0 or K3, in any group: **a new freeze**;
  - fewer than 8 XOR3 counted at K0, or fewer than 3 XOR3 K3 candidates: **"not conclusive"**. Nothing is refuted.
    What follows is decided then, in its own file.
- **Zero-noise identity**, once, here (A.11).
- **A scientific refutation in rehearsal 2 is published**, even when all the software worked.
- The result, costs, limits and budget go into Appendix B.

## 6. The analysis

As in the function-family campaign:
- **one analysis**, at the end, frozen with the code;
- no letter, output or score of any network run is looked at before the last stage has ended on every machine;
- the analysis, on a machine that ran no instance, first makes the checks of A.12: per machine, regeneration of every
  prediction to the byte, order against the record commit, one record commit; globally, pins, the text's hash, the
  draw and the instance set;
- **a failed check can only lower a verdict**: a per-machine failure removes that machine's held instances, a global
  failure leaves nothing established, and an observed difference on a counted instance stays "refuted" (A.12).

## 7. The code

- **The launcher** is `campaign.py` at `5d02acce`, which already ran D then N on 12 machines. It executes the plan
  and records what happened. **One analysis assigns every verdict of Appendix A**, U's included.
- What the launcher keeps, removes and adds, and what the analysis reuses, file by file, with the SHA-256 checks:
  A.15.

## 8. Order

1. The code, with its tests.
2. **The freeze commit**, pushed once, with the exclusion list for rehearsal 2 and this text's SHA-256.
3. The rehearsal 2 draw result, in the next commit; rehearsal 2 runs.
4. **This file, pushed alone**, with Appendix B, `LIMITS.json` and the campaign's exclusion list, only if rehearsal 2
   shows no difference on a counted instance at either level, is conclusive on both floors, and has verified the
   zero-noise identity (A.11).
5. The campaign draw result, in the next commit.
6. On each machine: stage D, the record commit, N0, N1, N2, N3. Then, once every record commit is public, U.
7. The one analysis, then the report.

## 9. What this campaign cannot show

- Nothing about silicon, a layout, parasitics, another corner, or any noise but the injected model.
- **The XOR3 rule rests on a fitted law** (k = 22.362415809996453 ns/µs², thresholds −150 / +50 ns), validated on
  isolated cells in step 3 and, in networks, only on six rehearsal-1 networks.
- **room_K3** certifies each cell's and inverter's noise margin alone, not the effect of noise on arrival times. A
  K3 round can leave its sealed range.
- **The inverters' K3 noise allowance** is an estimate from two noise draws (98011 and 98014), the larger of each
  value taken.
- **Machine dependence** is covered only by the blocking chain check on each machine. There is no duplicate.
- **A lost machine loses its extracts and its raw traces**, which stay on it until the analysis ends; its published
  run records, which carry every verdict input, remain.
- **Raw traces.** For a run outside the retention list (every run but the XOR3 N0 and U), a diverging letter can be
  checked in the extract, but a voltage that is not in the extract cannot be looked up afterwards.
- **D4** rests on an assumed bound; the audit checks it on the 6th, 12th, … instance of each group and assumes no
  other instance of the group is worse than its worst audited one (A.9).
- **The seeds.** Whoever makes a seed commit could in principle try several. Any code change changes the seeds, and
  judging a seed set needs stage D on all 168 instances. The exclusion list comes from known used seeds, not a scan.

---

## Appendix A. The rules that fix a count or a verdict

### A.1 Sizes and thresholds

- Rule, fixed before the freeze from the yield lot already known, not after rehearsal 2: for each group, the
  smallest N such that, with every prediction right, P(fewer eligible instances than the group's K0 threshold)
  ≤ 5 % at L0, the lower end of the 90 % Wilson interval (z = 1.6449) of the yield lot's eligible rate, on its 56
  development seeds (`YIELD_LOT_RULE_2.md` §4). Binomial; it assumes no eligible instance is lost to an interruption
  or an arrival out of range. Computed by `sizes_v6.py`.
  - ANDOR3: 19/24 at K0, L0 0.6295, threshold 20: N = 39 (P 4.88 %; 38 gives 7.04 %).
  - XOR3: 13/24 under the v6 eligibility (A.2), L0 0.3788, threshold 20: N = 69 (P 4.76 %; 68 gives 5.67 %).
  - NOT1: 8/8, L0 0.7473, threshold 30: the rule gives 47; NOT1 is fixed at 60, above it (P(fewer than 30) at 60
    ≈ 1e-5).
  - In all, 60 + 39 + 69 = 168 instances.
  - "Adopt the rule: at most 5 % risk at the lower bound, that is 60 NOT1, 39 ANDOR3 and 69 XOR3." (decided
    2026-11-30)
- K0 thresholds: 30 held for NOT1, 20 for ANDOR3, 20 for XOR3. K3 threshold: 5 held for every group.

### A.2 XOR3 eligibility

For each both cell, c1_0 and c1_1, from stage D's record:
1. The kept reads are the two-port reads, in lesson and test slots, with arrivals at T + 2 400 / T + 2 400 ns. A
   two-port read off that schedule makes the cell not measurable.
2. A read is F when it has both an emission and a latch. One without the other makes the cell not measurable.
3. margin = min(arrivals) + 20 000 − latch, in integer ns.
4. The minimum margin over the kept F reads must be **≥ 1 580 ns** (1 579 fails). A cell with no two-port F read is
   ineligible. An s after an F in the lesson is the abnormal word: ineligible, reported loudly.
5. Each cell publishes its first-F margin, its lesson minimum and its overall minimum.

**Bound (a)**: the inverter's latch is `measures.K0.emit` × 20 µs, unrounded; the instance is ineligible if
latch > 10 750 ns.

**XOR3 eligible** = the kernel's K0 eligibility AND rule 1–4 on both cells AND bound (a). NOT1 and ANDOR3: the
kernel's K0 eligibility alone.

### A.3 Sealed ranges and "counted"

The ranges and bound (b) concern XOR3 only.
- **Ranges.** Per port, the grid instants of latch − 50 ns and latch + 50 ns, by the network's rule: the arrival
  after T is `400 · ceil((x + 2 400) / 400)` ns. The direct port is at T + 11 200 ns. If two schedules are possible,
  the seal covers both: F is announced if the rule gives F at both, otherwise the read abstains.
- **The guard**, 50 ns, is computed on N0 and applied as is to N1–N3.
- **Bound (b).** Every two-port read of a layer-1 cell in N0, lessons and tests (not the skew slots), is judged on
  its arrival dates first, before any letter. One arrival out of range: "premise violated, not counted". The instance
  is still published, at the top of the results if its word differs or its run was stopped by its own check.
- **Counted at K0** = eligible, N0 completed, and, for XOR3, every N0 arrival in range. A run stopped by its own
  check, with every recorded arrival in range, is completed and counts refuted. A crash, a timeout or an interruption
  is "not completed".

### A.4 K3 and rule R1

- **K3 candidate** = eligible (A.2) AND room_K3.
- Each round N1, N2, N3 is judged alone: dates first, against the same ranges as N0. A round with an arrival out of
  range has its letters not judged.
- **Refuted at K3** as soon as one round with its dates in range shows a different letter, or is stopped by its own
  check with no arrival out of range. A premise violation in one round never erases a refutation in another.
- Otherwise **"premise violated, not counted"** if any round is out of range.
- Otherwise **held** if the three rounds are complete and conform. A missing round means "not completed".

### A.5 Outcomes and XOR3 measures

- Per group and level: **established** at the threshold of held instances (A.1) and no refutation; **refuted** on
  one counted difference, which prevails over every count; otherwise "held on n instances, not established", "held on
  one instance", or "not established".
- **Observed runs**: the N0 of an ineligible instance is "observed". Its reads stay in the coverage denominator;
  its result enters neither accuracy nor any verdict.
- **U and S**: U is refuted if any R-cell read of a test slot in its record has an emission, whatever the record's
  status; it holds if the status is "done" and none has; otherwise it is "not completed". "No eligible U" and "U not
  designated": A.10. S is judged on the skew slots recorded in the network run records, whatever each record's
  status: it holds if every both cell stays silent in every recorded skew slot, and is refuted otherwise; the report
  lists, next to it, the runs that did not finish, with their status. Neither changes a group's verdict.
- **XOR3 measures**, over the targeted reads: the two-port reads of both cells in N0, lessons and tests, fixed from
  the plan, not from the traces.
  - Coverage = reads with a prediction / reads of all drawn XOR3 instances. Two causes kept apart: "abstention by the
    rule", "no prediction because of a failure".
  - Accuracy = correct / issued and verified. Issued but unverified reported apart. The headline is over all sealed
    letters, with F only and s only beside it.
  - Per-network agreement, over the networks with at least one prediction: agreeing, disagreeing (one wrong verified
    letter is enough), incompletely verified. Networks entirely in abstention are counted apart.
  - An eligible-only line, labelled, never a headline.

### A.6 Known in advance

At 60 / 39 / 69 (`sizes_v6.py`), binomial at the lot's point rate / its lower 90 % bound:

- P(not established at K0 | every prediction right): NOT1 ≈ 0 / ≈ 0.001 %; ANDOR3 ≈ 0.003 % / ≈ 4.9 %; XOR3
  ≈ 0.001 % / ≈ 4.8 %. With one eligible instance lost: ANDOR3 ≈ 0.006 % / ≈ 7.0 %; XOR3 ≈ 0.001 % / ≈ 5.7 %.
- At K3, expected candidates: NOT1 37.5 / 20.9, ANDOR3 4.9 / 2.0, XOR3 17.2 / 9.3. P(fewer than 5): NOT1 ≈ 0 / ≈ 0,
  ANDOR3 ≈ 45 % / ≈ 95 %, XOR3 ≈ 0.003 % / ≈ 3.5 %. **ANDOR3 is not expected to be established at K3** (its
  expected count is below 5), so neither is "all three groups together" at K3.

### A.7 Seeds

- Group by group, in the fixed order NOT1, ANDOR3, XOR3, for `k = 0, 1, 2, …`:
  `H = SHA-256(commit + "|" + label + "|" + group + "|" + str(k))`, read as a big-endian integer, with `commit` the
  40-hex hash; candidate `S = 10 000 + (H mod 90 000)`. This is `draw_seeds.draw`'s formula at `5d02acce`, with the
  commit and the label in place of the beacon and the round.
- A candidate is kept if it is not in the exclusion list, not already kept in any group, and none of `10 S + j`,
  j = 0 to 3, is in the list (`draw_seeds.draw`'s test).
- The first kept seeds of each group are its seeds, in draw order (campaign 60, 39, 69; rehearsal 6, 6, 32).
- **The split.** Within each group, seeds are dealt in draw order to K01, K02, …, K15, one machine at a time in
  turn. When the group changes, dealing continues from the next machine, not from K01. In the campaign:
  - NOT1: 4 per machine, the last on K15;
  - ANDOR3, from K01: 3 on K01–K09, 2 on K10–K15;
  - XOR3, from K10: 5 on K10–K15 and K01–K03, 4 on K04–K09.
- Rehearsal 2 uses the same 15-machine split: NOT1 on K01–K06, ANDOR3 on K07–K12, XOR3 from K13: 3 on K13–K14,
  2 on K15 and K01–K12.
- **The exclusion list** holds every seed and every noise seed already used, with no bound on their size: the
  layered campaign's `EXCLUDED.json` on `main`, rehearsal 1, the yield lot, the XOR study steps 1–3, earlier
  campaigns, and, for the campaign, rehearsal 2 and any rehearsal simulated under a superseded freeze.

### A.8 Rehearsal 2

- A new freeze on any different letter, cell bit or output on a counted instance, at K0 or K3, in any group.
- "Not conclusive" with fewer than 8 XOR3 counted at K0, or fewer than 3 XOR3 K3 candidates. This floor makes the
  rehearsal readable; it is not statistical power.
- "Not conclusive" also while the zero-noise identity is unverified (A.11).
- Reported: the rate of instances lost by interruption, per machine.

### A.9 D4

- **What 0.005 is.** An assumed bound: `d4_stage` in `calibration.json`, the maximum of six 2x development
  measurements rounded up; twelve such measurements exist, all below it (max 0.00405) [`321284af` §8]. It enters every
  cell's gate budget, `H_D4 = ceil((2 if both else 1) × d × d4_stage)` (`fit.py`), so it bears on K0 eligibility and
  room_K3.
- **The audit**, a separate measurement: a stage D run with solo scans on the 6th, 12th, … instance of each group in
  draw order (campaign 10 NOT1, 5 ANDOR3, 8 XOR3; rehearsal 2: 1, 1, 5). It runs on the machine holding the
  instance, after that machine's record commit is public, alongside its network runs, so it cannot touch any
  prediction. Its own gate is not used. Every measured value is published. An audited instance whose stage D is not
  done has no audit, and no other instance replaces it.
- **The rule.** Every instance is sealed with D4 = 0.005. If the maximum D4 measured by the audit of a group is
  strictly above 0.005, the analysis rechecks, with that maximum, the margins of every counted instance of the group,
  the audited instances included, at each level concerned. An instance that keeps its margin keeps its verdict. An
  instance that loses its margin is marked "premise flagged (D4)" and does not count towards the threshold of held
  instances. A refutation already observed stays counted and also carries the mark. The sealed predictions are
  unchanged.
- A D4 exceedance triggers a check of the group's margins; it is never enough to refute a prediction.
- **Declared limit**: the check assumes no instance of the group is worse than its worst audited one.
- For information: in rehearsal 1, the largest audited D4 was NOT1 0.000055, ANDOR3 0.0039, XOR3 0.0031.

### A.10 Control U

- U is the final step. Once every machine's record commit is public, every prediction is published, and the first
  eligible seed of each group in draw order is known from the records.
- U runs once per group on that seed. Any machine may run it: U is deterministic and needs only the spec and the
  seed. Its run is published on that machine's results branch.
- The analysis checks that U ran on the designated seed; a run on another seed is reported and not used. Without a
  run on the designated seed, U is "not completed".
- "No eligible U": every seed of the group is recorded ineligible.

### A.11 The zero-noise identity

- **The case, fixed in advance**: the first XOR3 seed of rehearsal 2 in draw order. It is known from the draw, and by
  A.7 it goes to K13 (NOT1 fills K01–K06, ANDOR3 K07–K12, so XOR3 starts at K13). K13 runs the control after its
  own barrier, without waiting for other machines' record commits.
- If it cannot run (for example, its stage D is not done), it is "not run", with the cause, and the report says the
  zero-noise identity remains unverified. No other seed replaces it.
- It runs whether the seed is eligible or not: it compares N0 with the noise path at amplitude 0 and needs no
  prediction.
- **Unverified counts as "not conclusive"** for §8 step 4: this file is not pushed for the campaign until the identity
  is verified.
- Once, in rehearsal 2: the same case goes through N0 and through the noise path at amplitude 0. Their scientific
  outputs must agree: the same words, lessons, tests, skews and emissions, with u equal to ±1 in the record's last
  digit. Latch dates and inverter x readings are listed, not judged. If they do not agree: a new freeze.
- If the campaign uses the same code and configuration for both paths, this control is enough. A change that touches
  either path is a reason to run it again.

### A.12 The analysis's checks

- **Per machine**:
  - **regeneration**: the stage D files are read from the machine's results branch and must match the SHA-256 in
    its record commit; every prediction, regenerated from them, is byte-identical to the record commit's;
  - **order**: every published run record is later than the time GitHub records for that commit;
  - **one record**: the record branch holds exactly one commit above its base, the draw-result commit (§1): the
    rehearsal 2 draw result for `-rehearsal2-records-Knn`, the campaign draw result for `-records-Knn`; that commit
    only adds files to its base's tree, and deletes or changes none;
  - **results append**: from the draw-result commit to its tip, the results branch is a line of commits, each only
    adding files to the one before it.
- **Global**:
  - **pins**: the commit that publishes this file touches no pinned file;
  - **text**: this file's bytes, from its start to the line before the heading line that begins `## Appendix B`,
    have the SHA-256 recorded at the freeze;
  - **draw**: the draw recomputed from the commit's public hash and the exclusion list held inside that commit
    equals the published draw; otherwise the analysis refuses;
  - **instances**: no record lists an instance outside the draw, or one listed in another record: no instance can
    ever be added. A machine that publishes no record fails its own check (one record): its instances have no
    prediction, and the others still count;
  - **limits** (campaign): the commit the seeds come from contains `LIMITS.json`, equal to the limits written in
    Appendix B.
- **A failed check can only lower a verdict.**
  - A per-machine check fails: that machine contributes no held instance.
  - A global check fails: nothing is established.
  - In both cases, an observed difference on a counted instance stays "refuted", whatever check failed.

### A.13 The run record and the extract

- **The verdicts need only the run record** (`noisy_record.json`, published after each stage): `compare_d.compare`
  (`5d02acce`, which `compare_d2.compare` calls) reads the letters from it, and `arrival_bound.check_record`
  (`b68fcccc`) reads the first-layer slot and arrival dates from it. Neither reads the extract.
- **U's record** is `untrained_record.json`, published like the other run records; the analysis judges U from it
  alone. The fields it needs are in that file (`controls2.untrained`, `5d02acce`): `status`, `tests` (the test slots),
  and for each test slot its `reads` with `layer`, `index` and `emission`, and its `info.pattern`.
- **The extract** is written after every N run (not U; U has none) and kept on the machine with its SHA-256
  published. An extract the analysis designates is published and must match that SHA-256; otherwise it is reported
  and not used.
- **The extract's signals** (`trace_extract.py` at `5d02acce`): the time vector; per R cell, its latch node
  `v(x<c>.p)` and, per port, `v(x<c>.vmem<p>)` and `v(x<c>.x<p>.sum)`, whose difference is the stored voltage u_p;
  per inverter, `v(xn<j>.p)` and `v(xn<j>.vq)`. Original columns, not resampled.
- **With them**: the run's record (letters, arrival dates, status).
- **Why they suffice for a divergence like ssFF → sssFF** (rehearsal 1, seeds 27735 and 88529): such a divergence is
  one read whose cell did not latch. The extract shows, for that read, the stored voltage on each port, whether and
  when the latch node rose, and when the inverter feeding the other port fired. Those are the quantities of the
  margin rule (A.2) and of the step 1–3 replays. Internal nodes outside this list cannot be looked up afterwards.

### A.14 Records, publications and traces

The operational rules of sections 2 and 3, unchanged.

- **The record commit, one per machine.** When every stage D job of the machine has a final status, the machine
  pushes one commit to its own record branch (`evidence/campaign-v6-records-K01` … `K15`; in rehearsal 2,
  `evidence/campaign-v6-rehearsal2-records-K01` … `K15`), listing **every instance drawn for it**, failed ones
  included, with:
  - its status (done, or failed with the cause: for a failed stage D, the simulator's own status message);
  - its eligibility, room_K3 and designation for N1–N3;
  - its prediction files themselves, and the SHA-256 of every stage D file, a failed instance's included.
- **Append-only**: one commit above its base, the draw-result commit (A.12), that only adds files to the base's tree,
  all under `campaign-v6/records/Knn/`; it deletes or changes none of the base's files. The driver refuses a second
  push; the analysis checks it. After a crash between the push and its local record, a restart accepts the remote
  commit only when the branch holds exactly one commit above its base, that commit only adds files, and the files it
  adds are identical to the local record; any other case is refused.
- **Stage D files.** Right after its record commit, and before N0, each machine pushes its stage D files to its
  results branch (`evidence/campaign-v6-Knn`; in rehearsal 2, `evidence/campaign-v6-rehearsal2-Knn`; below). The
  analysis reads them there (A.12).
- **The barrier.** No network stage starts on a machine until its record commit is public (fetched by name), its
  stage D files are pushed, and every file on disk matches its hash in the record commit. The driver checks this at
  every start, resume or new container.
- **Order on each machine**: every stage D ends, then the record commit becomes public and the stage D files are
  pushed, then the network runs may start. Each machine goes at its own pace; U runs at the end (A.10).
  No per-instance seals, no duplicates.
- **The launcher compares nothing.** After each network run it keeps the observations the analysis needs (in
  particular the letters, the available arrivals and the run's status). After each N run (N0–N3, NZ, the D4 audit),
  once the extract is verified, it deletes the raw trace, except for the runs designated before execution; if the
  extraction or its verification fails, it keeps the raw trace and reports the incident. U has no extract; its raw
  trace is always kept, and its SHA-256 is published. The central analysis compares the observations with the sealed
  predictions and assigns the verdicts. Machines therefore go on at their own pace. The extract: A.13.
- **The retention list**, fixed by this text and so by the draw: the raw trace of **every XOR3 N0** and of **every U
  run**, in rehearsal 2 and in the campaign, ineligible instances included. In rehearsal 1 the observed word was
  enough to see the extra s, but it was the trace that allowed going back to the voltages and arrival times. The D4
  sample answers another question, the 0.005 bound, and plays no part in it.
- **Publication.** After each stage, each machine pushes once to its own evidence branch (`evidence/campaign-v6-K01`
  … `K15`; in rehearsal 2, `evidence/campaign-v6-rehearsal2-K01` … `K15`), with the pushes approved in advance: for
  each network run, the small run record (letters, first-layer arrival dates, status: `noisy_record.json`, or
  `untrained_record.json` for U), the SHA-256 of its extract and the SHA-256 of any retained raw trace (U has no
  extract: for U, the SHA-256 of its retained raw trace); the statuses; the D4 audit's records. The `-records-Knn`
  branches hold only the predictions published before the network runs; these `-Knn` branches hold the results.
  Each push only adds files, under `campaign-v6/results/Knn/`, to the tree before it (the draw-result commit's for
  the first); a file never changes, so a status is a new file per stage.
- **Extracts and raw traces stay on the machine** until the analysis ends. Only those the analysis designates are
  published, each checked against its published SHA-256 (A.13). This is enough because every verdict is computed from
  the run record (A.13). Publishing every extract would be about 15–20 GB for the campaign; GitHub recommends staying
  under 5 GB per repository, and a refused push mid-campaign would force improvisation.
- **Limits**: `10 × ceil(2 × expected / 10)`.
  - Rehearsal 2 runs with the limits of the frozen template.
  - The campaign's network limits (N, U and the D4 audit) are computed by this rule from rehearsal 2's measured costs.
    They are written in Appendix B and in `campaign-v6/LIMITS.json`, an unpinned file pushed in the commit that
    publishes this file. In campaign mode the launcher reads them there, and refuses if the file is absent or
    malformed.
  - The D4 audit's limit follows stage D's rule, since it reruns a full stage D with solo scans.
  - The v5 step's limit is 600 s.
- **Blocking checks** at every driver start: the environment check, and the chain check, a byte replay of
  XOR3_88529 case 3 against its frozen reference. A machine that fails runs nothing.
- **Resume: nothing is rerun.** A run found interrupted makes its instance "not completed", never relaunched.

### A.15 The code, file by file

The detail of section 7, unchanged.

- **Its order on each machine** becomes: every stage D ends, then the record commit becomes public and the stage D
  files are pushed, then the network runs may start; today each instance goes from its own stage D straight to its
  N0. Other machines go at their own pace.
- **Kept as they are**: the instance steps (deck, inverters, stage D, the local seal folder, N runs through
  `controls4.py`), the K3-budget refusal, nothing rerun, the time limits, the disk guard, the template and pin check.
- **Removed or replaced**, because they act on a result or follow the old design: noisy rounds only on room_K3;
  the comparison after each run and the deletion of the raw trace when it "agrees"; verdicts and eligibility copied
  into each machine's result; U on the first eligible instance of that machine, and U's raw kept only when it fails;
  the per-instance seal push and its wait; the remote duplicate; stage D with the audited instance's own solo value.
- **Added**: the record commit and the barrier; the seed rule and split; designation from the record; U as the final
  step, from the published records, with no waiting deadline; the two phases on each machine; the retention rule; the
  per-stage publication; the separate D4 audit measurement; the draw check.
- **The analysis** reuses, as libraries, `compare_d2.compare`, `analysis.regenerate`, `d4_regate.py` and
  `layer_d4` adapted to A.9. `check_draw` is not reused: it is built around the old draw (beacon signature, announce
  branch and its time). A new, short draw check replaces it; the check itself stays mandatory (A.12).
- **From `draw_seeds.py`**, only the exclusion test (the seed and its noise seeds `10 S + j`, j = 0 to 3) and the
  formula that turns a hash into a seed (A.7). The all-branch scan and the beacon draw are not reused.
- **Reused from v5 at `b68fcccc`**, by SHA-256, after a review confirms they apply Appendix A: `eligibility_v5.py`,
  `arrival_bound.py`, `stage_d7.py`, the K3 functions of `v5_rules.py`, the measures of `report_v5.py`, and the logic
  of `analysis_v5.regenerate_v5`. The review checks in particular what the 1 580 ns margin measures and to which reads.
  A function that already computes the right quantity is not rewritten.
- **`from_v5.py`** holds the only two functions kept from `analysis_v5.py` and `launch_v5.py` of `b68fcccc`, bodies
  unchanged, with the helpers they call: `regenerate_v5` (with `regen_d6`) and `blocking_checks` (with
  `container_id`, `uptime_s`, `raw_without_date`, `raw_sha256_without_date`). The two v5 files are not in the tree; a
  test loads the originals from `b68fcccc` and checks identical outputs on the same inputs.

## Appendix B. Rehearsal 2 (filled before this file is pushed)

Rehearsal 2 ran from the freeze `08a14148` and its draw-result commit `9a42fb37` (6 NOT1, 6 ANDOR3 and 32 XOR3 on
K01 to K15), with the limits of the frozen template. The one analysis, run twice, gave byte-identical results
(`RESULTS.json` SHA-256 `acb0e78e94844eaf06b9867ccf79aca7e37249662617daf077ec3092c0dee370`).

### B.1 Result

- **A.8: conclusive.** 23 XOR3 counted at K0 (floor 8) and 7 XOR3 K3 candidates (floor 3). No letter, cell bit or
  output differs on any counted instance (F letters only: 138 of 138; eligible only: 236 of 236). No refutation in
  any group, so no new freeze.
- **Per group and level:**
  - NOT1: K0 held on 6 of 6, "held on 6 instances, not established" (threshold 30); K3 held on 6, "established".
  - ANDOR3: K0 held on 5, observed on 1 (18786), not established (threshold 20); K3 held on 1 (49537), no room on 4.
  - XOR3: K0 held on 23, observed on 9, "established"; K3 held on 7 (12870, 39594, 42795, 81201, 91388, 91591,
    98814), no room on 16.
- **Zero-noise identity (A.11)**: verified on XOR3_62112 (K13).
- **U**: held in all three groups (NOT1_95629, ANDOR3_99620, XOR3_62112), run on K08. **S**: held, 217 slots.
- **D4 (A.9)**: no exceedance in any group; every audit has a value.
- **A.12**: every check ok, global and per machine.
- **Instances lost by interruption**: 0 on every machine.
- **Not completed**: XOR3_88592 (K04), N1 to N3, a simulator failure ("Too many iterations without convergence"),
  not an interruption. It is held at K0 and has no room at K3, so no verdict depends on it.

### B.2 Measured costs

Wall time in seconds, from the 15 results branches' status files (maximum / mean):

| Kind | NOT1 | ANDOR3 | XOR3 |
|---|---|---|---|
| Stage D | 227.0 / 205.2 | 2 995.6 / 2 794.6 | 3 737.0 / 3 206.8 |
| Inverters | | | 374.3 (max) |
| D4 audit | 225.5 | 4 422.9 | 6 374.4 / 5 394.4 (5 audits) |
| N0 | | | 2 703.3 / 2 360.1 |
| N1 | | | 3 454.1 / 3 106.5 |
| N2 | | | 3 470.4 / 3 112.6 |
| N3 | | | 3 373.2 / 3 052.3 |
| N, any round | 146.2 (max) | 2 572.3 (max) | 3 470.4 (max, XOR3 N2 on K07) |
| U (K08) | 25.8 | 121.8 | 177.7 |

The zero-noise run NZ took 2 650.4 s. Rehearsal 2 used 138.4 core-hours in all: per instance NOT1 0.22, ANDOR3 2.79,
XOR3 3.46; per D4 audit NOT1 0.06, ANDOR3 1.21, XOR3 1.49; NZ 0.73. The slowest machine, K09, ran 5 h 53 min 54 s
(17:11:35Z to 23:05:29Z).

### B.3 The campaign's network limits

By A.14's rule, `10 × ceil(2 × expected / 10)`, applied to each kind:

- **expected** = the largest wall time of the kind measured in rehearsal 2: N 3 470.4 s, U 177.7 s, D4 6 374.4 s.
- N: 10 × ceil(694.08) = 6 950; U: 10 × ceil(35.54) = 360; D4: 10 × ceil(1 274.88) = 12 750. The D4 audit's limit
  follows stage D's rule (A.14): the same rule, on the audit's own measured time.

  ```json
  {"N": 6950, "U": 360, "D4": 12750}
  ```

The same values are in `campaign-v6/LIMITS.json`. Every other limit is the frozen template's; stage D's stays at
7 200 s (largest measured 3 737.0 s).

### B.4 Sizes

Measured on the 15 results branches (mean / maximum per instance or per run):

- **Stage D files** (the files of each instance's record): NOT1 5.46 / 5.48 MB, ANDOR3 1.18 / 1.22 MB, XOR3 13.23 /
  13.35 MB. For the campaign: 60 × 5.46 + 39 × 1.18 + 69 × 13.23 = 1.29 GB.
- **A run record** (`noisy_record.json`): about 0.01 MB per NOT1 run, 0.03 MB per ANDOR3 run, 0.04 MB per XOR3 run.
- **The extract** stays on the machine (A.14); only its SHA-256 is published, so its size is not measured here.
- **The raw trace**, from each run's digest: NOT1 N0 0.02 / 0.03 GB, N1 to N3 0.04 / 0.05 GB; ANDOR3 N0 0.94 /
  1.02 GB, N1 to N3 1.46 / 1.60 GB; XOR3 N0 1.61 / 1.85 GB, N1 to N3 2.25 / 2.69 GB.
- **A D4 audit's published files**: NOT1 0.19 MB, ANDOR3 1.64 MB, XOR3 1.92 / 2.18 MB.
- The 15 results branches hold 482 MB in all (28 to 41 MB each).

### B.5 Disk

- **Measured**: 56 to 59 GB free at launch and 50 to 52 GB at the lowest on every machine, so a peak occupation of at
  most 9 GB per machine. The OUTROOT held 3.5 to 6.1 GB at the end, retained raws included.
- **For the campaign**, an estimate: up to 5 retained XOR3 N0 raws per machine, 5 × 1.85 = 9.3 GB, beside up to 4
  runs in progress, at most 4 × 2.69 = 10.8 GB, so about 20 GB at the peak, plus a few GB of other files. The launch
  needs 40 GB free (`disk_launch_gb`), and a step starts only while 20 GB are free (`disk_guard_gb`).

### B.6 Budget and duration

From rehearsal 2's core-hours per instance and per audit, for 60 NOT1, 39 ANDOR3 and 69 XOR3 with 10, 6 and 11 D4
audits:

- instances: 60 × 0.22 + 39 × 2.79 + 69 × 3.46 = 13.2 + 108.8 + 238.7 = 360.8 core-hours;
- D4 audits: 10 × 0.06 + 6 × 1.21 + 11 × 1.49 = 0.6 + 7.3 + 16.4 = 24.3 core-hours;
- **about 385 core-hours in all**, U and NZ aside (rehearsal 2's U took under 6 minutes; the campaign has no NZ).
  The same rates give 138.2 core-hours for rehearsal 2, against 138.4 measured.

Per machine, the busiest by this count is K03 (4 NOT1, 3 ANDOR3, 5 XOR3, and 2, 1 and 2 audits): 30.9 core-hours,
against 11.2 on rehearsal 2's K09. The duration per machine, all machines in parallel, is about 8 to 9 h. K03's 30.9
core-hours on its 4 cores, fully used, take 7.7 h. To that comes the end of its last chains, when fewer than 4 runs
remain: up to about one N round, 1 h. Rehearsal 2's elapsed times do not scale to the campaign: no rehearsal-2 machine
had more than 3 instances, so its 4 cores were not kept busy.

The longest single chain is about 5.8 h: stage D 3 737 s, inverters 374 s, the D4 audit 6 374 s (beside N0), then
N1 to N3 at 3 470 s each. U follows on one machine, once every record commit is public.

### B.7 Compute limit

None.

### B.8 The campaign's exclusion list

`campaign-v6/EXCLUDED_CAMPAIGN.json`: every number of the rehearsal-2 list (`EXCLUDED_REHEARSAL2.json`, 16 299), and
the 44 rehearsal-2 seeds with 10 S + 0..3 (220 numbers, none already listed): 16 519 numbers.

- No seed outside this list was simulated since the rehearsal-2 list was built. The only other runs, the test
  suite's (NOT1 6212, 6213 and 6217 to 6220, yield-lot seeds), are already in it.
- No rehearsal ran under a superseded campaign-v6 freeze. Rehearsal 1 ran under the withdrawn campaign's freeze
  `5d02acce`, and its seeds are already in the list.
