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
`Target → … → LayeredMonotoneTarget`, then `OrderNecessity`, `OrderBridge`, …, `OrderLocation`, `OrderKey`, `OrderRigidity`, `OrderDamage`, `OrderOTM` and `OrderAudit` with
`-DwarningAsError=true`. It fails if `sorryAx` appears in the audit. The script is not wired into CI yet; the
workflow `.github/workflows/network-stability.yml` was left untouched.

## Files

| File | Content |
|---|---|
| `OrderNecessity.lean` | Model, competition, explicit formula, theorem, fair runs |
| `OrderBridge.lean` | Bridge to `Layered.Cell` (stop rule, training schedule, `groupObserved`) |
| `OrderHidden.lean` | Finals behave alike on the curriculum; hidden memory needs competition |
| `OrderOffsets.lean` | Model with one firing test per pulsed set (offsets, per-set thresholds); theorem and fair runs |
| `OrderBridgeOffsets.lean` | Bridge to `Layered.Cell` without `Plain`; all groups of a cell; nodes of a cascade |
| `OrderTwoPort.lean` | Two-port Lemmas N and A for the campaign |
| `OrderSufficiency.lean` | Sufficient conditions for a unique final (`../sufficiency/SUFFICIENCY.md`): Thm 1 network form, Thm 6, single-cell Thms 2, 3(a), 4, examples |
| `OrderLocation.lean` | Lemma L (location): an unflagged cell has an order-independent final whatever happens upstream; C3a corollary; structural witnesses imply not flagged |
| `OrderKey.lean` | Owner-amendable record: a 3-SAT gadget for every 3-CNF `φ`; two honest finals differing at one port; `X ↦ Y` in one read iff the read encodes a satisfying assignment; any other write leaves a permanent witness bit |
| `OrderRigidity.lean` | Trace rigidity: a non-writing read on a bounded state fires iff `P_c ≠ ∅ ∧ θ_c ≤ |P_c|·cap`, so its trace does not depend on the state; probe collapse for fixed and adaptive probe sequences |
| `OrderDamage.lean` | Damage-map law: on a bounded state any read fires `c` iff `c ∉ W(g, L)`, `P_c ≠ ∅` and `θ_c ≤ |P_c|·cap`, where `W` is the set of cells whose ports change; equal writer sets give equal traces; the number of distinct traces is at most the number of distinct writer sets |
| `OrderOTM.lean` | A one-time memory made of learning: two keys in dual rail; the first non-empty read erases both by the learning rule; the exposed analog view along any read sequence depends on at most one key |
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

## Hidden memory (`OrderHidden.lean`)

**Hypothesis `CapSuffices N`:** every non-empty set `S` of ports of a cell `c` has `θ_c ≤ |S|·cap`
(`capSuffices_of_le`: implied by `θ_c ≤ cap` for every `c`).

| Statement | Content |
|---|---|
| `Hidden.fires_of_final` | (a) `Final K g`, `L ∈ K`, `pulsed g L c` non-empty ⇒ `fires g L c = true` |
| `Hidden.final_behaviour_eq` | (b) any two finals: `fires g L c = fires h L c` and `pulsed g L c = pulsed h L c` for `L ∈ K` (DAG induction) |
| `Hidden.behaviour_hides_history` | reachable finals agree on the curriculum, and differ in gains only under competition |
| `Hidden.hidden_memory_needs_competition` | two different reachable finals ⇒ some cell has competition (restates `order_trace_needs_competition`) |
| `Hidden.Example.example_hidden` | one cell, lessons `{1}`, `{1,2}`, `θ = cap = 2`: finals `(2,0)` and `(2,1)` differ yet behave alike |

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

- **Initial gains and bias.** (Now covered by `OrderOffsets.lean` and `OrderBridgeOffsets.lean`, below.) `Layered.Cell` allows non-zero `initialGain` and `help`. The theorem's formula assumes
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

## Offsets (`OrderOffsets.lean`)

`Offsets.GNet` replaces the rule `θ_c ≤ Σ_{p∈S} g p` with an arbitrary Boolean test `test c S g` per cell and pulsed
set. Its only requirement, `mono`, is monotonicity in the gains of the ports of `S`; so the test reads only those
gains (port independence, `test_congr`; built into the model by `mono`, not proved, so the Lean is no evidence for (P) in hardware). It need not be monotone in `S`: the old `fires_mono` is replaced by a version
between reachable states that uses the absence of competition. The stop value `kStop c S` is the least `k` at which
the test passes on the uniform state `k`, or `cap`.

