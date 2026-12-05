# A noise-decided key: paper analysis (development, not preregistered)

4 December 2026. Exploration opened at the owner's request by the learned-rekeying coordinator. Nothing here has
been simulated. The only computation is [`window.py`](window.py), a few lines of arithmetic on a Gaussian model.

## Summary

- **(A) is possible in principle with the existing cell.** A cell whose margin to the fire threshold, after k writes,
  is within about one noise rms of zero has its write count (k or k+1) decided by the read noise. Once decided, the
  two outcomes differ by a whole dose (2.7 mV), far above the noise, so the result itself is robust.
- **The window is narrow.** To get close to one bit per re-training, the margin must be held within about 0.15 σ of
  a sweet spot (min-entropy ≥ 0.9), or within 0.9 σ for half a bit, where σ is the decision noise of one read. σ is
  not measured; a rough bracket is 0.01 to 0.05 write. Phase 1 of the extension confirms the effect: under noise, 6 of
  85 units changed their write count, in both directions, all within 0.06 write of a whole number, which puts σ of
  the injected model near 0.02 to 0.04 write. A cell placed at random gives 0.01 to 0.06 bit of min-entropy on
  average: natural noise-decided cells are rare.
- **Placement cannot be open-loop.** The network's threshold sits up to 0.1 write away from stage D's, and the
  temperature moves the crossing by roughly 0.01 to 0.03 write per °C (rough, from phase 2). Both are larger than
  the window. Placement needs an on-chip feedback loop, as every metastability-based generator has. A calibration is
  not itself a threat here: knowing the margin tells an attacker the bias p, not the outcome. The threat is an
  attacker who moves temperature or supply to push the cell out of the window.
- **A differential pair helps.** Two cells placed alike, keeping only discordant outcomes (one took the extra write,
  the other did not), give an unbiased bit whatever the common shift; only their *difference* must be trimmed
  (about 0.1 σ for 0.87 bit). A common shift (temperature) then lowers the yield instead of biasing the bit.
- **The freeze holds for one outcome only.** The k+1 outcome sits a full dose inside the stopped region and is
  absorbing. The k outcome stops with no reserve: any later learning read of that cell is a new coin toss that can
  only add the missing write. The bit is frozen only if learning on that cell is sealed after the key lesson. The
  repository's freeze theorems assume strict margins and do not cover it; its counterexample
  `threshold_stop_not_robust` is exactly this case.
- **(B) as stated fails on paper.** In this circuit a leaky memory is maintained by the cell itself: it falls silent,
  writes one dose and fires again. That maintenance is many-to-one: both outcomes converge to the same cycle within
  one dose, and the bit survives only as the phase of the refresh cycle, which noise scrambles (21 to 25 periods per
  cycle). Keeping the bit under leakage needs a refresh that tells the two levels apart, which is a one-bit sense
  amplifier, that is, digital storage.
- **Prior art.** (A) is a stochastic-switching true random number generator (TRNG) of a known family:
  metastable latches with offset or delay feedback (Holleman et al. 2008; Majzoobi et al. 2011), spin-torque
  "spin dice" tuned to 50 % switching (Fukushima et al. 2014). Its known weaknesses (sensitivity of the 50 % point to
  process, voltage and temperature; ageing; injection attacks) apply here unchanged. (B) is what hardware security
  modules already do with a TRNG and a zeroized volatile register.
- **Recommendation.** A small single-cell test can settle the two facts that matter: σ (in writes) and whether the
  extra write is really noise-decided. It costs minutes per run. Kill criteria are drafted in section 9 and will be
  committed apart, before any run, once the owner agrees.

## 1. The mechanism with the existing cell

