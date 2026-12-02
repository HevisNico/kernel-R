import SelfTrimCell

/-! Rounding rules for tiny trims in the guarded model, and the choice of the
target under the `maxWrites` limit.

The circuit cannot write a fractional dose below a minimum `τ` (for example
`τ = k_min · D`). The computed shift `t = selfShift ĉ D T` is replaced by a
write `w` that is either `0` or at least `τ`:

- skip rule: `w = 0` when `t < τ` (no write);
- raise rule: `w = τ` when `0 < t < τ` (the target is moved down);
- nearest rule: when `t < τ`, `w = 0` if `2t ≤ τ` and `w = τ` otherwise. -/
namespace LearnedCoincidence.SelfTrim

open LearnedCoincidence.Layered LearnedCoincidence.MarginTrim

/-! ## Phase after a write that differs from the computed shift -/

/-- A smaller write raises the phase by the difference. -/
theorem phaseOf_write_le (s D thr t w φ : Nat) (ht : s + t < thr) (hw : w ≤ t)
    (hp : phaseOf (s + t) D thr = φ) (hφ : φ + (t - w) ≤ D) :
    phaseOf (s + w) D thr = φ + (t - w) := by
  unfold phaseOf at *
  have hdm := Nat.div_add_mod (thr - (s + t) - 1) D
  have e : thr - (s + w) - 1 =
      ((thr - (s + t) - 1) % D + (t - w)) + D * ((thr - (s + t) - 1) / D) := by omega
  rw [e, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt (by omega)]
  omega

/-- A larger write lowers the phase by the difference. -/
theorem phaseOf_write_ge (s D thr t w φ : Nat) (hD : 0 < D) (ht : s + t < thr)
    (htw : t ≤ w) (hp : phaseOf (s + t) D thr = φ) (hφ : w - t < φ) :
    phaseOf (s + w) D thr = φ - (w - t) := by
  unfold phaseOf at *
  have hdm := Nat.div_add_mod (thr - (s + t) - 1) D
  have hlt := Nat.mod_lt (thr - (s + t) - 1) hD
  have e : thr - (s + w) - 1 =
      ((thr - (s + t) - 1) % D - (w - t)) + D * ((thr - (s + t) - 1) / D) := by omega
  rw [e, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt (by omega)]
  omega

/-- The self-trimmed phase through `phaseOf`. -/
theorem selfPhaseOf (s0 D thr chat T ε : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε) (hT1 : ε < T) (hT2 : T + ε ≤ D) :
    phaseOf (s0 + selfShift chat D T) D thr = T + (thr - s0) - chat := by
  have ⟨_, hn, hf, hp, _⟩ := self_trim_spec s0 D thr chat T ε hD hroom hm1 hm2 hT1 hT2
  rw [← phaseAt_eq_phaseOf _ _ _ _ hD hn hf, hp]

/-- **Any write rule.** If the actual write `w < D` is at most `α` below or at
most `β` above the computed shift `t`, and `ε + β < T`, `T + ε + α ≤ D`, the
phase lies in `[T - ε - β, T + ε + α]`. -/
theorem rule_phase (s0 D thr chat T ε w α β : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε) (hT1 : ε + β < T)
    (hT2 : T + ε + α ≤ D)
    (hw : (w ≤ selfShift chat D T ∧ selfShift chat D T - w ≤ α) ∨
      (selfShift chat D T ≤ w ∧ w - selfShift chat D T ≤ β)) :
    T ≤ phaseOf (s0 + w) D thr + ε + β ∧ phaseOf (s0 + w) D thr ≤ T + ε + α := by
  have ⟨ht, _⟩ := self_trim_spec s0 D thr chat T ε hD hroom hm1 hm2 (by omega) (by omega)
  have hp := selfPhaseOf s0 D thr chat T ε hD hroom hm1 hm2 (by omega) (by omega)
  rcases hw with ⟨h1, h2⟩ | ⟨h1, h2⟩
  · rw [phaseOf_write_le _ _ _ _ _ _ (by omega) h1 hp (by omega)]; omega
  · rw [phaseOf_write_ge _ _ _ _ _ _ hD (by omega) h1 hp (by omega)]; omega

