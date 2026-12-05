# Hidden memory: what a network keeps of its history but never shows

Development, not preregistered. These are paper proofs, checked by an independent audit and by exhaustive search
over orders in the `../closure.py` model. Habitual behaviour is machine-checked in `../Lean/OrderHidden.lean`; the rest
is not in Lean.

**Question.** Can one know in advance what a learning network has retained of its history, while its habitual
behaviour never reveals it?

## Results

Notation: C is the cap, t_c = ⌈θ_c⌉, F is the set of reachable finals, and a probe is an untrained subset of
external lines.

- **A. Habitual behaviour is history-independent.**
  - In every frozen state, reachable or not, a cell fires on a trained lesson iff its pulsed set is non-empty and
    |P|·C ≥ θ_c.
  - So behaviour on the curriculum is a closed form, the same for every history.
  - No cap condition is needed. Lean: `final_behaviour_eq`, under `CapSuffices`.
- **B. Hidden memory is local.**
  - A cell without competition has the same gains in every final, even when upstream cells compete.
  - So hidden memory sits only at competition cells.
- **C. Inertness.**
  - From a frozen state, no lesson of the old curriculum ever writes again, whatever is learned next.
  - Relearning a new lesson is deterministic, and behaviour afterwards is again history-independent.
  - History shows only through the cost and course of relearning, and through the new hidden final.
- **D. Exact savings readout.**
  - Procedure:
    - kill the other ports of cell c;
    - present a curriculum lesson that activates the source of port p;
    - count the writes.
  - The count is exactly min(C, t_c) − g_p.
  - This holds from a fresh copy of the final, or with readouts ordered so that the cells downstream of c (which may
    write once c falls silent) do not matter. It is not a sequential readout on one physical system.
  - The hidden memory is therefore never inaccessible.
- **E. Single cell.** A probe P reveals the history iff min_F Σ_P g < θ ≤ max_F Σ_P g.
- **F. Nested pair, in closed form.**
  - Let T ⊂ S, a = |T|, b = |S∖T|, m_C = min(C, ⌈t/a⌉) and k_S = ⌈t/(a+b)⌉.
  - The finals have the ports of T at m_C, and every port of S∖T at the same value x ∈ [x_lo, x_hi], where:
    - x_lo = clamp(⌈(t − a·m_C)/b⌉, 0, C);
    - x_hi = max(x_lo, min(C, k_S)).
  - A probe with α ports in T and β in S∖T reveals iff α·m_C + β·x_lo < θ ≤ α·m_C + β·x_hi.
  - Damage to T leaves a backup path through S∖T iff b·x ≥ t. Which order created it decides whether it exists.
- **G. Complexity.**
  - Deciding whether a probe reveals the history is NP-complete, already for one cell at θ = 1/2. The proof
    reduces 3-SAT using the maximal-packing description of the finals at t = 1.
  - Membership in NP at t = 1: the certificate is two maximal packings.
  - Hardness is checked numerically and was audited as plausible, not in detail.
  - So certifying non-revelation exactly is coNP-hard.
  - A sound polynomial certificate exists, using per-port intervals over F. It missed 39 of 5,252 non-revealing
    probes, all caused by conservation laws between ports.
- **H. Propagation.** With a single varying cell, a probe reveals at the output iff it reveals at that cell and the
  path is pivotal. This was checked, not audited.

## Checks

Scripts are in this folder; `lib.py` imports `../closure.py`. Every claim below had 0 violations.

| Script | What | Cases |
|---|---|---|
| `q5_behaviour.py SEED N` | Thm A on every frozen state | seeds 1–3, 4,500 networks, 400,294 frozen states |
| `q_thms.py SEED N C` | Thms B, C, D | 1,600 networks; readout complete in 1,600 of 1,600 |
| `single.py` | Thm F, nested pairs | 1,404 cases, 56,940 probes |
| `np_reveal.py SEED N` | Thm G reduction | 400 formulas (361 satisfiable), 0 mismatches |
| `q1_probes.py`, `q1_pivot.py`, `q234.py` | probes, pivots, damage, savings (`res_*.txt`) | seeds 1–3 at C = 4, seed 4 at C = 2 |

How much each kind of observation separates the finals, over 829 networks and 3,499 finals:

| Observations | Classes of finals separated |
|---|---|
| probes | 1,332 |
| damage | 2,071 |
| probes, damage and global savings | 2,787 |
| per-cell lesion and retraining (Thm D) | every final |

## Prior art and what is new

- **Theorems A–C** follow from Keller-type confluence and from blocking with its elemental probe (Kamin;
  Rescorla–Wagner). See `../THEOREM.md`, "Prior art".
- **Theorem D** is the savings phenomenon (Ebbinghaus; lesion and relearning, Hinton & Plaut 1987), made exact.
- **Theorem G** is a modest complexity result.
- **What is new** is exactness:
  - closed forms for nested pairs;
  - the locality of hidden memory to competition cells;
  - the exact savings count;
  - the complexity dichotomy between a cheap sound certificate and NP-hard exact revelation.