From the [circuit README](../circuit/README.md) and the [learned re-keying report](https://github.com/HevisNico/kernel-R/blob/research/learned-rekeying-v2/research/learned-rekeying/REPORT.md)
(branch `research/learned-rekeying-v2`):
- a silent read writes one dose D; a firing read writes nothing (0.07 % of a dose at most without noise);
- a lesson ends after two consecutive FIRE reads;
- stage D gives each cell a real-valued crossing point s*, the number of writes it needs. The count is ⌈s*⌉ without
  noise, and the linear model `gap0 − n1·D1 + n2·D2` then predicts every end gap from the calibration.

Let x be the margin after k = ⌈s*⌉ writes, in the firing direction (x ≥ 0 without noise), and σ the rms of the
decision noise of one read, referred to the same scale. If x ≲ σ:
- read k fires with probability p = Φ(x/σ);
- if it fires, read k+1 (no write in between) fires again with probability p, and the lesson ends: count k;
- otherwise one write happens, the margin becomes x + D ≫ σ, and the lesson ends after two sure fires: count k+1.

So P(count = k) = p², P(count = k+1) = 1 − p², assuming independent reads (see section 4 on flicker). Both
patterns of the k+1 branch (`…sFF` and `…FsFF`) end with the same memory.

**Evidence that this happens in the repository already.**
- Circuit campaign: 9 of 200 ports had one silent pulse after their first FIRE ("relapse"), all of them after a first
  fire late in the pulse (> 0.97). That is the `FsFF` pattern of a marginal read. Whether it was noise or a timing
  edge is not known.
- [BRIDGE_APPLICATION.md](../circuit/BRIDGE_APPLICATION.md): the observed count differs from the predicted one on 10
  of 200 ports.
- Extension, phase 1 (17 XOR3 instances, 272 runs): under noise, 21 end signs changed, all where |gap| ≤ 0.24 mV.
  That is noise on the gap, not on the count. The coordinator's answer on the counts themselves (from the workers'
  archives, not yet in this repository) is the next item.
- **Extension, phase 1, words under noise** (coordinator, message of 4 December 2026, 18:34 UTC). 204 noisy runs,
  918 trained unit-runs, 85 distinct units; the 68 noiseless runs had no word mismatch. Under noise, 19 unit-runs on
  6 units had a word other than predicted. The four units not downstream of another changed unit:

  | Unit | s* (stage D) | Distance to the integer | Predicted | Observed | Changed (rounds 1, 2, 3) |
  |---|---|---|---|---|---|
  | XOR3_39913 c2_0 g1 | 1.9771 | 0.023 below | ssFF | sssFF, ssFsFF | 0/3, 0/3, 3/3 |
  | XOR3_32449 c3_0 g0 | 2.0298 | 0.030 above | sssFF | ssFF (one fewer) | 2/3, 0/3, 2/3 |
  | XOR3_57347 c2_0 g0 | 2.0342 | 0.034 above | sssFF | ssFF, ssFsFF | 4/4, 0/4, 1/4 |
  | XOR3_80993 c2_0 g0 | 0.9434 | 0.057 below | sFF | sFsFF | 1/4, 0/4, 0/4 |

  Two more (XOR3_57347 c3_0, XOR3_80993 c3_0) changed in the same rounds as their upstream c2_0, probably a cascade.
  Over the 85 units the distance of s* to the nearest integer has minimum 0.023, 4 units below 0.05, median 0.26.
  Variants of one round share the noise draw, so there are only 3 independent draws per instance.

  Reading against the model of this note: noise moves the count **in both directions** (one fewer write when s* is
  just above an integer: a margin x slightly negative after k writes, two lucky fires), unlike the phase-2 offset,
  which only adds one. That is what P(k) = Φ(x/σ)² predicts on both sides of the threshold. `ssFsFF` patterns appear,
  as predicted for a marginal read. Noise acts out to about 0.03 to 0.06 write from the integer, so under the
  injected model σ is of the order of 0.02 to 0.04 write (a rough reading from very few draws, not a fit). With the
  device model, perhaps 2 to 4 times less.
