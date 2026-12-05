# Learned re-keying: report (development, not preregistered)

3 and 4 December 2026. Folder: [README](README.md). Plans: [PLAN.md](PLAN.md) for the first 25 runs,
[ext/PLAN_EXT.md](ext/PLAN_EXT.md) for the extension.

## In short

**The idea.** Each cell of a kernel-R network has two memories, one per input port. Fabrication leaves them slightly
unequal (transistor mismatch). The sign of that difference is a bit set at fabrication, as in a physical unclonable
function (PUF). Training writes into these memories and can change the bit. The hope was a key that its owner could
renew by training the chip again: "learned re-keying".

**What we found**, all in transistor-level simulation (SKY130 models, ngspice):

1. **The bit is stable.** In campaign v6's records (168 networks, 492 cells), it keeps its sign in 1047 of 1052 noisy
   reads. The 5 changes are all on cells whose two memories differ by less than 0.1 mV.
2. **Training changes the bit exactly as computed from the cell's calibration.** A short formula gives every bit after
   training. 25 new runs on 4 networks, then 68 runs without noise on 17 networks: every bit and every training step
   was the predicted one, and all 23 predicted flips happened.
3. **Noise only decides cells that sit at zero.** In 204 noisy runs, 21 bits differed from the prediction, all on cells
   predicted within 0.24 mV of zero. None of 750 cells further than 0.5 mV from zero changed.
4. **Temperature and process corners barely move it.** From −40 °C to 85 °C and across corners, against 27 °C: 295
   bits the same, 24 too close to zero to count, 1 flipped. That flip comes from a small, systematic error of the
   formula: a cell that sits just under a whole number of writes can need one more write in the network than its
   calibration says (likely a matter of pulse timing; not tested). The same error is behind 30 of the 33 runs, out of
   240, that missed their prediction, and it always goes the same way.
5. **An outsider who watches every spike** learns nothing about the cells whose two ports learn together, but does
   learn about the cells that learn on one port only.
6. **An attacker who can switch training on can rewrite some bits, but not silently.** In 22 runs on 17 networks it
   flipped 1 bit of 68 and pushed 2 more too close to zero to use. It broke the circuit's function every time, which
   makes the attack visible.

**What it means for a key.**
- The fabrication bit is a reasonable physical bit, in simulation: about 0.86 bit of min-entropy per bit, 9 % of bits
  too close to zero to use, 2 to 4 bits per small circuit. Its randomness and independence come from the SKY130
  mismatch model, not from silicon.
