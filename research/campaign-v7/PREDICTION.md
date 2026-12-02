# Campaign v7: self-trimmed cells in a five-layer network, predictions (DRAFT)

**Status: draft, not frozen, not timestamped.** Nothing here is in force until the freeze (Appendix E, E.1). Every
value written `⟨P-n⟩` is a placeholder; every `[OPEN D-n]` is a decision not yet taken. Both are listed, with their
owners' questions, in `OPEN_ITEMS.md`. The appendices are `APPENDIX_A_CALIBRATION.md` (the controller and its
procedure), `APPENDIX_B_NETWORK.md` (the network and its timing), `APPENDIX_C_RULES.md` (outcomes, verdicts,
analysis, restart rules), `APPENDIX_D_BUDGET.md` (the proof budget) and `APPENDIX_E_DRAW.md` (the draw, the
integrity measures and the exclusion list).

**Words.** As in campaign v6 (`research/layered-networks/campaign-v6/PREDICTION.md`): **K0** is the noiseless level,
**K3** the level with the injected noise allowance; **F / s** a cell's letter in a read (fires / stays silent); a
**seal** is the prediction committed and public before the first network run of its instance. New here: an
**arm** is one of the two treatments of the same seed (self-trim or control); the **controller** is the external
calibration algorithm of Appendix A; a **trajectory** is the full sealed record of a network run (every training
word, every cell bit, every output, and every arrival window).

---

## 1. The claim

v7 tests one sentence. If, and only if, the results give it (section 5), the report states it in these words:

> "On each of the N fresh networks drawn, the cells acquired their margin through their own reads and writes; the
> trajectory announced before the first network run was then realised, up to the tested depth."

Here N = 60, "fresh" means drawn from a public random beacon after the plan is dated and outside an exclusion list
built by construction (section 6), "their own reads and writes" means the cells' own latch outputs and their own
write paths (the computation is done by an external controller, section 2), and "the tested depth" is the depth of
the fixed network of section 3.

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

**Procedure** (from the feasibility study; detailed in A.2–A.5):
1. *Calibration session.* The crossing is the probe amplitude at which the cell fires, found by bisection; the dose
   is the shift of ln(crossing) per nominal write. Then a reset.
2. *Trim session*, at the preset, before training: one fractional write per port, with the two dose levels switched
   for that write only and the write gate open on that port only. A both cell is trimmed by one group write that
   splits the shift equally. A computed write below the minimum usable dose τ_min is skipped (the skip rule of the
   self-trim study). The target phase is the centre of the window, or trainError + 1 by the rule of the theorems
   [OPEN D-3 for the exact target, D-4 for the maxWrites variant].
3. *Training* then proceeds with the nominal levels.

The algorithm, its constants and its code are frozen before the draw.

## 3. The network

y = ((a ⊕ b) ∧ c) ∨ d, with the imposed topology **XOR3 → AND → OR**. XOR3 is the v6 three-layer XOR block with its
inverter front end; c and d are delayed by copy cells to the layers where they enter. All 16 input patterns are
tested exhaustively. The exact simulated schematic, its depth and the admitted arrival window at every layer
boundary are fixed before the draw (Appendix B). Arrival dates are recorded at every layer boundary, so that a wrong
word can be told from a late one. Whether XOR3 alone is kept as a reference group is [OPEN D-1].

## 4. The design

- **60 fresh seeds**, each run in **two arms on the same mismatch draw and the same noise draws**:
  - **self-trim arm**: calibration session, reset, trim session with the write gates open as computed;
  - **control arm**: the same probes, sessions and slots, with every write gate of the trim session **closed**
    (a sham trim). The two arms differ only by the fractional writes.
- **Levels** as in v6: **K0** (one noiseless run) and **K3** (three noisy rounds, each judged alone, rule R1).
- Each arm of each seed has its own stage D and its own seal, committed and public before any network run of that
  seed (the barrier, C.6).
- **Prerequisite budget**: estimated 1 000–1 500 core-hours, to be confirmed in the rehearsal (section 8).

