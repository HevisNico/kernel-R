# Where a difference survives: the durability map (plan, not sealed)

**Status.**
- This is a plan under discussion, not a preregistration. Nothing is run under it.
- The owner's rule: no campaign starts before the research question is judged strong enough.
- Part C becomes a sealed preregistration only after the owner's go, in a later commit that fixes every number left open here.

Written after a discussion between the owner, the author and the audit session. The four corrections from the owner (C1 to C4 below) were checked by the audit session and accepted.

## The question

At a boundary read, noise decides between two learning histories: a cell stops after `k` or after `k + 1` writes. From the calibration of the cell and the reading protocol alone, can we predict:
- **(i)** the exact set of final memories;
- **(ii)** where the difference between the two histories lasts and where learning reabsorbs it, including downstream of the cell where it arose;
- **(iii)** which read separates the two histories, and which lesson first gives them a chance to rejoin;
- **(iv)** a lower bound on the error of any predictor that only has the calibration?

The strongest prediction it allows names three things:
- a place where the source has already rejoined while a downstream cell still differs;
- the first lesson able to erase that downstream difference;
- the hazard read by read.

## What is already known (existing records, development)

| Result | Bears on |
|---|---|
| v6: 26 deviating rounds, all on no-room instances; 0 of 166 on instances with room | where chance acts |
| v6: 10 rounds with extra writes, kept because tests are read-only | a difference lasting under read-only reads |
| noise-decided-key T2: P(k) = 0.40 at one placement | a measured branch probability |
| noise-decided-key T3a: 3 of 3 `k` runs converted under continued learning reads | resorption by catch-up |
| zero-reserve check: hazard per read 31/127, 12/96, 11/84, 11/73 | the hazard h_j, single cell |
| vq_min residual of the previous read predicts the outcome (P(4) from 0.2 to 0.6) | slow noise: the information problem |
| race-order test, 38 of 38 | readable at verification only; says nothing on persistence (C1) |
| reachable-set `net.py` | the exact set in the guarded model, before restricting branching to the noise support |

## Definitions (C1)

**Every verdict names a triple:**
- the **observable**: write count, stored voltage, or readable response, which can have three different lifetimes;
- the **allowed reads**: write-enabled or read-only, and the lesson pattern;
- the **horizon**: a number of reads, or a retention time.

Closing writes prevents catch-up but not leak. "Lasting" is always "lasting for this observable, under these reads, up to this horizon".

- **Two histories:** the two continuations of one boundary read, `k` and `k + 1`, under the same later stimulus.
- **Resorption:** both histories reach the same value of the observable. In an irreversible learner, resorption is completion. The lagging history writes what the other already wrote. Nothing is deleted.

## The predictions

**(i) Exact set.**
- **Bounded-noise model:** the guarded search with branching only at reads whose margin lies inside the noise support. Every member is reachable, every other final memory is excluded, and nothing abstains.
- **Gaussian noise:** an ε-accessible set, with a declared band around the cutoff where the uncertainty of σ forbids a decision.

These are claims about the model, kept apart from the simulated frequencies (C4).

**(ii) Durability map.**
- For each boundary read b, it lists the downstream cells whose writes differ between the two histories. A parent's silence is a missing arrival, and absence writes nothing.
- For each such cell, it gives the first lesson under the protocol that offers the lagging history a write-enabled read with an arrival there, at index `r(b)`. If there is none up to the horizon, the difference lasts.

**The non-trivial content.** "Never offered a catch-up read, so never caught up" is the write law, and claims nothing. The map makes three claims:
- which downstream cell keeps the difference after the source rejoins;
- which named lesson first offers it a catch-up;
- the hazard sequence.

**(iii) Hazards (C2).**
- The quantity sealed is the hazard conditional on survival, `h_j`, at each read j.
- `P(still distinct after n reads) = prod_{j<=n} (1 − h_j)` is the chain rule. It holds under any measure and needs no independence.
- `h_j` is conditioned only on the predictor's information (calibration and protocol), never on the run's analog trace.
- Three predictions are kept distinct: "can catch up", "will catch up", "will have caught up by read n".

**(iv) Bound (C3).**
- With `q = P(k | predictor's information)`, the minimal error of any predictor is `E[min(q, 1 − q)]`. It is at least p when q lies in [p, 1 − p] for every value of that information.
- Read-only reads carry the bound through to the final memory; they do not make it an equality.
- A refutation must be out of sample, with its uncertainty fixed before the runs.
- Measuring the calibration more than one correlation time earlier is a precaution, not a proof of independence.

## Part A: theory, no runs

1. Write the durability map as an algorithm on the guarded model (topology, protocol, calibration), and prove its catch-up index `r(b)` from the write law.
2. Restrict `net.py` branching to the noise support, and compute the exact set for the existing v6 and reachable-set instances.
3. Check the map against existing records, as a development check, not a validation:
   - v6 read-only rounds: lasting;
   - T3a: resorbed;
   - learned-rekeying: no branching without noise.

## Part B: infrastructure, no claims

- **Reproducible noise.** `research/circuit/DESIGN.md` records that ngspice noise is not reproducible (`setseed`, the netlist seed and `rndseed` all fail). So noise is generated outside the simulator, by a deterministic generator, as piecewise-linear sources at the existing noise nodes (`nzc`, `nzo`, `nzi`, `nzm`), with the levels of `noise.json`.
- **Validation.** Spectra and per-read statistics against the simulator's own noise, and against the noise-decided-key statistics (P(k) at the same placement within its interval).
- **Fork.** Two continuations from one history share their noise as a function of time. The records up to the fork read must be identical byte for byte.

## Part C: sealed validation (only after the owner's go)

**Instances:**
- new seeds, drawn after the sealing commit;
- avoiding every seed in `research/layered-networks/EXCLUDED.json`, the v7 draw and the crypto tracks.

**Batch sizes (C4):**
- at least 30 runs per condition to detect a 10 % branch with 95 % confidence (0.9^20 ≈ 12 % misses it with 20);
- about 100 runs to estimate a frequency to ±0.1;
- frequencies and survival curves are judged per batch, with an abstention band, not instance by instance.

**Sealed per cell before any trace is opened:**
- margin, boundary or abstain;
- under read-only reads: lasting, with the predicted frequency;
- under continued learning reads: `h_j` and the survival curve;
- **headline fork:** at read j the source has rejoined and a named downstream cell still differs. Two continuations follow:
  - continuation A: no catch-up for that cell up to horizon H;
  - continuation B: a named lesson opens the first catch-up, with its hazard.

**Kill criteria:**
- a margin cell shows two counts;
- a frequency or survival curve falls outside its pre-fixed interval;
- a difference lasts or vanishes against the map;
- a predictor using only the calibration does better than the bound, out of sample, beyond its pre-fixed uncertainty.

**Parallel runs.**
- Up to 15 machines, each with the pinned ngspice (sha256 `820658317b0b…`) and the SKY130 models at `1232782c`.
- Seeds are partitioned in the sealed plan, so no machine chooses anything.

## Neighbours

The work must be stated against:
- soft-error propagation and masking (architectural vulnerability factor);
- taint tracking and information flow;
- data provenance;
- influence functions;
- certified unlearning;
- complementary learning systems in neuroscience.

What none of them has, as far as is known: differences that are whole doses, propagated as present or missing writes, and resorbed only by completion.

## Open

- The owner asks for a result of a larger kind before any campaign. This plan is the vehicle for the experiment, not the answer to that question.