- **Re-keying does not give a new key.** The new bit is a fixed function of the calibration and of a public training
  choice. Whoever holds the calibration computes every "new" key, and a standard key derivation function applied to
  the fabrication bits does the same job, for free. An independent audit session reached the same conclusion: its
  twelve points are in [What this means for a key](#what-this-means-for-a-key).

**Why we stopped before the end.** The extension answered its question early, and the answer closed this angle: more
runs could only make the same answer more precise. The repository owner moved the remaining effort to a different
idea, a key decided by noise, studied separately. The reasons, and what the stop cost, are in
[Why the campaign stopped early](#why-the-campaign-stopped-early).

**Not shown.** No silicon, supply voltage, ageing, or transistor noise beyond the injected model; almost no data at
−40 °C (the simulator failed to start there); no security claim.

## How this report is organised

- **Parts 1 to 3**, the first study (3 December): campaign v6's records, 25 new runs, an outsider who watches spikes.
- **Part 4**, the extension (4 December): 17 networks with noise, then temperature and process corners, then an
  attacker who can switch training on, and the simulator failures met on the way.
- Then: what this means for a key; why the campaign stopped early; what is established and what is not; prior work;
  what comes next.

## Words used

- **Cell, port, memory.** A cell has two input ports, each with its own analog memory u (a voltage).
- **Gap.** Memory of port 1 minus memory of port 2. The cell's bit is the sign of the gap.
- **Write, dose.** A port that receives a pulse and does not fire is written: its memory drops by one dose, about
  2.7 mV.
- **Word.** The record of one training unit, one letter per read: s (silent, so written) or F (fired). Two fires in a
  row end the lesson. `ssFF` means two writes.
- **Calibration (stage D).** Each cell trained alone, all cells in parallel, before the network runs. It records the
  memories before any write, the dose of each port and the words.
- **Margin.** A predicted gap within 0.5 mV of zero is too close to call: the prediction abstains there.
- **Instance, network.** One XOR3 (or ANDOR3, NOT1) network with its own mismatch draw, named by its seed, for
  example XOR3_15785.
- **Corner.** A process variant of the SKY130 models: tt typical, ss slow, ff fast, sf and fs mixed.
- **`both`, `copy`, `either` cells.** Cells whose two ports learn together, whose port 1 only learns, and whose two
  ports learn in separate groups.

## The two gaps

For each cell, with u = v(vmem) − v(sum) the memory of a port (`instrument.CalNetwork.measure_u`):

- gap before writing = u[port 1] − u[port 2] before any write (calibration: `scans.u0` of `D/record.json`;
  network run: the first slot of `noisy_record.json`);
- dose gap = D[port 1] − D[port 2], the dose of one write (calibration: `scans.D`; network run: the drop of u at
  each write, for cells whose two ports write);
- end gap = u[port 1] − u[port 2] after training (calibration: `u_end`; network run: the last slot).

The s/F words record whether each read fired. They do not carry these gaps.

## Part 1: campaign v6's records

All numbers: [`campaign_gaps.py`](campaign_gaps.py) → [`CAMPAIGN_GAPS.json`](CAMPAIGN_GAPS.json), from the
`evidence/campaign-v6-K01` … `K15` branches. Calibration is stage D; N0 is the network run without noise; N1 to N3
are the three noisy rounds.

### A. Sign of each gap across calibration, N0 and the noisy rounds

| | Gap before writing (492 cells) | Dose gap (285 cells) |
|---|---|---|
| Median size | 4.2 mV | 0.007 mV |
| Same sign, calibration vs N0 | 464/464 | 264/264 |
| Same sign, calibration vs N1, N2, N3 | 342/344, 353/354, 352/354 | 156/185, 149/189, 152/189 |
| Same sign in all five | 325/328 | 103/173 |
| Positive | 238/492 (48 %) | 158/285 (55 %) |
| Noisy minus N0, median (max) | 0.049 mV (0.23 mV) | 0.0055 mV (0.027 mV) |

- **Calibration against N0 is not a test** for the gap before writing: the two values are equal bit for bit
  (464/464). Same seed, same deck, no noise, and nothing has happened before the first slot.
- **Masking.** Setting aside cells whose gap is below 0.1 mV (14 of 492) leaves 0 flips in 1025 noisy comparisons
  (0.25 mV: 470 cells kept, 0 flips in 1013). For the dose gap, 0 flips needs a 0.02 mV mask that keeps 23 of 285
  cells. Discarding bits with a small analog margin is standard practice for physical unclonable functions (PUFs).

### B. The two gaps are linked

On the 285 cells with both: Pearson 0.40, Spearman 0.38, same sign 183/285 (64 %). The port that starts higher
also receives the larger dose. The dose gap is about 0.2 % of the gap before writing (ratio of the medians), so
over 2 to 4 writes its effect on the gap is negligible; but the two signs are not independent bits.

### C. A port's dose does not depend on its memory

Over 892 pairs of successive writes on the same port (N0), the dose changes by −0.04 µV on average (sd 0.10 µV),
against a dose gap of about 7 µV between ports. The link in B is a shared source of mismatch, not a state effect.

### D. What training does to the bit

| Gate | Cells | Change of the gap by training, median (max) | Bits flipped by training | Positive before → after |
|---|---|---|---|---|
| `both` (two ports written together) | 177 | 0.015 mV (0.10 mV) | 2 | 79 → 77 |
| `copy` (port 1 only) | 207 | 5.4 mV (8.2 mV) | **69** | 110 → **41** |
| `either` (each port in its own group) | 108 | 0.026 mV (5.5 mV) | 8 | 49 → 49 |

The end gap in the network against the calibration's end gap: same sign 464/464 in N0 (only 122 of 464 equal bit
for bit, median difference 0.1 µV), and 342/344, 352/354, 351/354 in N1 to N3. The 7 noisy differences are 3 cells
whose end gap is below 0.04 mV. The calibration trains each cell alone, all cells in parallel (8 lesson slots for
XOR3); N0 trains them one after the other in closed loop through the inverters (21 slots).

**Bias.** After training, `copy` bits are 1 in 20 % of cells: about 0.72 bit of Shannon entropy and 0.32 bit of
min-entropy per bit, against about 0.85 bit of min-entropy for `both` and `either`.

### E. The linear model

`end gap = gap0 − n1·D1 + n2·D2`, with n_p the silent reads of the calibration words on the units that write port p,
gives the calibration's end gap within 1.2 µV (median 0.3 µV) on all 492 cells, with no sign error.

## Part 2: 25 runs with a changed calendar

[`PLAN.md`](PLAN.md) gives the variants, the choice of the four instances and the rule for noisy runs. The
predictions ([`PREDICTIONS.json`](PREDICTIONS.json), sha256 `a7298cf6…`) were written at 17:31:27 UTC and the first
run started at 17:32:18 UTC, by the declared timestamp `PREDICTIONS.written_at`. That order cannot be checked in git:
predictions and results were committed together. [`predict.py`](predict.py) regenerates the same bytes from a fresh
clone.

### Verdicts

**25 of 25 runs held.** In each run the memories before any write were v6's N0 values bit for bit (same mismatch
draw), and every training word and final sign was the predicted one ([`RESULTS.json`](RESULTS.json)). What this
covers: 21 runs are noiseless, so they show that the simulated network follows the calibration's arithmetic; only
the 4 noisy runs, from 2 independent noise draws, test robustness.

