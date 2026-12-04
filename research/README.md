# Research packages

Lean packages, circuit simulations and preregistered campaigns related to the
Kernel R model. The map below lists every folder; the sections after it
describe some of the earlier packages in more detail.

## Map

**Networks, proved in Lean**

| Folder | What it holds |
|---|---|
| [`network-stability/`](network-stability/THEOREM.md) | the network theorem (finite writes, order independence, freeze under endless pulses) and the refinement from the native cell model, for rings |
| [`native-multitoken/`](native-multitoken/README.md) | the refinement for rings with several pulses in flight |
| [`learned-coincidence/`](learned-coincidence/TWO_RAILS.md) | networks that compute a function: monotone recognition and characterization, two rails, inverter cells |
| [`recursive-learning/`](recursive-learning/README.md) | training that stops by itself, in the native cell model |
| [`reset-window/`](reset-window/README.md) | terminal saturation under reduced coupling, the Reset Operator's rule |
| [`rest-tolerance/`](rest-tolerance/README.md) | two-sided rest tolerance, phase 1 |
| [`margin-trim/`](margin-trim/README.md) | the margin window of a training group, and the trim of the initial gain that recentres it |

**Circuit simulation and preregistered campaigns**

| Folder | What it holds |
|---|---|
| [`circuit/`](circuit/README.md) | one cell at transistor level (SKY130, ngspice), its noise model and port-by-port certification |
| [`network-circuit/`](network-circuit/README.md) | phase 0 of campaign 1 |
| [`network-circuit-campaign/`](network-circuit-campaign/REPORT.md) | campaign 1: two cells in closed loop |
| [`network-circuit-ring/`](network-circuit-ring/README.md) | phase 0 of campaign 2 |
| [`network-circuit-ring-campaign/`](network-circuit-ring-campaign/REPORT.md) | campaign 2: a periodic ring of three cells |
| [`network-circuit-ring-campaign-3/`](network-circuit-ring-campaign-3/REPORT.md) | campaign 3: the same ring, corrected measurement |
| [`learned-dnf-circuit/`](learned-dnf-circuit/CAMPAIGNS_4_AND_5.md) | the learned AND-OR circuit: development, and campaigns 4 and 5, which stopped before testing their claim |
| [`learned-dnf-circuit-campaign-6/`](learned-dnf-circuit-campaign-6/REPORT.md) | campaign 6: a learned function, `(A and B) or (C and D)` |
| [`function-family/`](function-family/README.md) | development work for the family campaign |
| [`function-family-campaign/`](function-family-campaign/REPORT.md) | the family campaign: five monotone functions |
| [`layered-networks/`](layered-networks/README.md) | layered networks with inverter cells, and [campaign v6](layered-networks/campaign-v6/REPORT.md) |
| [`margin-trim-sim/`](margin-trim-sim/step2/REPORT.md) | the margin trim in simulation: v6 instances replayed after an ideal trim |
| [`learned-rekeying/`](learned-rekeying/REPORT.md) | the sign of each cell's port gap as a bit: in v6's records, in 25 v6 replays with a changed training calendar, then on 17 instances with noise, temperature, process corners and an attacker, predicted from calibration; re-keying adds no entropy (development, not preregistered; closed) |
| [`network-noise-study/`](network-noise-study/README.md) | the dedicated noise study |
| [`sky130-layout/`](sky130-layout/README.md) | the layout of one cell in SKY130 |

**Supervisor and refresh**

