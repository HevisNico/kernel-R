import SelfTrimNative

/-! Rounding rules for tiny trims in the native model.

The circuit cannot write a fractional dose below `τ` (for example
`τ = k_min · d`). The computed shift `t = selfShiftR ĉ d T` is replaced by a
write `w` that is `0` or at least `τ` (skip, raise or nearest rule, as in the
guarded model). -/
namespace LearnedCoincidence.SelfTrim.Native

open RecursiveLearning.Native KernelR.Hybrid Set LearnedCoincidence.MarginTrim.Native

/-- **A write that differs from the computed shift.** If the start `z₀ + t`
has phase `φ` at `m`, and `0 < φ + t - w ≤ d`, the start
`z₀ + w` reaches `F` first at the same `m`, with phase exactly `φ + t - w`. -/
theorem native_write_shift {z₀ d F t w : ℝ} {m : ℕ} (hm : 0 < m) (hd : 0 ≤ d)
    (hlo : 0 < rphase (z₀ + t) d F m + t - w) (hhi : rphase (z₀ + t) d F m + t - w ≤ d) :
    RFirstReach (z₀ + w) d F m ∧ rphase (z₀ + w) d F m = rphase (z₀ + t) d F m + t - w := by
  unfold rphase at *
  rw [cast_pred m hm] at *
  refine ⟨⟨by linarith, fun k hk => ?_⟩, by ring⟩
  have : (k : ℝ) ≤ (m : ℝ) - 1 := by
    have : k ≤ m - 1 := by omega
    rw [← cast_pred m hm]; exact_mod_cast this
  nlinarith

/-- **Any write rule, phase.** With `|ĉ - c| ≤ ε`, a write `w` with
`t - α ≤ w ≤ t + β` (`t` the computed shift), `ε + β < T` and
`T + ε + α ≤ d`: same stop `selfStopR ĉ d T`, and the phase lies in
`[T - ε - β, T + ε + α]`. -/
theorem native_rule_phase {z₀ d F chat T ε w α β : ℝ} (hd : 0 < d) (hroom : z₀ + d ≤ F)
    (hm : |chat - (F - z₀)| ≤ ε) (hα : 0 ≤ α) (hβ : 0 ≤ β) (hT1 : ε + β < T)
    (hT2 : T + ε + α ≤ d) (hw1 : selfShiftR chat d T - α ≤ w) (hw2 : w ≤ selfShiftR chat d T + β) :
    RFirstReach (z₀ + w) d F (selfStopR chat d T) ∧
    T - ε - β ≤ rphase (z₀ + w) d F (selfStopR chat d T) ∧
    rphase (z₀ + w) d F (selfStopR chat d T) ≤ T + ε + α := by
  have ⟨_, _, _, _, hp⟩ := native_self_trim (T := T) hd hroom hm (by linarith) (by linarith)
  have ⟨p1, p2⟩ := abs_le.mp hp
  have ⟨hf', he⟩ := native_write_shift (z₀ := z₀) (F := F) (t := selfShiftR chat d T) (w := w)
    (m := selfStopR chat d T) (by unfold selfStopR; omega) hd.le
    (by linarith) (by linarith)
  rw [he]
  exact ⟨hf', by linarith, by linarith⟩

/-- **Any write rule, window at the exact rest charge (sufficient).**
`E + ε + β < T` and `T + ε + α + E ≤ d` give the native window. -/
theorem native_rule_window {z₀ d F chat T ε E w α β : ℝ} (hd : 0 < d) (hroom : z₀ + d ≤ F)
    (hm : |chat - (F - z₀)| ≤ ε) (hα : 0 ≤ α) (hβ : 0 ≤ β) (hE : 0 ≤ E)
    (hw1 : selfShiftR chat d T - α ≤ w) (hw2 : w ≤ selfShiftR chat d T + β)
    (hlo : E + ε + β < T) (hhi : T + ε + α + E ≤ d) :
    E < rphase (z₀ + w) d F (selfStopR chat d T) ∧
    rphase (z₀ + w) d F (selfStopR chat d T) + E ≤ d := by
  have ⟨_, p1, p2⟩ := native_rule_phase hd hroom hm hα hβ (by linarith) (by linarith) hw1 hw2
  constructor <;> linarith