| Statement | Content |
|---|---|
| `GNet.final_eq_formula`, `GNet.final_value` | no competition, `Reach K g`, `Final K g` ⇒ `g = formula K`: `kStop c S` on an occurring `S`, 0 elsewhere |
| `GNet.fair_run_converges`, `GNet.fair_final_unique` | no competition ⇒ every fair run ends at the formula |
| `GNet.order_trace_needs_competition` | two different reachable finals ⇒ competition |
| `GNet.fair_run_converges_of` | if every reachable final is `w`, every fair run ends at `w` (no hypothesis on competition) |
| `thresholdNet_kStop` | per-set thresholds `θ_c(S)`: `kStop c S = min cap ⌈θ_c(S)/|S|⌉` |
| `offset_iff` | `T ≤ H + d·s ↔ ⌈(T−H)/d⌉ ≤ s` for `d > 0`: offsets are per-set thresholds |

## Bridge with offsets (`OrderBridgeOffsets.lean`)

`cellNet p` is the one-cell `GNet` whose test is the cell's own rule `threshold ≤ score w S`. No `Plain` hypothesis.

| Statement | Content |
|---|---|
| `stop_le_iff`, `kStop_cellNet` | `Cell.stop g` is the generalised stop value of the group mask (cap `maxWrites+1`) |
| `stop_eq_closed` | `dose > 0` ⇒ `Cell.stop g = min (maxWrites+1) ⌈θ'_S/|S|⌉`, `θ'_S = ⌈(threshold − help − Σ_{a∈S} initialGain a)/dose⌉` (`writeThreshold`; `writeThreshold_plain` recovers `unitThreshold`) |
| `run_eq`, `run_fires` | the idealised run follows `min r (stop g)`; fires iff `stop g ≤ r` |
| `observed_eq` | `groupObserved` equals the idealised run for `r ≤ maxWrites+1` (no budget hypothesis) |
| `trained_observed` | the schedule clause of `Cell.Trained` implies its `groupObserved` clause |
| `final_is_stop` | every final of curriculum `{S}` is `groupWrites g (stop g)` |
| `cell_noCompetition`, `cell_final_is_expected`, `cell_fair_run` | the group masks of a gate are disjoint; training all groups, in any fair order, ends at `expectedWrites` |
| `node_lessons`, `cascade_node_final` | in a valid `Cascade`, the lessons a node receives through its frozen lower layers are its group masks (`Node.Valid`), so its training has no competition and ends at `expectedWrites`. The absence of competition holds **by design**: `Node.Valid` already fixes disjoint group masks. Whole-cascade runs and lower layers still learning are not covered |

Not covered: a whole-cascade run. `GNet.step` lets every silent pulsed cell write in every lesson, whereas cascade
training writes only at the addressed node with lower layers frozen. Identifying the two needs an addressed-write
step (or the observation that, once lower layers are final, their lessons write nothing); `cascade_node_final`
covers the per-node part, which is where competition would arise. The analog layer (margins, dated reads, rail) is
still out of scope.

## Two-port lemmas (`OrderTwoPort.lean`)

One cell, ports `0` and `1` fed by their own lines (`hsrc`), any `GNet` (so (P) holds). `a = kStop {0}`,
`b = kStop {1}`, `k = kStop {0,1}`. (M) is `Mono2`: a silent `{0,1}` implies silent `{0}` and `{1}` at the same state.
A block `S^m` is `m` consecutive lessons `S` (`pulses`).

| Statement | Content |
|---|---|
| `lemmaN_F` | (M), `{0}` reaches its threshold at `a` ⇒ `{0}^m₁ {0,1}^m₂` with `m₁ ≥ a` ends at `(a, 0)` |
| `lemmaN_R` | `{0,1}^m₁ {0}^m₂` with `m₁ ≥ k`, `m₂ ≥ a` ends at `(max a k, k)` (no premise) |
| `lemmaN_differ` | `(a,0) ≠ (max a k, k) ↔ 1 ≤ k` |
| `lemmaN_competition` | both endpoints are finals of `{{0},{0,1}}`; if `k ≥ 1` the curriculum has competition |
| `lemmaA_final`, `lemmaA_fair` | (M) ⇒ every reachable final of `{{0},{1},{0,1}}` is `(a, b)`, and every fair order converges to it |
| `cell_mono2` | (M) holds for every `Layered.Cell`, whatever its offsets |
| `threshold_mono2`, `threshold_stops` | per-set thresholds: (M) if `θ{0,1} ≤ θ{0}, θ{1}`; `a = min C θ{0}`, `b = min C θ{1}`, `k = min C ⌈θ{0,1}/2⌉` |