/-- **Any write rule, room (sufficient).** Window and anchor hold for every
measurement within `ε` when `trainError + ε + β < T` and
`T + ε + α + max(trainError, testError) ≤ D`. -/
theorem rule_room (s0 D thr chat T ε w α β trE teE : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε)
    (hw : (w ≤ selfShift chat D T ∧ selfShift chat D T - w ≤ α) ∨
      (selfShift chat D T ≤ w ∧ w - selfShift chat D T ≤ β))
    (htr : trE + ε + β < T) (hte : T + ε + α + max trE teE ≤ D) :
    MarginTrim.Window D trE (phaseOf (s0 + w) D thr) ∧ phaseOf (s0 + w) D thr + teE ≤ D := by
  have := rule_phase s0 D thr chat T ε w α β hD hroom hm1 hm2 (by omega) (by omega) hw
  unfold MarginTrim.Window; omega

/-! ## The three rules -/

/-- Skip rule: no write when the computed shift is below `τ`. -/
def skipShift (chat D T τ : Nat) : Nat :=
  if selfShift chat D T < τ then 0 else selfShift chat D T

/-- Raise rule: write `τ` when the computed shift is positive and below `τ`. -/
def raiseShift (chat D T τ : Nat) : Nat :=
  if 0 < selfShift chat D T ∧ selfShift chat D T < τ then τ else selfShift chat D T

/-- Nearest rule: below `τ`, write `0` or `τ`, whichever is nearer. -/
def nearShift (chat D T τ : Nat) : Nat :=
  if selfShift chat D T < τ then (if 2 * selfShift chat D T ≤ τ then 0 else τ)
  else selfShift chat D T

/-- Every rule writes nothing or at least `τ`. -/
theorem rules_no_tiny (chat D T τ : Nat) :
    (skipShift chat D T τ = 0 ∨ τ ≤ skipShift chat D T τ) ∧
    (raiseShift chat D T τ = 0 ∨ τ ≤ raiseShift chat D T τ) ∧
    (nearShift chat D T τ = 0 ∨ τ ≤ nearShift chat D T τ) := by
  unfold skipShift raiseShift nearShift
  refine ⟨?_, ?_, ?_⟩ <;> split <;> (try split) <;> omega

theorem skip_bound (chat D T τ : Nat) :
    (skipShift chat D T τ ≤ selfShift chat D T ∧
      selfShift chat D T - skipShift chat D T τ ≤ τ - 1) ∨
    (selfShift chat D T ≤ skipShift chat D T τ ∧
      skipShift chat D T τ - selfShift chat D T ≤ 0) := by
  unfold skipShift; split <;> omega

theorem raise_bound (chat D T τ : Nat) :
    (raiseShift chat D T τ ≤ selfShift chat D T ∧
      selfShift chat D T - raiseShift chat D T τ ≤ 0) ∨
    (selfShift chat D T ≤ raiseShift chat D T τ ∧
      raiseShift chat D T τ - selfShift chat D T ≤ τ - 1) := by
  unfold raiseShift; split <;> omega

theorem near_bound (chat D T τ : Nat) :
    (nearShift chat D T τ ≤ selfShift chat D T ∧
      selfShift chat D T - nearShift chat D T τ ≤ τ / 2) ∨
    (selfShift chat D T ≤ nearShift chat D T τ ∧
      nearShift chat D T τ - selfShift chat D T ≤ τ / 2) := by
  unfold nearShift; split <;> (try split) <;> omega

/-- **Skip rule, phase.** With `T + ε + (τ - 1) ≤ D`, the phase lies in
`[T - ε, T + ε + (τ - 1)]`: `δ = ε + τ - 1`, upward only. -/
theorem skip_phase (s0 D thr chat T ε τ : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε) (hT1 : ε < T)
    (hT2 : T + ε + (τ - 1) ≤ D) :
    T ≤ phaseOf (s0 + skipShift chat D T τ) D thr + ε ∧
    phaseOf (s0 + skipShift chat D T τ) D thr ≤ T + ε + (τ - 1) := by
  have ⟨ht, _⟩ := self_trim_spec s0 D thr chat T ε hD hroom hm1 hm2 hT1 (by omega)
  have := rule_phase s0 D thr chat T ε _ (τ - 1) 0 hD hroom hm1 hm2 (by omega) hT2
    (skip_bound chat D T τ)
  omega

