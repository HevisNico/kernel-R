# Campaign v7: terminal-only self-trim on the v6 XOR3 networks, predictions [SET (completed text)]

**Status: [SET completed after the rehearsal; frozen text at the freeze; dated by the announce commit (E.1), not yet pushed].** Nothing here is in force until the freeze (section 9). Every value
written `⟨P-n⟩` is a placeholder; every `[OPEN D-n]` is a decision not yet taken; every `[SET …]` is a switch or
table cell completed from the rehearsal (C.10). Placeholders and decisions are listed in
`OPEN_ITEMS.md`. The appendices are `APPENDIX_A_CALIBRATION.md` (the controller and its procedure),
`APPENDIX_B_NETWORK.md` (the network, taken from v6), `APPENDIX_C_RULES.md` (outcomes, verdicts, analysis, restart
rules), `APPENDIX_D_BUDGET.md` (the proof budget) and `APPENDIX_E_DRAW.md` (the draw, the integrity measures and the
exclusion list).

**One change from v6.** Campaign v7 changes one thing with respect to campaign v6
(`research/layered-networks/campaign-v6/PREDICTION.md`, "v6" below): every trainable cell is **self-trimmed by a
terminal-only controller** before training. The network, its topology, its rules and its arrival windows are v6's
XOR3 network, unchanged (Appendix B). v7 tests the self-trim, not depth.

**Words.** As in v6: **K0** is the noiseless level, **K3** the level with the injected noise allowance; **F / s** a
cell's letter in a read (fires / stays silent); a **seal** is the prediction committed and public before the first
network run of its instance. New here: an **arm** is one of the two treatments of the same seed (self-trim or sham);
the **controller** is the external calibration algorithm of Appendix A; a **trajectory** is the full sealed record of
a network run (every training word, every cell bit, every output, every skew slot, and every arrival window).

---

## 1. The claim

v7 tests one sentence. If, and only if, the results give it (section 5), the report states it in these words:

> "On each of the N fresh networks drawn, the cells acquired their margin through their own reads and writes, driven
> by an external controller; the trajectory announced before the first network run was then realised, up to the
> tested depth."

Here N = 60 seed pairs; "fresh" means drawn from a public random beacon after the plan is dated and outside an
exclusion list built by construction (section 6); "their own reads and writes" means the cells' own latch outputs and
their own write paths, the computation being done by the external controller (section 2); and **"the tested depth" is
v6's: the three-layer XOR3 network with its inverter front end** (section 3). The claim says nothing about deeper
networks.

What is new is not the mechanism. Foreground calibration of analog cells from their own measured response is old
(auto-zero and offset correction, factory trim) and so is local adaptation of stored charge (floating-gate synapses
whose update rates are equalised on chip, already cited in `docs/RELATED_WORK.md`). The claimed novelty is (i) the
window theorem that says how much measurement error a one-write trim tolerates, (ii) a trim computed from terminal
measurements alone and applied by the cells' own write paths, and (iii) a network-level prediction preregistered and
tested on fresh, publicly drawn instances, with a paired sham control on the same seeds. We call the mechanism
**automatic calibration from local measurements**.

## 2. The mechanism: automatic calibration from local measurements

An **external controller** calibrates every trainable cell of the network before training, the read groups of a phase in parallel,
under a strict boundary (Appendix A, A.1):

- **It may only**: send probes through declared inputs (each port's input pulse amplitude); read the cell's terminal
  response (its latch output: fire or no fire); compute with **one frozen algorithm, identical for every cell**;
  command the two dose levels, the per-port write gates, reset and preset.
- **The cell receives a real write pulse** at a sub-threshold amplitude. The trim is not a change of the deck.
- **The simulator's internal voltages** are used only to verify and to seal, never to choose a dose.
- **Bench criterion.** The same controller could drive the same cell on a bench with the declared signals alone.
  This requires test access to each cell's inputs, gates, reset and preset during calibration (an ideal router in
  simulation; a limit, section 7).

