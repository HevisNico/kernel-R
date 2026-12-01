import LayeredMonotoneTarget
import MarginWindow

/-! Bridge from the phase window to `Cell.Valid` of
`research/learned-coincidence/LayeredMonotoneTarget.lean`, for the gates
`copy`, `both` and `either`. -/
namespace LearnedCoincidence.MarginTrim

open LearnedCoincidence.Layered

/-! ## The stop computed by `Cell.stop` is the least reaching write -/

theorem findRange_spec (P : Nat → Bool) (m : Nat) :
    ((List.range m).find? P).getD m ≤ m ∧
    (((List.range m).find? P).getD m < m → P (((List.range m).find? P).getD m) = true) ∧
    ∀ k, k < ((List.range m).find? P).getD m → P k = false := by
  induction m with
  | zero => simp
  | succ m ih =>
    rw [List.range_succ, List.find?_append]
    cases h : (List.range m).find? P with
    | some r =>
      have hr : r < m := List.mem_range.1 (List.mem_of_find?_eq_some h)
      have hp : P r = true := List.find?_some h
      simp only [h, Option.getD_some] at ih
      simp only [Option.some_or, Option.getD_some]
      exact ⟨by omega, fun _ => hp, ih.2.2⟩
    | none =>
      have hall : ∀ k, k < m → P k = false := by
        intro k hk
        have := List.find?_eq_none.1 h k (List.mem_range.2 hk)
        simpa using this
      simp only [Option.none_or, List.find?_cons, List.find?_nil]
      cases hm : P m with
      | true =>
        simp only [Option.getD_some]
        exact ⟨by omega, fun _ => hm, hall⟩
      | false =>
        simp only [Option.getD_none]
        refine ⟨Nat.le_refl _, fun h => absurd h (Nat.lt_irrefl _), fun k hk => ?_⟩
        by_cases hkm : k < m
        · exact hall k hkm
        · have : k = m := by omega
          subst this; exact hm

theorem cell_stop_spec (p : Cell) (g : Fin 2) :
    p.stop g ≤ p.maxWrites + 1 ∧
    (p.stop g ≤ p.maxWrites → p.threshold ≤ p.groupScore g (p.stop g)) ∧
    ∀ k, k < p.stop g → p.groupScore g k < p.threshold := by
  have h := findRange_spec (fun k => decide (p.threshold ≤ p.groupScore g k)) (p.maxWrites + 1)
  unfold Cell.stop
  refine ⟨h.1, fun hm => ?_, fun k hk => ?_⟩
  · have := h.2.1 (by omega)
    simpa using this
  · have := h.2.2 k hk
    simpa using this

/-! ## Affine scores -/

/-- Number of ports in a group's mask for the gates studied here. -/
def gatePorts : Gate → Nat
  | .copy => 1
  | .both => 2
  | .either => 1
  | _ => 0

/-- Score added by one write to a group: dose times the number of ports. -/
def cellStep (p : Cell) : Nat := p.dose * gatePorts p.gate

/-- A gate of campaign v6. -/
def Studied (gt : Gate) : Prop := gt = .copy ∨ gt = .both ∨ gt = .either

theorem cell_groupScore_affine (p : Cell) (hgate : Studied p.gate) (g : Fin 2)
    (hg : g.val < p.gate.groups) (k : Nat) :
    p.groupScore g k = p.groupScore g 0 + cellStep p * k := by
  rcases g with ⟨_ | _ | _, hg2⟩
  · rcases hgate with h | h | h <;>
      simp [Cell.groupScore, Cell.score, Cell.groupWrites, Cell.gain, cellStep, gatePorts,
        Gate.groupMask, MonotoneDNF.singleton, fullMask, h, Nat.mul_assoc, Nat.two_mul,
        Nat.mul_add] <;> omega
  · rcases hgate with h | h | h <;>
      simp [Gate.groups, h] at hg
    simp [Cell.groupScore, Cell.score, Cell.groupWrites, Cell.gain, cellStep, gatePorts,
      Gate.groupMask, MonotoneDNF.singleton, h]
    omega
  · omega

