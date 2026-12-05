# Lean: no competition, no memory of order

A machine-checked version of `../THEOREM.md`, connected to the guarded cell `LearnedCoincidence.Layered.Cell`
(`research/learned-coincidence/LayeredMonotoneTarget.lean`). It has no `sorry`. The axiom audit lists only `propext`,
`Classical.choice` and `Quot.sound`.

## Build

```
bash research/order-necessity/Lean/check.sh
```

The script follows `research/network-stability/check.sh`. It needs the pinned core package `proof/lean` (Lean
v4.35.0, Mathlib `v4.35.0`, `lake exe cache get` already run). It compiles the unmodified learned-coincidence chain
`Target → … → LayeredMonotoneTarget`, then `OrderNecessity`, `OrderBridge` and `OrderAudit` with
`-DwarningAsError=true`. It fails if `sorryAx` appears in the audit. The script is not wired into CI yet; the
workflow `.github/workflows/network-stability.yml` was left untouched.

## Files

| File | Content |
|---|---|
| `OrderNecessity.lean` | Model, competition, explicit formula, theorem, fair runs |
| `OrderBridge.lean` | Bridge to `Layered.Cell` (stop rule, training schedule, `groupObserved`) |
| `OrderAudit.lean` | `#print axioms` for the main statements |
| `check.sh` | Compile and audit |

## Model (`OrderNecessity.Net`)

- **Cells** are `Fin n`. **Ports** form a finite type, and each port has an `owner` and a `src` (an external line or a
  cell). `acyclic` requires that a source cell be strictly smaller than the owner. This index order is the
  topological order.
- Each cell has an integer `threshold` and the network has a `cap`. The state is a map `Port → ℕ` holding the write
  counts.
- **Lessons** are `Finset Line`.
- `fires` is defined by well-founded recursion along the DAG. `fires_iff` says that a cell fires iff its pulsed set is
  non-empty and `θ_c ≤ Σ_{p∈P} g p`.
- `step` adds 1 to a port iff the port is pulsed, its cell is silent, and the port is below the cap. Firing writes
  nothing. This is the same rule as `closure.py::step`.
- The predicates are:
  - `Reach K` holds for the states reachable from 0 with lessons in the curriculum `K`.
  - `Final K g` holds when no lesson writes in `g`.
  - `Occurs K c S` holds when `S` is a non-empty pulsed set of `c` in some reachable state.
  - `Competition K c` holds when two occurring pulsed sets of `c` are distinct and intersect.
- `formula K p` is `min cap ⌈θ_c / |S|⌉` if `p` lies in an occurring `S`, and `0` otherwise.

## Proved statements

| Statement | Meaning |
|---|---|
| `Net.final_eq_formula` | no competition, `Reach K g`, `Final K g` ⇒ `g = formula K` |
| `Net.final_value` | the same, port by port, in the wording of THEOREM.md |
| `Net.run_final` | every fair run (`FairOrder`: lessons from `K`, each recurring forever) reaches a reachable final and stays there |
| `Net.fair_run_converges` | no competition ⇒ every fair run is eventually equal to `formula K` |
| `Net.fair_final_unique` | no competition ⇒ any two fair orders end at the same state |
| `Net.order_trace_needs_competition` | two different reachable finals ⇒ some cell has competition |

The lemmas follow the four proof steps:

- **Step 1.** `fires_mono` and `pulsed_mono` give monotonicity, local to the cell and its upstream cells.
- **Steps 2 and 3.** `eq_of_competition_free` gives one occurring pulsed set per port. `uniform` shows that the ports
  of an occurring set hold equal gains in every reachable state.
- **Step 4.** `le_formula` shows that reachable states stay below the formula. `formula_le_final` is the induction
  along the DAG.

The proof is organised slightly differently from the paper proof. It compares every reachable state with the formula
(`h ≤ formula`), so it needs no chains along a single run, and step 4 follows from `pulsed_mono`. The hypothesis
`θ_c > 0` is not needed. With integer ceiling division, `θ_c = 0` gives `⌈0/|S|⌉ = 0`, which is correct. The
half-integer thresholds of `closure.py` correspond to the integer `⌈θ⌉`.

## Bridge to the repository's guarded cell (`OrderBridge.lean`)

**Hypothesis `Plain p`:** `help = 0`, every `initialGain = 0`, and `dose > 0`. Let `S = mask p g` be the group mask
`gate.groupMask g`, seen as a pulsed set.

| Statement | Content |
|---|---|
| `groupScore_eq`, `reaches_iff` | `groupScore g k = dose·|S|·k`. The repo's test `threshold ≤ groupScore g k` is the idealised firing test with `θ' = ⌈threshold/dose⌉` in write units. |
| `stop_eq` | **`Cell.stop g = min (maxWrites+1) ⌈θ'/|S|⌉`**. The repo's stop rule is the theorem's formula with `C = maxWrites+1`. |
| `net p` | The one-cell idealised network of `p`: the two ports are fed by two external lines. |
| `run_eq`, `run_fires` | Pulsing the mask `r` times gives `groupWrites g (min r (stop g))`, and the cell fires iff `stop g ≤ r` (for `r ≤ maxWrites`). These are the schedule clauses of `Cell.Trained`. |
| `observed_eq` | Take any `CellTrain` whose observations record this run (input = mask, `fired` = idealised firing). Its `groupObserved` equals the idealised gains. This is the rule "a write counts only on an observed arrival and an observed silence". It assumes `stop g ≤ maxWrites`, which is part of `Cell.Valid`. |
| `final_is_stop` | The order theorem applied to `net p` with curriculum `{S}`. There is no competition (`noCompetition`), so every final, and the limit of every fair run, is `groupWrites g (stop g)`. |

## What the bridge does not cover

- **Initial gains and bias.** `Layered.Cell` allows non-zero `initialGain` and `help`. The theorem's formula assumes
  zero offsets. With offsets the stop point is no longer `⌈θ/|S|⌉`, and the gains on a pulsed set are no longer
  uniform.
- **Network semantics.**
  - In a repo `Cascade`, training writes only at the addressed cell, and upstream layers are replayed read-only.
  - Here, every cell learns in every lesson, and upstream cells may still be learning (transients). Competition is
    defined over those transients.
  - The bridge is therefore cell-level. It does not identify a `Cascade` training run with a `Net` run.
- **Analog layer.** The bridge does not cover `trainError`/`testError` margins, dated `ReadObservation`s
  (`ThresholdRead`, `SlotTiming`), or the rail. The bridge takes the observed `fired` bits as given and does not derive
  them from measured scores.
- **Related code in `network-stability`.** `ScheduleConfluence.lean` (`bump`: `+1` iff the cell is silent) uses the
  same write rule. Its confluence theorems rely on margins and exclusivity of pending probes, not on the
  competition predicate. No formal link to it was made.