- Extension, phase 2: cells with s* just under a whole number (1.9966, 1.9859, 2.9608, 1.8916) took one more write in
  the network than predicted. This is **not** noise: it is always one more, reproducible, and shifts the threshold by
  0.003 to 0.1 write between stage D and the network (likely the later pulse arrival after routing, 30–55 µs against
  2.4 µs). For (A) it is a systematic offset that any open-loop placement must beat.

## 2. How close to a whole number

[`window.py`](window.py), with z = x/σ:

| Target min-entropy per re-training | Window in z | Width |
|---|---|---|
| ≥ 0.95 bit | 0.509 to 0.581 | 0.07 σ |
| ≥ 0.9 bit | 0.471 to 0.619 | 0.15 σ |
| ≥ 0.8 bit | 0.392 to 0.699 | 0.31 σ |
| ≥ 0.5 bit | 0.104 to 0.998 | 0.9 σ |

The sweet spot is z = 0.545 (p = 0.707, p² = 1/2), not z = 0: the two-fire stop rule squares p.

**σ is not measured.** What the repository gives:
- the stored voltage of a single cell reads with 0.070 mV rms from read to read under the injected noise, against a
  dose of 1.346 mV in that deck, i.e. about 0.05 write. This is a read of the memory, not the comparator's decision,
  so it is only an indication;
- the injected model is about 4 times the device model in rms, and about 2 times in 10 ms drift
  ([factor study](../network-noise-study/factor/REPORT.md));
- phase 1's word changes (section 1) put σ of the injected model at roughly 0.02 to 0.04 write;
- so a bracket of σ ≈ 0.01 to 0.05 write, i.e. 0.03 to 0.13 mV on the 2.7 mV dose. With σ = 0.026 write, the 0.9-bit
  window is 0.004 write (about 10 µV); the half-bit window 0.023 write (about 60 µV).

**Cells placed at random** (x uniform over one dose): mean min-entropy 0.008, 0.03 and 0.057 bit per cell for
σ = 0.007, 0.026 and 0.05 write; 0.2 % to 1.5 % of cells reach 0.8 bit. With about four trained cells per XOR3
network, natural noise-decided cells are a curiosity, not a key.

## 3. Can a cell be put there on purpose?

**Knobs that exist in the cell deck** ([`cell.spice`](../circuit/cell.spice)): the initial stored voltage `vinit`,
the fire reference `vfire = vr0 − 0.9·vunit`, the write current `ipk` (and so the dose), and the leak `rlk`. Any of
them moves x continuously. `vinit` is the cleanest for a test: it moves x without changing the dose or the threshold.

**Open-loop placement fails.** Three effects are each larger than the window:
- the network/stage-D offset of section 1 (0.003 to 0.1 write);
- temperature: from phase 2 (three units needing one more write at 60 °C than at 27 °C; at −40 °C, ss every cell
  fires after one write instead of two or three), the crossing moves by very roughly 0.01 to 0.03 write per °C. The
  half-bit window then corresponds to about 1 °C;
- flicker: the 10 ms drift of a read is 45 to 85 µV (device to injected model), comparable to the window.

**Closed-loop placement** is the standard answer: a counter that nudges the knob after each key lesson, up when the
count was k, down when it was k+1, converging where P(k) = 1/2. This is what Holleman et al. do with floating gates
and Majzoobi et al. with programmable delay lines. Costs: a trim actuator with steps well below 0.15 σ (µV), and a
loop that introduces a negative correlation between successive bits (to be measured; handled by conditioning).

**Does placement leak?** No, in the sense that matters. The KDF objection was that the re-keyed bit is a function of
the calibration. Here the calibration (or the servo state) gives the attacker p, the bias, and nothing about the
outcome. The right figure is the min-entropy computed with the attacker knowing x exactly. The real attack is
different: an attacker who can heat, cool or move the supply pushes z out of the window and biases the output.
Countermeasures: online health tests (NIST SP 800-90B repetition-count and adaptive-proportion tests), and the
differential pair.