## Sufficiency (`OrderSufficiency.lean`)

Formalises `../sufficiency/SUFFICIENCY.md` on the unchanged model (`Net`, `step`, `Reach`, `Final`, `pulsed`,
`fires`). `Writes K g h` is a writing transition (`step g L = h ≠ g`, `L ∈ K`); `exists_final` gives termination
(the potential `Σ_p (cap − g p)` drops at each write).

**Hypotheses.**

- `Commute N K` (Thm 1): for every reachable `g` and `L₁, L₂ ∈ K` with `step g L₁ ≠ g` and `step g L₂ ≠ g`,
  `step (step g L₁) L₂ = step (step g L₂) L₁`. The second write may be a no-op (cap, or the cell now fires): the
  equation is between states, so each branch joins in at most one step. `LocallyConfluent N K` is the general
  Newman hypothesis (joins by any number of writes) and is implied by `Commute`.
- `W K c S`: `S = pulsed g L c` for some reachable `g`, `L ∈ K`, with `c` silent and some `p ∈ S` below the cap.
  `Q K c S`: `S = pulsed f L c` for some reachable final `f`, `L ∈ K`. `written K`: the union of all `W` members.
- `AnchoredFamily F`: the minimal members (`MinimalMember F`, the blocks) are pairwise disjoint, and every port of a
  member lies in a block contained in that member (i.e. every member is a union of blocks).
- `AnchoredCompetition N K` (Thm 6): for every cell `c`, `AnchoredFamily (W K c)`, and every block `B` has
  `S'` with `Q K c S'`, `B ⊆ S'` and `S' ∩ written K = B`.

| Statement | Content |
|---|---|
| `Net.final_unique_of_commute` | Thm 1, network form: `Commute N K` ⇒ any two reachable finals are equal |
| `Net.final_unique_of_locallyConfluent` | Newman's lemma on reachable states (termination from the cap) |
| `Net.fair_final_unique_of_commute` | `Commute N K` ⇒ any two fair orders end at the same state |
| `Net.final_eq_anchoredFormula`, `Net.anchored_final_value` | Thm 6: `AnchoredCompetition N K` ⇒ every reachable final is `min(C, ⌈θ_c/|B|⌉)` on each block `B` of `W K c`, 0 elsewhere |
| `Net.anchoredCompetition_of_noCompetition` | `NoCompetition K` ⇒ `AnchoredCompetition N K` (each writing set is its own block and witness) |
| `Net.final_eq_anchoredFormula_of_noCompetition`, `Net.formula_eq_anchoredFormula` | the no-competition theorem as a corollary; consistency `formula K = anchoredFormula K` |
| `Cell.final_eq_formula`, `Cell.final_unique` | Thm 2: one cell, non-empty anchored lessons, any `θ`, `C` ⇒ the final is `min(C, ⌈θ/|B|⌉)` on each block, 0 on ports in no lesson (derived from Thm 6) |
| `Cell.two_finals` | Thm 3(a): `1 ≤ θ ≤ C`, non-empty lessons, a port in some lesson but in no minimal lesson ⇒ two distinct reachable finals |
| `Cell.two_lessons_unique_iff` | Thm 4: lessons `S`, `T`, `S ∩ T ≠ ∅`, `S \ T ≠ ∅`, `T \ S ≠ ∅`, `θ ≤ C` ⇒ (unique final ⇔ `NoKill S T θ`). **Non-nested pairs only;** the nested case of paper Thm 4 (via the covered-kill lemma) is not formalised |
| `Cell.example_unique_final` | `{012, 034}`, `θ = 6`, any `C ≥ 6`: the only reachable final is `(4,2,2,2,2)` |
| `Cell.example_competition_anchored` | `{a}, {b}, {a,b}`: competition, yet anchored |

`Cell.net θ C` is a single cell in which each port is fed by its own external line, so a lesson is a set of ports and
is its own pulsed set. Differences from the paper: Thm 3(a) states `t ≥ 1` explicitly (with `t = 0` nothing writes);
the single-cell theorems assume `∅ ∉ K`; `NoKill` is Thm 4's "no kill in D" written out in coordinates; the
counterexample is proved through Thm 4 rather than by `decide` over the state space. Not formalised: the single-cell
"no kill ⇒ commute" step of Thm 1, the covered-kill lemma, Thm 3(b) and Thm 5.