/-- The phase of a group: threshold minus the score one write before the stop. -/
def cellPhase (p : Cell) (g : Fin 2) : Nat := p.threshold - p.groupScore g (p.stop g - 1)

theorem cell_firstReach (p : Cell) (hgate : Studied p.gate) (g : Fin 2)
    (hg : g.val < p.gate.groups) (hm : p.stop g ≤ p.maxWrites) :
    IsFirstReach (p.groupScore g 0) (cellStep p) p.threshold (p.stop g) ∧
    cellPhase p g = phaseAt (p.groupScore g 0) (cellStep p) p.threshold (p.stop g) := by
  have hs := cell_stop_spec p g
  have ha := cell_groupScore_affine p hgate g hg
  refine ⟨⟨?_, fun k hk => ?_⟩, ?_⟩
  · rw [← ha]; exact hs.2.1 hm
  · rw [← ha]; exact hs.2.2 k hk
  · unfold cellPhase phaseAt; rw [ha]

/-- **Item 4, per group.** For a studied gate and a group with
`0 < stop ≤ maxWrites`, the two training clauses of `Cell.Valid` hold iff
the phase window holds with the training error. -/
theorem cell_train_iff_window (p : Cell) (hgate : Studied p.gate) (g : Fin 2)
    (hg : g.val < p.gate.groups) (h0 : 0 < p.stop g) (hm : p.stop g ≤ p.maxWrites) (E : Nat) :
    ((∀ k, k < p.stop g → p.groupScore g k + E < p.threshold) ∧
      p.threshold + E ≤ p.groupScore g (p.stop g)) ↔ Window (cellStep p) E (cellPhase p g) := by
  have ⟨hf, hp⟩ := cell_firstReach p hgate g hg hm
  have ha := cell_groupScore_affine p hgate g hg
  rw [hp, ← trainClauses_iff_window _ _ _ _ _ h0 hf]
  unfold TrainClauses
  constructor
  · intro ⟨h1, h2⟩
    refine ⟨fun k hk => ?_, ?_⟩
    · have := h1 k hk; rw [ha k] at this; exact this
    · rw [ha (p.stop g)] at h2; exact h2
  · intro ⟨h1, h2⟩
    refine ⟨fun k hk => ?_, ?_⟩
    · rw [ha k]; exact h1 k hk
    · rw [ha (p.stop g)]; exact h2

/-- The anchor clause at the stop is the upper half of the window. -/
theorem cell_anchor_iff (p : Cell) (hgate : Studied p.gate) (g : Fin 2)
    (hg : g.val < p.gate.groups) (h0 : 0 < p.stop g) (hm : p.stop g ≤ p.maxWrites) (E : Nat) :
    p.threshold + E ≤ p.groupScore g (p.stop g) ↔ cellPhase p g + E ≤ cellStep p := by
  have ⟨hf, hp⟩ := cell_firstReach p hgate g hg hm
  have ⟨hlo, hhi⟩ := (isFirstReach_iff _ _ _ _ h0).1 hf
  have hs := mul_pred_add (cellStep p) (p.stop g) h0
  rw [hp, cell_groupScore_affine p hgate g hg]
  unfold phaseAt
  omega

/-! ## Item 4, gate by gate -/

theorem forall_lt_one (P : Fin 2 → Prop) : (∀ g : Fin 2, g.val < 1 → P g) ↔ P 0 := by
  constructor
  · intro h; exact h 0 (by decide)
  · intro h g hg
    have : g = 0 := Fin.ext (by omega)
    subst this; exact h

theorem forall_lt_two (P : Fin 2 → Prop) : (∀ g : Fin 2, g.val < 2 → P g) ↔ P 0 ∧ P 1 := by
  constructor
  · intro h; exact ⟨h 0 (by decide), h 1 (by decide)⟩
  · intro ⟨h0, h1⟩ g _
    rcases g with ⟨_ | _ | _, hg⟩
    · exact h0
    · exact h1
    · omega