**Differential pair.** Cells A and B placed alike, both trained in the key lesson; keep the run only if exactly one of
them took the extra write; the bit says which. From `window.py`:

| Difference dz between the two (in σ) | Kept | Min-entropy of a kept bit |
|---|---|---|
| 0 | 0.38 to 0.50 | 1.00 |
| 0.1 | 0.38 to 0.50 | 0.86 |
| 0.3 | 0.39 to 0.51 | 0.61 to 0.64 |
| 1.0 | 0.48 to 0.61 | 0.16 to 0.19 |

The bias depends on dz only, not on the common position (z from 0 to 1 gives the same figures). A common shift
lowers the yield and is visible; only the pair's mismatch must be trimmed, once, and it is a fabrication offset, not a
condition. This is the analog form of von Neumann's debiasing. Readout: the gap uA − uB is then about ±D (kept) or
about the pair's threshold difference (discarded). It needs the two ports to share a threshold, or a known
threshold difference much smaller than D/2. Two ports of one cell share a comparator; two cells do not.

## 4. The repository's noise model: what it represents

- [`../circuit/noise.py`](../circuit/noise.py): ngspice adds no device noise to a transient. Each block (window
  comparator, fire comparator, integrator op-amp, mirror) is analysed alone with `.noise`, and its noise is injected
  at its input as band-limited white noise (sample time 400 ns, 1.25 MHz) plus a 1/f source from 100 Hz. Input-referred
  levels (`noise.json`): fire comparator 317 µV white + 109 µV flicker; window comparator 488 + 110 µV; op-amp
  267 + 38 µV; mirror shot noise 0.49 nA.
- The noise is thermal and flicker noise of the SKY130 device models, so the right kind of physics. But:
  - **it is about 4 times too large in rms**: the whole integrated noise, mostly above 1.25 MHz, is folded into the
    band ([factor study](../network-noise-study/factor/REPORT.md): folding explains 96 % of the gap at the hold
    point);
  - the device-model validation **failed** (V3, V4, V6, V7, V8), and no campaign has run under the device model;
  - in the simulator, "fresh randomness" is a new pseudo-random seed (FAKEPID in `variant_run.py`; in
    `circuit/run.py` a noisy run draws a new sample each time and cannot be replayed).
- **Consequence for (A).** A window measured in simulation is in units of the simulated σ. With the injected model σ
  is overstated, so the share of noise-decided cells, and any entropy measured at a fixed placement accuracy, is
  optimistic, by up to about 4. The claim must be stated as "min-entropy versus z = x/σ" plus a separate estimate of
  the physical σ, never as a raw entropy.
- **Flicker** correlates the two reads of a lesson and successive re-trainings. 1/f noise is random but partly
  predictable from recent outcomes, which lowers the min-entropy against an attacker who sees earlier bits. The test
  must look at the correlation between successive re-trainings.
- Not modelled at all: random telegraph noise, supply noise and coupling, which on silicon are often larger than
  thermal noise and partly attacker-controllable.

## 5. The freeze and the stop in Lean

Theorems that state the stop:
- `training_stops` ([`StopLearningLatency.lean`](../recursive-learning/native/Training/StopLearningLatency.lean)):
  increments between dMin > 0 and d, first pulse silent ⇒ some pulse fires first and the cell is stopped;
- `native_stop_training` ([`NativeStopLearning.lean`](../recursive-learning/native/Training/NativeStopLearning.lean)):
  after the n writing pulses the gain is in [9/5, 11/5] and every later pulse fires without changing any gain;
- `stop_unique` ([`ThresholdTolerance.lean`](../recursive-learning/native/Thresholds/ThresholdTolerance.lean)):
  under tolerances, the stop is unique.

All assume deterministic dynamics with strict margins. A noise-decided cell violates them *by design* at the
decision. After it:
- **k+1 branch:** a full dose inside the stopped region; the premises of `native_stop_training` are of the kind it
  meets. Frozen.