| Variant | Runs held | What it shows |
|---|---|---|
| `ref` | 1/1 | v6's N0 of XOR3_10738 replayed: identical field by field, inverters included |
| `rev` (reverse order within each layer) | 4/4 | the bit does not depend on the order of the lessons; end memories within 0.5 µV of v6's N0 |
| `rr` (interleaved within each layer) | 6/6, 2 noisy | same; end memories within 0.3 µV of v6's N0 without noise |
| `xnor` (same circuit trained for XNOR) | 5/5, 1 noisy | the network learns XNOR and keeps XOR3's bits: without noise, end memories equal to XOR3's at the record's resolution (0.1 µV) |
| `mask_or_g1` (`or` not trained on its group 1) | 4/4 | the bit depends on which ports are trained, as predicted |
| `mask_out` (`out` not trained) | 5/5, 1 noisy | same |

### The predicted flips

| Run | Cell | Full training (v6 N0) | Predicted | Observed |
|---|---|---|---|---|
| XOR3_87342 `mask_or_g1` | c2_0 | +4.55 mV | −3.565 mV | −3.564 mV |
| XOR3_15785 `mask_or_g1` | c2_0 | +4.23 mV | −3.860 mV | −3.859 mV |
| XOR3_63563 `mask_out` | c3_0 | −2.74 mV | +2.679 mV | +2.679 mV |
| XOR3_63563 `mask_out`, noisy | c3_0 | −2.74 mV | +2.679 mV | +2.755 mV |
| XOR3_87342 `mask_out` | c3_0 | −2.00 mV | +3.410 mV | +3.410 mV |

Where no flip was predicted, none occurred. For instance on XOR3_15785, `mask_out` moves c3_0 from −13.17 to
−5.05 mV, the predicted value, without a change of sign. The masked networks no longer compute XOR (the outputs are
in `RESULTS.json`); that is expected.

### Precision

- Without noise (21 runs, 84 cells): observed minus predicted end gap, median 0.1 µV, max 1.0 µV.
- Noisy (4 runs, 16 cells, a new noise seed): median 37 µV, max 211 µV. The smallest predicted margin was 2.68 mV;
  no cell was under the 0.5 mV abstention margin.

## Part 3: an outsider who watches every spike

[`leakage.py`](leakage.py) → [`LEAKAGE.json`](LEAKAGE.json), on campaign v6's noiseless network runs (N0): 39 ANDOR3,
60 NOT1 and 62 XOR3 instances.

**The adversary** sees every read of every cell: whether it fired and, if it fired, its latency to the nanosecond,
and so every output. It never sees a memory. This is its best case: no noise, every internal spike line probed.

**The test**, for each cell and for its end bit and its initial bit:
- a classifier on all these observables (leave-one-out accuracy, permutation p-value), once with the cell's own reads
  and once with every read of the network;
- each observable alone (latency AUC, mutual information of the fired flag), Bonferroni-corrected.

**Positive control.** The same classifier finds a quantity the spikes do carry, whether the cell's first training unit
needed 3 writes or more: accuracy 0.98 to 1.00, p = 0.001, wherever that quantity varies enough to be tested. So the
test can see a leak. With 39 to 62 instances, it detects one that lifts the accuracy by about 15 points above
guessing; a smaller leak would go unseen.

