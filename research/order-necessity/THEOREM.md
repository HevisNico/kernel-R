# No competition, no memory of order

Development, not preregistered. A theorem about an idealised model, with its proof, plus exhaustive computational
checks. It is not a transistor-level result.

## Model (idealised guarded cells)

- **Cells and ports.** The cells form a DAG. Each port of cell c receives either an external line or the output of an
  upstream cell, and holds an integer gain that starts at 0 and is capped at C. Each cell c has a threshold θ_c > 0.
- **A lesson L** is a set of active external lines.
  - The cells are evaluated in topological order.
  - The **pulsed set** P_c(g, L) of cell c, in state g, is the set of its ports whose source is active: an external
    line in L, or an upstream cell that fires in this same lesson.
  - The cell **fires** iff P_c is non-empty and Σ_{p ∈ P_c} g_p ≥ θ_c.
  - If P_c is non-empty and the cell does not fire, every port of P_c gains one dose (up to C). Firing writes nothing.
- **A curriculum** is a finite set of lessons, applied in a fair order: every lesson recurs until no lesson writes.
  A **final** is a state in which no lesson writes.
- **Competition.** Lessons compete at cell c if two **distinct** pulsed sets of c that **intersect** both occur, over
  the states reachable from the zero state. Transients are included, i.e. states in which upstream cells are still
  learning. Equal pulsed sets do not compete, and neither do disjoint ones.

## Prior art

The structure of this theorem, and the phenomenon it describes, are known. What follows is an application, and the
new parts are listed after the citations.

