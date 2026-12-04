# Learned re-keying: report (development, not preregistered)

3 December 2026. Folder: [README](README.md). Plan of the runs: [PLAN.md](PLAN.md).

## Summary

- **The sign of a cell's port gap is a stable per-cell bit.** In campaign v6's records (168 instances, 492 cells),
  the gap before writing keeps its sign in 1047 of 1052 noisy reads, and in all of them once the 3 % of cells with
  a gap under 0.1 mV are set aside. The dose gap does not: 19 % of its signs flip under noise.
- **Training rewrites that bit, as computed from the calibration.** A cell whose two ports write together keeps its
  bit; a cell that writes one port only (`copy`) has it rewritten (33 % flip). The end value follows
  `gap0 − n1·D1 + n2·D2` within 1.2 µV on all 492 cells.
- **25 new runs, 25 held.** On 4 XOR3 instances, every training word and every final sign (100 of each) was the one
  predicted from the v6 calibration alone, with no abstention: in reversed or interleaved lesson order, with the same
  circuit trained for XNOR, and with parts of the training removed. The 5 predicted flips all occurred, and no bit
  flipped where none was predicted. 21 runs are noiseless: in a deterministic simulator they show that the network
  follows the calibration's arithmetic. Only the 4 noisy runs test robustness, and they come from 2 independent
  noise draws (each noisy instance used one noise seed for both of its variants).
- **What the bit depends on.** Not on the order of the lessons, not on the function learned, only on which ports
  are trained and on how many writes each cell makes by itself.
- **An outsider who watches every spike** learns nothing about the bits of the cells whose two ports are written
  together, but does learn about the cells that write one port only, whose bits learning rewrites (Part 3).
- **Not shown.** Simulation only, 27 °C, typical corner, injected noise; 4 instances chosen on their calibration;
  and the bit is computable by anyone who holds the calibration.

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

## What this establishes, and what it does not

Established, in SKY130 transistor-level simulation (27 °C, typical corner with mismatch, injected noise):
- each cell's bit after training is computed from that cell's calibration;
- it does not depend on the order of the lessons, nor on the function learned;
- it depends on which ports are trained, as predicted to the µV;
- the four noisy runs (2 independent noise draws) kept every sign.

Not established:
- **Small numbers.** 4 instances, chosen on their calibration, and 4 noisy runs from 2 independent noise draws.
- **Order of predictions and runs** rests on a declared timestamp, not on git (one commit holds both).
- **Simulation only.** No silicon; no temperature, supply or process corner; no transistor noise (see the
  [noise study](../network-noise-study/README.md)).
- **No security claim.**
  - The bit is computable by whoever holds the calibration.
  - `copy` bits are biased after training.
  - The only "challenge" is the choice of the ports that are trained.
  - The order independence comes from the network theorem's premises; an order outside them (an upper layer
    trained before a lower one) was not run.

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

## Next steps

1. More instances: the 17 XOR3 instances held without noise that have at least one predicted flip, with several
   noise seeds per run.
2. Temperature and process corners on the gap before writing and on the end gap (the
   [temperature study](../temperature-study/README.md) has the tooling to change the simulator temperature).
3. Debiasing of `copy` bits; entropy and correlations between cells of one network.
