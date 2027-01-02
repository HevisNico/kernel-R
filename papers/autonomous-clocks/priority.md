# Prior work and questions for review

[Paper](paper.pdf) · [Reading guide](README.md) · 1 January 2027

## What came before

The [Kernel R cell](../../model/CELL.md) supplies a main unit, sensors, protected recovery and pulse tails. [Hybrid.lean](../../proof/lean/KernelR/Hybrid.lean#L44-L58) supplies a way to send a list of delayed deliveries. The particular networks and mathematical arguments in this directory are proposals for review.

Delayed feedback in excitable systems has a substantial literature. See Schöll, Hiller, Hövel and Dahlem, [Time-delayed feedback in neurosystems](https://doi.org/10.1098/rsta.2008.0258) (2009). The narrow question here is whether the leading part of a returning R pulse can change recovery enough to admit its own tail. Pages 2–3 give a start condition for that mechanism.

Filk, [Proper time and Minkowski structure on causal graphs](https://arxiv.org/abs/gr-qc/0102088), studies clocks based on interval volume. Brightwell, Henson and Surya, [A 2D model of Causal Set Quantum Gravity](https://arxiv.org/abs/0706.0375), discuss pairs of orders, random points and causal diamonds. An interval area proportional to a product of two coordinate differences is familiar in this setting.

Here a meeting physically initiates another search in the proposed pulse network. Independent marks then give an exact probability of no meeting along a prescribed route. We ask how that probability controls readings on routes with turns. The proof uses a supplied grid and a specified mark law. No claim of priority is made.

The [two-cell clock](divider.pdf) is related to mode locking in excitable systems. See Coombes, Owen and Smith, [Mode locking in a periodically forced integrate-and-fire-or-burst neuron model](https://doi.org/10.1103/PhysRevE.64.041914) (2001). The contribution proposed for review is the analysis from nominal birth in this specific model, the guarantee for varying gaps and the contrast between two neighbouring omissions. The [third cell](divider.pdf#page=5) converts a transient timing difference into a persistent change in recovery.

[What sets the pace?](direct.pdf) builds on two familiar ideas. The relation between stage latency and oscillation period is studied in [An analytical investigation on the propagation delay in ring oscillators](https://www.sciencedirect.com/science/article/pii/016792609290002G). Period adding in driven spiking models is studied in [Border Collision Bifurcations of Stroboscopic Maps in Periodically Driven Spiking Models](https://doi.org/10.1137/13094637X). Here an R pulse returns through other cells, every wire is immediate, and the period change can survive removal of the extra connection. The receiver proof follows the acquisition transient and identifies a spacing that also lets another cell copy the pattern.

[How far is a reply?](ranging.pdf) uses the familiar convention of half the round-trip travel time after subtracting the local turnaround. See Perlick, [On the radar method in general-relativistic spacetimes](https://arxiv.org/abs/0708.0170), and Minguzzi, [Synchronization of clocks in relativity theory and computer science](https://arxiv.org/abs/1009.3005). The reconstruction on a spanning tree uses elementary potential differences. The specific question is how a closed R cell can store a duration and how other cells can read enough of it to distinguish two networks that agree on all pairs. Page 6 shows why the past of the measuring cell matters.

[Was it the clock or the journey?](pace.pdf) relates a change of transmission time to the difference between successive received intervals and the source period. For context see [RFC 3393](https://datatracker.ietf.org/doc/html/rfc3393) on differences of one-way delays and Freris, Graham and Kumar, [Fundamental Limits on Synchronizing Clocks Over Networks](https://ieeexplore.ieee.org/document/5605654) on rates, offsets and link times. The special question here is whether the same R learning rule can produce an exact ambiguity, distinguish the histories on a third pulse and retain the result while the source runs. Pages 6–9 address a separate repeated experiment on physical lanes that can be used again.

[What can a changing clock still tell us?](invariant.pdf) distinguishes the physical effect of learning from a change in the labels on a record. For earlier work on order and local clocks see Lamport, [Time, Clocks, and the Ordering of Events in a Distributed System](https://doi.org/10.1145/359545.359563), and Lall, Cascaval, Izzard and Spalink, [Logical Synchrony and the bittide Mechanism](https://arxiv.org/abs/2308.00144). Pages 3–7 exhibit a hidden change that no downstream processor can identify and an order distinction a single R cell can retain. Pages 9–11 characterize the relative tick histories determined by local correspondences up to bounded index errors.

[How fast can one cell change another?](speed.pdf) adds a charging term to the [recovery bound](../../docs/RESET_RATE_SATURATION.md). For related work on propagation and background activity see [Stable propagation of synchronous spiking in cortical neural networks](https://www.nature.com/articles/990101) and [Dynamics of spatio-temporal patterns in associative networks of spiking neurons](https://www.sciencedirect.com/science/article/abs/pii/S0925231200002174). The comparison here holds the preparation fixed and removes a single test contact. The two runs differ at every relay and in the permanent gain of each. The exponential rate on page 7 concerns the specific family on page 6.

[Can the same circuit get closer?](margin.pdf) uses two different changes of phase. Both test rings approach the reference, while a gap between the rings grows after one missed delivery. For the general stability question see Timme and Wolf on [synchrony in pulse-coupled networks](https://arxiv.org/abs/0810.4472). The specific issue here is whether the same nominal R graph can prepare a smaller margin on every lap and convert one lost contact into an extra firing.

[When is a cell close enough to act?](enough.pdf) combines the [protected pulse tail](direct.pdf#page=3) with the [approach to threshold](margin.pdf#page=6). The question is whether a reader can act on the time an actual relay takes to fire, without being sent a tolerance. Its response changes its own cutoff on the next lap. Removing one silent input reveals how long this dependence can last and when the future firing dates cease to distinguish the histories.

[What stops the next pair?](feedback.pdf) closes a loop through the follower of the [earlier reader](enough.pdf#page=10). The same wire carries an early pulse that helps set the comparison time and a late pulse that can change the next comparison. The [sixth receipt](feedback.pdf#page=9) links recovery to the exposed part of a sensor's ERROR phase. The [gain boundary](feedback.pdf#page=10) then decides whether any further pair can occur as the relay answers faster and faster.

[What brings the pair back?](again.pdf) uses the [ordinary ring](direct.pdf) as a source and sends every firing of the reader back through six relays. The [earlier feedback experiment](feedback.pdf) allowed the pairs to end permanently. Here the charge left by one return helps the next pair form even after all gains have settled. On the same wire, [three separate omissions](again.pdf#page=8) distinguish a shift of phase, a change of rate and a change of firing times that preserves every count.

## Questions for review

1. Does the first-return calculation continue to hold for the chosen gain and sensor dynamics throughout the stated timing window? Which inequality fails first outside it?
2. Can a competing delivery reach a candidate that the first-firing reduction treats as silent? Check the complete fan-out, including duplicated boundary pulses.
3. The [companion](fronts.pdf#page=3) bounds the messages needed for a deterministic comparison restricted to exits. What changes if the detector can also read a trace at another site?
4. Does the scale condition on page 9 control the error on each piece of the path? Page 10 gives a test for any proposed weakening.
5. Which features of the rate survive correlations in the marks or a turn rule that selects its next step from the observations?
6. Can a different transient evade the proof of alternation with all gaps in the stated band? Does the relay retain the same contrast under perturbations of the nominal circuit?
7. Can changing only the launch site on one fixed graph select different lasting periods from nominal rest? How large a fabrication range preserves the nine-arrival pattern from birth?
8. Can both stations renew their records and use the same physical links again without outside rearming? How does repeated contact affect the measured difference around a loop?
9. If local rates also differ, which combinations of returns and loops can distinguish a change of rate from a change of route?
10. Can the two stations use one shared lane in each direction without a prior schedule or a collision detector? Can they recover continuous ratios when all local reference branches are also plastic?
11. Can a finite adaptive network preserve a changing order through arbitrarily many reversals? Under what conditions can its firings expose an unbounded discrepancy in the tick correspondence without a supplied counter?
12. Does a positive time per reliable step survive when only the destination has to stay silent without the test? Can other circuits tolerate larger threshold variations than the prepared line at the same deadline?
13. Can a single finite graph approach threshold on successive internally generated tests, fire arbitrarily soon in ON and stay silent for a fixed positive interval in OFF? [Page 10](margin.pdf#page=10) restricts how the background can behave near such a test.
14. Can the circuit choose the first test below a given margin by its own firings? Must a separate pulse reporting the omission take longer as the margin shrinks, or is that cost particular to these two rings?
15. Does the reliable first-firing bound survive a reset that lets the same relay fire again with the same uncertain threshold? A precise rule for recovery under a changed threshold would be needed.
16. Can the follower’s response change the next test on the same graph? Can such feedback preserve a useful timing distinction under small independent parameter changes?
17. Can a return from the follower also change the relay's own response time? Can the same cells repeatedly stop and restore doublets without an external reset?
18. Can interactions inside one intact circuit change the rate of returning pairs and then restore the original rate, without losing a pulse or resetting any cell?

[Was it the clock or the journey?](pace.pdf) answers question 7 on launch selection and parts of questions 8–9 for nominal cells and a finite set of histories. Repeated journeys on separate lanes do not yet handle simultaneous traffic on the same cells.

[The hidden-clock example](invariant.pdf) gives a limit for question 10. Absolute internal intervals can remain hidden forever even with precise observations of two output trains. The correspondence result uses bounded travel times and complete, ordered delivery.

[The common threshold assignment](margin.pdf#page=11) answers the first part of question 12 when relays retire after firing, the background is fixed and all threshold assignments are admissible. It leaves the optimal achievable tolerance open.

[The local cutoff](enough.pdf#page=7) answers a version of question 14 in which the first useful test depends on the state of the reader. A faster reply can fail on the very next lap. [The two interventions](enough.pdf#page=9) separate the actual response from the predicted one. Selection for an arbitrary prescribed margin and a general lower bound on reporting time remain open.

[The feedback experiment](feedback.pdf#page=13) answers the first part of question 16 for the comparison made on the next trial. The two sources and the relay follow the same trajectory in every intervention. The proof covers nominal cells and specified losses on one wire. Stability under independent parameter changes remains open.

[The six relays](again.pdf#page=3) answer question 17 for a loop with its own return path. Pairs stop and resume indefinitely after one launch. In a separate experiment, [one lost delivery](again.pdf#page=9) changes the gain of the first relay five trials later. The second relay then receives [one triplet in every four](again.pdf#page=11) before reopening. The source keeps its original pace in all cases.

The fifth question and the robustness of the third cell are open here. The travelling-clock proofs condition on routes chosen independently of the marks.