/-- Pattern with a single port set. -/
abbrev one (a : Fin 2) : Pattern 2 := MonotoneDNF.singleton a

/-- **Copy.** `Cell.Valid` is equivalent to: positive dose; for the single
group, `0 < stop ≤ maxWrites` and the window with the training error; the
anchor half-window `φ + testError ≤ dose`; the rail clause (unchanged); and
the silent mask `{1}` (the unused port), which the window does not imply:
`help + initialGain 1 + testError < threshold`. -/
theorem cell_valid_copy_iff (p : Cell) (hgate : p.gate = .copy) :
    p.Valid ↔
      0 < p.dose ∧ (0 < p.stop 0 ∧ p.stop 0 ≤ p.maxWrites) ∧
      Window p.dose p.trainError (cellPhase p 0) ∧ cellPhase p 0 + p.testError ≤ p.dose ∧
      (∀ a, p.gain p.expectedWrites a < p.rail) ∧
      p.help + p.initialGain 1 + p.testError < p.threshold := by
  have hst : Studied p.gate := Or.inl hgate
  have hstep : cellStep p = p.dose := by simp [cellStep, hgate, gatePorts]
  have hg0 : (0 : Fin 2).val < p.gate.groups := by simp [hgate, Gate.groups]
  have hw0 : p.expectedWrites 0 = p.stop 0 := by
    simp [Cell.expectedWrites, hgate, Gate.groups, Cell.groupWrites, Gate.groupMask,
      MonotoneDNF.singleton]
  have hw1 : p.expectedWrites 1 = 0 := by
    simp [Cell.expectedWrites, hgate, Gate.groups, Cell.groupWrites, Gate.groupMask,
      MonotoneDNF.singleton]
  have hanc : p.score p.expectedWrites (one 0) = p.groupScore 0 (p.stop 0) := by
    simp [Cell.score, Cell.groupScore, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
      MonotoneDNF.singleton, hw0]
  unfold Cell.Valid
  simp only [hgate, Gate.groups, Gate.anchors, List.mem_singleton, forall_eq]
  rw [forall_lt_one, ← hstep]
  constructor
  · intro ⟨hd, ⟨⟨h0, hm⟩, htr, htt⟩, hrail, hsil, ha⟩
    refine ⟨hd, ⟨h0, hm⟩, (cell_train_iff_window p hst 0 hg0 h0 hm _).1 ⟨htr, htt⟩,
      (cell_anchor_iff p hst 0 hg0 h0 hm _).1 (hanc ▸ ha), hrail, ?_⟩
    have := hsil (one 1) (by decide)
    simpa [Cell.score, Cell.gain, hw1, MonotoneDNF.singleton] using this
  · intro ⟨hd, ⟨h0, hm⟩, hwin, hta, hrail, hsil⟩
    have ⟨htr, htt⟩ := (cell_train_iff_window p hst 0 hg0 h0 hm _).2 hwin
    refine ⟨hd, ⟨⟨h0, hm⟩, htr, htt⟩, hrail, fun x hx => ?_,
      hanc ▸ (cell_anchor_iff p hst 0 hg0 h0 hm _).2 hta⟩
    simp only [Gate.eval] at hx
    cases h1 : x 1 <;> simp [Cell.score, Cell.gain, hx, h1, hw1] <;> omega

