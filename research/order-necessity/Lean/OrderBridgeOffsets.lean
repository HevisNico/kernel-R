import OrderOffsets
import OrderBridge
import Mathlib.Tactic.FinCases

/-! # Bridge to the guarded cell, with offsets

`OrderBridge` covers only `Plain` cells (zero initial gains, zero bias). Here the
cell's own firing rule, `threshold ≤ score w x`, is the firing test of a
one-cell `Offsets.GNet` (`cellNet`), for any initial gains, bias and dose.

* `stop_le_iff`, `kStop_cellNet`: `Cell.stop g` is the generalised stop value
  `kStop` of the group mask (cap `maxWrites + 1`);
* `stop_eq_closed`: for a positive dose, the closed form
  `Cell.stop g = min (maxWrites + 1) ⌈⌈(threshold - help - ∑_{a∈S} g₀ a) / dose⌉ / |S|⌉`;
* `run_eq`, `run_fires`: the idealised run, pulsed with the group mask, follows
  `Cell.Trained`'s schedule `min r (stop g)`;
* `observed_eq`, `trained_observed`: the silent-arrival write rule
  (`groupObserved`) reproduces that schedule for `r ≤ maxWrites + 1`;
* `final_is_stop`: every final of the one-group network is `groupWrites g (stop g)`;
* `cell_noCompetition`, `cell_final_is_expected`: training all groups of a
  cell has no competition (the group masks are disjoint), and every final is
  `expectedWrites`;
* `node_lessons`, `cascade_node_final`: in a valid cascade, upstream layers are
  frozen, so the lessons that the addressed node sees are exactly its group
  masks; its idealised training therefore has no competition and ends at
  `expectedWrites` in every fair order. -/
namespace OrderNecessity.BridgeOffsets

open Finset
open LearnedCoincidence LearnedCoincidence.Layered
open OrderNecessity.Offsets
open OrderNecessity.Bridge (mask mem_mask groupWrites_eq Plain unitThreshold)

/-- The input pattern of a pulsed set. -/
def patternOf (S : Finset (Fin 2)) : Pattern 2 := fun a => decide (a ∈ S)

theorem patternOf_mask (p : Cell) (g : Fin 2) : patternOf (mask p g) = p.gate.groupMask g := by
  funext a; simp [patternOf, mem_mask]

theorem score_mono (p : Cell) (S : Finset (Fin 2)) {w v : Writes}
    (le : ∀ a ∈ S, w a ≤ v a) : p.score w (patternOf S) ≤ p.score v (patternOf S) := by
  have h : ∀ a, (if patternOf S a = true then p.gain w a else 0) ≤
      (if patternOf S a = true then p.gain v a else 0) := by
    intro a
    by_cases ha : a ∈ S
    · simp only [patternOf, ha, decide_true, ite_true, Cell.gain]
      exact Nat.add_le_add_left (Nat.mul_le_mul_left _ (le a ha)) _
    · simp [patternOf, ha]
  unfold Cell.score
  have := h 0; have := h 1
  omega

/-- The guarded cell as a one-cell network with offsets. Two external lines feed
the two ports; the cell fires on `S` iff `threshold ≤ score w S`. -/
def cellNet (p : Cell) : GNet 1 (Fin 2) (Fin 2) where
  owner _ := 0
  src a := .line a
  acyclic := by intro _ _ h; cases h
  test _ S w := decide (p.threshold ≤ p.score w (patternOf S))
  mono _ S w v le t := by
    simp only [decide_eq_true_eq] at t ⊢
    exact le_trans t (score_mono p S le)
  cap := p.maxWrites + 1

theorem pulsed_cellNet (p : Cell) (w : State (Fin 2)) (L : Lesson (Fin 2)) :
    (cellNet p).pulsed w L 0 = L := by
  ext a
  simp [GNet.mem_pulsed, cellNet, GNet.srcActive]

theorem owner_cellNet (p : Cell) (a : Fin 2) : (cellNet p).owner a = 0 := rfl

theorem cap_cellNet (p : Cell) : (cellNet p).cap = p.maxWrites + 1 := rfl