/-- **Raise rule, phase.** With `ε + (τ - 1) < T`, the phase lies in
`[T - ε - (τ - 1), T + ε]`: `δ = ε + τ - 1`, downward only. -/
theorem raise_phase (s0 D thr chat T ε τ : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε)
    (hT1 : ε + (τ - 1) < T) (hT2 : T + ε ≤ D) :
    T ≤ phaseOf (s0 + raiseShift chat D T τ) D thr + ε + (τ - 1) ∧
    phaseOf (s0 + raiseShift chat D T τ) D thr ≤ T + ε := by
  have ⟨ht, _⟩ := self_trim_spec s0 D thr chat T ε hD hroom hm1 hm2 (by omega) hT2
  have := rule_phase s0 D thr chat T ε _ 0 (τ - 1) hD hroom hm1 hm2 hT1 (by omega)
    (raise_bound chat D T τ)
  omega

/-- **Nearest rule, phase.** With `ε + τ/2 < T` and
`T + ε + τ/2 ≤ D`, the phase lies within `ε + ⌊τ/2⌋` of `T`. -/
theorem near_phase (s0 D thr chat T ε τ : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε)
    (hT1 : ε + τ / 2 < T) (hT2 : T + ε + τ / 2 ≤ D) :
    T ≤ phaseOf (s0 + nearShift chat D T τ) D thr + ε + τ / 2 ∧
    phaseOf (s0 + nearShift chat D T τ) D thr ≤ T + ε + τ / 2 := by
  have ⟨ht, _⟩ := self_trim_spec s0 D thr chat T ε hD hroom hm1 hm2 (by omega) (by omega)
  exact rule_phase s0 D thr chat T ε _ (τ / 2) (τ / 2) hD hroom hm1 hm2 hT1 hT2
    (near_bound chat D T τ)

/-! ## Skip rule: exact room requirement -/

/-- The phase after the skip rule. -/
def skipPhase (s0 D thr chat T τ : Nat) : Nat := phaseOf (s0 + skipShift chat D T τ) D thr

/-- The skip rule realises the top of its band: crossing `D + T + ε + (τ - 1)`,
measurement `ĉ = c - ε`. -/
theorem skip_top (D thr T ε τ : Nat) (hD : 0 < D) (hτ : 1 ≤ τ) (hT1 : ε < T)
    (hT2 : T + ε + (τ - 1) ≤ D) (hthr : 2 * D ≤ thr) :
    skipPhase (thr - (D + T + ε + (τ - 1))) D thr (D + T + (τ - 1)) T τ = T + ε + (τ - 1) := by
  have hs : thr - (thr - (D + T + ε + (τ - 1))) = D + T + ε + (τ - 1) := by omega
  have hsh : selfShift (D + T + (τ - 1)) D T = τ - 1 := by
    unfold selfShift
    rw [show D + T + (τ - 1) - T = (τ - 1) + D * 1 by omega, Nat.add_mul_mod_self_left,
      Nat.mod_eq_of_lt (by omega)]
  have hp := selfPhaseOf (thr - (D + T + ε + (τ - 1))) D thr (D + T + (τ - 1)) T ε hD
    (by omega) (by omega) (by omega) hT1 (by omega)
  rw [hs, hsh] at hp
  unfold skipPhase skipShift
  rw [hsh]
  simp only [show τ - 1 < τ by omega, ↓reduceIte]
  rw [phaseOf_write_le _ D thr (τ - 1) 0 _ (by omega) (Nat.zero_le _) hp (by omega)]
  omega

/-- The skip rule realises the bottom of its band: crossing `D + T - ε`,
measurement `ĉ = c + ε` (computed shift `0`). -/
theorem skip_bottom (D thr T ε τ : Nat) (hD : 0 < D) (hT1 : ε < T) (hT2 : T + ε ≤ D)
    (hthr : 2 * D ≤ thr) :
    skipPhase (thr - (D + T - ε)) D thr (D + T) T τ = T - ε := by
  have hs : thr - (thr - (D + T - ε)) = D + T - ε := by omega
  have hsh : selfShift (D + T) D T = 0 := by
    unfold selfShift; rw [show D + T - T = 0 + D * 1 by omega, Nat.add_mul_mod_self_left]; rfl
  have hp := selfPhaseOf (thr - (D + T - ε)) D thr (D + T) T ε hD (by omega) (by omega)
    (by omega) hT1 hT2
  rw [hs, hsh, Nat.add_zero] at hp
  unfold skipPhase skipShift
  rw [hsh]
  split <;> simp only [Nat.add_zero] <;> omega

