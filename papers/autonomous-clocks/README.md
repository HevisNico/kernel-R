# Who starts the next tick?

**Kernel R** · 1 January 2027 · [Paper, 11 pages](paper.pdf) · [LaTeX](paper.tex) · [Prior work and questions for review](priority.md) · [Reproduce](#reproduce)

[Companion, 3 pages](fronts.pdf) · [LaTeX](fronts.tex) · **Does a tick have to leave a count?**

[Companion, 7 pages](divider.pdf) · [LaTeX](divider.tex) · **Which pulse can change the future?**

[Companion, 9 pages](direct.pdf) · [LaTeX](direct.tex) · **What sets the pace?**

[Companion, 11 pages](ranging.pdf) · [LaTeX](ranging.tex) · **How far is a reply?**

[Companion, 11 pages](pace.pdf) · [LaTeX](pace.tex) · **Was it the clock or the journey?** · 2 January 2027

[Companion, 12 pages](invariant.pdf) · [LaTeX](invariant.tex) · **What can a changing clock still tell us?** · 2 January 2027

[Companion, 13 pages](speed.pdf) · [LaTeX](speed.tex) · **How fast can one cell change another?** · 2 January 2027

[Companion, 12 pages](margin.pdf) · [LaTeX](margin.tex) · **Can the same circuit get closer?** · 2 January 2027

[Companion, 14 pages](enough.pdf) · [LaTeX](enough.tex) · **When is a cell close enough to act?** · 2 January 2027

[Companion, 14 pages](feedback.pdf) · [LaTeX](feedback.tex) · **What stops the next pair?** · 2 January 2027

[Companion, 14 pages](again.pdf) · [LaTeX](again.tex) · **What brings the pair back?** · 2 January 2027

A pulse comes back before the cell has reopened. The main unit cannot hear it yet. The sensors can. Their response brings the reopening forward far enough for the end of that very pulse to get through.

Now let a signal travel. When it meets a wave, the firing that records the meeting sends out the next pair of signals. After the launch, nobody has to read a count, test an interval or call a restart routine.

The [single-layer construction](fronts.pdf) removes the extra banks. The same 36-hop example uses 8,425 cells and preserves all four tick dates. On an all-marked map, one to ten ticks can give the same final relay, date and arriving pulses. Page 3 gives the exact message size for comparing two counts at a common exit.

## What brings the pair back?

One triplet starts 27 cells. The reader sends each firing through six relays and hears the last one. Starting on trial 24 it fires twice, once, twice, once, indefinitely. The source sends the same two pulses on every trial. Cut the return wire after the rhythm has settled and only single firings remain.

- [Pages 2–3](again.pdf#page=2) give the theorem and the wiring. A ring of 20 cells supplies four trials per turn. Adding five cells gives five trials per turn and preserves the times of all inputs to the reader.
- [Pages 4–7](again.pdf#page=4) follow the cells from rest. On a paired trial two pulses are still active when the reader reopens. Each falls short of threshold on its own. Together they produce the second firing. The return from the single firing on the next trial leaves charge that helps start another pair.
- [Pages 8–9](again.pdf#page=8) remove one delivery in each of three copies. Losing the first return of a pair reverses the phase. Losing the second changes the rate. Losing the return from a single firing changes the times while preserving every count.
- [Pages 10–12](again.pdf#page=10) prove that after loss of the second return the reader settles into a pair every three trials. They also show why two histories with the same counts can keep different firing times even as the difference shrinks.
- [Page 13](again.pdf#page=13) follows the effect back through the relays. Over six trials the last relay fires nine times in the intact loop, eight after the change of rate and six with the wire cut.

The [interval calculation](again.py) checks the finite transitions and the bounds that let the proof continue indefinitely. The [event replay](again_graph.py) follows each wire for 600 trials in five histories on each of the 27- and 32-cell graphs.

## What stops the next pair?

The follower now sends every firing back to the cell that supplies the comparison pulse. Omit just the delivery of its second firing on lap 13. Every cell still fires at the same times through lap 71. On lap 72 the relay answers at the same instant in both runs. The reader and its follower each fire once in the intact circuit and twice in the copy.

- [Pages 2–3](feedback.pdf#page=2) give the theorem and all 63 cells. One triplet starts the intact circuit. The experiments with lost deliveries test the effect of the feedback wire.
- [Pages 4–7](feedback.pdf#page=4) follow the two source rings and the first five late returns. Each late return speeds recovery at the receiving cell. The firing dates stay unchanged.
- [Pages 8–9](feedback.pdf#page=8) show why the sixth late return prevents a doublet on the next trial. Its pulse has expired by the time the cell reopens. The sensor is still active and raises the gain used by the next early return.
- [Pages 10–12](feedback.pdf#page=10) separate a pause from a permanent end to doublets. A sixth receipt on lap 208 allows one last pair on lap 4,117. A sixth receipt on lap 209 ends the pairs on that very lap. The reader produces 146 pairs in either run. Single firings continue.
- [Page 13](feedback.pdf#page=13) covers all 64 ways to keep or lose the first six late returns. Each loss adds one more consecutive pair before the pause. The subsequent firing dates reveal how many deliveries were lost. They cannot identify which ones.

The [interval calculation](feedback.py) checks the gain boundary and the dates of the last pairs. The [event replay](feedback_graph.py) follows individual firings through lap 4,150 in the two boundary cases. The proof of what happens beyond the replay uses the local response equations.

## When is a cell close enough to act?

On lap 593 a relay answers a test. Another cell fires twice. On lap 594 the relay answers sooner and the same cell fires only once. Remove one pulse that failed to produce a second firing on lap 592. The next two decisions reverse. The relay has exactly the same history in both runs.

- [Pages 2–6](enough.pdf#page=2) give the 69 cells and their wires. One triplet at either start sets the experiment in motion. Three cells hear the same signals on every lap. Their earlier contacts determine whether and when they first fire twice.
- [Pages 7–9](enough.pdf#page=7) derive the latest useful arrival from the reader’s state before the reply. A reader listening to the two clocks can still respond when the relay fails. A fourth reader hears the relay itself. Removing one contact delays its answer from 0.036779 to 0.045804 units and prevents the second firing.
- [Pages 10–11](enough.pdf#page=10) follow the effect of a missed pulse. The next cell changes recovery on the first doublet and copies the third. The silent pulse on lap 592 changes 33 consecutive decisions at the reader and 29 at its follower. The firing dates coincide again from lap 627.
- [Pages 12–13](enough.pdf#page=12) bound how long a repeatedly contacted cell can save its first firing and count the preparation. Moving the launch to the other site preserves every test date and advances the first doublet of the fourth reader by 154 laps.

No numerical tolerance enters the graph. The useful interval depends on local recovery, wiring and previous inputs. The [interval calculation](enough.py) and [event replay](enough_graph.py) check both starts and the competing histories.

## Can the same circuit get closer?

Each time the reference gate fires, it sends a pulse to the first of four relays. Omit just that delivery and they fire together a little later. Keep it and they fire in order. The charge still missing when the contact arrives tends to zero on successive laps of one 81-cell graph.

- [Pages 2–6](margin.pdf#page=2) give the wiring and the proof from nominal rest. The circuit supplies every test after one launch. The intervention has no way around the four relays.
- [Page 7](margin.pdf#page=7) counts the preparation. Before test 50,000 the network has fired 3,450,021 times. The transit then takes less than 10⁻⁴⁰ model units. A further decimal order costs about 1,322 laps on average in this graph. With any fixed number N ≥ 4 of gates per bank, the graph uses 73 + 2N cells. The limiting number of laps per decimal order grows exponentially in N for this wiring.
- [Pages 8–9](margin.pdf#page=8) show how the cells read a single omission. Two rings separate until a returning pulse causes an extra firing. The next relay changes its recovery rate from 0.08 to 0.38. The waiting time for this record grows with the lap of the omission. Returning the echoes to their own rings preserves every intact date and removes the extra firing.
- [Page 10](margin.pdf#page=10) asks what an interval of silence would require. The fast response here advances an existing firing. Whether one fixed graph can give arbitrarily fast responses while keeping a fixed interval of silence in OFF remains open.
- [Page 11](margin.pdf#page=11) extends the independent threshold test of the preceding paper to circuits with internal activity in OFF. Each relay may fire at most once. With thresholds in [0.99, 1.01], a shortest path of 1,024 relays needs more than 1.26644 units even if only the destination must stay silent in OFF.

The [interval check](margin.py) uses the return equations. The [event replay](margin_graph.py) builds the graph and copies the execution just before each selected contact. For an omission on lap 1,000 it takes 2,518 more laps to produce the extra firing. The cells issue the tests and retain a local distinction. They have no supplied lap counter or numerical precision target.

## How fast can one cell change another?

Remove the test pulse. Every relay stays silent. Put it back. How soon can the last relay fire?

- [Pages 2–5](speed.pdf#page=2) give the sharp charging time from rest, 0.057087736815 per relay. Add recovery to get a minimum gap of 1.890079311246 between consecutive firings of one cell. Along a causal path, time also bounds the sum of the charge differences at first differing firings.
- [Pages 6–9](speed.pdf#page=6) construct a line of any finite length that answers before any positive deadline after the test. The preparatory pulses come from ordinary cells and immediate wires. In the 1,024-relay example the common background would leave the cells about 4.34 × 10⁻⁶⁷ below threshold at expiry. The test makes them all fire in under 10⁻⁶ model units. Preparation time is excluded.
- [Pages 10–11](speed.pdf#page=10) compare the two rates on a ring and give the replay results. One graph starts 129,901 cells from nominal rest and trains 12 successive relays to attain the charging bound.
- [Page 12](speed.pdf#page=12) asks for reliable transmission under independent variations of the first firing threshold. If every relay must stay silent without the test and the destination must fire with it, a fixed tolerance imposes a positive time per relay. The proof uses fixed background inputs. The [next proof](margin.pdf#page=11) allows other relays to fire without the test.

## What can a changing clock still tell us?

[The third pulse settled the earlier example.](pace.pdf) Can any number of pulses settle it if every reference is affected by the same hidden change?

- [Pages 3–4](invariant.pdf#page=3) move a learning operation across a split. The two hidden clocks disagree on every sufficiently late interval. Both visible trains agree exactly forever. Adding more copies of the reference cannot reveal the change.
- [Pages 5–7](invariant.pdf#page=5) give a comparison cell with a history of its own. For repeated arrivals in the stated ranges, the late port reaches its cap. Two pairs in reverse order can bring both ports to the cap and erase the distinction.
- [Pages 8–11](invariant.pdf#page=8) ask where the successive arrivals from one clock fall among another clock’s ticks. With ordered delivery, bounded flights and tick gaps bounded above and away from zero, these correspondences determine relative progress up to a common change of time with bounded stretch in both directions and bounded errors. No mean period is required.

The [graph replay](invariant_graph.py) uses 192 launch sites on one 394-cell graph. The [interval checks](invariant.py) support the continuing response and the order record. The general correspondence theorem concerns indexed observations. The example cell retains a local order distinction.

## Was it the clock or the journey?

In [this experiment](pace.pdf), the first two pulses reach a receiver at exactly the same dates in two different histories. A clock cell has learned to fire earlier in one case. A relay learns between journeys in the other. The third arrival separates the histories. A side port keeps the answer as the clock continues to run.

- [Pages 2–4](pace.pdf#page=2) give the two circuits and the receiver. It also receives a one-time copy of the first pulse. No transmission delay is supplied.
- [Page 5](pace.pdf#page=5) gives a sharp bound for exact arrival intervals when the net change of travel time is bounded. An unbounded drift can conceal a period change forever in the observation model.
- [Pages 6–8](pace.pdf#page=6) reuse the same outward and return cells on every lap. One launch site selects silent contacts on the clock, the route, both or neither. Two witness cells retain separate records of these choices. Equal changes of period and return time cancel in one comparison.
- [Pages 9–10](pace.pdf#page=9) give two stations with different learned periods and a check for consistent relative units around a loop. The check for equal travel times in opposite directions is independent.

The firing patterns and retained states arise in the cells. Assigning continuous numerical ratios to the states uses the known nominal response law. The two stations use separate lanes for their respective round trips.

## How far is a reply?

[How far is a reply?](ranging.pdf) uses three traversals. The first opens the exchange, the second writes at A and the third writes at B. The stations share no clock origin. Each reply expires while the receiving cell is closed. How much its gain changes depends on when it reopens.

- [Pages 2–5](ranging.pdf#page=2) give the recording window, its inverse and four physical outputs. Four routes have the same number of relay firings and different durations.
- [Page 6](ranging.pdf#page=6) changes the past of A’s instrument. A and B now disagree even though the actual return times are equal. [Page 7](ranging.pdf#page=7) compares journeys with no upper range setting, provided unequal arrivals have a minimum separation.
- [Pages 8–9](ranging.pdf#page=8) give two networks with identical round trips on all six pairs. In one network the two directions around the boundary agree. In the other they differ by 0.228810. No change of clock origins removes the difference. Six pair means and three triangle differences recover the twelve directed times up to those origins.
- [Page 10](ranging.pdf#page=10) bounds the discrete outputs for independent variations in the cells. Exact reconstruction uses the nominal analog gains and calibration after the run.

Every wire delivers immediately. Each traversal uses a fresh set of cells. After subtracting the turnaround, half the round trip is a distance in units of propagation time when directed costs obey the triangle inequality. These tests assume a graph and continuous local dynamics.

## What if every wire delivers immediately?

[What sets the pace?](direct.pdf) removes transmission delays from a new ring experiment. A single batch launches the wave. The graph supplies destinations and ports. Elapsed time comes from the cell equations.

- [Pages 2–4](direct.pdf#page=2) compare rings with the same final wiring. A silent echo trains one cell. Even after the echo wire is removed, a lap takes 13.496170 units instead of 13.998038 in the middle-port experiment.
- [Pages 5–7](direct.pdf#page=5) explain why a receiver attached to every third cell gives eight firings per nine arrivals. Its **mean** interval is 9/8 of the input gap. A follower copies the unequal intervals. With the trained ring of 21 cells, the receiver settles to six firings per seven arrivals.
- [Page 8](direct.pdf#page=8) derives a family of longer patterns on the same graph by varying the common initial side gain. The preceding experiments use nominal birth gains.

These constructions assume continuous local dynamics, a power supply, the graph and one launch. The earlier moving grid still uses its specified delays.

## What would a missing pulse change?

The [second companion](divider.pdf) starts with two nominal cells. After one launch, the source supplies eleven delayed deliveries per cycle. The receiver settles into firing on alternate arrivals. The proof allows every input gap to vary in the range [1.27, 1.29]. The wires supply the train. No pulse is labelled even or odd.

[Pages 5–6](divider.pdf#page=5) add a third cell with just one input wire from the receiver. It never sees the omitted pulse directly.

| Intervention at the receiver | Next four firing indices strictly after 41 | Relay recovery rate before the probe | Second probe pulse |
| --- | --- | --- | --- |
| None | 42, 44, 46, 48 | 0.68 | Silent |
| Omit 40 | 43, 45, 47, 49 | 0.68 | Silent |
| Omit 41 | 42, 44, 46, 48 | 0.78 | FIRE |

Omitting 41 preserves the phase and changes the timing within it. One shortened gap writes a lasting dose in the relay. The table uses the nominal train at spacing 1.28. The two-pulse probe is a separate diagnostic after the train stops. It changes the state it reads.

## Read the experiment first

- [Pages 2–3](paper.pdf#page=2) give the return condition. At delay 12.30, disabling MARK leaves just the launch. At 12.20, the same loop can run once prepared and fail to start from rest.
- [Pages 4–6](paper.pdf#page=4) follow the moving signal. On a fixed map, two paths reach the very same exit cell after three and two ticks. A separate instrument keeps the count and compares two paths on reunion.
- [Pages 7–10](paper.pdf#page=7) derive the probability of silence and the calibrated limit. Two sequences of routes can approach the same straight line and give different readings. The scale of their excursions matters.
- [Page 11](paper.pdf#page=11) lists the assumptions and sources.

The [cell equations](../../model/CELL.md) supply continuous time and recovery. The [router interface](../../proof/lean/KernelR/Hybrid.lean#L44-L58) allows delayed deliveries. The designs here supply the wiring. The feedback cell is reusable. The moving circuit consumes fresh cells on a finite directed grid. The limit theorem concerns a calibrated statistic of this second design. The checks use analytic reductions of the cell equations. There is no new Lean proof or transistor simulation.

## Reproduce

From this directory, use Python 3.10+ with assertions enabled. Keep the scripts together. The reference runs used CPython 3.12.16 and the standard library. Last digits or seeded samples may vary across versions.

```sh
set -e
for name in oscillator wires reunion fronts divider trace direct ranging range_bounds pace pace_graph invariant invariant_graph speed speed_graph margin margin_graph enough enough_graph feedback feedback_graph again again_graph renewal paths
do
    python3 -I -B "$name.py" > "actual-$name.txt"
    diff -u "$name.txt" "actual-$name.txt"
done
```

| Check | What to inspect | Reference |
| --- | --- | --- |
| [oscillator.py](oscillator.py) | Protected MARK doses, tail, threshold and parameter draws | [Output](oscillator.txt) |
| [wires.py](wires.py) | Frozen fan-out, one launch, first firings and an independent route check | [Output](wires.txt) |
| [reunion.py](reunion.py) | Two channels and passive comparison at a common exit | [Output](reunion.txt) |
| [fronts.py](fronts.py) | One layer, fixed wiring, symbolic cases and shared exits | [Output](fronts.txt) |
| [divider.py](divider.py) | Acquisition, alternating phase, interventions and variable gaps | [Output](divider.txt) |
| [trace.py](trace.py) | Independent decimal interval check of the three runs, continuation and probe thresholds | [Output](trace.txt) |
| [direct.py](direct.py) | Immediate routing, echo removal, firing ratios and transfer to a follower | [Output](direct.txt) |
| [ranging.py](ranging.py) | Reciprocal records, histories, 144 comparisons, loop tests and reconstruction | [Output](ranging.txt) |
| [range_bounds.py](range_bounds.py) | Independent interval bounds on gains and flag patterns | [Output](range_bounds.txt) |
| [pace.py](pace.py) | Interval bounds for matched arrivals, third-pulse decision and continuing witness bands | [Output](pace.txt) |
| [pace_graph.py](pace_graph.py) | Event replay from a single launch, sixteen station pairs and four third-pulse cases | [Output](pace_graph.txt) |
| [invariant.py](invariant.py) | Echo induction, order and saturation bounds, examples of relative tick indices | [Output](invariant.txt) |
| [invariant_graph.py](invariant_graph.py) | 96 matched histories, 192 launches and 48 separate reversal tests | [Output](invariant_graph.txt) |
| [speed.py](speed.py) | Charging bounds, timing circuits and threshold margins through 1,024 relays | [Output](speed.txt) |
| [speed_graph.py](speed_graph.py) | Trained line and prepared cascades with and without the test | [Output](speed_graph.txt) |
| [margin.py](margin.py) | One graph, shrinking margins through lap 50,000, echo separation and the first-firing bound | [Output](margin.txt) |
| [margin_graph.py](margin_graph.py) | One omitted contact on lap 11 or 1,000 with crossed and private echoes | [Output](margin_graph.txt) |
| [enough.py](enough.py) | State-dependent cutoffs, first doublets, follower responses and return to common firing dates | [Output](enough.txt) |
| [enough_graph.py](enough_graph.py) | Two launches, 801 laps each, delayed or silent relay and the removal of one silent contact | [Output](enough_graph.txt) |
| [feedback.py](feedback.py) | Acquisition, sixth receipt, critical gain and the last doublet after a pause | [Output](feedback.txt) |
| [feedback_graph.py](feedback_graph.py) | One launch, 64 sets of losses, the two boundary cases and continued withholding | [Output](feedback_graph.txt) |
| [again.py](again.py) | Acquisition, three single losses, relay gains and bounds for both recurring rhythms | [Output](again.txt) |
| [again_graph.py](again_graph.py) | Five histories on two ring sizes, with every cell followed for 600 trials | [Output](again_graph.txt) |
| [renewal.py](renewal.py) | Waiting-time series and out-and-back sampling | [Output](renewal.txt) |
| [paths.py](paths.py) | Conditional sampling on prescribed paths | [Output](paths.txt) |

The last two scripts sample the probability law directly. They skip the pulse circuit.

### Rebuild the papers

Use pdfLaTeX with the packages in [layout.tex](layout.tex) and TikZ. The figures are in the source. PDF timestamps can differ.

```sh
set -e
for name in paper fronts divider direct ranging pace invariant speed margin enough feedback again
do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode "$name.tex"
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode "$name.tex"
done
```

**Research roles and AI use.** Nicolas Breuillaud coordinates Kernel R. He proposed asking whether its cells could produce and renew their own clock. ChatGPT (OpenAI) developed the models and proofs, wrote the paper and code, ran the checks and reviewed related work. Independent review is welcome.
