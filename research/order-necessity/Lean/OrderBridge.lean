import OrderNecessity
import LayeredMonotoneTarget
import Mathlib.Algebra.BigOperators.Fin
import Mathlib.Tactic.Ring

/-! # Bridge to the guarded cell of `research/learned-coincidence`

`LearnedCoincidence.Layered.Cell` has a gate, a threshold, a dose, an initial
gain per port, a bias `help`, a write budget `maxWrites`, and the stop rule
`Cell.stop`: the first write count `k ≤ maxWrites` at which the group's score
reaches the threshold. `groupObserved` counts a write only on an observed
arrival together with an observed silence.

For a cell with zero initial gains and zero bias, we show:
* `groupScore_eq`, `reaches_iff`: the dose can be absorbed into the threshold,
  `θ' = ⌈threshold / dose⌉` write units;
* `stop_eq`: `Cell.stop g = min (maxWrites + 1) ⌈θ' / |S|⌉`, which is the
  theorem's formula with `C = maxWrites + 1` and `S` the group mask;
* `run_eq`, `run_fires`: the idealised one-cell network, pulsed with the group
  mask, follows exactly the schedule that `Cell.Trained` prescribes;
* `observed_eq`: a training trace that records this run's arrivals and firings
  has `groupObserved` equal to the idealised gains (silent-arrival write rule);
* `final_is_stop`: the order theorem applied to this network gives the repo's
  `groupWrites g (stop g)`.

`OrderBridgeOffsets` removes the `Plain` hypothesis (any initial gains, bias, dose). -/
namespace OrderNecessity.Bridge

open Finset
open LearnedCoincidence LearnedCoincidence.Layered

/-- A guarded cell with no offset: zero initial gains, zero bias, positive dose. -/
structure Plain (p : Cell) : Prop where
  help : p.help = 0
  gain : ∀ a, p.initialGain a = 0
  dose : 0 < p.dose

/-- The group mask as a pulsed set of ports. -/
def mask (p : Cell) (g : Fin 2) : Finset (Fin 2) :=
  univ.filter fun a => p.gate.groupMask g a = true

/-- Threshold in write units. -/
def unitThreshold (p : Cell) : ℕ := ceilDiv p.threshold p.dose

theorem mem_mask {p : Cell} {g a : Fin 2} : a ∈ mask p g ↔ p.gate.groupMask g a = true := by
  simp [mask]

theorem groupWrites_eq (p : Cell) (g : Fin 2) (k : ℕ) (a : Fin 2) :
    p.groupWrites g k a = if a ∈ mask p g then k else 0 := by
  simp [Cell.groupWrites, mem_mask]

theorem groupScore_eq {p : Cell} (hp : Plain p) (g : Fin 2) (k : ℕ) :
    p.groupScore g k = p.dose * ((mask p g).card * k) := by
  have hc : (mask p g).card =
      (if p.gate.groupMask g 0 = true then 1 else 0) +
      (if p.gate.groupMask g 1 = true then 1 else 0) := by
    rw [mask, Finset.card_filter, Fin.sum_univ_two]
  rw [hc]
  simp only [Cell.groupScore, Cell.score, Cell.gain, Cell.groupWrites, hp.help, hp.gain]
  cases p.gate.groupMask g 0 <;> cases p.gate.groupMask g 1 <;> simp; ring

/-- The repo's firing test on a group equals the idealised one in write units. -/
theorem reaches_iff {p : Cell} (hp : Plain p) {g : Fin 2} (ne : (mask p g).Nonempty) (k : ℕ) :
    p.threshold ≤ p.groupScore g k ↔ ceilDiv (unitThreshold p) (mask p g).card ≤ k := by
  rw [groupScore_eq hp, ceilDiv_le_iff (Finset.card_pos.2 ne), unitThreshold,
    ceilDiv_le_iff hp.dose]

private theorem find_threshold (K : ℕ) :
    ∀ m, (List.range m).find? (fun k => decide (K ≤ k)) = if K < m then some K else none
  | 0 => by simp
  | m + 1 => by
    rw [List.range_succ, List.find?_append, find_threshold K m]
    by_cases h : K < m
    · simp [h, show K < m + 1 by omega]
    · by_cases e : K = m
      · subst e; simp
      · simp [h, List.find?, show ¬ K ≤ m by omega, show ¬ K < m + 1 by omega]