- **k branch:** stopped with zero reserve. The repository already has the counterexamples
  ([`Counterexamples.lean`](../self-certifying-learning/SelfCertifyingLearning/Counterexamples.lean)):
  `threshold_stop_not_robust` (stopping exactly at the threshold gives no downward reserve) and
  `half_dose_not_exact_count` (an error below half a dose does not fix the count when the threshold lies on the dose
  lattice). Any later learning read is a new toss, which can only add the write. Inference reads that never write
  are safe (to be checked in the network: a non-lesson read must not open the write path).

So "frozen by learning" is true only if learning on the key cells is sealed after the key lesson. A proof of the
freeze of the k branch would need a theorem with zero margin and no further lessons; none exists, and the stop
theorems cannot give it.

## 6. (B): an ephemeral key in a leaky, refreshed node

- The circuit README's leak test: under 0.1 TΩ, the cell maintains itself. It falls silent for one pulse every 21 to
  25 periods, writes one dose, fires again, and stays within about one dose.
- This maintenance is the learning rule itself, and it is **contracting**: whatever the starting level, the memory
  is driven into the same band. The k+1 outcome is one dose deeper; it simply reaches its first refresh about 22
  periods later than the k outcome. After that the two are in the same cycle, offset only in phase, and the period
  varies from 21 to 25 under noise. The phase diffuses within a few cycles. **The bit is erased by refresh.**
- Without a leak, the capacitor holds (no silent pulse in 150 pulses), but a real capacitor leaks (junction
  leakage, strongly temperature dependent), so some refresh is needed sooner or later.
- A refresh that preserves the bit must distinguish levels one dose apart: a comparator with a reference half a dose
  from the threshold, that is, a one-bit sense amplifier. The key is then held by a refreshed latch, which is digital
  storage in all but name. What remains distinctive is that the bit is never written by a digital path.
- **Erased at power-off** is not guaranteed: capacitor and SRAM contents show data remanence, longer when cold
  (cold-boot attacks, Halderman et al. 2008).
- Sessions keys born from a TRNG, held in volatile memory and zeroized on tamper are standard in hardware security
  modules (FIPS 140-3 zeroization). (B) adds little beyond (A).

## 7. Prior art, and what (A) and (B) would add

Checked by a short web search (abstracts and front matter only), plus general knowledge; not exhaustive.

- **Metastability with offset feedback.** Holleman, Bridges, Otis, Diorio, "A 3 µW CMOS true random number generator
  with adaptive floating-gate offset cancellation", IEEE JSSC 43(5), 2008: latch metastability, floating gates that
  cancel mismatch and correlated noise, a post-processor. Closest analog relative of (A).
- **Metastability with delay feedback.** Majzoobi, Koushanfar, Devadas, "FPGA-based true random number generation using
  circuit metastability with adaptive feedback control", CHES 2011: programmable delay lines equalize arrival
  times, a feedback loop keeps the flip-flop at its balance point. The servo of section 3.
- **Tuned stochastic switching.** Fukushima et al., "Spin dice", Appl. Phys. Express 7, 083001, 2014: the switching
  probability of a magnetic tunnel junction tuned near 1/2; later work reports that process, voltage and temperature
  variation of the 50 % current degrades the randomness. The same structure as (A): a write whose success is a coin
  tuned to 1/2.
- **SRAM power-up states** (Holcomb, Burleson, Fu, 2007–2009, not re-checked): most cells are fixed by mismatch (a
  PUF); a minority is decided by noise (a TRNG). Known weaknesses: entropy falls at low temperature, ageing (NBTI)
  changes the cells' skew and depends on stored data (Maes, van der Leest, "Countering the effects of silicon aging on
  SRAM PUFs", 2014), remanence and imprinting attacks. The noise-decided minority is the direct analogue of the
  noise-decided cells of section 2.