**Procedure**, as validated terminal-only in the feasibility study (detailed in A.2–A.6):
1. *Calibration session*, a separate simulator session under its own noise seed (C.6). The crossing is the probe
   amplitude at which the latch fires, found by bisection in log amplitude (14 reads over [0.1, 8.0]). Nominal writes
   at half the lower end of the current bracket (sub-threshold) are repeated, at most 6, until the bracket's upper end
   is at or below the training amplitude; the fractional stop is found by local interpolation between the last silent
   and the first firing state, which does not multiply the dose error by the number of steps. One write at k = 1/4
   calibrates the fractional dose. Stage D and every run then start a new session from the same preset.
   The session runs once per seed and is shared by both arms.
2. *Trim write*, at the preset, before training: one fractional write per port, at half the initial crossing,
   with the two dose levels switched for that write only and the write gate open on that port only. A both cell is
   trimmed by one group write that splits the shift equally. A computed write below the minimum usable dose τ_min is
   skipped (the skip rule). The target phase is **(step − τ_min)/2** (A.5); there is no maxWrites variant. τ_min is a
   parameter of the frozen controller: 1/64 in the rehearsal, max(measured value, 1/64) in the campaign.
3. The controller's commands are **sealed**, and replayed at the preset at the start of every network run, N0 and
   every noisy round; the controller is never run again (A.7). *Training* then proceeds with the nominal levels.

The algorithm, its constants and its code are frozen before the rehearsal (section 9). The algorithm holds no
constant other than what it measures at the cell's terminals, plus the gate type and the declared schedule.

## 3. The network