## Lemma L: location (`OrderLocation.lean`)

The model is `Offsets.GNet`, and the curriculum is `K`. A cell `c` is **flagged** when `Competition K c` holds, i.e.
two distinct, intersecting pulsed sets occur at `c` over the reachable states, transients included. Nothing is
assumed about other cells, so upstream cells may compete.

**Hypotheses.**

- Per final, for `location`: in the reachable final `g`, no port of a cell `≤ c` is at the cap,
  `∀ q, owner q ≤ c → g q < cap`.
- `NoCap N K` is the plan's premise: every reachable final `g` has `g p < cap` for every `p`. Gains never exceed the
  cap, so this means that no port reaches the cap.

| Statement | Content |
|---|---|
| `fires_of_final_loc` | at a final, a pulsed cell whose ports are below the cap fires |
| `pulsed_sub_final` | in the uncapped final `g`, for every `u ≤ c` and every state `h`: `pulsed h L u ⊆ pulsed g L u`, and firing in `h` implies firing in `g` (DAG induction, no hypothesis on competition) |
| `final_pulsed_eq` | two uncapped finals pulse and fire identically on every `L ∈ K`: the final pulsed sets depend only on the lesson |
| `transient_eq_final` | at an unflagged `c`, a non-empty pulsed set in any reachable state equals the pulsed set of the same lesson at the uncapped final |
| `location` | **Lemma L.** `¬ Competition K c`, `Reach K g`, `Final K g`, uncapped on cells `≤ c`, `owner p = c` ⇒ `g p = formula K p` |
| `location_value` | the same port by port: `g p = kStop c S` for the occurring `S ∋ p`, and `0` if there is none |
| `location_eq`, `fair_location` | `NoCap` ⇒ all reachable finals, and the limits of all fair runs, agree on the ports of an unflagged cell |
| `diffCells_subset_flagged` | **C3a.** `NoCap` ⇒ `{c ∣ ∃ p, owner p = c ∧ g p ≠ h p} ⊆ {c ∣ Competition K c}` for reachable finals `g`, `h` |
| `structural_not_flagged`, `location_of_structural` | THEOREM.md's witness (`StructuralWitness`) at `c` ⇒ `c` is not flagged. The witness asks, for each `L ∈ K`, that `minSet = maxSet`, or that `minSet = ∅` and `maxSet` have at most one port, and that the `maxSet`s of any two lessons be equal or disjoint |
| `flagged_planFlagged`, `diffCells_subset_planFlagged` | the plan's §2.4 flag (`PlanFlagged`: two distinct, intersecting sets `E ∪ U′`, where `U′` is the ports whose source cell can be pulsed, `canFire`) over-approximates the flag. So, under `NoCap`, the cells with a difference are plan-flagged |

**How the proof departs from the paper.**
- The paper first shows that the final pulsed sets depend only on the external lines (`final_pulsed_eq`). The Lean
  proof of `location` does not use that step. Instead, `pulsed_sub_final` puts every pulsed set, from any state,
  inside the final one. At an unflagged cell the two sets intersect and both occur, so they are equal.
- The single-cell lemmas `uniform_loc` and `le_formula_loc` are `uniform` and `le_formula` from `OrderOffsets`,
  with the global `NoCompetition` replaced by `¬ Competition K c`. The global `fires_mono` is not used.