/-- The score on the group mask reads only the masked ports. -/
theorem score_groupWrites (p : Cell) (g : Fin 2) (w : Writes) {k : ℕ}
    (hw : ∀ a ∈ mask p g, w a = k) : p.score w (p.gate.groupMask g) = p.groupScore g k := by
  have e : ∀ a, (if p.gate.groupMask g a = true then p.gain w a else 0) =
      (if p.gate.groupMask g a = true then p.gain (p.groupWrites g k) a else 0) := by
    intro a
    by_cases ha : p.gate.groupMask g a = true
    · simp [ha, Cell.gain, hw a (mem_mask.2 ha), Cell.groupWrites]
    · simp [ha]
  unfold Cell.groupScore Cell.score
  rw [e 0, e 1]

theorem test_cellNet (p : Cell) (g : Fin 2) (w : Writes) {k : ℕ}
    (hw : ∀ a ∈ mask p g, w a = k) :
    (cellNet p).test 0 (mask p g) w = decide (p.threshold ≤ p.groupScore g k) := by
  simp [cellNet, patternOf_mask, score_groupWrites p g w hw]

theorem groupScore_mono (p : Cell) (g : Fin 2) {j k : ℕ} (h : j ≤ k) :
    p.groupScore g j ≤ p.groupScore g k := by
  have := score_mono p (mask p g) (w := p.groupWrites g j) (v := p.groupWrites g k)
    (fun a _ => by rw [groupWrites_eq, groupWrites_eq]; split_ifs; omega)
  rwa [patternOf_mask] at this

/-! ## The stop rule -/

theorem stop_le (p : Cell) (g : Fin 2) : p.stop g ≤ p.maxWrites + 1 := by
  unfold Cell.stop
  cases h : (List.range (p.maxWrites + 1)).find?
      (fun k => decide (p.threshold ≤ p.groupScore g k)) with
  | none => simp
  | some j =>
    rw [List.find?_range_eq_some] at h
    simp only [Option.getD_some]
    have := List.mem_range.1 h.2.1; omega

/-- `Cell.stop` is the least write count within budget at which the group's
score reaches the threshold: for `k ≤ maxWrites`, `stop g ≤ k` iff it reaches. -/
theorem stop_le_iff (p : Cell) (g : Fin 2) {k : ℕ} (hk : k ≤ p.maxWrites) :
    p.stop g ≤ k ↔ p.threshold ≤ p.groupScore g k := by
  unfold Cell.stop
  cases h : (List.range (p.maxWrites + 1)).find?
      (fun k => decide (p.threshold ≤ p.groupScore g k)) with
  | none =>
    rw [List.find?_range_eq_none] at h
    have := h k (by omega)
    simp only [Option.getD_none]
    constructor
    · intro; omega
    · intro t; simp [t] at this
  | some j =>
    rw [List.find?_range_eq_some] at h
    obtain ⟨pj, -, before⟩ := h
    simp only [Option.getD_some]
    constructor
    · intro le
      exact le_trans (by simpa using pj) (groupScore_mono p g le)
    · intro t
      by_contra lt
      have := before k (by omega)
      simp [t] at this

/-- Two numbers bounded by `M + 1` that agree on every threshold `k ≤ M` are equal. -/
theorem eq_of_le_iff {a b M : ℕ} (ha : a ≤ M + 1) (hb : b ≤ M + 1)
    (h : ∀ k, k ≤ M → (a ≤ k ↔ b ≤ k)) : a = b := by
  by_contra ne
  rcases Nat.lt_or_gt_of_ne ne with lt | lt
  · have := (h a (by omega)).1 le_rfl; omega
  · have := (h b (by omega)).2 le_rfl; omega

/-- **`Cell.stop` is the generalised stop value** of the group mask, for any
initial gains, bias and dose. -/
theorem kStop_cellNet (p : Cell) (g : Fin 2) : (cellNet p).kStop 0 (mask p g) = p.stop g := by
  apply eq_of_le_iff ((cellNet p).kStop_le_cap 0 _) (stop_le p g)
  intro k hk
  rw [(cellNet p).kStop_le_iff (by rw [cap_cellNet]; omega), stop_le_iff p g hk,
    test_cellNet p g _ (fun _ _ => rfl)]
  simp

/-- The offset of a group: bias plus the initial gains of its ports. -/
def offset (p : Cell) (g : Fin 2) : ℕ := p.help + ∑ a ∈ mask p g, p.initialGain a

/-- The threshold of a group in write units, after absorbing its offset. -/
def writeThreshold (p : Cell) (g : Fin 2) : ℕ := ceilDiv (p.threshold - offset p g) p.dose