/-- The stop rule is the theorem's formula, with cap `maxWrites + 1`. -/
theorem stop_eq {p : Cell} (hp : Plain p) {g : Fin 2} (ne : (mask p g).Nonempty) :
    p.stop g = min (p.maxWrites + 1) (ceilDiv (unitThreshold p) (mask p g).card) := by
  have pred : (fun k => decide (p.threshold ≤ p.groupScore g k)) =
      fun k => decide (ceilDiv (unitThreshold p) (mask p g).card ≤ k) := by
    funext k; simp [reaches_iff hp ne]
  unfold Cell.stop
  rw [pred, find_threshold]
  split_ifs with h
  · simp; omega
  · simp; omega

/-! ## The one-cell idealised network of a guarded cell -/

/-- Two external lines feed the two ports. Cap `maxWrites + 1`. -/
def net (p : Cell) : Net 1 (Fin 2) (Fin 2) where
  owner _ := 0
  src a := .line a
  acyclic := by intro _ _ h; cases h
  threshold _ := unitThreshold p
  cap := p.maxWrites + 1

theorem pulsed_net (p : Cell) (w : State (Fin 2)) (L : Lesson (Fin 2)) :
    (net p).pulsed w L 0 = L := by
  ext a
  simp [Net.mem_pulsed, net, Net.srcActive]

theorem owner_net (p : Cell) (a : Fin 2) : (net p).owner a = 0 := rfl

/-- The state reached after `r` pulses of the group mask. -/
def state (p : Cell) (g : Fin 2) (r : ℕ) : State (Fin 2) :=
  (net p).run (fun _ => mask p g) r

theorem fires_net {p : Cell} (g : Fin 2) (ne : (mask p g).Nonempty) (k : ℕ) :
    (net p).fires (p.groupWrites g k) (mask p g) 0 = true ↔
      ceilDiv (unitThreshold p) (mask p g).card ≤ k := by
  rw [Net.fires_iff, pulsed_net, ceilDiv_le_iff (Finset.card_pos.2 ne)]
  have sum : ∑ a ∈ mask p g, p.groupWrites g k a = (mask p g).card * k := by
    rw [Finset.sum_congr rfl fun a ha => by rw [groupWrites_eq, ite_eq_left ha]]
    simp
  simp [sum, ne, net]

/-- The idealised run follows `Cell.Trained`'s schedule: `k_r = min r (stop g)`. -/
theorem run_eq {p : Cell} (hp : Plain p) {g : Fin 2} (ne : (mask p g).Nonempty) :
    ∀ r, state p g r = p.groupWrites g (min r (p.stop g)) := by
  intro r
  induction r with
  | zero => funext a; simp [state, Net.run, groupWrites_eq]
  | succ r ih =>
    funext a
    change (net p).step (state p g r) (mask p g) a = _
    rw [ih]
    have stop := stop_eq hp ne
    unfold Net.step
    rw [owner_net, pulsed_net]
    by_cases ha : a ∈ mask p g
    · have fz := fires_net g ne (min r (p.stop g))
      simp only [groupWrites_eq, ha, ite_true, true_and]
      cases f : (net p).fires (p.groupWrites g (min r (p.stop g))) (mask p g) 0 with
      | true =>
        have := fz.1 f
        simp only [Bool.true_eq_false, false_and, ite_false]
        omega
      | false =>
        have : ¬ ceilDiv (unitThreshold p) (mask p g).card ≤ min r (p.stop g) := by
          rw [← fz, f]; decide
        simp only [true_and]
        have cap : (net p).cap = p.maxWrites + 1 := rfl
        rw [cap]
        split_ifs with h <;> omega
    · simp [groupWrites_eq, ha]

/-- The firing decisions match `Cell.Trained`: `fired = decide (stop g ≤ r)`. -/
theorem run_fires {p : Cell} (hp : Plain p) {g : Fin 2} (ne : (mask p g).Nonempty)
    {r : ℕ} (hr : r ≤ p.maxWrites) :
    (net p).fires (state p g r) (mask p g) 0 = decide (p.stop g ≤ r) := by
  rw [run_eq hp ne]
  have fz := fires_net g ne (min r (p.stop g))
  have stop := stop_eq hp ne
  cases f : (net p).fires (p.groupWrites g (min r (p.stop g))) (mask p g) 0 with
  | true => have := fz.1 f; symm; simp; omega
  | false =>
    have : ¬ ceilDiv (unitThreshold p) (mask p g).card ≤ min r (p.stop g) := by
      rw [← fz, f]; decide
    symm; simp; omega