/-- **Both.** `Cell.Valid` is equivalent to: positive dose; for the single
group (mask `{0, 1}`, step `2·dose`), `0 < stop ≤ maxWrites` and the window
with the training error; the anchor half-window `φ + testError ≤ 2·dose`;
the rail clause; and the two single-port silent masks, which the window does
not imply: `help + gain_a + testError < threshold` with
`gain_a = initialGain a + dose·stop`, for `a = 0, 1`. -/
theorem cell_valid_both_iff (p : Cell) (hgate : p.gate = .both) :
    p.Valid ↔
      0 < p.dose ∧ (0 < p.stop 0 ∧ p.stop 0 ≤ p.maxWrites) ∧
      Window (2 * p.dose) p.trainError (cellPhase p 0) ∧ cellPhase p 0 + p.testError ≤ 2 * p.dose ∧
      (∀ a, p.gain p.expectedWrites a < p.rail) ∧
      ∀ a, p.help + (p.initialGain a + p.dose * p.stop 0) + p.testError < p.threshold := by
  have hst : Studied p.gate := Or.inr (Or.inl hgate)
  have hstep : cellStep p = 2 * p.dose := by simp [cellStep, hgate, gatePorts, Nat.mul_comm]
  have hg0 : (0 : Fin 2).val < p.gate.groups := by simp [hgate, Gate.groups]
  have hw : ∀ a, p.expectedWrites a = p.stop 0 := by
    intro a
    simp [Cell.expectedWrites, hgate, Gate.groups, Cell.groupWrites, Gate.groupMask, fullMask]
  have hanc : p.score p.expectedWrites fullMask = p.groupScore 0 (p.stop 0) := by
    simp [Cell.score, Cell.groupScore, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
      fullMask, hw]
  unfold Cell.Valid
  simp only [hgate, Gate.groups, Gate.anchors, List.mem_singleton, forall_eq]
  rw [forall_lt_one, ← hstep]
  constructor
  · intro ⟨hd, ⟨⟨h0, hm⟩, htr, htt⟩, hrail, hsil, ha⟩
    refine ⟨hd, ⟨h0, hm⟩, (cell_train_iff_window p hst 0 hg0 h0 hm _).1 ⟨htr, htt⟩,
      (cell_anchor_iff p hst 0 hg0 h0 hm _).1 (hanc ▸ ha), hrail, fun a => ?_⟩
    rcases a with ⟨_ | _ | _, ha2⟩
    · have := hsil (one 0) (by decide)
      simpa [Cell.score, Cell.gain, hw, MonotoneDNF.singleton] using this
    · have := hsil (one 1) (by decide)
      simpa [Cell.score, Cell.gain, hw, MonotoneDNF.singleton] using this
    · omega
  · intro ⟨hd, ⟨h0, hm⟩, hwin, hta, hrail, hsil⟩
    have ⟨htr, htt⟩ := (cell_train_iff_window p hst 0 hg0 h0 hm _).2 hwin
    refine ⟨hd, ⟨⟨h0, hm⟩, htr, htt⟩, hrail, fun x hx => ?_,
      hanc ▸ (cell_anchor_iff p hst 0 hg0 h0 hm _).2 hta⟩
    have s0 := hsil 0
    have s1 := hsil 1
    simp only [Gate.eval] at hx
    cases h0' : x 0 <;> cases h1 : x 1 <;> simp [Cell.score, Cell.gain, h0', h1, hw] at hx ⊢ <;>
      omega