theorem groupScore_offset (p : Cell) (g : Fin 2) (k : ℕ) :
    p.groupScore g k = offset p g + p.dose * ((mask p g).card * k) := by
  have hc : (mask p g).card =
      (if p.gate.groupMask g 0 = true then 1 else 0) +
      (if p.gate.groupMask g 1 = true then 1 else 0) := by
    rw [mask, Finset.card_filter, Fin.sum_univ_two]
  have hs : ∑ a ∈ mask p g, p.initialGain a =
      (if p.gate.groupMask g 0 = true then p.initialGain 0 else 0) +
      (if p.gate.groupMask g 1 = true then p.initialGain 1 else 0) := by
    rw [mask, Finset.sum_filter, Fin.sum_univ_two]
  rw [offset, hc, hs]
  simp only [Cell.groupScore, Cell.score, Cell.gain, Cell.groupWrites]
  cases p.gate.groupMask g 0 <;> cases p.gate.groupMask g 1 <;> simp <;> ring

/-- **Closed form, with offsets.** For a positive dose and a non-empty group,
`stop g = min (maxWrites + 1) ⌈θ'_S / |S|⌉` with the per-group write threshold
`θ'_S = ⌈(threshold - help - ∑_{a ∈ S} initialGain a) / dose⌉`. -/
theorem stop_eq_closed {p : Cell} (hd : 0 < p.dose) {g : Fin 2} (ne : (mask p g).Nonempty) :
    p.stop g = min (p.maxWrites + 1) (ceilDiv (writeThreshold p g) (mask p g).card) := by
  apply eq_of_le_iff (stop_le p g) (min_le_left _ _)
  intro k hk
  rw [stop_le_iff p g hk, groupScore_offset, offset_iff hd, ← writeThreshold]
  constructor
  · intro h; exact le_trans (min_le_right _ _) ((ceilDiv_le_iff (Finset.card_pos.2 ne)).2 h)
  · intro h
    rcases le_total (p.maxWrites + 1) (ceilDiv (writeThreshold p g) (mask p g).card) with c | c
    · rw [min_eq_left c] at h; omega
    · rw [min_eq_right c] at h; exact (ceilDiv_le_iff (Finset.card_pos.2 ne)).1 h

/-- With no offset the write threshold is `OrderBridge`'s `unitThreshold`. -/
theorem writeThreshold_plain {p : Cell} (hp : Plain p) (g : Fin 2) :
    writeThreshold p g = unitThreshold p := by
  simp [writeThreshold, offset, unitThreshold, hp.help, hp.gain]

/-! ## The trained schedule -/

/-- The state reached after `r` pulses of the group mask. -/
def state (p : Cell) (g : Fin 2) (r : ℕ) : State (Fin 2) :=
  (cellNet p).run (fun _ => mask p g) r

theorem fires_cellNet (p : Cell) (g : Fin 2) (ne : (mask p g).Nonempty) (m : ℕ) :
    (cellNet p).fires (p.groupWrites g m) (mask p g) 0 =
      decide (p.threshold ≤ p.groupScore g m) := by
  rw [GNet.fires_eq, pulsed_cellNet,
    test_cellNet p g _ (fun a ha => by rw [groupWrites_eq, ite_eq_left ha])]
  simp [ne]

/-- The idealised run follows `Cell.Trained`'s schedule `k_r = min r (stop g)`,
for any initial gains, bias and dose. -/
theorem run_eq (p : Cell) (g : Fin 2) : ∀ r, state p g r = p.groupWrites g (min r (p.stop g)) := by
  intro r
  induction r with
  | zero => funext a; simp [state, GNet.run, groupWrites_eq]
  | succ r ih =>
    funext a
    change (cellNet p).step (state p g r) (mask p g) a = _
    rw [ih]
    unfold GNet.step
    rw [owner_cellNet, pulsed_cellNet, cap_cellNet]
    have sl := stop_le p g
    by_cases ha : a ∈ mask p g
    · rw [fires_cellNet p g ⟨a, ha⟩]
      simp only [groupWrites_eq, ha, ite_true, true_and]
      by_cases hr : r < p.stop g
      · have nf : ¬ p.threshold ≤ p.groupScore g (min r (p.stop g)) := by
          rw [min_eq_left hr.le, ← stop_le_iff p g (by omega)]; omega
        simp only [nf, decide_false, true_and]
        rw [ite_eq_left (by omega)]; omega
      · rw [min_eq_right (by omega : p.stop g ≤ r), min_eq_right (by omega : p.stop g ≤ r + 1)]
        by_cases hs : p.stop g ≤ p.maxWrites
        · have : p.threshold ≤ p.groupScore g (p.stop g) := (stop_le_iff p g hs).1 le_rfl
          simp [this]
        · rw [ite_eq_right (by omega)]
    · simp [groupWrites_eq, ha]