/-- **Skip rule, exact room requirement.** Over every start at least one step
below the threshold and every measurement within `ε`, the skip rule leaves
the window (training error) and the anchor half-window (test error) iff
`trainError + ε < T` and `T + ε + (τ - 1) + max(trainError, testError) ≤ D`.
For equal errors `E` and the best target `E + 1 + ε` this is
`2(E + ε) + τ ≤ D`, that is `2(E + ε) + (τ - 1) < D`. -/
theorem skip_room_iff (D thr T ε τ trE teE : Nat) (hD : 0 < D) (hτ : 1 ≤ τ) (hT1 : ε < T)
    (hT2 : T + ε + (τ - 1) ≤ D) (hthr : 2 * D ≤ thr) :
    (∀ s0 chat, s0 + D ≤ thr → chat ≤ thr - s0 + ε → thr - s0 ≤ chat + ε →
      MarginTrim.Window D trE (skipPhase s0 D thr chat T τ) ∧
        skipPhase s0 D thr chat T τ + teE ≤ D) ↔
    trE + ε < T ∧ T + ε + (τ - 1) + max trE teE ≤ D := by
  constructor
  · intro h
    have top := h (thr - (D + T + ε + (τ - 1))) (D + T + (τ - 1)) (by omega) (by omega) (by omega)
    have bot := h (thr - (D + T - ε)) (D + T) (by omega) (by omega) (by omega)
    rw [skip_top D thr T ε τ hD hτ hT1 hT2 hthr] at top
    rw [skip_bottom D thr T ε τ hD hT1 (by omega) hthr] at bot
    unfold MarginTrim.Window at top bot
    omega
  · intro ⟨h1, h2⟩ s0 chat hr hm1 hm2
    have := skip_phase s0 D thr chat T ε τ hD hr hm1 hm2 hT1 hT2
    unfold skipPhase MarginTrim.Window; omega

/-- **Skip rule, copy cell (sufficient).** The copy cell trimmed by the skip
rule is valid when `trainError + ε < T`,
`T + ε + (τ - 1) + max(trainError, testError) ≤ dose`, and the side
conditions hold at the actual stop `n` (new stop, rail, unused-port silent
clause). -/
theorem skip_copy_valid (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose) (chat T ε τ : Nat)
    (hroom : p.help + p.initialGain 0 + p.dose ≤ p.threshold)
    (hm1 : chat ≤ copyCrossing p + ε) (hm2 : copyCrossing p ≤ chat + ε)
    (htr : p.trainError + ε < T) (hte : T + ε + (τ - 1) + max p.trainError p.testError ≤ p.dose)
    (hmax : (p.threshold - (p.help + p.initialGain 0 + skipShift chat p.dose T τ) - 1) / p.dose + 1
      ≤ p.maxWrites)
    (hrail : p.initialGain 0 + skipShift chat p.dose T τ + p.dose *
      ((p.threshold - (p.help + p.initialGain 0 + skipShift chat p.dose T τ) - 1) / p.dose + 1)
        < p.rail ∧ p.initialGain 1 < p.rail)
    (hsil : p.help + p.initialGain 1 + p.testError < p.threshold) :
    (trimCell p (copyTrim (skipShift chat p.dose T τ))).Valid := by
  unfold copyCrossing at hm1 hm2
  have ⟨ht, _⟩ := self_trim_spec _ p.dose p.threshold chat T ε hd hroom hm1 hm2 (by omega)
    (by omega)
  have hw : skipShift chat p.dose T τ < p.dose := by unfold skipShift; split <;> omega
  have ph := skip_phase _ p.dose p.threshold chat T ε τ hd hroom hm1 hm2 (by omega) (by omega)
  have ⟨hn, hf, hp⟩ := phaseOf_spec (p.help + p.initialGain 0 + skipShift chat p.dose T τ)
    p.dose p.threshold hd (by omega)
  rw [trimmed_copy_valid_iff p hgate hd _ _ _ hn hf hp]
  unfold MarginTrim.Window
  refine ⟨hmax, ⟨by omega, by omega⟩, by omega, hrail, hsil⟩

/-! ## Skip rule: counting corollary -/

/-- A self-trimmed group with a minimum write `τ`. -/
structure SkipGroup extends TrimGroup where
  tau : Nat