/-- **Either.** `Cell.Valid` is equivalent to: positive dose; for each of the
two groups (masks `{0}` and `{1}`, step `dose`), `0 < stop ≤ maxWrites`, the
window with the training error and the anchor half-window with the test
error; the rail clause; and the empty silent mask, which the windows do not
imply: `help + testError < threshold`. -/
theorem cell_valid_either_iff (p : Cell) (hgate : p.gate = .either) :
    p.Valid ↔
      0 < p.dose ∧
      (∀ g : Fin 2, (0 < p.stop g ∧ p.stop g ≤ p.maxWrites) ∧
        Window p.dose p.trainError (cellPhase p g) ∧ cellPhase p g + p.testError ≤ p.dose) ∧
      (∀ a, p.gain p.expectedWrites a < p.rail) ∧
      p.help + p.testError < p.threshold := by
  have hst : Studied p.gate := Or.inr (Or.inr hgate)
  have hstep : cellStep p = p.dose := by simp [cellStep, hgate, gatePorts]
  have hg : ∀ g : Fin 2, g.val < p.gate.groups := fun g => by
    rw [hgate]; exact g.isLt
  have hw : ∀ g : Fin 2, p.expectedWrites g = p.stop g := by
    intro g
    rcases g with ⟨_ | _ | _, hg2⟩
    · simp [Cell.expectedWrites, hgate, Gate.groups, Cell.groupWrites, Gate.groupMask,
        MonotoneDNF.singleton]
    · simp [Cell.expectedWrites, hgate, Gate.groups, Cell.groupWrites, Gate.groupMask,
        MonotoneDNF.singleton]
    · omega
  have hanc : ∀ g : Fin 2, p.score p.expectedWrites (one g) = p.groupScore g (p.stop g) := by
    intro g
    rcases g with ⟨_ | _ | _, hg2⟩
    · simp [Cell.score, Cell.groupScore, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
        MonotoneDNF.singleton, hw]
    · have := hw 1
      simp [Cell.score, Cell.groupScore, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
        MonotoneDNF.singleton] at this ⊢
      simp [this]
    · omega
  have hmem : ∀ y, y ∈ [one 0, one 1] ↔ y = one 0 ∨ y = one 1 := by simp
  unfold Cell.Valid
  simp only [hgate, Gate.groups, Gate.anchors]
  rw [forall_lt_two, ← hstep]
  constructor
  · intro ⟨hd, ⟨hg0, hg1⟩, hrail, hsil, ha⟩
    have side : ∀ g : Fin 2,
        ((0 < p.stop g ∧ p.stop g ≤ p.maxWrites) ∧
          (∀ k, k < p.stop g → p.groupScore g k + p.trainError < p.threshold) ∧
          p.threshold + p.trainError ≤ p.groupScore g (p.stop g)) →
        p.threshold + p.testError ≤ p.score p.expectedWrites (one g) →
        (0 < p.stop g ∧ p.stop g ≤ p.maxWrites) ∧
          Window (cellStep p) p.trainError (cellPhase p g) ∧ cellPhase p g + p.testError ≤ cellStep p := by
      intro g ⟨⟨h0, hm⟩, htr, htt⟩ hag
      exact ⟨⟨h0, hm⟩, (cell_train_iff_window p hst g (hg g) h0 hm _).1 ⟨htr, htt⟩,
        (cell_anchor_iff p hst g (hg g) h0 hm _).1 (hanc g ▸ hag)⟩
    refine ⟨hd, fun g => ?_, hrail, ?_⟩
    · rcases g with ⟨_ | _ | _, hg2⟩
      · exact side 0 hg0 (ha _ ((hmem _).2 (Or.inl rfl)))
      · exact side 1 hg1 (ha _ ((hmem _).2 (Or.inr rfl)))
      · omega
    · have := hsil emptyMask (by decide)
      simpa [Cell.score, emptyMask] using this
  · intro ⟨hd, hgr, hrail, hsil⟩
    have side : ∀ g : Fin 2,
        (0 < p.stop g ∧ p.stop g ≤ p.maxWrites) ∧
          (∀ k, k < p.stop g → p.groupScore g k + p.trainError < p.threshold) ∧
          p.threshold + p.trainError ≤ p.groupScore g (p.stop g) := by
      intro g
      have ⟨⟨h0, hm⟩, hwin, _⟩ := hgr g
      exact ⟨⟨h0, hm⟩, (cell_train_iff_window p hst g (hg g) h0 hm _).2 hwin⟩
    refine ⟨hd, ⟨side 0, side 1⟩, hrail, fun x hx => ?_, fun y hy => ?_⟩
    · simp only [Gate.eval] at hx
      cases h0 : x 0 <;> cases h1 : x 1 <;> simp [Cell.score, h0, h1] at hx ⊢
      exact hsil
    · have anc : ∀ g : Fin 2, p.threshold + p.testError ≤ p.score p.expectedWrites (one g) :=
        fun g => by
          have ⟨⟨h0, hm⟩, _, hta⟩ := hgr g
          exact hanc g ▸ (cell_anchor_iff p hst g (hg g) h0 hm _).2 hta
      rcases (hmem y).1 hy with rfl | rfl
      · exact anc 0
      · exact anc 1

end LearnedCoincidence.MarginTrim