**v6's XOR3 network, unchanged**: y = x0 ⊕ x1, three R-cell layers with the inverter front end, its deck, schedule,
test patterns, eligibility rule (v6 §2, A.2: the kernel's K0 gate, the 1 580 ns margin rule and bound (a)) and sealed
arrival ranges (v6 A.3), at 27 °C, typical corner, the family design point (Appendix B). There is no new
composition. One v6 rule is made stricter by v7's counting (section 5): an arrival out of its sealed range is a
failure of the arm, not "premise violated, not counted".

v7 runs no other network: there is no five-layer annex (D-14, decided: no).

## 4. The design

- **N = 60 fresh seeds**, each run in **two arms on the same mismatch draw and the same noise draws**. The
  calibration session runs **once per seed** and is shared by both arms; the trim plan computed from it is sealed and
  replayed at the preset at the start of stage D, N0 and each of N1–N3:
  - **self-trim arm**: the plan replayed with the trim write gates as computed;
  - **sham arm**: the same plan, slots and level commands, with every trim write gate **closed** (a sham trim). The
    two arms differ only by the fractional writes.
- **The sham arm replicates v6 on new seeds**: it is v6's XOR3 network, untrimmed. The shared calibration is a
  separate session, and both arms start from the same preset, so the sham arm's runs start from v6's state. It is
  the real "before" of this campaign, on the same seeds as the self-trim arm.
- **Levels** as in v6: **K0** (one noiseless run, N0) and **K3** (three noisy rounds N1–N3, each judged alone, rule
  R1). The claim therefore needs every counted noisy round of the self-trim arm to hold, on every seed.
- Each arm of each seed has its own stage D and its own seal, committed and public before any network run of that
  seed (the barrier, C.6).
- **The trim write under noise.** The sealed trim write, replayed in each noisy round, sees that round's noise. The
  sealed K3 budget includes this write error as an explicit term, measured in the rehearsal; as a fallback, the
  rehearsal shows it negligible by a criterion fixed in advance. Which applies is decided from the rehearsal, before
  the announce commit (D.4).
- **Compute budget**: about 4 h per XOR3 arm; about 500 machine-hours for the campaign, about 1 day on 20 machines,
  to be confirmed in the rehearsal ⟨P-3: corrected by the rehearsal, the figures above are too low: about 5.1 CPU-h per arm (stage D, N0, N1–N3), about 3.5 CPU-h of calibration per seed with single-port probes, about 3.6 CPU-h per audited seed for D4 (both arms); in all about 860 CPU-h for 60 seeds and 10 D4 audits (about 800 without single-port probes), about 13–14 h of wall time on 20 machines with 3 seeds each and 4 cores⟩. Running two 2-thread runs side by side on a 4-thread machine is
  [OPEN D-13 closed: not adopted; it was not tested in the rehearsal, and runs use one configuration (threads 1)], adopted only if the rehearsal shows it byte-identical to the 4-thread runs.

## 5. Outcomes, fixed in advance

**Holds.** An arm *holds* on a seed when its complete sealed trajectory is realised at K0 **and** in each of the
three K3 rounds: every training word, cell bit, output and skew slot, and every arrival inside its sealed range. A seed for
which an arm has no seal at a level (not eligible, no room, a failed stage D) is **unpredictable** in that arm and
counts as a **failure** of that arm, never as an exclusion. Interruptions and abstentions are counted as failures
and named one by one, after the mandatory reruns (at most three per step) of platform interruptions (C.8).

**Primary outcome.** The four-cell paired table over **all 60 seeds**, every drawn seed in the denominator:

| | sham holds | sham fails |
|---|---|---|
| **self-trim holds** | both hold | trim only |
| **self-trim fails** | sham only | neither |

- **The claim of section 1** is established **iff the self-trim arm holds on 60 / 60**. With 0 failures in 60, the
  one-sided 95 % upper bound on the self-trim failure rate is 1 − 0.05^(1/60) ≈ 4.9 %, for independent and
  representative seeds; a bound below 1 % would need 299 seeds. One failure in the self-trim arm refutes "each of
  the N"; the report then gives the table and the failure, nothing softer.
- **The paired comparison**: an exact one-sided McNemar test on the discordant cells (trim only against sham only),
  α = 0.05 (C.3).
- **What the primary McNemar test shows, and what it does not.** The sham arm fails partly by construction: wherever
  its untrimmed cells have no room at K3, it has no K3 seal, and "unpredictable" counts as a failure. So the primary
  test mostly reflects **"the trim gives room"**. The informative comparisons are the secondary ones below.
- **Equal denominators.** Every count is over all drawn seeds. On that denominator v6 held under noise on **6 of 69**
  XOR3 instances (its K3 held count over all 69 drawn); v6's counts over eligible instances are not comparable with
  v7's 60 / 60 and are not used. The comparison that counts is the sham arm on the same 60 seeds.

**Secondary outcomes**, preregistered:
1. **Conformity to the noiseless seal** (with a test; not selected on a post-treatment variable). For each arm,
   over all 60 seeds: is the observed trajectory of every run, N0 and N1–N3, the one the arm's **K0 seal** predicts,
   room or not? An arm with no K0 seal counts as not conforming. Paired table and exact one-sided McNemar test,
   α = 0.05 (C.4). This is the measure behind v6's 26 of 226 noisy rounds without room that differed from the word
   sealed without noise.
2. **Restricted comparison** (descriptive, no test): the primary comparison restricted to the seeds sealed in both
   arms, with per-round agreement there. It conditions on a quantity the trim itself changes (C.4).
3. **Letters against outputs** (descriptive, no verdict): every completed run of both arms classed against the arm's
   K0 trajectory (letters only, a lower-layer cell bit, a wrong output with or without a letter), with the first
   difference and its direction, with and without room (C.4.3).

**Naive predictors**, fixed in advance and scored per letter and per cell bit on the same runs: the nominal-write
prediction, "always F", and the untrimmed (sham) seal used as a predictor of the trimmed arm. Outputs taken from the
truth table are not a useful baseline: by construction every sealed trajectory, trimmed or not, predicts the
truth-table output on every pattern, so outputs cannot separate a good predictor from a bad one; the information is
in the training words, the cell bits and the arrival dates (C.5).

## 5a. Known in advance

- **The sham arm.** Without trim, v6 held under noise on 6 of 69 XOR3 instances drawn. The sham arm is therefore
  expected to hold on **about 5 of 60** seeds (6/69 × 60 ≈ 5.2). This is stated now so that it cannot be adjusted
  after the runs.
- **The criterion is all or nothing.** Let p be the probability that one network, in the self-trim arm, holds N0
  **and all three noisy rounds N1–N3**. If networks succeed independently, P(60 / 60) = p^60: p = 0.99 gives 55 %,
  p = 0.98 gives 30 %, p = 0.95 gives 5 %. p, estimated in the rehearsal, is ⟨P-23: 3 of 3 self-trim networks held N0 and N1–N3 in the rehearsal; Clopper–Pearson 95 %: two-sided [0.29, 1], one-sided lower bound 0.37⟩ (printed with its uncertainty),
  giving P(60 / 60) ≈ ⟨P-23: an uninformative bound with three seeds — 1 at the point estimate, and at the one-sided lower bound 0.37⟩^60.
- **Per read group.** The v6 XOR3 network has 4 trainable cells (c1_0 both, c1_1 both, c2_0 either, c3_0 copy), that
  is 5 read groups (the either cell has two). With independent failures at rate q per read group, p ≈ (1 − q)^5
  before any network effect: p = 0.98 needs q ≈ 0.40 %, p = 0.99 needs q ≈ 0.20 % per read group.
- **The known risk: v6's families of ineligibility.** v6's XOR3 had **28 of 69 instances ineligible**. The 60 / 60
  claim depends on the trim rescuing every family of them, and that is not yet shown for all:
  - **rescued in development**, one instance each: the measurement family (XOR3_36892) and the maxWrites family
    (XOR3_34461);
  - **the largest family, timing** (10 instances, A.2 margin between 350 and 1 434 ns, below the 1 580 ns rule), is
    tested in development on XOR3_60616, XOR3_29811 and XOR3_33202 (**a development result, not a test**):
    - with noise-off calibration, all three rescued: A.2 margins 350–896 ns became 3 417–3 437 ns, each eligible with
      room at K3, N0 agreeing with the trimmed seal;
    - with noise-on calibration at 10 S + 4, the two smallest (XOR3_60616, XOR3_33202) again: margins 3 354–3 638 ns,
      N0 agreeing;
    - noisy rounds N1–N3 not run; phase after the trim 0.45–0.56 of a step under noise (target 63/128);
  - any other family (a silent clause, the rail) is not addressed by the trim; every such seed is a failure of the
    self-trim arm.
- **maxWrites.** There is no maxWrites variant: a cell whose centred target (step − τ_min)/2 leaves its stop above
  maxWrites fails the self-trim arm. In v6, 3 of 69 XOR3 blocks had a stop above maxWrites untrimmed, and 1 of 69
  after the centred trim in the model. The rehearsal's estimate is ⟨P-29: 0 of 15 read groups have a stop above maxWrites, untrimmed (s*) or at the centred target (s* + u), against the sham record's maxWrites⟩.
- **The criterion stays 60 / 60** whatever the rehearsal estimate.

## 6. Integrity, each measure with the guarantee it gives

| Measure | Guarantee |
|---|---|
| Seeds from a public drand quicknet round fixed by the announce-commit rule, after the dated plan (E.2) | **unpredictable draw**: nobody could know the seeds when the plan was written |
| The completed plan dated by the announce commit's GitHub-recorded push time, on a single-use branch (E.1) | **dated plan**: the text existed, unchanged, before the draw |
| The frozen analysis rerunnable from a fresh clone, and an invitation to an outside person to rerun it (E.4) | **independent rerun**: the verdicts follow from published data and frozen code |
| Exclusion list by construction (E.5): every seed used before, and every instance used to shape or test the self-trim rule | **fresh instances**: no seed seen during development can be drawn |

## 7. Limits written in advance

Simulation only (ngspice, SKY130 models); the injected noise model of v6, unchanged; an ideal router (test access to
every cell during calibration); 27 °C; typical corner; v6's network depth only; an external controller (the cell does
not compute its own trim); no claim on energy, area or speed. The calibration cost (probe reads, fractional writes,
simulated time) is measured and reported, without comparison to anything. The proof budget (Appendix D) links the
model to the circuit only through measured ε and τ_min; a value outside its proved condition is reported as such,
and the run still counts.