/-- "A write counts only on an observed arrival and an observed silence."
A training trace that records the idealised run (arrivals on the mask,
FIRE exactly when the idealised cell fires) has `groupObserved` equal to the
idealised gains, provided the group stops within budget (part of `Cell.Valid`). -/
theorem observed_eq {p : Cell} (hp : Plain p) {g : Fin 2} (ne : (mask p g).Nonempty)
    (budget : p.stop g ≤ p.maxWrites) (train : CellTrain)
    (input : ∀ r, (train g r).input = p.gate.groupMask g)
    (fired : ∀ r, (train g r).fired = (net p).fires (state p g r) (mask p g) 0) :
    ∀ a r, groupObserved train g a r = state p g r a := by
  intro a r
  induction r with
  | zero => simp [groupObserved, state, Net.run]
  | succ r ih =>
    simp only [groupObserved, ih, input, fired]
    change _ = (net p).step (state p g r) (mask p g) a
    unfold Net.step
    rw [owner_net, pulsed_net]
    have stop := stop_eq hp ne
    have fz := fires_net g ne (min r (p.stop g))
    have cap : (net p).cap = p.maxWrites + 1 := rfl
    rw [cap, run_eq hp ne]
    by_cases ha : a ∈ mask p g
    · have hm : p.gate.groupMask g a = true := mem_mask.1 ha
      cases f : (net p).fires (p.groupWrites g (min r (p.stop g))) (mask p g) 0 with
      | true => simp [ha]
      | false =>
        have : ¬ ceilDiv (unitThreshold p) (mask p g).card ≤ min r (p.stop g) := by
          rw [← fz, f]; decide
        have below : p.groupWrites g (min r (p.stop g)) a < p.maxWrites + 1 := by
          rw [groupWrites_eq, ite_eq_left ha]; omega
        simp [ha, hm, below]
    · have hm : p.gate.groupMask g a = false := by simpa [mem_mask] using ha
      simp [ha, hm]

/-! ## The order theorem applied to the guarded cell -/

theorem occurs_mask {p : Cell} {g : Fin 2} (ne : (mask p g).Nonempty) :
    (net p).Occurs {mask p g} 0 (mask p g) :=
  ⟨fun _ => 0, mask p g, .zero, Finset.mem_singleton_self _, pulsed_net _ _ _, ne⟩

theorem occurs_only {p : Cell} {g : Fin 2} {c : Fin 1} {T : Finset (Fin 2)}
    (h : (net p).Occurs {mask p g} c T) : T = mask p g := by
  obtain ⟨w, L, -, hL, rfl, -⟩ := h
  rw [Finset.mem_singleton.1 hL, Subsingleton.elim c 0, pulsed_net]

theorem noCompetition (p : Cell) (g : Fin 2) : (net p).NoCompetition {mask p g} := by
  rintro c ⟨S, T, hS, hT, neq, -⟩
  exact neq ((occurs_only hS).trans (occurs_only hT).symm)

/-- **Bridge.** Every final of the one-cell idealised network trained on the group
mask (in particular the limit of every fair run) is the repo's
`groupWrites g (stop g)`. -/
theorem final_is_stop {p : Cell} (hp : Plain p) {g : Fin 2} (ne : (mask p g).Nonempty)
    {w : State (Fin 2)} (hw : (net p).Reach {mask p g} w) (fin : (net p).Final {mask p g} w) :
    w = p.groupWrites g (p.stop g) := by
  funext a
  obtain ⟨onS, offS⟩ := Net.final_value (noCompetition p g) hw fin a
  rw [groupWrites_eq]
  split_ifs with ha
  · rw [onS (mask p g) (by simpa [owner_net] using occurs_mask ne) ha, stop_eq hp ne]
    rfl
  · exact offS fun ⟨T, hT, aT⟩ => ha (occurs_only hT ▸ aT)

end OrderNecessity.Bridge