## 5. Outcomes, fixed in advance

**Holds.** An arm *holds* on a seed when its complete sealed trajectory is realised at K0 **and** in each of the
three K3 rounds: every training word, cell bit and output, and every arrival inside its sealed window. A seed for
which an arm has no seal at a level (not eligible, no room, a failed stage D) is **unpredictable** in that arm and
counts as a **failure** of that arm, never as an exclusion. Interruptions and abstentions are counted as failures
and named one by one (C.2, and restart rules C.8).

**Primary outcome.** The four-cell paired table over **all 60 seeds**, every drawn seed in the denominator:

| | control holds | control fails |
|---|---|---|
| **self-trim holds** | both hold | trim only |
| **self-trim fails** | control only | neither |

- **The claim of section 1** is established **iff the self-trim arm holds on 60 / 60**. With 0 failures in 60, the
  one-sided 95 % upper bound on the self-trim failure rate is 1 − 0.05^(1/60) ≈ 4.9 %, for independent and
  representative seeds; a bound below 1 % would need 299 seeds. One failure in the self-trim arm refutes "each of
  the N"; the report then gives the table and the failure, nothing softer.
- **The paired comparison**: an exact one-sided McNemar test on the discordant cells (trim only against control
  only), α = 0.05 (C.3).

**Secondary outcome** (preregistered, descriptive): the comparison restricted to the seeds predictable in both arms,
with per-round agreement there. It conditions on a quantity the trim itself changes; it is reported, never a verdict
(C.4).

**Naive predictors**, fixed in advance and scored per letter and per cell bit on the same runs: the nominal-write
prediction, "always F", and the untrimmed seal used as a predictor of the trimmed arm. Outputs taken from the truth
table are not a useful baseline: by construction every sealed trajectory, trimmed or not, predicts the truth-table
output on every pattern, so outputs cannot separate a good predictor from a bad one; the information is in the
training words, the cell bits and the arrival dates (C.5).

## 6. Integrity, each measure with the guarantee it gives

| Measure | Guarantee |
|---|---|
| Seeds from a public drand quicknet round, fixed in the plan, later than the dated plan (E.2) | **unpredictable draw**: nobody could know the seeds when the plan was written |
| The plan timestamped by a third party (OSF) before that round (E.1) | **dated plan**: the text existed, unchanged, before the draw |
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
| The five-layer network deck and its design-point validation | **not built** |
| The terminal-only controller code | **being validated** |
| ε and τ_min measured under the injected noise, with sources (Appendix D) | **not measured** — ⟨P-1⟩, ⟨P-2⟩ |
| Compute budget | **estimated** 1 000–1 500 core-hours, to confirm in the rehearsal — ⟨P-3⟩ |
| The rehearsal (seeds, composition, criteria: C.9) | **not run** |
| The freeze (code, this text's hash, the beacon round, the exclusion list) | **not done** |
| The OSF timestamp | **not done** |

## 9. Order

1. The deck, the controller and the analysis, with their tests.
2. The rehearsal (C.9): ε, τ_min, costs, limits; it fills Appendix D and the placeholders.
3. **The freeze**: code, this text's SHA-256, the exclusion list, the chosen drand round, `LIMITS.json`.
4. **The OSF timestamp** of the frozen text, before the round's time.
5. The round is published by drand; the draw is computed and published in the next commit.
6. Per seed and arm: calibration, trim (or sham), stage D, the seal commit, then the network runs (N0, N1–N3).
7. The one analysis, then the report.

## 10. How the report will read

Before any summary, the report follows **one seed end to end**, the first in draw order: for each cell, the
comparator responses of the calibration session (each probe and its fire / no-fire answer), the computed and chosen
trim, the dose obtained (verified from internal voltages), both arms' sealed predictions, and the observed
trajectories at K0 and in each K3 round, with the arrival dates at every layer boundary. Then the four-cell table
over the 60, the McNemar test, the secondary outcome, the naive predictors, the proof budget against its conditions,
the calibration cost, and every failure by name.