/-- The firing decisions match `Cell.Trained`: `fired = decide (stop g ≤ r)`. -/
theorem run_fires (p : Cell) {g : Fin 2} (ne : (mask p g).Nonempty) {r : ℕ}
    (hr : r ≤ p.maxWrites) :
    (cellNet p).fires (state p g r) (mask p g) 0 = decide (p.stop g ≤ r) := by
  rw [run_eq, fires_cellNet p g ne]
  have := stop_le_iff p g (k := min r (p.stop g)) (by omega)
  by_cases h : p.stop g ≤ r
  · rw [min_eq_right h] at this ⊢; simp [h, this.1 le_rfl]
  · rw [min_eq_left (by omega)] at this ⊢
    have : ¬ p.threshold ≤ p.groupScore g r := fun t => h (this.2 t)
    simp [h, this]

/-- The silent-arrival write rule reproduces the idealised run up to
`maxWrites + 1` rounds, for a trace that records the idealised arrivals and firings. -/
theorem observed_eq (p : Cell) (g : Fin 2) (train : CellTrain)
    (input : ∀ r, r ≤ p.maxWrites → (train g r).input = p.gate.groupMask g)
    (fired : ∀ r, r ≤ p.maxWrites →
      (train g r).fired = (cellNet p).fires (state p g r) (mask p g) 0) :
    ∀ a r, r ≤ p.maxWrites + 1 → groupObserved train g a r = state p g r a := by
  intro a r
  induction r with
  | zero => intro; simp [groupObserved, state, GNet.run]
  | succ r ih =>
    intro hr
    have hr' : r ≤ p.maxWrites := by omega
    simp only [groupObserved, ih (by omega), input r hr', fired r hr']
    change _ = (cellNet p).step (state p g r) (mask p g) a
    unfold GNet.step
    rw [owner_cellNet, pulsed_cellNet, cap_cellNet]
    by_cases ha : a ∈ mask p g
    · have hm : p.gate.groupMask g a = true := mem_mask.1 ha
      cases f : (cellNet p).fires (state p g r) (mask p g) 0 with
      | true => simp [ha]
      | false =>
        have below : state p g r a < p.maxWrites + 1 := by
          rw [run_eq, groupWrites_eq, ite_eq_left ha]; omega
        simp [ha, hm, below]
    · have hm : p.gate.groupMask g a = false := by simpa [mem_mask] using ha
      simp [ha, hm]

/-- **The write clause of `Cell.Trained` follows from its schedule clause.**
If the trace delivers the group mask and fires exactly when `stop g ≤ r`, then
`groupObserved g a r = groupWrites g (min r (stop g)) a` for all `r ≤ maxWrites + 1`,
for any initial gains, bias and dose. -/
theorem trained_observed (p : Cell) {g : Fin 2} (ne : (mask p g).Nonempty) (train : CellTrain)
    (sched : ∀ r, r ≤ p.maxWrites →
      (train g r).input = p.gate.groupMask g ∧ (train g r).fired = decide (p.stop g ≤ r)) :
    ∀ a r, r ≤ p.maxWrites + 1 →
      groupObserved train g a r = p.groupWrites g (min r (p.stop g)) a := by
  intro a r hr
  rw [observed_eq p g train (fun r hr => (sched r hr).1)
    (fun r hr => (sched r hr).2.trans (run_fires p ne hr).symm) a r hr, run_eq]

/-! ## The order theorem applied to one group -/

theorem occurs_iff {p : Cell} {K : Finset (Lesson (Fin 2))} {c : Fin 1} {T : Finset (Fin 2)} :
    (cellNet p).Occurs K c T ↔ T ∈ K ∧ T.Nonempty := by
  constructor
  · rintro ⟨w, L, -, hL, rfl, ne⟩
    rw [Subsingleton.elim c 0, pulsed_cellNet] at ne ⊢
    exact ⟨hL, ne⟩
  · rintro ⟨hT, ne⟩
    exact ⟨fun _ => 0, T, .zero, hT, by rw [Subsingleton.elim c 0, pulsed_cellNet], ne⟩

