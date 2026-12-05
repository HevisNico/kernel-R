# Timed necessity: arrival order is also kept only at competitions

Development, not preregistered. This file extends `../THEOREM.md` from the order of lessons to the timing of
arrivals inside a read. It is proved for a timed abstraction and checked exhaustively. It is **not** proved for the
native cell: see "Native cell" below, where a counterexample is recorded.

## Timed abstraction

- **Network.** As in THEOREM.md: a DAG, integer gains in [0, C] starting at 0, and a threshold θ > 0 per cell. A
  fire at time F reaches each downstream port at F + d, where d is the edge delay.
- **Reads.** A read is a set of external arrivals (line, time). Reads are separated by more than the interaction
  horizon, gains are frozen during a read, and writes apply at its end.
- **Episodes.**
  - When the cell is ready, an arrival at t₀ opens a window [t₀, t₀ + w].
  - The cell fires at the first arrival at which the summed gain of the ports charged in the window reaches θ.
  - After firing, every later arrival in the read is masked: it charges nothing, writes nothing, and joins the
    firing episode.
  - A window that ends silent writes +1 to each charged port.
  - The **episode set** is the set of ports charged or masked in one episode.
- **Stated assumptions.** These are the ones the audit made explicit:
  1. a cell fires at the instant of an arrival, with zero latency;
  2. a cell fires at most once per read, because protection lasts the rest of the read;
  3. writes land at the end of the read, which in particular is after the window;
  4. each line arrives at most once per read.
- **Timed competition at a cell** means that two distinct, intersecting episode sets occur. This is evaluated over
  every read and over the union of all timings being compared, transients included.

## Results

**Lemma.** An episode with set S fires iff Σ_{p∈S} g_p ≥ θ. If it is silent it writes +1 to every port of S; if it
fires it writes nothing.

**Theorem (retiming).** Suppose no cell sees timed competition. Then every timing of the same reads gives the same
boolean firing pattern in every read and the same gains after every read. Fire times may differ.

*Proof.* Induction over reads, then along the topological order:
- the upstream firings are the same, so the set P of arrived ports is the same;
- without competition, each port p has a single class S(p), so the episodes are exactly {S(p) : p ∈ P};
- by the Lemma, each class fires or writes as a function of the gains alone. ∎

**Unified law.** Lessons are now timed reads, and the same line set may appear with different timings. Suppose no
cell sees timed competition. Then every fair order reaches the same final:
- g_p = min(C, ⌈θ_c / |S|⌉) if p belongs to an occurring episode set S;
- g_p = 0 otherwise.

*Proof.* The proof of THEOREM.md, with episode sets in place of pulsed sets. Its monotonicity step can fail in the
timed model, because more gain can make an upstream cell fire earlier and so split or shift a window. Any such change
makes some port belong to two distinct occurring sets, which is competition. Example: {a, x} becomes {u, a} and
{x}, and {a, x} ∩ {u, a} = {a}. So without competition the classes are fixed and monotonicity holds again. One
further obligation: a port's first appearance cannot be masked-only without competition. Its first episode is
silent because θ > 0, and a later masking would create a new, intersecting set. This is not circular, because
competition is defined over everything that occurs.

## Checks

Scripts are in this folder; each takes `SEED NNETS`. Seed 7 was re-run and reproduced exactly.

**`expA_retime.py`: retiming of a fixed read sequence.**
- 3,000 random DAGs per seed: 1 to 3 cells, 2 to 3 lines, fan-in ≤ 3, w = 1, delays in {0.5, 1, 2}, 8 reads.
- Timings: every per-lesson assignment from the grid {0, 0.6, 2.0}, plus 60 random timings.

| Seed | No competition, timing matters | No competition, timing does not matter | Competition, timing matters | Competition, timing does not matter |
|---|---|---|---|---|
| 7 | **0** | 1,392 | 1,050 | 558 |
| 8 | **0** | 1,383 | 1,084 | 533 |

- Some networks have no competition between lessons but do have timed competition: 271 (seed 7) and 302 (seed 8).
- 211 and 241 of these keep the arrival timing. **Timing is a real, extra source of order memory.**

**`expB_unified.py`: every fair order of 2 to 3 timed lessons, by breadth-first search to the finals.**

| Seed | No competition, several finals | No competition, unique final | Competition, several finals | Competition, unique final |
|---|---|---|---|---|
| 7 | **0** | 1,079 | 1,015 | 906 |
| 8 | **0** | 1,111 | 1,058 | 831 |

Every competition-free final equals the formula (2,190 of 2,190).

**Biases (from the audit):**
- a coarse time grid with fixed w, so few cases fall at window edges;
- small networks;
- expA's 8 reads are not frozen states;
- expB drops runs whose search exceeds 60,000 states, a selection bias against large state spaces.

## Native cell: transfer is open, with a counterexample

`native2.py` integrates the `model/CELL.md` laws on one three-port cell. Two pulses, on ports P and Q, arrive Δ
apart in both orders; the energy gate is open. Output is in `native2.txt` and `native2.json`.

- **Firing episodes write b.** Gains (P, Q) = (2.0, 1.2), Δ ∈ [0.5, 1.0].
  - The abstraction with w = 1 gives both orders the same firing episode {P, Q}, so no competition.
  - Natively, b still depends on the order (swap difference ≈ 1.0 b-dose): a masked arrival writes b under
    protection.
  - **The order-independence of b does not transfer.** b is an order-memory channel that the competition criterion
    above does not see. For z it holds.
- **The write delay is shorter than the window.** A write lands about 1.10 tu after the arrival, but the
  effective window is about 2.2 tu. With Q first and Δ ≥ 1.1, Q's z is written before P's arrival makes the cell
  fire, so a firing episode writes z.
  - The abstraction is faithful to z only for w below the write delay.
  - Natively, competition must be read as "a different subset is present when a port's write is decided".
- **The interaction horizon is about 13 tu.** It comes from the FAST and SLOW recovery and is shorter than the
  22 tu slot spacing of the race-order campaign.

## Link to the race-order campaign

- In the abstraction, R in the A–B–R circuit sees {1, 2}, which fires, and {loser}, which is silent. These are
  distinct and intersect, so R is a competition point, and it is the only one if A and B each receive one pulse per
  read on a single port.
- The campaign compares a tie with a late loser. The loser fires once more in the late case, so the two stories
  differ in a count, not only in an order. Necessity applies through the timing pattern at R. Two separate,
  unsaturated counters could also tell the stories apart.
- **Native caveats:**
  - R's record mixes z and b.
  - Arrivals more than about 1.1 tu apart write the earlier port's z even if R then fires.
  - A second pulse to A or B inside its protection would write b there, adding competition points outside R.

## Limits

- **The abstraction:** zero latency, one fire per read, writes at the end of the read, one arrival per line.
- **The retiming theorem** is close to a tautology once competition is defined over all compared timings. Its content
  is that the boolean pattern and the gains, not the fire times, are invariant.
- **Not in Lean.**
- **Native transfer is open,** and is broken for b.