- **Attacks on TRNGs:** frequency injection on ring-oscillator TRNGs (Markettos and Moore, CHES 2009), temperature and
  supply manipulation, electromagnetic injection. Standards: NIST SP 800-90B and BSI AIS 31 require a stochastic
  model of the source, online health tests and min-entropy estimation.

**What (A) would add, honestly:** not a new principle. A TRNG built from the learning cell itself, whose result is
stored by the same act that generates it, in the same analog memory the network uses, with a stochastic model that
is simple (p² from the two-fire stop) and testable. It answers the KDF objection, because the output is not a
function of the fabrication secret. It inherits every known weakness of tuned-metastability generators, and it needs
the same feedback loop. **What (B) would add:** essentially nothing beyond (A) plus a standard zeroized register, and
its "kept by refresh" form fails in this circuit (section 6).

## 8. Proposed small test (only with the owner's go)

A single cell, not a network: the question is the cell's coin, and a network adds routing, inverters and minutes per
run.

- **Tool:** [`../circuit/run.py`](../circuit/run.py) `refresh` mode (N pulses on port 1), nominal `tt` section, noise
  on (`nz=1`), sweeping `vinit` in small steps across one whole-number crossing (found first without noise).
- **T1, the S-curve:** at each of about 9 `vinit` values, 20 noisy runs; record the count. Fit P(k) = Φ(x/σ)² to get
  σ in writes, and check the shape (p², not p). Also fit without noise to locate the crossing exactly.
- **T2, entropy across re-trainings:** at the fitted sweet spot, 50 noisy runs of the same cell; estimate P(k) and
  its min-entropy, with a binomial interval; lag-1 correlation of the sequence of outcomes (flicker).
- **T3, stability of the frozen bit:** for each branch, continue for 150 further pulses with learning sealed
  (inference only) and without leak; then the same with `rlk` = 0.1 TΩ (prediction from section 6: the two branches
  become indistinguishable after their first maintenance cycles).
- **Seeds:** the mismatch seeds reserved for this session are 56047, 84439 and 91132; only one is needed for T1–T3,
  the others for a second cell. In `run.py` the noise sample cannot be seeded (each noisy run draws a new one), so runs
  cannot be replayed. To be checked before the test: whether `setseed` also seeds `trnoise`; if it does, use
  documented noise seeds derived from the reserved ones.
- **Cost:** a single-cell run is short (to be timed on one run before asking for the go); about 9×20 + 50 + 4 ≈ 240
  runs.

## 9. Kill criteria (draft; superseded by [PLAN.md](PLAN.md), which fixes the final ones)

The direction stops if any of these holds:
1. **Noise does not decide.** In T1, the transition from count k to k+1 is a step (no `vinit` point with
   0.1 < P(k) < 0.9 at the sweep resolution, which must be finer than the noiseless step width), or its width in
   `vinit` does not shrink when noise is switched off.
2. **Too narrow to place.** The fitted σ is below 0.005 write under the injected model (so below about 0.0013 write,
   roughly 3.5 µV, with device noise): the 0.9-bit window would be under 1 µV.
3. **Not enough entropy where placed.** In T2, the min-entropy of the count at the fitted sweet spot is below 0.5 bit
   (upper end of a 95 % interval), or the lag-1 correlation of outcomes exceeds 0.3.
4. **The frozen bit drifts.** In T3 without leak and with learning sealed, any change of count, or a stored-voltage
   change of more than a quarter of a dose, in either branch.
5. For (B) only: if T3 with leak confirms the erasure of section 6, (B) in its "kept by refresh" form stops; (A) can
   go on.

## 10. Open questions

- Answered by the coordinator (section 1): 19 of 918 noisy unit-runs, on 6 of 85 units. Open: those archives are in
  the private transfer repository; an excerpt of the six units' noisy records would let section 2 fit σ instead of
  reading it roughly.
- Does a non-lesson read in the network ever open the write path? (needed for the freeze of the k branch).
- Is there a knob with fine enough steps for a servo in the existing cell (vfire trim, write duration)?
