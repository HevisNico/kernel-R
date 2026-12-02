# Kernel R v1.2.0

Every Boolean function with inverter cells, and its first preregistered test: networks learning `not x`,
`(x0 and x1) or x2` and `x0 xor x1` were predicted before the run from measurements of each cell alone, and every
counted instance answered as predicted, without noise and under noise. This release also proves where a cell's
margin comes from and how a trim of its initial gain restores it, and tests that trim in simulation.

## Highlights

**Campaign v6: negation and depth, predicted before the run** (simulation, preregistered). 168 new SKY130 networks,
drawn after the preregistration was published, run on fifteen machines and analysed once at the end.

| | NOT1 | ANDOR3 | XOR3 |
|---|---|---|---|
| Without noise: instances held | **58** (threshold 30) | **33** (threshold 20) | **37** (threshold 20) |
| Under noise (three rounds, each judged alone): instances held | **41** (threshold 5) | **7** (threshold 5) | **6** (threshold 5) |
| Verdict | **established** | **established** | **established** |

Nothing refuted: 166 of 166 noisy rounds held on the instances with room; on XOR3, 383 of the 423 predicted letters
were checked, all right; the other 40 are on the 4 networks whose N0 was interrupted. The analysis gave the same
result file, byte for byte, in three runs on two machines.
[Report](../research/layered-networks/campaign-v6/REPORT.md) ·
[preregistration](../research/layered-networks/campaign-v6/PREDICTION.md)

**The margin of a cell, proved** (Lean). A read group has room exactly when the threshold falls in the window
`E < φ ≤ D − E` of its dose step; exactly `D − 2E` of the `D` phases have room, and the counts multiply over groups. A
trim of the initial gain by less than one dose recentres the phase; the trimmed cell is valid, gate by gate, under
exact conditions; a structurally valid cascade of trimmed cells keeps its prediction and the layered recognition
theorem applies to it, even when the untrimmed cells were not valid. The window and the trim are also proved in the
native model of the physical kernel. [margin trim](../research/margin-trim/README.md)

**The trim in simulation** (development, not preregistered). On the 19 v6 instances that had no room under noise and
a noisy round that differed, an ideal trim of each cell's initial gain gave room to all 19; every replayed round
agreed with the trimmed prediction, including the 26 rounds that had differed in v6 and the five with a wrong
output, and no round that had agreed stopped agreeing. The trim shortens 43 of the 91 training words by one write;
the predicted outputs are unchanged. [report](../research/margin-trim-sim/step2/REPORT.md)

## Also new since v1.1.0

- **The family campaign** (simulation, preregistered): five monotone functions, `A`, `A and B`, `A or B`,
  `A and (B or C)`, `A or (B and C)`; 15 of 15 new instances held without noise, all 8 with room under noise, nothing
  refuted. [report](../research/function-family-campaign/REPORT.md)
- **Negation in the theory** (Lean): every Boolean function on two rails, each input with its complement; a
  transistor-level inverter cell that makes the complement inside the network, trained through, at any depth, with a
  bridge from each measured inverter's gate. [two rails](../research/learned-coincidence/TwoRails.lean) ·
  [inverters](../research/learned-coincidence/Inverters.lean) ·
  [layered](../research/learned-coincidence/LayeredInverters.lean)
- **The injected noise, decomposed** (simulation, descriptive): it is about four times the in-band rms, and 1.7 to
  1.9 times the drift of a read, of the noise computed from the transistors' own models; the rms factor is almost
  entirely high-frequency noise folded into band. [decomposition](../research/network-noise-study/factor/REPORT.md)
- Campaign v5 stopped before testing its claim, with the reasons; a research index of every folder; one requirements
  file per Python folder; CI for the margin proofs.

## Limits

Under noise, the claim covers the instances with room only: on the 76 eligible instances without room, where no
prediction under noise was made, 26 of 226 noisy rounds differed from the word predicted without noise, 5 of them in
an output. Simulation only, no silicon. Claims under noise hold for the injected noise model, with constants fixed in
advance. Every claim is about eligible instances, selected by per-cell measures before any network run. The trim in
simulation is ideal (a preset offset, not a trim circuit) and its replay was selected after v6. Up to four learning
cells and two inverter cells per network.

## How to check

Lean 4.35.0 and Mathlib v4.35.0, from the repository root:

```sh
(cd proof/lean && lake exe cache get && lake build && lake build Audit)
bash research/learned-coincidence/check.sh
bash research/margin-trim/check.sh
bash research/margin-trim/check-native.sh
```

Every audit allows only `propext`, `Classical.choice` and `Quot.sound`. Each campaign folder holds its
preregistration, its frozen code, its evidence and the commands that reproduce its predictions.

Archived on Zenodo under the concept DOI [10.5281/zenodo.23884521](https://doi.org/10.5281/zenodo.23884521).