## 8. Prerequisites, with status

The status column is updated in the completed text (C.10).

| Prerequisite | Status |
|---|---|
| v6's XOR3 deck and rules | [SET **frozen in v6**; reused unchanged; deck identical on all rehearsal seeds] |
| The terminal-only controller code | [SET **frozen** at the freeze commit 0872fded (feasibility study: research/self-trim-sim at ac82647f)] |
| The code still to write (OPEN_ITEMS) | [SET **written and frozen** at 0872fded; completion commits 6c77ba88 and 0d23837c change values only] |
| The timing-family test (XOR3_60616, XOR3_29811, XOR3_33202) | [SET **done in development** (§5a); N1–N3 not run] |
| ε and τ_min measured under the injected noise, with sources (Appendix D) | [SET **measured in the rehearsal** (Appendix D)] — ⟨P-1: ε = 0.16325 steps, sum of the component maxima⟩, ⟨P-2: τ_min = 1/64⟩ |
| Compute budget | [SET **measured in the rehearsal**: about 860 CPU-h; about 13–14 h on 20 machines] — ⟨P-3: see §4⟩ |
| The freeze of the code | [SET **done**: freeze commit 0872fded] |
| The rehearsal, on the frozen code (C.9) | [SET **run** on the frozen code: 3 seeds; self-trim held 3 of 3, sham 0 of 3 (C.9)] |
| The completed text and its dating by the announce commit (E.1) | [SET **completed text**: this version; **announce commit not yet pushed**] |