**Not covered.**
- Timing and latency (the plan's "why latency does not matter"). `GNet` propagates within a lesson synchronously,
  so latency does not exist in this model.
- Equality of `canFire` with the plan's "can be pulsed" in hardware. `canFire` ignores firing tests, so it is an
  over-approximation by construction.

## Owner-amendable record (`OrderKey.lean`)

Everything here is proved **for an arbitrary 3-CNF formula** `φ` (`CNF`: `m` clauses of exactly three literals over
`nv` variables; a clause may repeat a literal). Nothing is instance-checked. The network `net φ` is built by a
function of `φ` on the unchanged `Net` model, cap 1.

**Gadget.** Lines: `lit i b` (literal `xᵢ` if `b`, `¬xᵢ` otherwise), `h`, `go`. Cells in topological order (index
`Kind.idx`): target (ports `h`, `go`), relay (`go`), one clause witness per clause (its three literal lines and the
relay output), then per variable a detector (`xᵢ`, `¬xᵢ`) followed by its contradiction witness (`h` and the
detector output). Thresholds in write units: 2 on detectors, 1 elsewhere (the owner's "seuil 1/2" for the 0.5/1.5 of
`slack.py`). Curriculum `curr φ = {A, B}`, `A = univ.erase go` (`h` and all literals), `B = univ`.

**Explicit finals.** `st a b` puts `a` on the target's `go` port, `b` on the relay port, 0 on the clause-relay ports
and on the contradiction witnesses' detector ports, and 1 everywhere else. `X = st 0 1` ("A first"),
`Y = st 1 1` ("B first"). `afterX L` is the explicit response of `X` to any read `L`: the target's `go` port is set
iff `go ∈ L ∧ h ∉ L`; the relay port of clause `j` iff `go ∈ L` and `L` misses clause `j`; the detector port of the
contradiction witness `i` iff `xᵢ, ¬xᵢ ∈ L ∧ h ∉ L`.

| Statement | Content |
|---|---|
| `X_reach`, `Y_reach`, `X_final`, `Y_final` | (1) `X` and `Y` are reachable finals of `curr φ` (`X = A;B`, `Y = B`) |
| `X_ne_Y_iff` | (1) `X p ≠ Y p ↔ p = tGo`: they differ exactly at the target's `go` port |
| `reach_iff`, `finals_iff` | the reachable states are `0`, `st 0 0`, `X`, `Y`; the reachable finals are exactly `X` and `Y` |
| `stepX` | `step X L = afterX L` for every read `L` |
| `stepX_eq_Y_iff` | `step X L = Y ↔ Opens φ L` (`go ∈ L`, `h ∉ L`, no complementary pair, every clause hit) |
| `key_works` | (2) `φ.Sat a ⇒ step X (key a) = Y`, `key a = {go} ∪ {lit i (a i)}` |
| `only_keys`, `only_keys_sat` | (3) `step X L = Y ⇒ Opens φ L`, hence some `a` with `φ.Sat a` agrees with every literal of `L` |
| `tamper` | (4) `step X L ≠ X`, `≠ Y` ⇒ some clause-relay port `cRel j` or detector port `wD i` has `Y p < step X L p` |
| `run_ne_of_lt`, `tamper_forever` | (4) by `step_ge`, `W p < g p` ⇒ `run g Ls ≠ W` for every list of reads; so after a failed read neither `Y` nor `X` is ever reached |
| `lie_iff_sat` | (5) `(∃ L, step X L = Y) ↔ ∃ a, φ.Sat a` |
| `recover_X_iff`, `reach_Y_after` | (5) `X` is reachable again after a read iff the read wrote nothing; `Y` is reachable after a read only if it wrote nothing or was a key |

All lines (literals, `h`, `go`) are controllable, so "a read over the controllable lines" is any `Finset Line`.
The simulation `slack.py` (cap 1, the same cells and thresholds) is the reference semantics; the Lean statements
cover all formulas rather than the 400 sampled ones.

## Trace rigidity (`OrderRigidity.lean`)

`Bounded N g`: every gain is at most the cap. `Silent N g L`: `step g L = g` (the read writes nothing). No
`CapSuffices` hypothesis (compare `Hidden.fires_final_eq`): the cap term stays in the statement. `trace N g L` is
`fun c => fires g L c`. A `Strategy` maps the traces seen so far to the next lesson; `history N σ g m` is the list of
the first `m` traces it sees on `g`, and `asked N σ g m` the lessons it asks.

| Statement | Content |
|---|---|
| `Rigidity.fires_of_silentRead` | (T1) `Bounded g`, `Silent g L` ⇒ `fires g L c = decide (P.Nonempty ∧ θ_c ≤ P.card * cap)`, `P = pulsed g L c`. A silent pulsed cell that writes nothing has every pulsed port at the cap; a firing cell has sum ≤ `cap·|P|` |
| `Rigidity.rigid`, `fires_rigid`, `pulsed_rigid` | (T1, corollary) two bounded states on which `L` writes nothing have the same `fires` and `pulsed` at every cell (DAG induction) |
| `Rigidity.trace_eq`, `no_silent_probe_distinguishes` | the trace of a non-writing read is the same on any two bounded states |
| `Rigidity.traces_eq` | (T2) for a list of lessons each writing nothing from `g` and from `h`: `Ls.map (trace g) = Ls.map (trace h)` |
| `Rigidity.adaptive_eq` | if no lesson asked in the first `m` rounds writes (on `g` along its run, on `h` along its run), both runs see the same history and ask the same lessons |
| `Rigidity.history_eq_map`, `adaptive_is_fixed` | the history is the trace sequence of the asked lessons; under `adaptive_eq`'s hypotheses the history on `h` is the fixed list `asked N σ g m` read on `h` |

Reads here do not change the state (the hypotheses say they write nothing), so a probe that writes is outside the
statement; such a probe changes the state, by `step_ge` permanently.

## Damage-map law (`OrderDamage.lean`)

Generalises T1 from non-writing reads to every read. `writers N g L` (the writer set `W(g, L)`) is the set of cells
that are pulsed, silent (`fires g L c = false`) and have a pulsed port with gain below the cap. All statements take
`Bounded N g` (and `Bounded N h`) only; there is no `Silent` hypothesis.

| Statement | Content |
|---|---|
| `Damage.mem_writers_iff_changes` | `c ∈ W(g, L) ↔ ∃ p, owner p = c ∧ step g L p ≠ g p`: the writers are exactly the cells whose ports change |
| `Damage.writers_eq_empty_iff` | `W(g, L) = ∅ ↔ Silent N g L` |
| `Damage.fires_damage` | (damage-map law) `fires g L c = decide (c ∉ W ∧ P.Nonempty ∧ θ_c ≤ P.card * cap)`, `P = pulsed g L c`. A writer is silent; a non-writer either fires (`θ ≤ sum ≤ cap·|P|`) or is silent with every pulsed port at the cap (`sum = cap·|P| < θ`) |
| `Damage.rigid_of_writers_eq`, `trace_eq_of_writers_eq` | two bounded states with `W(g, L) = W(h, L)` have the same `fires` and `pulsed` at every cell (DAG induction), hence the same trace |
| `Damage.trace_factors` | `∃ F, ∀ g, Bounded g → trace N g L = F (W(g, L))` |
| `Damage.card_traces_le` | for a `Finset` `S` of bounded states: `(S.image (trace · L)).card ≤ (S.image (W(·, L))).card` |
| `Damage.fires_of_silentRead'` | T1 (`Rigidity.fires_of_silentRead`) recovered as the case `W = ∅` |

## One-time memory (`OrderOTM.lean`)

For every key length `m` and cap `C ≥ 1`, `net m C` holds two keys `k₀, k₁ : Fin m → Bool`, read through lines
`false` and `true`. Cells: `E` fires on any non-empty read; `B` (gains at the cap, `θ = C + 1`) fires iff both lines
are presented; each key bit has two key cells `K b i r` in dual rail, fed by `E` (`θ = 1`, rail `r` preset to `1` iff
`kᵦ(i) = r`); a gate `G b i` (ports from `K b i true`, line `b` and `B`, all at the cap, `θ = C + 1`); and the exposed
output `O b i` (ports from `G b i` and `B`, at the cap, `θ = 1`). Capped ports are never written, so the gates and
outputs record nothing of what they see.

| Statement | Content |
|---|---|
| `OrderOTM.step_st` | one read changes only key cells: a key cell pulsed by a non-empty read and at `0` writes one dose |
| `OrderOTM.step_init` | from any fresh token, any non-empty read gives the same state `erased`: both keys are erased by the learning rule |
| `OrderOTM.erased_step`, `step_empty` | `erased` never changes again; the empty read changes nothing |
| `OrderOTM.balanced` | on that read, rail `r` of bit `(b, i)` writes iff `kᵦ(i) ≠ r`: exactly one write per bit, whatever the keys |
| `OrderOTM.honest` | reading line `b` from a fresh token, `O b i` fires iff `kᵦ(i)` |
| `OrderOTM.obs_st` | the exposed view `obs` (pulsed set of each output and its gain sum, hence its analog margin) is a function of the gate and `B` firings |
| `OrderOTM.obs_single`, `obs_both` | on a fresh token, reading line `b` shows only key `b`; reading both lines shows neither |
| `OrderOTM.one_time` | for every list of reads, the views from two fresh tokens are equal whenever their keys agree on the key named by the first non-empty read (`revealed`); if that read presents both lines, or none is non-empty, the views do not depend on the keys |

Scope: this is the atomic model. Internal margins during the first read (the standard tamper-proof assumption), the
timed model (two reads within one output pulse), and the analog imprint of a write are outside the statement.