/-- A curriculum of pairwise disjoint pulsed sets has no competition. -/
theorem noCompetition_of_disjoint {p : Cell} {K : Finset (Lesson (Fin 2))}
    (dis : ∀ S ∈ K, ∀ T ∈ K, S ≠ T → Disjoint S T) : (cellNet p).NoCompetition K := by
  rintro c ⟨S, T, hS, hT, neq, nd⟩
  exact nd (dis S (occurs_iff.1 hS).1 T (occurs_iff.1 hT).1 neq)

/-- **Bridge, with offsets.** Every final of the one-cell network trained on the
group mask is the repo's `groupWrites g (stop g)`; no `Plain` hypothesis. -/
theorem final_is_stop (p : Cell) (g : Fin 2) {w : State (Fin 2)}
    (hw : (cellNet p).Reach {mask p g} w) (fin : (cellNet p).Final {mask p g} w) :
    w = p.groupWrites g (p.stop g) := by
  have nc : (cellNet p).NoCompetition {mask p g} := noCompetition_of_disjoint (by
    intro S hS T hT ne
    exact absurd ((Finset.mem_singleton.1 hS).trans (Finset.mem_singleton.1 hT).symm) ne)
  funext a
  obtain ⟨onS, offS⟩ := GNet.final_value nc hw fin a
  rw [groupWrites_eq]
  split_ifs with ha
  · rw [onS (mask p g) (occurs_iff.2 ⟨Finset.mem_singleton_self _, ⟨a, ha⟩⟩) ha,
      owner_cellNet, kStop_cellNet]
  · exact offS fun ⟨T, hT, aT⟩ => by
      rw [Finset.mem_singleton.1 (occurs_iff.1 hT).1] at aT; exact ha aT

/-! ## All groups of a cell -/

/-- The group masks that `Cell.Trained` delivers, as a curriculum. -/
def groupLessons (p : Cell) : Finset (Lesson (Fin 2)) :=
  (univ.filter fun g : Fin 2 => g.val < p.gate.groups).image (mask p)

theorem mem_groupLessons {p : Cell} {S : Lesson (Fin 2)} :
    S ∈ groupLessons p ↔ ∃ g : Fin 2, g.val < p.gate.groups ∧ mask p g = S := by
  simp [groupLessons]

/-- The masks of a gate, as a function of the gate alone. -/
def gateMask (G : Gate) (g : Fin 2) : Finset (Fin 2) := univ.filter fun a => G.groupMask g a = true

theorem mask_eq (p : Cell) (g : Fin 2) : mask p g = gateMask p.gate g := rfl

theorem gateMask_disjoint : ∀ (G : Gate) (g h : Fin 2), g.val < G.groups → h.val < G.groups →
    gateMask G g ≠ gateMask G h → Disjoint (gateMask G g) (gateMask G h) := by
  intro G; cases G <;> decide

theorem gateMask_nonempty : ∀ (G : Gate) (g : Fin 2), g.val < G.groups →
    (gateMask G g).Nonempty := by
  intro G g hg
  cases G <;> fin_cases g <;> simp_all [Gate.groups] <;> decide

/-- The two groups of an `either` gate are disjoint, `both` and `copy` have one
group: training a cell's groups has no competition, by construction. -/
theorem cell_noCompetition (p : Cell) : (cellNet p).NoCompetition (groupLessons p) := by
  apply noCompetition_of_disjoint
  intro S hS T hT ne
  obtain ⟨g, hg, rfl⟩ := mem_groupLessons.1 hS
  obtain ⟨h, hh, rfl⟩ := mem_groupLessons.1 hT
  exact gateMask_disjoint p.gate g h hg hh ne

theorem expected_of_mem (p : Cell) {g : Fin 2} (hg : g.val < p.gate.groups) {a : Fin 2}
    (ha : a ∈ mask p g) : p.expectedWrites a = p.stop g := by
  rw [mask_eq] at ha
  unfold Cell.expectedWrites Cell.groupWrites
  revert hg ha
  cases p.gate <;> fin_cases g <;> fin_cases a <;>
    simp [Gate.groups, Gate.groupMask, gateMask, MonotoneDNF.singleton, fullMask]

theorem expected_of_not_mem (p : Cell) {a : Fin 2}
    (h : ∀ g : Fin 2, g.val < p.gate.groups → a ∉ mask p g) : p.expectedWrites a = 0 := by
  simp only [mask_eq] at h
  unfold Cell.expectedWrites Cell.groupWrites
  revert h
  cases p.gate <;> fin_cases a <;>
    simp [Gate.groups, Gate.groupMask, gateMask, MonotoneDNF.singleton, fullMask, emptyMask]