## 9. Order

As in v6:
1. The controller, the replay, the sham arm and the analysis, with their tests.
2. **The freeze**: the code, this text with its placeholders unfilled (SHA-256), the rehearsal's exclusion list and
   seed source.
3. **The rehearsal, on the frozen code** (C.9). It measures ε, τ_min, the trim write's noise term, the costs and the
   limits. The frozen code may change only by the completion commit of C.9 (`PLACEHOLDERS.json` and `draws/`).
   **A difference in the rehearsal that requires any other code change means a new freeze and a new rehearsal**; the
   old freeze stays public with the reason, and its seeds join the exclusion list.
4. **The completed text**: the placeholders filled with the measured values only (C.10 checks that nothing else
   changed), with the limits (C.7a) and the campaign's exclusion list.
5. **The announce commit** is pushed; it dates the completed text (E.1); the drand round is the first at least 600 s after its push (E.2); the draw is
   computed and published in the next commit, at `research/campaign-v7/draws/DRAW_<MODE>.json`.
6. Per seed and arm: calibration, trim (or sham), stage D, the seal commit, then the network runs (N0, then N1–N3).
7. The one analysis, then the report.

## 10. How the report will read

Before any summary, the report follows **one seed end to end**, the first in draw order: for each cell, the
comparator responses of the calibration session (each probe and its fire / no-fire answer), the computed and chosen
trim, the dose obtained (verified from internal voltages), both arms' sealed predictions, and the observed
trajectories at K0 and in each K3 round, with the arrival date at every port against its sealed range. Then the four-cell table
over the 60 seeds, the McNemar tests, the secondary outcomes, the sham arm against its expected 5 of 60, the naive
predictors, the proof budget against its conditions, the calibration cost, and every failure by name.