/-- Every group has room after the skip rule (target `E + 1 + ε`). -/
def skipRoomAll : List SkipGroup → List Nat → Bool
  | [], [] => true
  | g :: gs, s :: ss =>
    decide (MarginTrim.Window g.D g.E
      (phaseOf (s + skipShift (g.meas s) g.D (g.E + 1 + g.eps) g.tau) g.D g.thr)) &&
      skipRoomAll gs ss
  | _, _ => false

/-- **Counting corollary, skip rule.** If every group has
`2E + 2ε + τ ≤ D` (with `1 ≤ τ`), every start of its interval at least one step
below the threshold and every measurement within `ε`, then after the skip
rule every start vector gives room to every group: the count is `∏ L_i`. -/
theorem skip_roomAll_count (gs : List SkipGroup)
    (h : ∀ g ∈ gs, 0 < g.D ∧ 1 ≤ g.tau ∧ g.a + g.L + g.D ≤ g.thr + 1 ∧
      2 * g.E + 2 * g.eps + g.tau ≤ g.D ∧
      ∀ s, g.a ≤ s → s < g.a + g.L → g.meas s ≤ g.thr - s + g.eps ∧ g.thr - s ≤ g.meas s + g.eps) :
    ((startVectors (gs.map (·.toGroup))).filter (skipRoomAll gs)).length =
      prod (gs.map (·.L)) := by
  have all : ∀ v ∈ startVectors (gs.map (·.toGroup)), skipRoomAll gs v = true := by
    intro v hv
    have hf := mem_startVectors _ v hv
    clear hv
    induction gs generalizing v with
    | nil => cases v <;> simp_all [InIntervals, skipRoomAll]
    | cons g gs ih =>
      cases v with
      | nil => simp [InIntervals] at hf
      | cons s ss =>
        have ⟨hs0, hrest⟩ := hf
        have hs : g.a ≤ s ∧ s < g.a + g.L := hs0
        have ⟨hD, hτ, hL, herr, hm⟩ := h g (by simp)
        simp only [skipRoomAll, Bool.and_eq_true, decide_eq_true_eq]
        refine ⟨?_, ih (fun g hg => h g (by simp [hg])) ss hrest⟩
        have := skip_phase s g.D g.thr (g.meas s) (g.E + 1 + g.eps) g.eps g.tau hD (by omega)
          (hm s hs.1 hs.2).1 (hm s hs.1 hs.2).2 (by omega) (by omega)
        unfold MarginTrim.Window; omega
  rw [List.filter_eq_self.2 all, startVectors_length, List.map_map]
  rfl

/-! ## Target under the `maxWrites` limit -/

/-- **Target inside the window that keeps the stop within `maxWrites`.** A
higher target gives a lower stop. Some target in the window (training error
`trE`, test error `teE`) keeps `selfStop ≤ maxWrites` for every measurement
within `ε` iff the window is non-empty, `trE + max(trE, teE) + 2ε < D`, and the
highest target `D - ε - max(trE, teE)` keeps the stop of the worst measurement
`ĉ = c + ε` within `maxWrites`. -/
theorem target_maxWrites_iff (c D ε trE teE mW : Nat) (hc : D ≤ c) :
    (∃ T, ε < T ∧ T + ε ≤ D ∧ trE + ε < T ∧ T + ε + max trE teE ≤ D ∧
      ∀ chat, chat ≤ c + ε → c ≤ chat + ε → selfStop chat D T ≤ mW) ↔
    trE + max trE teE + 2 * ε < D ∧ (c + ε - (D - ε - max trE teE)) / D + 1 ≤ mW := by
  constructor
  · intro ⟨T, h1, h2, h3, h4, h⟩
    refine ⟨by omega, ?_⟩
    have := h (c + ε) (by omega) (by omega)
    unfold selfStop at this
    have : (c + ε - (D - ε - max trE teE)) / D ≤ (c + ε - T) / D :=
      Nat.div_le_div_right (by omega)
    omega
  · intro ⟨h1, h2⟩
    refine ⟨D - ε - max trE teE, by omega, by omega, by omega, by omega, fun chat hm1 _ => ?_⟩
    unfold selfStop
    have : (chat - (D - ε - max trE teE)) / D ≤ (c + ε - (D - ε - max trE teE)) / D :=
      Nat.div_le_div_right (by omega)
    omega

end LearnedCoincidence.SelfTrim