/-- **Bridge for a whole cell, with offsets.** Training all groups of a cell, in
any interleaving, ends at `expectedWrites`: every reachable final of the group
curriculum is `expectedWrites`, and every fair order converges to it. -/
theorem cell_final_is_expected (p : Cell) {w : State (Fin 2)}
    (hw : (cellNet p).Reach (groupLessons p) w) (fin : (cellNet p).Final (groupLessons p) w) :
    w = p.expectedWrites := by
  funext a
  obtain ⟨onS, offS⟩ := GNet.final_value (cell_noCompetition p) hw fin a
  by_cases ex : ∃ g : Fin 2, g.val < p.gate.groups ∧ a ∈ mask p g
  · obtain ⟨g, hg, ha⟩ := ex
    have occ : (cellNet p).Occurs (groupLessons p) 0 (mask p g) :=
      occurs_iff.2 ⟨mem_groupLessons.2 ⟨g, hg, rfl⟩, gateMask_nonempty _ g hg⟩
    rw [onS _ occ ha, owner_cellNet, kStop_cellNet, expected_of_mem p hg ha]
  · rw [expected_of_not_mem p fun g hg ha => ex ⟨g, hg, ha⟩]
    exact offS fun ⟨T, hT, aT⟩ => by
      obtain ⟨g, hg, rfl⟩ := mem_groupLessons.1 (occurs_iff.1 hT).1
      exact ex ⟨g, hg, aT⟩

theorem cell_fair_run (p : Cell) (σ : OrderNecessity.Net.FairOrder (groupLessons p)) :
    ∃ m, ∀ i, m ≤ i → (cellNet p).run σ.lesson i = p.expectedWrites :=
  GNet.fair_run_converges_of (fun _ hw fin => cell_final_is_expected p hw fin) σ

/-! ## Nodes of a cascade

In `Cascade` training, a lesson replays the trained lower layers read-only and
writes only at the addressed node. The node's ports are pulsed by its inputs
`d.inputs (lower.predict (d.stimulus g))`, which `Node.Valid` pins to the group
mask. So the addressed cell sees exactly the curriculum `groupLessons`. -/

/-- The lessons a node sees: the inputs routed from its stimuli through the
frozen lower layers. -/
def nodeLessons {M N : ℕ} (d : Node M N) (predict : Pattern M → Pattern N) :
    Finset (Lesson (Fin 2)) :=
  (univ.filter fun g : Fin 2 => g.val < d.cell.gate.groups).image fun g =>
    univ.filter fun a => d.inputs (predict (d.stimulus g)) a = true

theorem node_lessons {M N : ℕ} {d : Node M N} {predict : Pattern M → Pattern N}
    (hd : d.Valid predict) : nodeLessons d predict = groupLessons d.cell := by
  unfold nodeLessons groupLessons
  apply Finset.image_congr
  intro g hg
  have := hd.2.2 g (Finset.mem_filter.1 hg).2
  simp [mask, this]

/-- **Cascade calendars have no competition at the addressed node.** For each
node of a valid cascade, training on the lessons its frozen lower layers deliver
has no competition, every final is `expectedWrites`, and every fair order
reaches it. -/
theorem cascade_node_final {M L N B : ℕ} {lower : Cascade M L N} {timing}
    {nodes : Fin B → Node M N} (hc : (Cascade.layer lower timing nodes).Valid) (i : Fin B) :
    (cellNet (nodes i).cell).NoCompetition (nodeLessons (nodes i) lower.predict) ∧
    (∀ w, (cellNet (nodes i).cell).Reach (nodeLessons (nodes i) lower.predict) w →
      (cellNet (nodes i).cell).Final (nodeLessons (nodes i) lower.predict) w →
      w = (nodes i).cell.expectedWrites) ∧
    ∀ σ : OrderNecessity.Net.FairOrder (nodeLessons (nodes i) lower.predict),
      ∃ m, ∀ j, m ≤ j → (cellNet (nodes i).cell).run σ.lesson j = (nodes i).cell.expectedWrites := by
  have e := node_lessons (hc.2.2 i)
  rw [e]
  exact ⟨cell_noCompetition _, fun w hw fin => cell_final_is_expected _ hw fin,
    cell_fair_run _⟩

end OrderNecessity.BridgeOffsets
