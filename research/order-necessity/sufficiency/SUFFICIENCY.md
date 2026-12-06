# When does a competition keep the order?

Development, not preregistered. This file covers the converse of `../THEOREM.md`. Proofs are on paper, checked by
an independent audit and exhaustive computation. Not in Lean.

**Notation.** One cell, t = ⌈θ⌉, a family of lessons (pulsed port sets). The single-cell results assume a cap C ≥ t;
Thm 3(a) needs it essentially.

## Summary

- **There is no exact local criterion in general.** At t = 1 the exact condition is a global matching property
  (Thm 5), so no criterion built from pairs of lessons can be exact.
- **Exact criteria exist in two regimes:**
  - for a single cell whose minimal lessons are disjoint (Thm 3b);
  - for any two-lesson cell (Thm 4).
- **For networks, a sufficient condition strictly extends the necessity theorem** (Thm 6).
- **The earlier conjecture is false:** "for t above the largest lesson, unique iff every port is anchored". The
  counterexample is {012, 034} at t = 6, which has the single final (4, 2, 2, 2, 2).

## Definitions

- **Anchored family.** The minimal lessons are pairwise disjoint, and every lesson is a union of minimal lessons.
  These minimal lessons are the *blocks*.
- **Kill.** A reachable state where two distinct lessons S and T are both silent, and S's write would make T fire:
  Σ_T g + |S ∩ T| ≥ t.
  - This test ignores the cap, so it over-approximates kills, which is safe for a sufficient condition.
  - "Silent" includes silent lessons whose ports are all at the cap; these generate no transition.

## Single cell

- **Thm 1 (no kill ⇒ unique).**
  - With no kill, two silent writing lessons commute at every reachable state, since capped increments commute per
    port.
  - If the second write becomes a no-op at the cap, the two branches still join in at most one step each.
  - Gains are capped, so every run terminates. By Newman's lemma the final is unique.
  - This contains the no-competition case, because disjoint lessons cannot kill each other.
- **Lemma.** If S kills T with T ⊊ S, then T also kills S. So a covered kill adds nothing.
- **Thm 2 (anchored ⇒ unique).** Each block B ends at min(C, ⌈t/|B|⌉), for any C.
  - The ports of a block move together.
  - A write needs a silent superset of B, so |B|·k_B < t before each write.
  - B is itself a lesson, so it trains until it fires.
- **Thm 3 (necessity), with C ≥ t.**
  - **(a)** If some port lies in no minimal lesson, there are at least two finals. Training every minimal lesson
    first leaves that port at 0; presenting a lesson that contains it at the zero state writes it.
  - **(b)** If the minimal lessons are pairwise disjoint: unique ⟺ anchored, for every t.
- **Thm 4 (two lessons, exact).**
  - Let S and T be the two lessons, with c = |S ∩ T| ≥ 1 and both differences non-empty. The states are x·1_S + y·1_T.
  - Let D = {(x, y) : |S|x + cy < t and cx + |T|y < t}. D is downward closed, so every point of D is reachable.
  - **Unique ⟺ there is no kill in D:** no (x, y) ∈ D with c(x+1) + |T|y ≥ t, nor with |S|x + c(y+1) ≥ t.
  - Corollaries:
    - c < t ≤ min(|S|, |T|) implies unique;
    - t ≤ c implies order matters;
    - a nested pair always has a kill.
- **Thm 5 (t = 1, exact and global).**
  - A lesson writes iff all its ports are 0, and the write sets them to 1. So the finals are exactly the unions of
    the maximal packings of disjoint lessons.
  - For lessons of size 2, read as the edges of a graph, the final is unique iff the graph is randomly matchable.
    By Sumner (1979, "Randomly matchable graphs", J. Graph Theory 3), that means every component is K_{2n} or K_{n,n}.
  - K5 and K6 contain the same types of lesson pairs, yet K6 has one final and K5 has five. So no criterion that
    depends only on pair types and t can be exact.

## Networks

**Thm 6 (anchored competition ⇒ unique final).** For each cell c, in topological order, use three objects:
- **W_c**, the pulsed sets that write in some reachable state, transients included;
- **Q_c**, the pulsed sets at the finals, which are well defined because the upstream finals are unique by
  induction;
- **written**, the union of the writes over every reachable run.

Suppose that, for every cell, W_c is anchored and every block B has a *saturation witness*: some S′ ∈ Q_c with
B ⊆ S′ and S′ ∩ written = B. Then every final has g_p = min(C, ⌈θ_c/|B|⌉) on the ports of a block B, and g_p = 0
elsewhere.

- **Upper bound.** Same argument as Thm 2.
- **Lower bound.** At the final the witness does not write, and its unwritten ports are at 0. So |B|·k_B ≥ θ_c,
  or k_B = C.
- **Strict extension.** Without competition, each pulsed set is its own block and its own witness. Lessons {a},
  {b} and {a, b} at one cell compete, yet the family is anchored, so the final is unique.

## Checks

The scripts import the model from the parent folder. Run them from this folder with `PYTHONPATH=..`.

| Check | Cases | Result |
|---|---|---|
| `pairkill.py`: Thm 4 for c ≤ 5, \|S\|, \|T\| ≤ 9, t ≤ 49 | 9,310 (8,376 with several finals) | 0 mismatches (`RESULTS_pairkill.txt`) |
| `test4.py 4 9`: every isomorphism class of covering families on ≤ 4 ports, t = 1..9 | 1,991 classes, 17,919 cases | 1,918 unique: 1,908 anchored, 10 not anchored, all with intersecting minimal lessons and t ≤ 3; 0 violations of Thm 3 |
| `test6.py 4 9`: same classes, kill criterion | 17,919 | 0 cases with several finals and no kill; 6 unique cases with kills that are not anchored ("compensated kills") |
| `net2.py SEED 3000`: random DAGs in the `closure.py` model (C = 4) | 3,000 per seed | see below (`RESULTS_net2_seed7.txt`, `RESULTS_net2_seed8.txt`) |

| Networks | Seed 7 | Seed 8 |
|---|---|---|
| No competition (all unique) | 639 | 586 |
| Competition, several finals | 1,403 | 1,492 |
| Competition, unique final | 958 | 922 |
| … explained by Thm 6 | 716 | 687 |
| … explained by Thm 1 (global commutation, `net3.py`) | 64 | 66 |
| … unexplained | 178 | 169 |
| Violations of either sufficient condition | 0 | 0 |

The unexplained cases are of two kinds. Some are single cells with compensated kills. The others are transient
blocks written in step with upstream learning, mostly at θ = 0.5.

Generator: 2 or 3 external lines, 1 to 4 cells, C = 4. Runs whose state search exceeds 200,000 states are skipped,
which biases the sample against large state spaces.

## Open

- **Cells whose minimal lessons intersect.** Uniqueness there depends on the arithmetic of t and on global packing
  structure.
- **Conjecture:** if the final is unique, every lesson is a union of minimal lessons. This is proved when a port
  lies in no minimal lesson, and when the minimal lessons are disjoint.
- **Lean formalisation.**