/-- **Any write rule, window over the rest-charge band.** With
`1/8000 + E + ε + β < T` and `T + ε + α + E ≤ d`, every start within `E` of
`z₀ + w` needs exactly `selfStopR ĉ d T` doses (`NeedIs`). -/
theorem native_rule_needIs {z₀ d level chat T ε E e w α β : ℝ} (fire : 19 / 20 ≤ level)
    (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (hα : 0 ≤ α) (hβ : 0 ≤ β) (he : |e| ≤ E)
    (hw1 : selfShiftR chat d T - α ≤ w) (hw2 : w ≤ selfShiftR chat d T + β)
    (hlo : 1 / 8000 + E + ε + β < T) (hhi : T + ε + α + E ≤ d) :
    NeedIs level d (z₀ + w + e) (selfStopR chat d T) := by
  have hE : 0 ≤ E := le_trans (abs_nonneg e) he
  have ⟨_, p1, p2⟩ := native_rule_phase hd hroom hm hα hβ (by linarith) (by linarith) hw1 hw2
  exact native_window_needIs fire (by unfold selfStopR; omega) hd.le he (by linarith)
    (by linarith)

/-! ## The three rules -/

/-- Skip rule: no write when the computed shift is below `τ`. -/
noncomputable def skipShiftR (chat d T τ : ℝ) : ℝ :=
  if selfShiftR chat d T < τ then 0 else selfShiftR chat d T

/-- Raise rule: write `τ` when the computed shift is positive and below `τ`. -/
noncomputable def raiseShiftR (chat d T τ : ℝ) : ℝ :=
  if 0 < selfShiftR chat d T ∧ selfShiftR chat d T < τ then τ else selfShiftR chat d T

/-- Nearest rule: below `τ`, write `0` or `τ`, whichever is nearer. -/
noncomputable def nearShiftR (chat d T τ : ℝ) : ℝ :=
  if selfShiftR chat d T < τ then (if 2 * selfShiftR chat d T ≤ τ then 0 else τ)
  else selfShiftR chat d T

/-- **No tiny write, and every write is realisable by one pulse.** Each rule
writes `0` or a dose in `[τ, d)`, provided `τ < d`. With the levels in the
domain, a nonzero write `w` is the dose of the levels `(upper, upper - w/8)`
(`trim_levels`). -/
theorem rules_realisable {chat d T τ upper lower : ℝ} (hτ0 : 0 < τ) (hτ : τ < d)
    (ht0 : 0 ≤ selfShiftR chat d T) (ht : selfShiftR chat d T < d)
    (exit : 1 / 200 ≤ lower ∧ lower < upper) (hdose : d = 8 * (upper - lower)) :
    ∀ w ∈ ({skipShiftR chat d T τ, raiseShiftR chat d T τ, nearShiftR chat d T τ} : Set ℝ),
      w = 0 ∨ (τ ≤ w ∧ w < d ∧ (1 / 200 ≤ upper - w / 8 ∧ upper - w / 8 < upper) ∧
        8 * (upper - (upper - w / 8)) = w) := by
  have real : ∀ w, τ ≤ w → w < d → w = 0 ∨ (τ ≤ w ∧ w < d ∧
      (1 / 200 ≤ upper - w / 8 ∧ upper - w / 8 < upper) ∧ 8 * (upper - (upper - w / 8)) = w) :=
    fun w h1 h2 => by
      have ⟨a, b, _⟩ := trim_levels (t := w) exit (by linarith) (by rw [← hdose]; exact h2)
      exact Or.inr ⟨h1, h2, a, b⟩
  intro w hw
  simp only [Set.mem_insert_iff, Set.mem_singleton_iff] at hw
  rcases hw with rfl | rfl | rfl
  · unfold skipShiftR; split_ifs with h
    · exact Or.inl rfl
    · exact real _ (by linarith) ht
  · unfold raiseShiftR; split_ifs with h
    · exact real _ le_rfl hτ
    · by_cases h0 : selfShiftR chat d T = 0
      · exact Or.inl h0
      · exact real _ (by
          by_contra hc; exact h ⟨lt_of_le_of_ne ht0 (Ne.symm h0), by linarith⟩) ht
  · unfold nearShiftR; split_ifs with h h2
    · exact Or.inl rfl
    · exact real _ le_rfl hτ
    · exact real _ (by linarith) ht

theorem skipR_bound {chat d T τ : ℝ} (hτ : 0 ≤ τ) (ht0 : 0 ≤ selfShiftR chat d T) :
    selfShiftR chat d T - τ ≤ skipShiftR chat d T τ ∧ skipShiftR chat d T τ ≤ selfShiftR chat d T + 0 := by
  unfold skipShiftR; split_ifs with h <;> constructor <;> linarith

theorem raiseR_bound {chat d T τ : ℝ} (hτ : 0 ≤ τ) :
    selfShiftR chat d T - 0 ≤ raiseShiftR chat d T τ ∧ raiseShiftR chat d T τ ≤ selfShiftR chat d T + τ := by
  unfold raiseShiftR; split_ifs with h
  · constructor <;> linarith [h.1, h.2]
  · constructor <;> linarith

theorem nearR_bound {chat d T τ : ℝ} (hτ : 0 ≤ τ) (ht0 : 0 ≤ selfShiftR chat d T) :
    selfShiftR chat d T - τ / 2 ≤ nearShiftR chat d T τ ∧
      nearShiftR chat d T τ ≤ selfShiftR chat d T + τ / 2 := by
  unfold nearShiftR; split_ifs with h h2 <;> constructor <;> linarith

/-- **Skip rule.** The phase lies in `[T - ε, T + ε + τ]` (`δ = ε + τ`, upward);
over the rest-charge band, `1/8000 + E + ε < T` and `T + ε + τ + E ≤ d` give
`NeedIs`. -/
theorem native_skip_needIs {z₀ d level chat T ε E e τ : ℝ} (fire : 19 / 20 ≤ level)
    (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (hτ : 0 ≤ τ) (he : |e| ≤ E)
    (hlo : 1 / 8000 + E + ε < T) (hhi : T + ε + τ + E ≤ d) :
    T - ε ≤ rphase (z₀ + skipShiftR chat d T τ) (d) (firingLogGain level) (selfStopR chat d T) ∧
    rphase (z₀ + skipShiftR chat d T τ) d (firingLogGain level) (selfStopR chat d T) ≤ T + ε + τ ∧
    NeedIs level d (z₀ + skipShiftR chat d T τ + e) (selfStopR chat d T) := by
  have hE : 0 ≤ E := le_trans (abs_nonneg e) he
  have hε : 0 ≤ ε := le_trans (abs_nonneg _) hm
  have ⟨ht0, _⟩ := native_self_trim (T := T) hd hroom hm (by linarith) (by linarith)
  have ⟨b1, b2⟩ := skipR_bound hτ ht0
  have ⟨_, p1, p2⟩ := native_rule_phase hd hroom hm hτ le_rfl (by linarith) (by linarith) b1 b2
  exact ⟨by linarith, p2, native_rule_needIs fire hd hroom hm hτ le_rfl he b1 b2 (by linarith) hhi⟩

/-- **Skip rule, explicit bound.** With the target `T = (d - τ)/2`, the
condition is `1/8000 + E + ε < (d - τ)/2`, that is
`ε + τ/2 < d/2 - E - 1/8000`. -/
theorem native_skip_needIs_bound {z₀ d level chat ε E e τ : ℝ} (fire : 19 / 20 ≤ level)
    (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (hτ : 0 ≤ τ) (he : |e| ≤ E)
    (hbound : 1 / 8000 + E + ε + τ / 2 < d / 2) :
    NeedIs level d (z₀ + skipShiftR chat d ((d - τ) / 2) τ + e) (selfStopR chat d ((d - τ) / 2)) :=
  (native_skip_needIs fire hd hroom hm hτ he (by linarith) (by linarith)).2.2

/-- **Raise rule.** The phase lies in `[T - ε - τ, T + ε]`;
`1/8000 + E + ε + τ < T` and `T + ε + E ≤ d` give `NeedIs`. -/
theorem native_raise_needIs {z₀ d level chat T ε E e τ : ℝ} (fire : 19 / 20 ≤ level)
    (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (hτ : 0 ≤ τ) (he : |e| ≤ E)
    (hlo : 1 / 8000 + E + ε + τ < T) (hhi : T + ε + E ≤ d) :
    NeedIs level d (z₀ + raiseShiftR chat d T τ + e) (selfStopR chat d T) := by
  have ⟨b1, b2⟩ := raiseR_bound (chat := chat) (d := d) (T := T) hτ
  exact native_rule_needIs fire hd hroom hm le_rfl hτ he b1 b2 hlo (by linarith)

/-- **Nearest rule, centred.** The phase lies within `ε + τ/2` of `d/2`;
the bound `1/8000 + E + ε + τ/2 < d/2` gives `NeedIs`. -/
theorem native_near_needIs {z₀ d level chat ε E e τ : ℝ} (fire : 19 / 20 ≤ level)
    (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (hτ : 0 ≤ τ) (he : |e| ≤ E)
    (hbound : 1 / 8000 + E + ε + τ / 2 < d / 2) :
    NeedIs level d (z₀ + nearShiftR chat d (d / 2) τ + e) (selfStopR chat d (d / 2)) := by
  have hE : 0 ≤ E := le_trans (abs_nonneg e) he
  have hε : 0 ≤ ε := le_trans (abs_nonneg _) hm
  have ⟨ht0, _⟩ := native_self_trim (T := d / 2) hd hroom hm (by linarith) (by linarith)
  have ⟨b1, b2⟩ := nearR_bound hτ ht0
  exact native_rule_needIs fire hd hroom hm (by linarith) (by linarith) he b1 b2 (by linarith)
    (by linarith)

end LearnedCoincidence.SelfTrim.Native
