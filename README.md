# kernel-R

[![Lean proof checks](https://github.com/HevisNico/kernel-R/actions/workflows/lean.yml/badge.svg)](https://github.com/HevisNico/kernel-R/actions/workflows/lean.yml)
[![Network stability proofs](https://github.com/HevisNico/kernel-R/actions/workflows/network-stability.yml/badge.svg)](https://github.com/HevisNico/kernel-R/actions/workflows/network-stability.yml)

**Current release** [v1.2.1](https://github.com/HevisNico/kernel-R/releases/tag/v1.2.1) · **Zenodo archive (all versions)** [10.5281/zenodo.23884521](https://doi.org/10.5281/zenodo.23884521)

Our companion project [**Kernel-R-Unforgeable-Learning**](https://github.com/HevisNico/Kernel-R-Unforgeable-Learning)
studies what a network's final weights reveal about its training history.
Its papers and Lean 4 proofs connect this question to pseudorandomness
and computational complexity.

**Learning that ends by itself, with a machine-checked proof, in a state
computed before the run.**

> In an analog network that learns in closed loop, learning stops by itself:
> while every read has room for its error budget, every memory settles after
> finitely many writes, whatever the order of the pulses and even while they
> keep arriving. Its final value is computed before the network is run, from
> measurements made cell by cell.

Learning that stops once a unit answers correctly is a classical idea
(perceptron convergence, stop-learning synapses, adaptive resonance), and
an end state that does not depend on the order of events is known for
abelian networks. What is specific here is the combination. The stop comes
from the cell itself, with no comparison to a target inside the cell. The
end is proved in Lean, for the cell model and for closed-loop networks of
any size in the network model. The final memory is computed before the run
from measurements of each cell alone, and was then observed in
transistor-level simulation on new instances. To our knowledge no earlier
work has all three; the search was not exhaustive
([related work](docs/RELATED_WORK.md)).

Kernel R is a small analog learning cell, and networks of such cells. Their
behaviour is proved in Lean 4 and tested in transistor-level simulation
(SKY130, ngspice). In preregistered campaigns on new instances, what each
network learns, and later what it computes, was predicted from measurements
of each cell alone, before the network was run. There is no chip.

**Latest: campaign v7.** 60 new XOR3 networks, each run twice on the same
mismatch and noise: once after every cell trimmed its own margin from its
terminal responses, once untrimmed. **The claim, that the trimmed network
holds on all 60, is not established: 53 of 60**; untrimmed, 5 of 60, as
announced in advance ([below](#campaign-v7-self-trim)). Before it,
campaign v6: 168 new networks learning `not x`, `(x0 and x1) or x2` and
`x0 xor x1`, established for all three functions, without noise and under
noise; nothing refuted ([below](#campaign-v6-negation-and-depth)).

## Words used here

| Word | Meaning |
|---|---|
| **cell**, **port** | one analog circuit that learns; each input (port) has its own memory |
| **gain** (the **memory**) | how strongly a pulse on a port charges the cell, stored as a voltage |
| **read**, **fire** | a pulse on a port either leaves the cell silent or makes it fire |
| **dose**, **need** | a silent read adds a fixed dose (about 1.35 mV) to its port; a read that fires writes nothing; the need is the number of doses before a port fires |
| **closed loop**, **freeze** | the pulses a cell emits train the other cells and come back; the freeze is when no port writes any more, although pulses keep coming |
| **mismatch** | each simulated cell gets its own random sample of manufacturing variation |
| **margin**, **room** | how far a read is from changing its outcome; a read has room when its margin exceeds its error budget |
| **instance** | one simulated network, with its own mismatch draw |
| **eligible** | an instance whose measures complete and whose prediction passes the check, so the theorem applies to it |
| **letter**, **word** | in each read, a cell fires (F) or stays silent (s); a word is a cell's letters over its training; the predictions also give each cell's bit and the network's output |
| **held**, **refuted**, **established** | an instance is held when every predicted letter, cell bit and output occurred, refuted when one differs; a group is established when its held instances reach a threshold fixed in advance and none is refuted |
| **abstain**, **coverage** | where the measures leave too little margin, the rule makes no prediction; coverage is the share of reads it predicts |
| **preregistered** | the predictions and the rules of analysis were published, alone, before any run they concern |
| **guarded**, **native model** | the discrete model of a network (doses, read outcomes), and the continuous model of the analog cell |
| **Lean** | a proof assistant: a Lean result is a theorem checked by a machine |

## What is proved, what is simulated, what is not done

| Claim | Proved in Lean | Simulated, preregistered | Not done |
|---|---|---|---|
| A cell stops learning by itself | native (continuous) cell model | campaigns 1 to 3 | silicon |
| Network memory: finitely many writes, independent of pulse order, frozen even under endless pulses | guarded model, every N | 52 of 52 ports exact (campaigns 1 to 3) | silicon |
| The analog cell model follows the network model | three classes of rings, every N ≥ 2 | | layered networks; from transistors to the cell model |
| Networks learn monotone functions | guarded model, any depth; premises decided by proved checkers | `(A and B) or (C and D)` (campaign 6); five functions (family) | larger networks |
| Every Boolean function, with inverter cells | guarded model, as an existence statement whose premises are shown satisfiable on NOT, AND-OR and XOR; a bridge from each measured inverter's gate | `not x`, `(x0 and x1) or x2`, `x0 xor x1`, up to three layers, nothing refuted (campaign v6) | more inputs and layers |
| Under noise | a bounded error per read, into which the noise allowance is put | injected noise model, constants fixed in advance (campaigns 2, 3, 6, family, v6) | transistor noise ([study committed](research/network-noise-study/COMMITMENT.md)) |
| Margin of a cell restored by a trim of its initial gain | window, counting, trimmed cells and cascades; native kernel window ([margin trim](research/margin-trim/README.md)) | ideal trim, 19 of 19 instances given room (development) ([report](research/margin-trim-sim/step2/REPORT.md)); a trim computed from terminal responses, preregistered: 53 of 60 XOR3 networks held without and under noise, the claim of 60 of 60 not established (campaign v7) | a trim circuit; a controller on the chip |
| A physical cell | | one cell laid out in SKY130 with open tools | a network layout; a chip |

The theorems hold under premises. The simulations do not prove those
premises in general: each run checks them on its own records. The proved
bridge from the analog cell model covers the rings only.

## Campaign v7: self-trim

Campaign v6 held under noise on only 6 of its 69 XOR3 instances: most cells
had no room. Campaign v7 adds one thing to v6's XOR3 network, unchanged: before
training, an external controller trims every learning cell. It probes the cell
through its inputs, reads only whether it fires, and commands one sub-threshold
write through the cell's own write path, centred on the window that the margin
theorem allows. The commands are sealed and replayed at the start of every run.

60 new seeds were drawn from a public drand round fixed by a dated announce
commit. Each seed ran in two arms on the same mismatch and the same noise:
**self-trim**, and **sham** (the same commands, every trim gate closed: v6's
network, untrimmed). The preregistered claim was all or nothing: the
self-trimmed network holds, without noise and in three noisy rounds, on every
one of the 60.

| | sham holds | sham fails |
|---|---|---|
| **self-trim holds** | 5 | **48** |
| **self-trim fails** | 0 | 7 |

- **Not established: 53 of 60.** Five failures are of the shared chain, in
  both arms: three timeouts on one slow machine before calibration, one
  simulator failure, one timeout on another slow machine. Two are the trim's
  own: on one seed the trimmed cell needs one write more than its maximum (a
  risk named in advance); on another the controller refused a trim that would
  have crossed the threshold, as its rule requires.
- **Every sealed self-trim run held its seal**: on the 54 seeds with a seal,
  216 of 216 runs, without and under noise, matched every predicted letter,
  cell bit and output. The three wrong outputs found against a seal are all
  in the sham arm.
- **The comparison**: 48 seeds hold trimmed and not untrimmed, 0 the reverse
  (exact one-sided McNemar, p = 2⁻⁴⁸). The untrimmed arm held on 5 of 60, the
  number announced before the draw. This mostly shows that the trim gives the
  cells room, as the preregistration says.
- **Checks**: every global check passed, every seal regenerated with the
  pinned Lean build, the controls held, and the analysis gave the same result
  file, byte for byte, from two fresh clones of the published branches.

[Report](https://github.com/HevisNico/kernel-R/blob/98e6939bf040c8f6c7d3730476871fbeb0511b81/research/campaign-v7/REPORT.md) · [preregistration](https://github.com/HevisNico/kernel-R/blob/896bc60c4b7ff4d3aa256df9d13d9a6ae02cd3ee/research/campaign-v7/PREDICTION.md) · [results](https://github.com/HevisNico/kernel-R/blob/09091ecba17ab531f62996706c828b661f37efb6/research/campaign-v7/analysis/RESULTS.json)

## Campaign v6: negation and depth

With inverter cells, the theory says a layered network can learn every
Boolean function (section 2). Campaign v6 tests three functions that need
negation or depth (the digit is the number of layers):

- **NOT1**, `y = not x`, one layer, through an inverter cell;
- **ANDOR3**, `y = (x0 and x1) or x2`, three layers;
- **XOR3**, `y = x0 xor x1`, three layers, with inverter cells on its inputs.

168 new instances (60, 39, 69) were drawn from the hash of the commit that
published the preregistration and run on fifteen machines. From per-cell
measures only, each network's training, cell bits and outputs were
predicted, Lean's kernel checking every cell; each machine published its
predictions in one commit before any network run, and one analysis at the
end assigned every verdict.

| | NOT1 | ANDOR3 | XOR3 |
|---|---|---|---|
| **Without noise** (K0): instances held | **58** (threshold 30) | **33** (threshold 20) | **37** (threshold 20) |
| **Under noise** (K3, three rounds, each judged alone) | **41** (threshold 5) | **7** (threshold 5) | **6** (threshold 5) |
| Verdict | **established** | **established** | **established** |

- **Nothing refuted**: on the instances with room, 166 of 166 noisy rounds
  held. On XOR3 the rule predicted 423 of the 710 letters and abstained on the
  others; 383 of the 423 were checked, all right, and the other 40 are on the 4
  networks whose N0 was interrupted. ANDOR3 under noise was not expected to be
  established; it was.
- **Under noise, the claim covers the instances with room only.** On the 76
  eligible instances without room, where no prediction under noise was made,
  26 of 226 noisy rounds differed from the word predicted without noise, 5 of
  them in an output.
- **Controls** held (untrained networks fire no output; inputs arriving out
  of step leave the first layer silent). The analysis gave the same result file,
  byte for byte, in three runs on two machines, and all 168 predictions
  regenerated byte for byte.
- A platform restart and an assumed bound are stated in [Limits](#limits).

[Report](https://github.com/HevisNico/kernel-R/blob/048ee4b0fbff2533942892536b16329a543d3acb/research/layered-networks/campaign-v6/REPORT.md) · [preregistration](https://github.com/HevisNico/kernel-R/blob/48b5ac5e30489cec0b678a380f3b16a0940655c8/research/layered-networks/campaign-v6/PREDICTION.md)

## 1. The cell

A silent read raises the gain of its port by a fixed dose, set by two
voltage levels and not by how fast the circuit discharges; a read that fires
writes nothing. So a port takes doses until it fires, and stops: the final
memory is set by the cell itself.
[cell laws](model/CELL.md) ·
[`stop_training_exists`](research/recursive-learning/native/Training/TrainingLoop.lean) ·
[tolerance](research/recursive-learning/native/Search/VariableNeedTolerance.lean)

## 2. Networks, proved for every N

**The network theorem** (guarded model). If every read has room, each port
makes finitely many writes and stays below its ceiling, the final memory does
not depend on the order of the pulses, and under traffic that never stops
the memory still freezes.
[`dated_network_memory`](research/network-stability/DatedNetwork.lean) ·
[`memory_stabilizes`](research/network-stability/PerpetualFeedback.lean) ·
[guide](research/network-stability/THEOREM.md)

**From the analog cell to the network model.** For three classes of rings,
every N ≥ 2 and every parameter set that passes a check in exact arithmetic,
a native execution follows the guarded model step by step and ends in
the predicted memory; every other complete execution ends in the same
state. Each condition is rejected by a checked counterexample.

| Class | What happens in it | Theorem |
|---|---|---|
| ring with one launch | one pulse goes round once; one write in all | [`native_ring_refinement`](research/network-stability/NativeRingRefinement.lean) |
| periodic ring | a launch every period, forever; the memory freezes at its predicted value | [`native_periodic_ring_refinement`](research/network-stability/NativePeriodicRingExecution.lean) |
| multi-token ring | several pulses in flight, pulses admitted while a cell recovers | [`native_multi_token_refinement`](research/native-multitoken/NativeExternalRows.lean) |

**Networks that compute a function.** A Boolean function is monotone when
switching an input on never turns its answer from true to false.

- A two-layer network whose parameters are valid and whose records show
  training slots separated in time and calibrated reads has trained as
  predicted and answers every input pattern as predicted; these networks
  express exactly the monotone functions. The same holds at any depth. The
  premises are decided by checkers proved sound and complete; the validity
  checker only evaluates the validity predicate itself, so the checkers
  that do real work are those of the records.
  [`two_layer_monotone_recognition_one_sided`](research/learned-coincidence/MonotoneOneSidedRecognition.lean) ·
  [`monotone_characterization`](research/learned-coincidence/MonotoneCharacterization.lean) ·
  [soundness](research/learned-coincidence/MonotonePremiseSoundness.lean) ·
  [completeness](research/learned-coincidence/MonotonePremiseCompleteness.lean) ·
  [`layered_monotone_recognition_one_sided`](research/learned-coincidence/LayeredMonotoneRecognition.lean) ·
  [`layered_monotone_characterization`](research/learned-coincidence/LayeredMonotoneCharacterization.lean) ·
  [checkers](research/learned-coincidence/LayeredMonotoneCheckerProofs.lean)
- **Negation.** With each input also given as its complement, every Boolean
  function is the predicted answer of such a network, with no change to the
  cell. A transistor-level inverter cell can make that complement inside
  the network; trained through it, a valid cascade of any depth computes
  every Boolean function. Tested in campaign v6.
  [`every_function_on_two_rails`](research/learned-coincidence/TwoRails.lean) ·
  [`every_function_with_inverters`](research/learned-coincidence/Inverters.lean) ·
  [`every_function_trained_through_inverters`](research/learned-coincidence/InverterTraining.lean) ·
  [`every_function_layered_with_inverters`](research/learned-coincidence/LayeredInverters.lean) ·
  [gate bridge](research/circuit/lean/CircuitInverterGateProof.lean) ·
  [XOR3 report](research/layered-networks/XOR3_REPORT.md)

These theorems are about records that satisfy their premises; whether a
simulated cell satisfies them is what the experiments test. The "every
function" theorems state that a network exists, chosen by classical choice;
that its premises can all hold together is shown only on hand-built
networks for NOT, AND-OR and XOR
([witness](research/learned-coincidence/InverterWitness.lean),
[NOT](research/learned-coincidence/LayeredWitnessNot.lean),
[AND-OR](research/learned-coincidence/LayeredWitnessAndOr.lean),
[XOR](research/learned-coincidence/LayeredWitnessXor.lean)).

## 3. Earlier preregistered campaigns

Each campaign: every cell is measured alone; from those numbers only, the
prediction is published; then the network is simulated, once per machine;
one analysis at the end. Instances are new in each campaign.

| Campaign | Network | Eligible | Without noise | Under noise |
|---|---|---|---|---|
| [1](research/network-circuit-campaign/REPORT.md) | two cells in closed loop | 4 of 6 | **16 of 16 ports exact** | no claim |
| [2](research/network-circuit-ring-campaign/REPORT.md) | periodic ring of three cells | 2 of 6 | **8 of 8 exact** | words 6 of 6; one learned state failed (a measurement artifact, [diagnosis](research/network-circuit-ring-campaign-3/DIAGNOSIS_N_OWN.md)) |
| [3](research/network-circuit-ring-campaign-3/REPORT.md) | the same ring, corrected measurement | 7 of 12 | **28 of 28 exact** | **learned states 21 of 21, words 11 of 11** |
| [6](research/learned-dnf-circuit-campaign-6/REPORT.md) | three cells learning `(A and B) or (C and D)` | 4 of 5 | **4 of 4**, all 16 answers | per training port established; per output not established, as anticipated |
| [family](research/function-family-campaign/REPORT.md) | five monotone functions, two or three cells | 15 of 15 | **15 of 15** | established pooled (8 with room); per function, for `A` and `A and B` |

- A predictor that ignores the measures, giving every port the nominal 4
  writes, would have been wrong on the number of writes of 11 of 16, 3 of 8
  and 19 of 28 ports in campaigns 1 to 3, and on the training word of 11 of
  16, 8 of 8 and 25 of 28 (in a ring, a port's word also depends on the ports
  before it). Outside the timing
  condition the prediction fails, as predicted, in campaigns 1 and 3.
- In campaigns 6 and family, a Lean proof checked before any network run
  that each prediction implies its function; no run was lost or repeated.
  Campaigns 4 and 5 stopped before testing their claim
  ([what happened](research/learned-dnf-circuit/CAMPAIGNS_4_AND_5.md)).
- Every waveform is public on its `evidence/…` branch with its SHA-256 list.

**Also in this release:** port-by-port certification on 200 simulated ports
([circuit](research/circuit/README.md)); a supervisor that keeps a leaking
memory in service, 0 failed services of 2 232 against 44 of 240 without it
([campaign](research/sky130-supervisor-campaign/REPORT.md)); one cell laid
out in SKY130 with open tools ([conclusion](research/sky130-layout/CONCLUSION.md)).

## Limits

- **Simulation only**; no silicon. 27 °C, typical corner, ideal router and
  pulses; up to four learning cells and two inverter cells per network.
  [Implementation assumptions](model/IMPLEMENTATION_ASSUMPTIONS.md)
- **Noise.** Claims under noise hold for the injected noise model
  ([`noise.py`](research/circuit/noise.py)), with constants fixed in
  advance; in campaign 3 the noise measured in the runs was larger than
  those constants. At the nominal cell's operating point, the injected
  noise is about four times the in-band rms, and 1.7 to 1.9 times the
  drift of a read, of the noise computed from the transistors' own noise
  models; nearly all of the rms factor is high-frequency noise folded into
  the band, and the drift factor comes mostly from the flicker amplitude
  ([decomposition](research/network-noise-study/factor/REPORT.md)).
  **Still open:** the model built from the transistors did not pass its
  [validation](research/network-noise-study/validation/REPORT_A2.md), so
  the injected model stays the reference; the noise above 1.25 MHz is
  carried by neither model; the inverter cells are not covered; no campaign
  has run under transistor noise; and neither model has been compared with
  silicon. [Noise study](research/network-noise-study/README.md)
- **Two objects.** The refinement from the analog cell model is proved for
  the native ring classes, not for the transistor networks. In campaigns 6
  and family, the measured runs do not satisfy the Lean proof's calibration
  premise as measured (see the reports); no verdict depends on it.
- **Small functions.** Under its premises, the theory covers every
  monotone function, and every Boolean function with complements; the
  campaigns test functions of one to four inputs on networks of up to
  three layers.
- **Selected instances.** Every claim is about eligible instances, selected
  before any network run. In campaign v6, 28 of 69 XOR3 instances were
  ineligible (18 by the per-cell check, 10 by a timing rule for XOR3). That
  rule is a fitted law, validated in networks on six rehearsal networks
  only. On 7 of those 10, the noiseless run differed from the word computed
  before the run, in the training word of one first-layer cell; every
  output was right.
- **Campaign v6.** The predictions assumed a bound of 0.005 on one error
  term of each cell's budget (D4); an audit of 11 XOR3 instances (10 with
  a value, 5 of them among the 37 counted) measured up to 0.0058. Rechecked at that value, every counted
  instance kept its margin, assuming none is worse than the worst audited
  one. A platform restart stopped three machines once; nothing was rerun,
  so 4 XOR3 instances are "not completed" without noise and 2 NOT1 under
  noise; every threshold was still met.
- **Campaign v7.** The controller is external: the cell does not compute its
  own trim, and calibration needs test access to every cell (an ideal
  router). Two machines ran about twice as slow as the others; the limits
  fixed in advance counted their four timeouts as failures. One condition
  of the proof budget, the native form, was not met on any read group of the
  two-port cells, in either arm, with a unit conversion the preregistration
  calls rough; it is reported, not a gate, and no verdict depends on it.
- **Small numbers and the draw.** Under noise, campaign v6's verdicts rest
  on 41 NOT1, 7 ANDOR3 and 6 XOR3 instances, against a threshold of 5 fixed
  in advance; campaigns 6 and family require at least 2 instances to
  establish a claim. The
  seeds come from the hash of a commit, and whoever makes that commit could
  in principle try several; the v6 preregistration states this
  ([section 9](research/layered-networks/campaign-v6/PREDICTION.md)).

## How to check it

Lean 4.35.0 and Mathlib v4.35.0, from the repository root:

```sh
(cd proof/lean && lake exe cache get && lake build && lake build Audit)
bash research/network-stability/check.sh
bash research/native-multitoken/check.sh
bash research/learned-coincidence/check.sh
for s in check_layered_composition check_inverters check_inverter_training check_inverter_schedule check_inverter_lag; do python3 -B research/learned-coincidence/$s.py; done
```

The last line builds the inverter theorems with their audits and negative
controls.

Every audit allows only `propext`, `Classical.choice` and `Quot.sound` and
fails on admitted proofs. Each campaign folder holds its `PREDICTION.md`,
frozen code, evidence, `REPORT.md` and the commands that reproduce its
predictions. [Validation ledger](docs/VALIDATION_LEDGER.md) · [reviewer's path](REVIEW.md)

## Predictable or untraceable: the other side of this repository

> **Predictable before the run, or untraceable after it — never both. Competition between lessons decides.**

This repository computes a network's final memory before the run. The companion repository [Kernel-R-Unforgeable-Learning](https://github.com/HevisNico/Kernel-R-Unforgeable-Learning) proves in Lean 4, in the idealised guarded network of `research/order-necessity/`, why that prediction and a secret past exclude each other.

- **Without competition between lessons,** every reachable final state equals a closed formula of the curriculum, and a secret-free run reaches it. This is the regime studied here.
- **A secret past needs competition.**
- **With competition, the past can be as hard to trace as a one-way function is to invert.** In a Goldreich-wired guarded network, recovering any admissible history from the final state is exactly inverting Goldreich's function, in both directions. Hardness is conditional on Goldreich's conjecture.

## History

| Version | What it added |
|---|---|
| [v0.1.0](https://github.com/HevisNico/kernel-R/releases/tag/v0.1.0) – [v0.5.0](docs/RELEASE_V0_5_0.md) | cells, chains, training that stops by itself, a circuit certified port by port, a supervisor |
| [v1.0.0](https://github.com/HevisNico/kernel-R/releases/tag/v1.0.0) | closed-loop networks proved for every N; their memory predicted in three preregistered campaigns |
| [v1.1.0](https://github.com/HevisNico/kernel-R/releases/tag/v1.1.0) | networks that compute any monotone Boolean function; campaign 6 |
| [v1.2.0](https://github.com/HevisNico/kernel-R/releases/tag/v1.2.0) | every Boolean function with inverter cells, tested preregistered (campaign v6, family campaign); the margin of a cell and its trim, proved and simulated |
| [v1.2.1](https://github.com/HevisNico/kernel-R/releases/tag/v1.2.1) | the content of v1.2.0, with citation metadata that Zenodo can archive |

All versions: [releases](docs/RELEASES.md). Folders: [`research/`](research/README.md),
[`proof/lean/`](proof/lean/README.md), [`model/`](model/README.md), [`docs/`](docs/RELEASES.md).

## Related work, origin and license

Learning that stops once a unit responds correctly goes back to Novikoff
(1962); order-independent halting is a theorem for abelian networks (Bond
and Levine, 2016). The cell is not abelian in general, so order-independence
holds only under the separation and margin conditions. No precedent was
found for the refinement from an analog cell model to a network model, or
for a preregistered prediction of a network's exact memory from per-cell
measurements. [Comparison and references](docs/RELATED_WORK.md)

**Origin.** This work started from Nicolas Breuillaud's preprint, under
review, [*The Reset Operator: A Structural Constraint on Recursivity*](https://ssrn.com/abstract=6964960):
a system that crosses a threshold again and again needs, after each
crossing, an interval of reduced coupling to its input while it returns
below the threshold. The cell is built on that rule
([cell laws](model/CELL.md), [design](research/circuit/DESIGN.md)), and a
Lean package states it on a scalar load model
([reset window](research/reset-window/README.md)). Because the cell was
designed with this interval, its behaviour is not evidence for the
preprint's claim about natural systems. A two-arm test on the cell, with
and without the interval, is planned, not run.

Nicolas Breuillaud directs the work with assistance from **Claude**
(Anthropic) and **ChatGPT** (OpenAI) on models, code, proofs and
documentation. Lean checks the proof terms against their definitions and
hypotheses. Physical assumptions and claims outside those proofs remain
subject to independent review.

Source code is [MIT](LICENSE). Documents, proofs, data and other non-code
material are CC BY 4.0 under [LICENSE-docs.md](LICENSE-docs.md).