- **Confluence.** "No competition ⇒ one final" is an instance of local-to-global confluence: Newman's lemma with
  critical pairs (Knuth–Bendix 1970; Huet 1980). The closest result is Keller 1975 ("A Fundamental Theorem of
  Asynchronous Parallel Computation", LNCS 24), where determinism, commutativity and persistence give confluence.
  "Success inhibits learning" is a persistence failure, and a kill (`sufficiency/SUFFICIENCY.md`) is exactly where
  it occurs. Bond & Levine 2016 (abelian networks, SIAM J. Discrete Math.) is also close: locally abelian
  processors give an order-independent final state.
- **The phenomenon is blocking.** In Kamin 1969 and Rescorla & Wagner 1972, training A then AX, against AX then A,
  leaves the same response to the trained compound but a different strength for X, revealed only by probing X
  alone. That is the nested pair {1}, {1,2} of this model. The mechanism is called cue competition.
- **Physics.** Order is stored in hysterons (Preisach; Mungan & Terzi 2019). Without competitive interactions
  there is return-point memory (Middleton 1992; Sethna et al. 1993). Interacting hysterons lose it (Paulsen &
  Keim 2024).
- **Machine learning.** Equal behaviour on the training data with different internal states is underspecification
  (D'Amour et al. 2020). Data order alone can steer a model (Shumailov et al. 2021).

**What may be new here:**
- the exact converses for threshold cells that learn only while silent (`sufficiency/`), whereas rewriting theory
  gives only one direction and blocking is analysed case by case;
- the identification of competition points from the wiring, with a formula for the finals;
- the machine-checked bridge to kernel-R's guarded cell (`Lean/`);
- the transistor-level test.

## Theorem

If no cell sees competition, the final is the same for every fair order. Every port p of cell c ends at

  g_p = min(C, ⌈θ_c / |S|⌉) if p belongs to a pulsed set S of c that occurs; g_p = 0 otherwise.

**Equivalently:** if the order of the lessons changes the final, some cell saw competition. Order leaves a trace only
where lessons compete for a shared threshold.

## Proof

1. **Monotonicity.** Gains never decrease. By induction along the topological order, for a fixed lesson L the pulsed
   set P_c(g, L) can only grow along a run, and so can each cell's firing:
   - external lines are fixed by L;
   - an upstream cell u fires on L iff Σ over its pulsed set ≥ θ_u, and its pulsed set and its gains can only grow;
   - so once u fires on L, it fires on L in every later state.
2. **One pulsed set per lesson and cell.**
   - Along a run, the successive non-empty values of P_c(·, L) form a chain S₁ ⊂ S₂ ⊂ ….
   - Two distinct members of such a chain intersect, which would be competition.
   - So without competition, P_c(·, L) takes at most one non-empty value S_{c,L}. It switches from ∅ to S_{c,L} at most
     once and then keeps it.
   - The same holds across lessons and across runs: two occurring pulsed sets of c are equal or disjoint.
3. **The ports of each pulsed set move together.**
   - A port p of c belongs to at most one occurring pulsed set S, since distinct ones are disjoint.
   - Only lessons that pulse exactly S write p, and they write every port of S at once.
   - So the gains on S stay equal, to a common value k_S, starting from 0.
   - S fires iff |S|·k_S ≥ θ_c. Every silent pulse adds 1 to k_S (until C), and a firing pulse adds nothing.
   - Hence k_S stops exactly at min(C, ⌈θ_c / |S|⌉), provided S is pulsed at least once. Its first pulse, at k_S = 0, is
     silent, because θ_c > 0.
4. **Which pulsed sets occur does not depend on the order.**
   - By induction along the topological order, assume every upstream cell has the same final in every fair run.
     Then whether u finally fires on L is the same in every run, so the final pulsed set of c for L is the same.
   - By step 2, a pulsed set that occurs transiently is also the final one. A fair run reaches the upstream finals
     after finitely many writes, because the gains are capped. After that, c sees its final pulsed sets infinitely
     often, so each of them occurs.
   - Thus the set of occurring pulsed sets of c is the same for every fair order, and by step 3 so is c's final.
   - The base case is a cell with only external ports.

∎

## The structural witness

- Competition is a property of the wiring plus the curriculum. It can be over-approximated before any learning:
  for each cell and lesson, take the smallest possible pulsed set (the external lines) and the largest (adding every
  upstream port whose cell can be pulsed under that lesson).
- If these coincide, or the smallest is empty and the largest has a single port, and if the largest sets of
  different lessons are equal or disjoint, then there is no competition.
- **The theorem then guarantees, before learning, that the network forgets the order of its lessons.** Conversely,
  a network that remembers order must contain a competition, which is the witness of where that memory sits.
- The A–B–R circuit of the race-order campaign (`research/order-campaign-dev`, PR 211) is built so that R is such a
  competition point.

## The converse fails

Competition is necessary for a memory of order, but not sufficient. In the checks below, 20 to 45 % of the cases
with competition still had a unique final. When a competition actually keeps the order is treated in
`sufficiency/SUFFICIENCY.md`; the earlier anchored-port conjecture (θ above the largest lesson) is refuted there.

## Computational checks (exhaustive over all orders)

Scripts in this folder. `closure.py` holds the model; finals are found by breadth-first search over every order.

**`order_law.py SEED`** (`RESULTS_order_law_seed7.txt`, `RESULTS_order_law_seed8.txt`) uses random DAGs of 1 to 3 cells
with 2 or 3 external lines. Competition is measured over the reachable states, transients included.

| Seed | Kind | Competition, order matters | Competition, order does not matter | No competition, order matters | No competition, order does not matter |
|---|---|---|---|---|---|
| 7 | pairs of lessons | 739 | 207 | **0** | 554 |
| 7 | whole curricula | 626 | 501 | **0** | 373 |
| 8 | pairs of lessons | 754 | 192 | **0** | 554 |
| 8 | whole curricula | 613 | 539 | **0** | 348 |

**A further run** used fan-in ≤ 2, thresholds above the fan-in and 4,000 pairs, with no file kept: **0** cases of
order mattering without competition (2,152 without competition); 1,440 with competition where order mattered, 408
where it did not.

**`formula_check.py SEED`** (`RESULTS_formula_seed3.txt`, `RESULTS_formula_seed4.txt`) covers every competition-free
case: 1,468 and 1,432 networks. Every final was unique and equal to the theorem's formula.

## Limits

- **Idealised guarded cells:** integer doses, a hard threshold, synchronous propagation within a lesson, a DAG, fair
  orders. Not the transistor cell, and not feedback loops.
- **Exact competition is defined over reachable states.** The structural witness above is a sufficient,
  conservative check.
- **Machine-checked in Lean** (`Lean/`, no `sorry`; see `Lean/README.md`). The bridge to the repository's guarded
  cell covers one cell with zero initial gains and zero bias.

## Timed extension

`timed/TIMED.md` extends the theorem to arrival timing within reads, for a timed abstraction. Native transfer is
open, and is broken for b.

## Converse

`sufficiency/SUFFICIENCY.md`: exact criteria for one cell with disjoint minimal lessons and for two lessons, a
sufficient condition for networks (anchored competition), and a proof that no exact pairwise criterion exists.
