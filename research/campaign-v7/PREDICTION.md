# Campaign v7: self-trimmed cells in a five-layer network, predictions (DRAFT)

**Status: draft, not frozen, not timestamped.** Nothing here is in force until the freeze (section 9). Every value
written `⟨P-n⟩` is a placeholder; every `[OPEN D-n]` is a decision not yet taken. Both are listed in
`OPEN_ITEMS.md`. The appendices are `APPENDIX_A_CALIBRATION.md` (the controller and its procedure),
`APPENDIX_B_NETWORK.md` (the network and its timing), `APPENDIX_C_RULES.md` (outcomes, verdicts, analysis, restart
rules), `APPENDIX_D_BUDGET.md` (the proof budget) and `APPENDIX_E_DRAW.md` (the draw, the integrity measures and the
exclusion list).

**Words.** As in campaign v6 (`research/layered-networks/campaign-v6/PREDICTION.md`): **K0** is the noiseless level,
**K3** the level with the injected noise allowance; **F / s** a cell's letter in a read (fires / stays silent); a
**seal** is the prediction committed and public before the first network run of its instance. New here: an
**arm** is one of the two treatments of the same seed (self-trim or control); the **controller** is the external
calibration algorithm of Appendix A; a **trajectory** is the full sealed record of a network run (every training
word, every cell bit, every output, and every arrival window).

---

## 1. The claim

v7 tests one sentence. If, and only if, the results give it (section 5), the report states it in these words:

> "On each of the N fresh networks drawn, the cells acquired their margin through their own reads and writes, driven
> by an external controller; the trajectory announced before the first network run was then realised, up to the
> tested depth."

Here N = 60 seed pairs, "fresh" means drawn from a public random beacon after the plan is dated and outside an exclusion list
built by construction (section 6), "their own reads and writes" means the cells' own latch outputs and their own
write paths, the computation being done by the external controller (section 2), and "the tested depth" is the depth
of the fixed network of section 3.

What is new is not the mechanism. Foreground calibration of analog cells from their own measured response is old
(auto-zero and offset correction, factory trim) and so is local adaptation of stored charge (floating-gate synapses
whose update rates are equalised on chip, already cited in `docs/RELATED_WORK.md`). The claimed novelty is (i) the
window theorem that says how much measurement error a one-write trim tolerates, (ii) its composition through a
five-layer network, and (iii) a network-level prediction preregistered and tested on fresh, publicly drawn
instances, with a paired control. We call the mechanism **automatic calibration from local measurements**.

## 2. The mechanism: automatic calibration from local measurements

An **external controller** calibrates every trainable cell of the network, one cell at a time, before training,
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
1. *Calibration session*, under its own noise seed (C.6). The crossing is the probe amplitude at which the latch
   fires, found by bisection in log amplitude. Nominal writes at half the current crossing (sub-threshold) are
   repeated until the crossing falls below the training amplitude; the fractional stop is found by local
   interpolation between the last silent and the first firing state, which does not multiply the dose error by the
   number of steps. One write at k = 1/4 calibrates the fractional dose. Then reset and preset.
2. *Trim session*, at the preset, before training: one fractional write per port, at half the initial crossing,
   with the two dose levels switched for that write only and the write gate open on that port only. A both cell is
   trimmed by one group write that splits the shift equally. A computed write below the minimum usable dose τ_min is
   skipped (the skip rule). The target phase is **(step − τ_min)/2** (A.5); there is no maxWrites variant.
3. The controller's commands are **sealed**, and replayed at the preset at the start of every network run, N0 and
   every noisy round; the controller is never run again (A.7). *Training* then proceeds with the nominal levels.

The algorithm, its constants and its code are frozen before the rehearsal (section 9). The algorithm holds no
constant other than what it measures at the cell's terminals, plus the gate type and the declared schedule.

## 3. The network

y = ((a ⊕ b) ∧ c) ∨ d, with the imposed topology **XOR3 → AND → OR**: **five R-cell layers**, four inputs a, b, c,
d. XOR3 is the v6 three-layer XOR block with its inverter front end. The later inputs c and d reach their layers
through chains of **copy cells**: every signal passes through real cells, none is injected directly by the router,
and every copy cell is a trainable cell, calibrated, trimmed and predicted like the others. The deck is **DEEP5A**:
**13 R cells**, about 3 200 transistors ⟨P-28: count by gate type and deck SHA-256⟩. The timing variant is **A**
(copy chains, no declared delays) by default; A or A′ is decided from the design runs before the freeze ⟨P-30⟩
(B.1). All **16 input patterns** are tested exhaustively. The exact simulated schematic, its depth and the admitted arrival window at every layer
boundary are fixed before the freeze (Appendix B). Arrival dates are recorded at every layer boundary, so that a
wrong word can be told from a late one. There is no XOR3-alone reference group.

## 4. The design