| Cell (gate) | End bit: share of +, min-entropy | What the spikes reveal |
|---|---|---|
| XOR3 c1_0, c1_1 (`both`) | 0.50, 1.00; 0.45, 0.87 | nothing: accuracy at the guessing level, no single observable significant |
| ANDOR3 c1_0, c1_1 (`both`) | 0.36, 0.64; 0.31, 0.53 | nothing |
| XOR3 c2_0 (`either`) | 0.47, 0.91 | nothing (0.58 against 0.53, p = 0.24) |
| ANDOR3 c2_0 (`either`) | 0.46, 0.89 | some: end bit 0.74 against 0.54 (p = 0.011), from the latencies of its test reads; not significant once corrected over the 18 cell-bits tested |
| XOR3 c3_0, ANDOR3 c3_0, NOT1 c1_0 (`copy`) | 0.19, 0.31; 0.10, 0.16; 0.18, 0.29 | a leak (below) |

**Copy cells leak.**
- Whether the written port needed 2 or 3 writes is visible in the cell's word, and it is tied to the bit, since the
  end gap moves by one dose per write.
- XOR3 c3_0's initial bit is predicted at 0.76 to 0.79 against 0.55 (p = 0.002, still significant once corrected over
  the 18 cell-bits).
- The fired flag of one training read (the second for ANDOR3, the third for XOR3 and NOT1) is significantly
  informative about the end bit on all three copy cells (corrected p 0.014 to 0.02).
- On top of that, their end bits are strongly biased.

**Between the cells of one network**, no correlation of end bits is significant (|phi| ≤ 0.28, every p ≥ 0.086).

**Reading.** The cells whose bit learning rewrites (`copy`) are the cells whose bit leaks through the spikes. The cells
whose bit does not leak (`both`) are the cells learning leaves almost unchanged. A key from these networks would use
the `both` cells (two per XOR3 or ANDOR3 network, 0.5 to 1 bit of min-entropy each) and exclude the `copy` cells.
`either` cells need more instances.

Not covered: supply-current side channels, noise (it can only blur the timings), an adversary who can preset or
calibrate the cells (it computes the bits by construction), and an adversary who sends pulses of its own.

## Part 4: the extension (17 networks, noise, temperature, corners, an attacker)

The plan, [ext/PLAN_EXT.md](ext/PLAN_EXT.md), was written before any counted run. Every change made while the
campaign ran is logged in its section 7, at the time it was decided. The runs were made by 16 cloud sessions of 4
cores each ("workers"), with one coordinator. Every count below comes from
[`ext/summarize_ext.py`](ext/summarize_ext.py) → [`ext/RESULTS_EXT.json`](ext/RESULTS_EXT.json), over the records
in [`ext/records/`](ext/records/README.md). The diagnostics of the simulator failures and of the one-more-write offset
cite their own files.

### 4.1 What was planned, and what ran

| Phase | Planned | Ran | Outcome |
|---|---|---|---|
| 1. Noise at 27 °C, corner tt | 272 runs: 17 networks × 4 training variants × (1 run without noise + 3 noisy) | all 272 | without noise, 68 of 68 runs as predicted; with noise, only cells at zero changed |
| 2. Temperature and corners | 170 groups (17 networks × 10 conditions): a calibration at the condition, predictions, 3 runs | 93 calibrations and 240 runs; 51 calibrations failed (the simulator could not start); 26 groups not run | 207 runs as predicted; 33 refuted, 30 of them by one more write |
| 3. An attacker who switches training on | 51 runs (17 networks × 3 variants) | 22 runs (17 networks, 5 of them in two orders) | of 68 bits, 1 flipped and 2 pushed into the margin; the function broken in all 22 runs |
| Rerun of the failed calibrations with a corrected start | 30 groups and 7 controls | cancelled before it ran | – |
| Re-keying test `mask_or_g0` | 17 runs | cancelled before it ran (predictions committed) | – |

### 4.2 Phase 1: three noise seeds at 27 °C

The 17 XOR3 networks are those of campaign v6 for which a mask is predicted to flip a bit. Each ran 4 training
variants (`mask_or_g1`, `mask_out`, `rr`, `xnor`, as in Part 2), once without noise and with 3 noise seeds. The
predictions come from campaign v6's calibration only, and were written and hashed before any run
([`ext/PREDICTIONS_P1.json`](ext/PREDICTIONS_P1.json)).

- **Without noise, 68 of 68 runs held.** Every word and every final sign was the predicted one, and the 18 predicted
  flips all happened. In every run, the memories before training equal campaign v6's bit for bit.