| Folder | What it holds |
|---|---|
| [`self-certifying-learning/`](self-certifying-learning/README.md) | discrete foundations: repair budgets, coupling certificates, deadlines |
| [`discrete-refresh-experiment/`](discrete-refresh-experiment/README.md) | refresh experiment v1, known leak ceiling |
| [`adaptive-refresh-experiment/`](adaptive-refresh-experiment/README.md) | refresh experiment v2, estimated ceiling |
| [`refresh-contract-rupture/`](refresh-contract-rupture/README.md) | v3: a broken assumption and a blocked stop |
| [`recovery-v4/`](recovery-v4/README.md) | v4: a registered recovery |
| [`refusal-recovery/`](refusal-recovery/README.md) | bounded recovery after refusal |
| [`fixed-boundary-v5/`](fixed-boundary-v5/README.md) | v5: service inside a fixed boundary |
| [`sky130-supervisor-map/`](sky130-supervisor-map/README.md) | phase 0: can the simulated cell accept a supervisor |
| [`sky130-supervisor-qualification/`](sky130-supervisor-qualification/README.md) | the supervisor's qualification and launch kit |
| [`sky130-supervisor-closure/`](sky130-supervisor-closure/README.md) | closing the qualification |
| [`sky130-supervisor-campaign/`](sky130-supervisor-campaign/REPORT.md) | the supervisor campaign: 0 failed services of 2 232 |
| [`reusable-controller/`](reusable-controller/README.md) | a reusable discrete teaching controller |
| [`robust/`](robust/) | robust prepared chains: drift, bounded noise, pulse amplitude |

**Exploratory, no claim**

| Folder | What it holds |
|---|---|
| [`boundary-cost-study/`](boundary-cost-study/README.md) | the price of a fixed safety boundary |
| [`economic-sweep/`](economic-sweep/README.md) | a capacity and price sweep |
| [`exploratory-reproduction/`](exploratory-reproduction/README.md) | regenerating exploratory traces without publishing them |

## Self-certifying learning foundations

[`self-certifying-learning/`](self-certifying-learning/README.md) is an
independent Lean/Std package for discrete repair budgets, weighted coupling
certificates and observation deadlines, with a constructed two-level repair
example and counterexamples. It imports no R definitions. Its supervisor
is tested in three preregistered discrete experiments:
[`discrete-refresh-experiment/`](discrete-refresh-experiment/README.md) (known leak ceiling),
[`adaptive-refresh-experiment/`](adaptive-refresh-experiment/README.md) (estimated ceiling, with a
calibration on the circuit's refresh records) and
[`refresh-contract-rupture/`](refresh-contract-rupture/README.md) (broken assumption), with
recovery in [`refusal-recovery/`](refusal-recovery/README.md) and [`recovery-v4/`](recovery-v4/README.md).

## Recursive learning and trained cells

[`recursive-learning/`](recursive-learning/README.md) holds the adaptive
teaching loop, a discrete Lean model of feedback that changes both a lesson
and the next edit it proposes.

Its [`native/`](recursive-learning/native/README.md) package carries the
results of the latest releases, in actual R cells:

- training that stops by itself, and the joint read of two trained ports;
- the two-cell coincidence decision, with and without a lag in each cell;
- networks of trained cells of any depth, joined by forward wires;
- searches built from trained cells: the need of a port, a tree of
  questions and successive approximation.

Start with the
[map of the stop-learning results](recursive-learning/native/README.md#map-of-the-stop-learning-results)
and the [v0.4.0 release notes](../docs/RELEASE_V0_4_0.md).

## Reusable discrete controller

[`reusable-controller/`](reusable-controller/README.md) studies a reusable
teaching loop over the unchanged discrete two-block learner. Rejected edits
preserve the accepted lesson and allow search to continue. Lean proves
termination, the minimum two-block lesson and explicit trial-cost accounting.
The native R realization is a separate, documented proof obligation.

## Robust slow chain

[`robust/`](robust/) contains the tested Python sources, certificates,
written arguments and summary reports for preparation from birth and
noise-dependent latency. The compressed raw traces are not included; run
`validate.py`, `periodic/validate.py`, `birth/validate.py` and
`latency/validate.py` from `robust/` to generate new campaigns. For the Lean
proofs and their scope, see
[robust coverage](../proof/lean/ROBUST_COVERAGE.md).

[`robust/ranges/`](robust/ranges/README.md) extends the eight point
certificates to closed ranges of the noise bound and the amplitude
deviation, without modifying the pinned sources.

## Reset window

[`reset-window/`](reset-window/README.md) is a standalone Lean model of
terminal saturation under compressed protection or residual coupling.

## Circuit simulation

[`circuit/`](circuit/README.md) is a transistor-level simulation of one cell
in an open 130 nm process. It is not a proof and not a hardware measurement.