- **N = 60 fresh seeds**, each run in **two arms on the same mismatch draw and the same noise draws** (the calibration
  session's included):
  - **self-trim arm**: calibration session, reset, trim session with the write gates open as computed;
  - **control arm**: the same probes, sessions and slots, with every write gate of the trim session **closed**
    (a sham trim). The two arms differ only by the fractional writes.
- **Levels** as in v6: **K0** (one noiseless run, N0) and **K3** (the noisy rounds, each judged alone, rule R1).
  Each arm runs N0 and **three noisy rounds N1–N3**, as in v6. The claim therefore needs every counted noisy round
  of the self-trim arm to hold, on every seed.
- Each arm of each seed has its own stage D and its own seal, committed and public before any network run of that
  seed (the barrier, C.6).
- **The trim write under noise.** The sealed trim write, replayed in each noisy round, sees that round's noise. The
  sealed K3 budget includes this write error as an explicit term, measured in the rehearsal; as a fallback, the
  rehearsal shows it negligible by a criterion fixed in advance. Which applies is decided before the freeze (D.4).
- **Compute budget**: about 4 000 machine-hours, about 5 days on 20 machines with 2×2-thread scheduling, to be
  confirmed in the rehearsal ⟨P-3⟩; costs measured so far in section 8a.
  Running two 2-thread runs side by side on a 4-thread machine is [OPEN D-13], adopted only if the rehearsal shows
  it byte-identical to the 4-thread runs.

## 5. Outcomes, fixed in advance

**Holds.** An arm *holds* on a seed when its complete sealed trajectory is realised at K0 **and** in each of the
K3 rounds: every training word, cell bit and output, and every arrival inside its sealed window. A seed for
which an arm has no seal at a level (not eligible, no room, a failed stage D) is **unpredictable** in that arm and
counts as a **failure** of that arm, never as an exclusion. Interruptions and abstentions are counted as failures
and named one by one, after the one mandatory rerun of a platform interruption (C.8).

**Primary outcome.** The four-cell paired table over **all N seeds**, every drawn seed in the denominator:

| | control holds | control fails |
|---|---|---|
| **self-trim holds** | both hold | trim only |
| **self-trim fails** | control only | neither |

- **The claim of section 1** is established **iff the self-trim arm holds on 60 / 60**. With 0 failures in N, the
  one-sided 95 % upper bound on the self-trim failure rate is 1 − 0.05^(1/N), for independent and representative
  seeds: about 4.9 % for N = 60; a bound below 1 % would need 299 seeds. One failure in the self-trim arm refutes "each of
  the N"; the report then gives the table and the failure, nothing softer.
- **The paired comparison**: an exact one-sided McNemar test on the discordant cells (trim only against control
  only), α = 0.05 (C.3).
- **What the primary McNemar test shows, and what it does not.** The control arm fails partly by construction:
  wherever its untrimmed cells have no room at K3, it has no K3 seal, and "unpredictable" counts as a failure. In
  v6, only 6 of 69 XOR3 networks had room at K3, and the five-layer network has 13 cells. So the primary test mostly
  reflects **"the trim gives room"**. The informative comparisons are the secondary ones below.

**Secondary outcomes**, preregistered:
1. **Conformity to the noiseless seal** (with a test; not selected on a post-treatment variable). For each arm,
   over all N seeds: is the observed trajectory of every run, N0 and each noisy round, the one the arm's **K0 seal** predicts,
   room or not? An arm with no K0 seal counts as not conforming. Paired table and exact one-sided McNemar test,
   α = 0.05 (C.4). This is the measure behind v6's 26 of 226 noisy rounds without room that differed from the word
   sealed without noise.
2. **Restricted comparison** (descriptive, no test): the primary comparison restricted to the seeds sealed in both
   arms, with per-round agreement there. It conditions on a quantity the trim itself changes (C.4).

**Naive predictors**, fixed in advance and scored per letter and per cell bit on the same runs: the nominal-write
prediction, "always F", and the untrimmed seal used as a predictor of the trimmed arm. Outputs taken from the truth
table are not a useful baseline: by construction every sealed trajectory, trimmed or not, predicts the truth-table
output on every pattern, so outputs cannot separate a good predictor from a bad one; the information is in the
training words, the cell bits and the arrival dates (C.5).

## 5a. Known in advance

- **The criterion is all or nothing.** Let p be the probability that one network, in the self-trim arm, holds N0
  **and all three noisy rounds N1–N3**. If networks succeed independently, P(60 / 60) = p^60: p = 0.99 gives 55 %,
  p = 0.98 gives 30 %, p = 0.95 gives 5 %. p on the five-layer network, estimated in the rehearsal, is ⟨P-23⟩
  (printed with its uncertainty), giving P(60 / 60) ≈ ⟨P-23⟩^60.
- **Per cell.** With 13 trainable cells per network and independent cell failures at rate q, p ≈ (1 − q)^13 before
  any network effect: p = 0.98 needs q ≈ 0.16 %, p = 0.99 needs q ≈ 0.08 %.
- **The known risk** is eligibility, not the trim. In v6, 28 of 69 XOR3 instances were ineligible: 18 by the
  kernel's K0 gate and 10 by the XOR3 timing rule. The trim acts on the training window; it does not by itself
  repair a cell that fails another clause of the kernel gate (a silent clause, the rail) or a timing rule. Every such
  seed is a failure of the self-trim arm.
- **maxWrites.** There is no maxWrites variant: a cell whose centred target (step − τ_min)/2 leaves its stop above
  maxWrites fails the self-trim arm. In v6, 3 of 69 XOR3 blocks had a stop above maxWrites untrimmed, and 1 of 69
  after the centred trim in the model. The rehearsal's estimate on the five-layer network is ⟨P-29⟩.
- **The criterion stays 60 / 60** whatever the rehearsal estimate.

## 6. Integrity, each measure with the guarantee it gives

| Measure | Guarantee |
|---|---|
| Seeds from a public drand quicknet round fixed by the announce-commit rule, after the dated plan (E.2) | **unpredictable draw**: nobody could know the seeds when the plan was written |
| The completed plan timestamped by a third party (OSF) before the announce commit (E.1) | **dated plan**: the text existed, unchanged, before the draw |
| The frozen analysis rerunnable from a fresh clone, and an invitation to an outside person to rerun it (E.4) | **independent rerun**: the verdicts follow from published data and frozen code |
| Exclusion list by construction (E.5): every seed used before, and every instance used to shape or test the self-trim rule | **fresh instances**: no seed seen during development can be drawn |

## 7. Limits written in advance

Simulation only (ngspice, SKY130 models); the injected noise model of v6, unchanged; an ideal router (test access to
every cell during calibration); 27 °C; typical corner; an external controller (the cell does not compute its own
trim); no claim on energy, area or speed. The calibration cost (probe reads, fractional writes, simulated time) is
measured and reported, without comparison to anything. The proof budget (Appendix D) links the model to the circuit
only through measured ε and τ_min; a value outside its proved condition is reported as such, and the run still
counts.

## 8. Prerequisites, with status

| Prerequisite | Status |
|---|---|
| The five-layer deck DEEP5A (13 R cells, about 3 200 transistors) and its design-point validation | **in design runs**; timing variant A or A′ — ⟨P-28⟩, ⟨P-30⟩ |
| The terminal-only controller code | **validated in the feasibility study** (branch to be named) — to be frozen |
| ε and τ_min measured under the injected noise, with sources (Appendix D) | **not measured** — ⟨P-1⟩, ⟨P-2⟩ |
| Compute budget | **estimated** about 4 000 machine-hours, about 5 days on 20 machines with 2×2-thread scheduling; to confirm in the rehearsal (section 8a) — ⟨P-3⟩ |
| The freeze of the code | **not done** |
| The rehearsal, on the frozen code (C.9) | **not run** |
| The completed text and its OSF timestamp | **not done** |

## 8a. Costs measured so far

Five layers, deck DEEP5A, 4 threads per run, on development seeds; each figure is replaced by the rehearsal's
measurement ⟨P-31⟩:

| Step | Measured so far |
|---|---|
| N0 lesson slot | about 7.7 min |
| N0 | about 54 slots, about 7 h |
| Inverter gate | about 23 min |
| Stage D slot | 13–17 min; the number of slots depends on the data: training 4–20, masks 3, scans ≤ 64 per group |
| Noisy round | ⟨P-32⟩ |
| Calibration and trim sessions | ⟨P-33⟩ |

Platform interruptions on runs this long are expected; the mandatory rerun rule (C.8) applies. Seven layers were
considered and dropped: a lesson slot took about 32 min against 7.7 min at five layers, N0 53–106 h and stage D
30–90 h per instance, beyond the infrastructure and the life of a machine.

## 9. Order

As in v6:
1. The deck, the controller and the analysis, with their tests.
2. **The freeze**: the code, this text with its placeholders unfilled (SHA-256), the rehearsal's exclusion list and
   seed source.
3. **The rehearsal, on the frozen code** (C.9). It measures ε, τ_min, the trim write's noise term, the costs and the
   limits. **A difference in the rehearsal that requires a code change means a new freeze and a new rehearsal**; the
   old freeze stays public with the reason, and its seeds join the exclusion list.
4. **The completed text**: the placeholders filled with the measured values only (C.10 checks that nothing else
   changed), with `LIMITS.json` and the campaign's exclusion list; **timestamped on OSF**.
5. **The announce commit** is pushed; the drand round is the first at least 600 s after its push (E.2); the draw is
   computed and published in the next commit.
6. Per seed and arm: calibration, trim (or sham), stage D, the seal commit, then the network runs (N0, then the noisy
   rounds).
7. The one analysis, then the report.

## 10. How the report will read

Before any summary, the report follows **one seed end to end**, the first in draw order: for each cell, the
comparator responses of the calibration session (each probe and its fire / no-fire answer), the computed and chosen
trim, the dose obtained (verified from internal voltages), both arms' sealed predictions, and the observed
trajectories at K0 and in each K3 round, with the arrival dates at every layer boundary. Then the four-cell table
over the N seeds, the McNemar tests, the secondary outcomes, the naive predictors, the proof budget against its
conditions, the calibration cost, and every failure by name.