- **With noise, 204 runs.**
  - The rule fixed in advance judges noisy runs only on XOR3_63563, the one network with enough room in campaign v6:
    12 of 12 held.
  - Over all 204, 21 final signs differed from the prediction. All 21 were on cells predicted within 0.24 mV of zero.
    None of the 750 cells predicted further than 0.5 mV from zero changed sign.
  - The training words changed in 19 of 918 trained units. Noise sometimes decides whether a unit needs one more
    write, when the cell sits within a few hundredths of a write of a whole number. This is the effect that the
    noise-decided key now studies (see [What comes next](#what-comes-next)).

### 4.3 Phase 2: temperature and process corners

Ten conditions: corner tt at −40, 0, 60 and 85 °C; 27 °C at corners ss, ff, sf and fs; ss at −40 °C; ff at 85 °C.
For each network and condition (a "group"):
1. a new calibration at that condition;
2. predictions from that calibration only, hashed before any run of the group;
3. three runs without noise: `ref` (the normal training), `mask_or_g1` and `mask_out`.

The mismatch draw is the same at every condition (checked, PLAN_EXT section 3), so a group is the same chip at
another temperature or corner.

**The predictions.** 240 runs judged: 207 held, 33 refuted. 30 of the refuted runs contain a "one more write"; the
other 3 are one group. In all, 37 training words differ from the prediction:
- 33 are "one more write": the cell needed one more silent read than its calibration said.
- 3 are one unit of one cell, in the three runs of one group (XOR3_36320 at 85 °C ff): `ssFsFF` predicted, `sssFF`
  observed. A fire expected at the third read did not happen.
- 1 is a knock-on (XOR3_37912 at 85 °C ff). There, cell c2_0 took one more write and its bit flipped; the next cell,
  c3_0, then no longer received pulses.

That c2_0 is the only final sign refuted, in two runs (`ref` and `mask_out`).

**One more write.** It is always one more, never one fewer.
- Where: 85 °C tt (8 times), 60 °C tt (8), 27 °C sf (6), 85 °C ff (5), 0 °C tt (3) and 27 °C ff (3); never at 27 °C tt
  (68 of 68 runs in phase 1), 27 °C ss, 27 °C fs or −40 °C ss.
- Which cells: in every case examined, the calibration put the number of writes the cell needs just under a whole
  number (for example 1.9966 or 2.9608).
- What it means: in the network, the firing threshold sits a little higher than in the calibration, by 0.003 to 0.1
  write (up to about 0.3 mV).
- A likely cause, not tested: in the calibration, the pulses arrive 2.4 µs after the start of the slot; in the network,
  after routing, 30 to 55 µs after.

Details: [ext/diag_solver/README.md](ext/diag_solver/README.md), last section.

**Does the bit survive?** The end bit of each `ref` run, against the same cell's bit at 27 °C, tt. "Too close" means
within 0.5 mV of zero at either condition.

| Condition | Calibrations done (with runs) / failed / not run | Same | Too close | Flipped |
|---|---|---|---|---|
| −40 °C ss | 6 (5) / 11 / 0 | 16 | 4 | 0 |
| −40 °C tt | 0 / 15 / 2 | – | – | – |
| 0 °C tt | 13 (12) / 0 / 4 | 45 | 3 | 0 |
| 27 °C ff | 12 (12) / 0 / 5 | 45 | 3 | 0 |
| 27 °C fs | 6 (5) / 7 / 4 | 19 | 1 | 0 |
| 27 °C sf | 6 (5) / 10 / 1 | 19 | 1 | 0 |
| 27 °C ss | 15 (14) / 1 / 1 | 54 | 2 | 0 |
| 60 °C tt | 14 (10) / 3 / 0 | 37 | 3 | 0 |
| 85 °C ff | 11 (10) / 1 / 5 | 35 | 4 | 1 |
| 85 °C tt | 10 (7) / 3 / 4 | 25 | 3 | 0 |
| **Total** | **93 (80) / 51 / 26** | **295** | **24** | **1** |

- These 320 comparisons are 64 distinct cells (16 networks × 4 cells), each seen at up to 9 conditions. They are not
  320 independent bits.
- The flip: XOR3_37912 c2_0, at −1.14 mV at 27 °C and +1.56 mV at 85 °C ff, from one more write (one dose is about
  2.7 mV). So for a trained cell, the scale of the drift is one dose, not the noise. A key would need a margin of about
  one dose, or would have to leave out the cells whose write count sits near a whole number.

**The failed calibrations: the simulator, not the circuit.** 51 of the 170 calibrations stopped before the end. A
diagnostic, run apart on the coordinator's machine and not counted ([ext/diag_solver/README.md](ext/diag_solver/README.md)),
sorted them:

| What happened | Calibrations |
|---|---|
| While looking for its starting point, ngspice printed a "singular matrix" warning, then recovered by itself. The frozen campaign code stops as soon as it sees those words. | 35 |
| ngspice found no starting point. Its fallback (a 10 µs settling run) is too short, and leaves one cell fired from the very start. | 13 |
| "Timestep too small" at the first time point (XOR3_36320, 85 °C tt) | 1 |
| "Timestep too small" in the middle of the calibration (XOR3_57347, −40 °C ss) | 1 |
| The inverter step timed out on an overloaded worker (XOR3_14328, −40 °C tt) | 1 |

- The two fixes (ignore the warning when ngspice recovered; a 400 µs fallback) were tested on 4 failed cases, at 85 °C
  tt, 60 °C tt, −40 °C ss and 27 °C sf. All 4 ran to the end, with results consistent with the neighbouring
  conditions.
- On a simulation that starts normally, the fixes change nothing: its starting point is identical, node by node.
- The failures still count as failures here: the rerun with the fixes was cancelled (see
  [Why the campaign stopped early](#why-the-campaign-stopped-early)). They are concentrated at −40 °C, so no
  conclusion is drawn there.

### 4.4 Phase 3: an attacker who can switch training on

In normal use the write gates are closed, so driving the inputs cannot change a memory. This test gives the attacker
more. After the normal training, it sends the two input patterns that training never uses (00 and 11), 10 times each,
with every write gate open.
- Plan and predictions: [ext/ADV_PLAN.md](ext/ADV_PLAN.md), written before the runs.
- Analysis: [`ext/compare_adv.py`](ext/compare_adv.py).
- Runs: 22, without noise, at 27 °C, tt. The 17 networks in one random order of the 20 patterns (`adv_off_a`), and 5
  of them also in a second order (`adv_off_b`).

**What happened as predicted.**
- Only the two `both` cells (c1_0 and c1_1) were written, on the port that receives a pulse alone, one dose per write.
  No memory went up. The other two cells moved by at most 2.5 µV.
- The writes stop by themselves: each port stops after 7, 8 or 9 writes, once it fires alone.
- The order does not matter: in the 5 networks run in both orders, the end states agree within 0.7 µV.
- The function is broken in every run: all four tests fire. A `both` cell that fires on one port alone no longer
  detects a coincidence. Whoever tests the circuit sees that it was attacked.

**What the plan did not predict: how many writes each port takes, and so what happens to the bits.**
- In 25 of the 34 `both` cells, the two ports took the same number of writes, and the gap moved by less than 0.2 mV.
- In the other 9, the counts differed by one or two writes, and the gap moved by that many doses (about 2.7 mV each):
  - 1 bit flipped beyond the margin: XOR3_42193 c1_0, from −1.73 to +1.02 mV (7 writes on one port, 8 on the other);
  - 2 bits ended inside the 0.5 mV margin, so they are lost as bits: XOR3_87342 c1_0, from −2.51 to +0.26 mV (its
    sign changed), and XOR3_15273 c1_0, from −3.07 to −0.33 mV;
  - 1 moved toward zero but stayed outside the margin (XOR3_58940 c1_1, from −4.67 to −1.89 mV);
  - 5 moved away from zero.
- So, of the 68 bits of the 17 networks, this attacker rewrote 1, erased 2, and left 65 with their sign. By the
  reading rule written in advance (ADV_PLAN, "How the outcome reads"): the attacker can rewrite the key, but not
  silently, because the function changes every time.

### 4.5 What was planned and not run

- **The rerun of the failed calibrations with a corrected start.** 30 failed groups and 7 control groups, with
  safeguards fixed in advance (PLAN_EXT section 7). Cancelled before any of it ran.
- **The re-keying test `mask_or_g0`** (the `or` cell trained on its other port), 17 runs. Its predictions were
  committed before any run ([ext/REKEY_TEST.md](ext/REKEY_TEST.md)); not run.
- **Two attacker variants:** `adv_replay` (the training patterns again; it wrote nothing in the pilot), and 12 of
  the 17 `adv_off_b` runs.
- **Phase 2:** 26 groups never started, and the runs of 13 groups whose calibration was done.
- **One declared rerun:** the calibration that timed out on an overloaded worker (XOR3_14328, −40 °C tt).

The job files keep the cancelled lists ([`ext/JOBS_P2F.json`](ext/JOBS_P2F.json), [`ext/JOBS_P3.json`](ext/JOBS_P3.json)).

## What this means for a key

An independent audit session reviewed the extension's results on 4 December and raised twelve points. Both sides
agreed on all twelve. In plain words:

**Temperature and corners**
1. The 320 comparisons are cells × conditions: 64 distinct cells at up to 9 conditions, not 320 independent bits.
2. Bits too close to zero (24 of 320 here; 9 % of `both` cells at 27 °C as well) are erasures. A real device must
   store which bits to skip, and that list leaks a little. They are a cost, not a detail.
3. The one flip was at −1.1 mV, outside the noise margin. A margin must come from the worst drift measured (one dose,
   for a trained cell), not from the noise alone.
4. The −40 °C data are not missing at random: the simulator fails most where conditions are hardest. No conclusion at
   −40 °C.
5. The mismatch draw is the same at every condition, to a good approximation: the gap before writing at each condition
   correlates with 27 °C at r = 0.998, while it spreads by 6.6 mV between cells. A direct check, deck by deck, was not
   made. The circuit's references are ideal, so temperature acts on the transistors only.
6. The "one more write" offset is a small, systematic error of the prediction formula. It is worth understanding, not
   only describing.

**Fabrication entropy**

7. Size a key with min-entropy, not Shannon entropy. 45 % ones gives 0.99 bit of Shannon entropy but 0.86 bit of
   min-entropy (about 0.69 at the edge of the 95 % interval).
8. Independence within a circuit and uniqueness between circuits come from the SKY130 Monte Carlo model, which draws
   each transistor independently. They validate the model, not a chip. On silicon, gradients and correlation between
   neighbours lower both.
9. One small circuit is not a key. Among 62 XOR3 chips (1891 pairs, 1 to 4 bits compared per pair), 14.6 % of the
   pairs have identical bits; among 39 ANDOR3 chips, 19.3 % ([KEYSTATS.json](KEYSTATS.json)).

**Re-keying**

10. **Re-keying adds no entropy.** The new bit is a fixed function of the fabrication secret (the calibration) and of a
    public training choice, so successive keys are never independent. Against whoever holds the calibration, a
    re-keyed bit carries 0 bit. Against an outsider who knows the training choice, the `either` cell has 0.73 bit of
    Shannon entropy but only 0.33 bit of min-entropy (choice s = 1).
11. **A standard key derivation function does as much.** Applied to the fabrication bits, it gives as many new keys as
    wanted, for free and without loss. As a key generator, learned re-keying adds nothing to that.
12. **"Predictable" means predictable from the calibration**, which today is a measurement made outside the device:
    whoever holds it reads every bit.

One nuance, from the coordinator: against an outsider, a re-keyed bit still carries fabrication entropy, re-expressed.
It is just not new entropy.

The audit suggested another target: an on-chip PUF whose calibration never leaves the device. The repository owner
declined, aiming instead for a genuinely new key.

## Why the campaign stopped early

The extension was planned for about 12 hours on 16 machines. On 4 December at about 18:40 UTC, with phase 2 well
advanced, the repository owner cut its compute to the minimum and let it finish cleanly
([PLAN_EXT](ext/PLAN_EXT.md), section 7, last entry). Four reasons:

1. **The question was answered.** The extension asked whether the bit, and its prediction, survive noise, temperature
   and process corners. By then: 93 calibrations, 240 runs judged at 9 conditions, and 1 bit flipped out of 296 that
   were not too close to zero, explained by the one-more-write offset. More conditions would make that answer more
   precise, not different.
2. **That answer closed this angle.** It confirmed that the re-keyed bit is fully set by the calibration and the
   training choice. Re-keying therefore brings no new entropy (points 10 to 12 above; the audit agreed). A more
   precise "yes, it is predictable" does not bring a new key closer.
3. **The remaining compute served the closed angle.** Everything not yet run (26 groups, the rerun with the corrected
   start, the `mask_or_g0` re-keying test) would have measured how predictable and robust deterministic re-keying is.
4. **The effort moved to a new angle.** Phase 1 showed that noise does decide some cells: those whose write count sits
   within a few hundredths of a whole number (19 of 918 units). If a cell were placed there on purpose, each new
   training would draw a fresh bit from thermal noise, unpredictable even with the calibration, and learning would
   then freeze it. It is the only route found that answers the key-derivation objection, and it is studied
   separately. The attacker test (phase 3) was kept, because it bears on any key held in these memories.

**What the stop cost.**
- Phase 2 is uneven: 26 groups never started, and 13 more stopped after their calibration (table in 4.3).
- −40 °C is almost empty: no calibration finished at −40 °C tt, and 6 of 17 at −40 °C ss.
- The 51 failed calibrations stay failures. Their cause is diagnosed and the fixes work on 4 cases, but the rerun was
  not made, so this report draws no conclusion from those groups.
- The `mask_or_g0` re-keying test was not run. Its predictions stay committed, untested.

**What stays solid.**
- Nothing was cut mid-run. Runs already started ended by themselves, and every result received is counted.
- Jobs not run are reported as "not run (stopped by decision)", never as failures or successes, and the job files
  list them.
- The stop cannot hide a bad result among the runs that were made: all of them are counted. What it leaves is
  untested conditions, listed above.
- The tools to finish stay in the repository: the corrected start (`ext/diag_solver/`, `ext/fixchain.py`), the rerun's
  job list (`ext/jobs_p2f.py`), and the judge of the re-keying test (`ext/compare_p4.py`).

## What is established, and what is not

Established, in SKY130 transistor-level simulation:
- each cell's bit after training is computed from that cell's calibration: 25 + 68 runs without noise, 23 predicted
  flips, none unpredicted;
- the bit does not depend on the order of the lessons, nor on the function learned; it depends on which ports are
  trained;
- the injected noise changes only bits within about 0.25 mV of zero;
- from −40 °C (corner ss) to 85 °C, the bit after training keeps its sign against 27 °C, tt in 295 of the 296
  comparisons not too close to zero; the exception is explained;
- an attacker who switches training on and sends the untrained patterns, in 22 runs, moved bits by whole doses,
  flipped 1 bit of 68, erased 2 more, and broke the function every time.

Not established:
- **Silicon.** No chip was measured. Independence and uniqueness come from the mismatch model.
- **Other conditions.** No supply voltage, no ageing, no transistor noise beyond the injected model; almost no data at
  −40 °C; 26 + 13 groups of phase 2 not run.
- **Small numbers.** 17 networks (4 in the first study, chosen on their calibration). Noisy runs are judged on one
  network only.
- **Order of predictions and runs.** In the first study it rests on a declared timestamp: one commit holds both. In
  the extension, phase 1's predictions were hashed before any run, and phase 2's in each worker's status file before
  the runs of each group.
- **No security claim.** The re-keyed bit is computable by whoever holds the calibration, and re-keying adds no
  entropy.

## Prior work

From a web search in which most publisher sites could not be opened, so mostly from abstracts. Not exhaustive.

- **Already covered:**
  - reconfigurable PUFs (Kursawe et al., HOST 2009; logically reconfigurable PUFs, Katzenbeisser et al., CHES 2011);
  - the sign of an analog offset as a bit, and discarding bits with a small margin (Hofer and Böhm, CHES 2010);
  - deterministic, irreversible rewrites that reinforce a sense-amplifier PUF's existing sign (Bhargava and Mai,
    CHES 2013);
  - devices fully predictable from public parameters (public PUFs, Beckmann and Potkonjak, 2009) and modeling
    attacks on PUFs with few parameters per element (Rührmair et al., CCS 2010);
  - order-independent halting in abelian networks (Bond and Levine; see [related work](../../docs/RELATED_WORK.md)).
- **Not found:**
  - a bit rewritten by local, self-terminating on-chip learning that stays frozen under further traffic;
  - machine-checked proofs about a PUF's physical dynamics;
  - a rewritten value predicted from enrollment measurements;
  - abelian dynamics used in PUFs.

In the reconfigurable-PUF literature, the new response is meant to be unpredictable. What is shown here is the
opposite property: a deterministic re-keying that whoever holds the calibration can check.

## What comes next

- **This study is closed.** Its tools and records stay here, so it can be reopened.
- **A key decided by noise is studied separately.** The idea: place cells where thermal noise decides whether training
  needs one more write, then let learning freeze the outcome; perhaps as a key that exists only while the chip is
  powered. It starts from phase 1's 19 noise-decided units, and from the one-more-write offset, which acts on the same
  cells. Nothing of it is in this folder.
- **If this angle were reopened:** the rerun with the corrected start (the tools are ready), a direct check of the
  mismatch draw deck by deck, and a calibration with the network's pulse timing, to remove the one-more-write offset.
