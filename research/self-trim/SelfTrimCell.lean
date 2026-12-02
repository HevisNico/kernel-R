import SelfTrim

/-! Self-trim at `Cell` level: the trimmed-cell theorems of `MarginCellTrim`
and `MarginStrong` applied unchanged to the cell trimmed by one fractional
write computed from a measurement within `ε`, and the counting corollary. -/
namespace LearnedCoincidence.SelfTrim

open LearnedCoincidence.Layered LearnedCoincidence.MarginTrim

/-! ## Band splitting -/

/-- Window, anchor and a side condition on the whole band split into the
two error conditions and the side condition on the band. -/
theorem band_split (D trE teE T ε : Nat) (S : Nat → Prop) :
    (∀ φ, T ≤ φ + ε → φ ≤ T + ε → (MarginTrim.Window D trE φ ∧ φ + teE ≤ D) ∧ S φ) ↔
    (trE + ε < T ∧ T + ε + max trE teE ≤ D) ∧ (∀ φ, T ≤ φ + ε → φ ≤ T + ε → S φ) := by
  rw [← band_window_iff]
  constructor
  · intro h; exact ⟨fun φ h1 h2 => (h φ h1 h2).1, fun φ h1 h2 => (h φ h1 h2).2⟩
  · intro ⟨h, hs⟩ φ h1 h2; exact ⟨h φ h1 h2, hs φ h1 h2⟩

/-- For an even step and the centred target `D/2`, the band `[D/2 - ε, D/2 + ε]`
is exactly the band `Near D ε` of `MarginStrong`. -/
theorem band_near_iff (D ε φ : Nat) (heven : D % 2 = 0) (h2ε : 2 * ε < D) :
    (D / 2 ≤ φ + ε ∧ φ ≤ D / 2 + ε) ↔ (1 ≤ φ ∧ φ ≤ D ∧ Near D ε φ) := by
  unfold Near; omega

/-! ## Copy -/

/-- The crossing of a copy cell. -/
def copyCrossing (p : Cell) : Nat := p.threshold - (p.help + p.initialGain 0)

/-- The copy cell trimmed by the explicit trim to phase `φ` is valid iff the
window, the anchor half-window and `copySide p φ` hold. -/
theorem copy_key (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose)
    (hroom : p.help + p.initialGain 0 + p.dose ≤ p.threshold) (φ : Nat) (h1 : 1 ≤ φ)
    (h2 : φ ≤ p.dose) :
    (trimCell p (copyTrim (trimShift (p.help + p.initialGain 0) p.dose p.threshold φ))).Valid ↔
      (MarginTrim.Window p.dose p.trainError φ ∧ φ + p.testError ≤ p.dose) ∧ copySide p φ := by
  have ⟨_, hn, hf, hp, _⟩ := trim_spec (p.help + p.initialGain 0) p.dose p.threshold φ hd
    h1 h2 (by omega)
  rw [trimmed_copy_valid_iff p hgate hd _ _ φ hn hf hp]
  unfold copySide
  constructor
  · intro ⟨a, b, c, d, e⟩; exact ⟨⟨b, c⟩, a, d, e⟩
  · intro ⟨⟨b, c⟩, a, d, e⟩; exact ⟨a, b, c, d, e⟩

/-- Over the measurements within `ε`, the self-trimmed copy cell is the copy
cell trimmed to each phase of the band `[T - ε, T + ε]`. -/
theorem self_copy_band (p : Cell) (T ε : Nat) (hT1 : ε < T) (hT2 : T + ε ≤ p.dose)
    (hroom : p.help + p.initialGain 0 + p.dose ≤ p.threshold) :
    (∀ chat, chat ≤ copyCrossing p + ε → copyCrossing p ≤ chat + ε →
      (trimCell p (copyTrim (selfShift chat p.dose T))).Valid) ↔
    (∀ φ, T ≤ φ + ε → φ ≤ T + ε →
      (trimCell p (copyTrim (trimShift (p.help + p.initialGain 0) p.dose p.threshold φ))).Valid) := by
  unfold copyCrossing at *
  rw [← band_iff (p.threshold - (p.help + p.initialGain 0)) T ε hT1 (by omega)]
  constructor
  · intro h chat h1 h2
    rw [← (selfShift_eq (p.help + p.initialGain 0) p.dose p.threshold chat T (by omega) (by omega)).1]; exact h chat h1 h2
  · intro h chat h1 h2
    rw [(selfShift_eq (p.help + p.initialGain 0) p.dose p.threshold chat T (by omega) (by omega)).1]
    exact h chat h1 h2

/-- **Copy, self-trim, exact, any target.** One fractional write of dose
`selfShift ĉ dose T` on port 0 (`fracWrite_eq_trim`, `copy_maskWrite`): the
cell is valid for every measurement within `ε` iff
`trainError + ε < T`, `T + ε + max(trainError, testError) ≤ dose`, and the
side conditions (new stop, rail, unused-port silent clause) hold on the band
`[T - ε, T + ε]`. -/
theorem self_copy_valid_iff (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose) (T ε : Nat)
    (hT1 : ε < T) (hT2 : T + ε ≤ p.dose)
    (hroom : p.help + p.initialGain 0 + p.dose ≤ p.threshold) :
    (∀ chat, chat ≤ copyCrossing p + ε → copyCrossing p ≤ chat + ε →
      (trimCell p (copyTrim (selfShift chat p.dose T))).Valid) ↔
    (p.trainError + ε < T ∧ T + ε + max p.trainError p.testError ≤ p.dose) ∧
      (∀ φ, T ≤ φ + ε → φ ≤ T + ε → copySide p φ) := by
  rw [self_copy_band p T ε hT1 hT2 hroom, ← band_split]
  constructor
  · intro h φ h1 h2; exact (copy_key p hgate hd hroom φ (by omega) (by omega)).1 (h φ h1 h2)
  · intro h φ h1 h2; exact (copy_key p hgate hd hroom φ (by omega) (by omega)).2 (h φ h1 h2)

/-- **Copy, self-trim, centred, exact, in the terms of `MarginStrong`.** For
an even dose and the target `dose/2`, the cell is valid for every measurement
within `ε` iff the conditions of `copy_near_valid_iff` hold with `δ = ε`. -/
theorem self_copy_near_valid_iff (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose) (ε : Nat)
    (heven : p.dose % 2 = 0) (h2ε : 2 * ε < p.dose)
    (hroom : p.help + p.initialGain 0 + p.dose ≤ p.threshold) :
    (∀ chat, chat ≤ copyCrossing p + ε → copyCrossing p ≤ chat + ε →
      (trimCell p (copyTrim (selfShift chat p.dose (p.dose / 2)))).Valid) ↔
    2 * (p.trainError + ε) < p.dose ∧ 2 * (p.testError + ε) ≤ p.dose + p.dose % 2 ∧
      (∀ φ, 1 ≤ φ → φ ≤ p.dose → Near p.dose ε φ → copySide p φ) := by
  rw [self_copy_band p (p.dose / 2) ε (by omega) (by omega) hroom,
    ← copy_near_valid_iff p hgate hd ε (Or.inl heven) h2ε hroom]
  constructor
  · intro h φ h1 h2 hn
    exact h φ ((band_near_iff _ ε φ heven h2ε).2 ⟨h1, h2, hn⟩).1
      ((band_near_iff _ ε φ heven h2ε).2 ⟨h1, h2, hn⟩).2
  · intro h φ h1 h2
    have ⟨a, b, c⟩ := (band_near_iff _ ε φ heven h2ε).1 ⟨h1, h2⟩
    exact h φ a b c

/-! ## Either -/

/-- The crossing of group `g` of an either cell. -/
def eitherCrossing (p : Cell) (g : Fin 2) : Nat := p.threshold - (p.help + p.initialGain g)

theorem either_key (p : Cell) (hgate : p.gate = .either) (hd : 0 < p.dose)
    (hroom : ∀ g, p.help + p.initialGain g + p.dose ≤ p.threshold) (φ : Fin 2 → Nat)
    (hφ : ∀ g, 1 ≤ φ g ∧ φ g ≤ p.dose) :
    (trimCell p (fun g => trimShift (p.help + p.initialGain g) p.dose p.threshold (φ g))).Valid ↔
      (∀ g, MarginTrim.Window p.dose p.trainError (φ g) ∧ φ g + p.testError ≤ p.dose) ∧
        eitherSide p φ := by
  have spec := fun g => trim_spec (p.help + p.initialGain g) p.dose p.threshold (φ g) hd
    (hφ g).1 (hφ g).2 (by have := hroom g; have := (hφ g).2; omega)
  rw [trimmed_either_valid_iff p hgate hd _ _ φ (fun g => (spec g).2.1)
    (fun g => (spec g).2.2.1) (fun g => (spec g).2.2.2.1)]
  unfold eitherSide
  constructor
  · intro ⟨h, hr, hs⟩
    exact ⟨fun g => ⟨(h g).2.1, (h g).2.2⟩, fun g => (h g).1, hr, hs⟩
  · intro ⟨h, hn, hr, hs⟩
    exact ⟨fun g => ⟨hn g, (h g).1, (h g).2⟩, hr, hs⟩

/-- **Either, self-trim, exact, any target.** Each group `g` is measured
(`ĉ g` within `ε` of its crossing) and trimmed by one fractional write of dose
`selfShift (ĉ g) dose T` on port `g` (`either_maskWrite`). The cell is valid
for every pair of measurements within `ε` iff `trainError + ε < T`,
`T + ε + max(trainError, testError) ≤ dose`, and `eitherSide` holds for every
pair of phases of the band. -/
theorem self_either_valid_iff (p : Cell) (hgate : p.gate = .either) (hd : 0 < p.dose) (T ε : Nat)
    (hT1 : ε < T) (hT2 : T + ε ≤ p.dose)
    (hroom : ∀ g, p.help + p.initialGain g + p.dose ≤ p.threshold) :
    (∀ chat : Fin 2 → Nat, (∀ g, chat g ≤ eitherCrossing p g + ε ∧ eitherCrossing p g ≤ chat g + ε) →
      (trimCell p (fun g => selfShift (chat g) p.dose T)).Valid) ↔
    (p.trainError + ε < T ∧ T + ε + max p.trainError p.testError ≤ p.dose) ∧
      (∀ φ : Fin 2 → Nat, (∀ g, T ≤ φ g + ε ∧ φ g ≤ T + ε) → eitherSide p φ) := by
  unfold eitherCrossing
  have hφ : ∀ φ : Fin 2 → Nat, (∀ g, T ≤ φ g + ε ∧ φ g ≤ T + ε) → ∀ g, 1 ≤ φ g ∧ φ g ≤ p.dose :=
    fun φ h g => ⟨by have := h g; omega, by have := h g; omega⟩
  -- measurements to phases
  have meas : (∀ chat : Fin 2 → Nat, (∀ g, chat g ≤ p.threshold - (p.help + p.initialGain g) + ε ∧
        p.threshold - (p.help + p.initialGain g) ≤ chat g + ε) →
      (trimCell p (fun g => selfShift (chat g) p.dose T)).Valid) ↔
      (∀ φ : Fin 2 → Nat, (∀ g, T ≤ φ g + ε ∧ φ g ≤ T + ε) →
        (trimCell p (fun g => trimShift (p.help + p.initialGain g) p.dose p.threshold (φ g))).Valid) := by
    constructor
    · intro h φ hb
      have := h (fun g => T + (p.threshold - (p.help + p.initialGain g)) - φ g)
        (fun g => by have := hb g; have := hroom g; omega)
      have e : (fun g => selfShift (T + (p.threshold - (p.help + p.initialGain g)) - φ g) p.dose T) =
          (fun g => trimShift (p.help + p.initialGain g) p.dose p.threshold (φ g)) := by
        funext g
        have := hb g; have := hroom g
        rw [(selfShift_eq (p.help + p.initialGain g) p.dose p.threshold _ T (by omega) (by omega)).1]
        congr 1; omega
      rwa [e] at this
    · intro h chat hm
      have := h (fun g => T + (p.threshold - (p.help + p.initialGain g)) - chat g)
        (fun g => by have := hm g; have := hroom g; omega)
      have e : (fun g => trimShift (p.help + p.initialGain g) p.dose p.threshold
            (T + (p.threshold - (p.help + p.initialGain g)) - chat g)) =
          (fun g => selfShift (chat g) p.dose T) := by
        funext g
        have := hm g; have := hroom g
        rw [(selfShift_eq (p.help + p.initialGain g) p.dose p.threshold _ T (by omega) (by omega)).1]
      rwa [e] at this
  rw [meas]
  constructor
  · intro h
    have hw : ∀ ψ, T ≤ ψ + ε → ψ ≤ T + ε →
        MarginTrim.Window p.dose p.trainError ψ ∧ ψ + p.testError ≤ p.dose := by
      intro ψ h1 h2
      have hb : ∀ _ : Fin 2, T ≤ ψ + ε ∧ ψ ≤ T + ε := fun _ => ⟨h1, h2⟩
      exact (((either_key p hgate hd hroom (fun _ => ψ) (hφ _ hb)).1 (h _ hb)).1 0)
    exact ⟨(band_window_iff _ _ _ T ε).1 hw, fun φ hb =>
      ((either_key p hgate hd hroom φ (hφ φ hb)).1 (h φ hb)).2⟩
  · intro ⟨hc, hS⟩ φ hb
    have hw := (band_window_iff _ _ _ T ε).2 hc
    exact (either_key p hgate hd hroom φ (hφ φ hb)).2
      ⟨fun g => hw (φ g) (hb g).1 (hb g).2, hS φ hb⟩

/-! ## Both, two per-port fractional writes (exact) -/

/-- The crossing of the both group. -/
def bothCrossing (p : Cell) : Nat := p.threshold - (p.help + p.initialGain 0 + p.initialGain 1)

/-- The both cell self-trimmed by two per-port writes realising the greedy
split of the total shift (`portWrites_eq_trim`). -/
def selfBoth (p : Cell) (chat T : Nat) : Cell :=
  let n := selfStop chat (2 * p.dose) T
  let t := selfShift chat (2 * p.dose) T
  trimCell p (bothTrim (bothGreedy p n t).1 (bothGreedy p n t).2)

theorem selfBoth_eq (p : Cell) (chat T : Nat) (h : T ≤ chat) (h2 : chat ≤ bothCrossing p + T) :
    selfBoth p chat T = bothTrimmed p (T + bothCrossing p - chat) := by
  unfold selfBoth bothTrimmed bothCrossing at *
  have ⟨e1, e2⟩ := selfShift_eq (p.help + p.initialGain 0 + p.initialGain 1) (2 * p.dose)
    p.threshold chat T h h2
  simp only [e1, e2]

/-- Over the measurements within `ε`, the self-trimmed both cell is
`bothTrimmed` at each phase of the band. -/
theorem self_both_band (p : Cell) (T ε : Nat) (hT1 : ε < T) (hT2 : T + ε ≤ 2 * p.dose)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + 2 * p.dose ≤ p.threshold) :
    (∀ chat, chat ≤ bothCrossing p + ε → bothCrossing p ≤ chat + ε → (selfBoth p chat T).Valid) ↔
    (∀ φ, T ≤ φ + ε → φ ≤ T + ε → (bothTrimmed p φ).Valid) := by
  have hc : 2 * p.dose ≤ bothCrossing p := by unfold bothCrossing; omega
  rw [← band_iff (bothCrossing p) T ε hT1 (by omega)]
  constructor
  · intro h chat h1 h2
    rw [← selfBoth_eq p chat T (by omega) (by omega)]; exact h chat h1 h2
  · intro h chat h1 h2
    rw [selfBoth_eq p chat T (by omega) (by omega)]; exact h chat h1 h2

/-- **Both, self-trim with two per-port writes, exact, any target.** Valid for
every measurement within `ε` iff `trainError + ε < T`,
`T + ε + max(trainError, testError) ≤ 2·dose`, and `bothSide` (new stop and
the caps criterion of the greedy split, which protects the silent clauses and
the rail) holds on the band. -/
theorem self_both_valid_iff (p : Cell) (hgate : p.gate = .both) (hd : 0 < p.dose) (T ε : Nat)
    (hT1 : ε < T) (hT2 : T + ε ≤ 2 * p.dose)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + 2 * p.dose ≤ p.threshold) :
    (∀ chat, chat ≤ bothCrossing p + ε → bothCrossing p ≤ chat + ε → (selfBoth p chat T).Valid) ↔
    (p.trainError + ε < T ∧ T + ε + max p.trainError p.testError ≤ 2 * p.dose) ∧
      (∀ φ, T ≤ φ + ε → φ ≤ T + ε → bothSide p φ) := by
  rw [self_both_band p T ε hT1 hT2 hroom, ← band_split]
  constructor
  · intro h φ h1 h2
    have := (bothTrimmed_valid_iff p hgate hd φ (by omega) (by omega) (by omega)).1 (h φ h1 h2)
    exact ⟨⟨this.1, this.2.1⟩, this.2.2⟩
  · intro h φ h1 h2
    exact (bothTrimmed_valid_iff p hgate hd φ (by omega) (by omega) (by omega)).2
      ⟨(h φ h1 h2).1.1, (h φ h1 h2).1.2, (h φ h1 h2).2⟩

/-- **Both, self-trim with two per-port writes, centred, exact, in the terms
of `MarginStrong`.** With the target `dose` (centre of the step `2·dose`),
valid for every measurement within `ε` iff the conditions of
`both_near_valid_iff` hold with `δ = ε`. -/
theorem self_both_near_valid_iff (p : Cell) (hgate : p.gate = .both) (hd : 0 < p.dose) (ε : Nat)
    (h2ε : 2 * ε < 2 * p.dose)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + 2 * p.dose ≤ p.threshold) :
    (∀ chat, chat ≤ bothCrossing p + ε → bothCrossing p ≤ chat + ε →
      (selfBoth p chat p.dose).Valid) ↔
    2 * (p.trainError + ε) < 2 * p.dose ∧ 2 * (p.testError + ε) ≤ 2 * p.dose ∧
      (∀ φ, 1 ≤ φ → φ ≤ 2 * p.dose → Near (2 * p.dose) ε φ → bothSide p φ) := by
  rw [self_both_band p p.dose ε (by omega) (by omega) hroom,
    ← both_near_valid_iff p hgate hd ε h2ε hroom]
  have hb := fun φ => band_near_iff (2 * p.dose) ε φ (by omega) h2ε
  have hdiv : 2 * p.dose / 2 = p.dose := by omega
  rw [hdiv] at hb
  constructor
  · intro h φ h1 h2 hn
    exact h φ ((hb φ).2 ⟨h1, h2, hn⟩).1 ((hb φ).2 ⟨h1, h2, hn⟩).2
  · intro h φ h1 h2
    have ⟨a, b, c⟩ := (hb φ).1 ⟨h1, h2⟩
    exact h φ a b c

/-! ## Both, one group write (rounding by one) -/

/-- One group write of dose `u` adds `u` to both ports (`both_maskWrite`), so
it shifts the group score by `2u`. The self-trim takes `u = ⌊t/2⌋` with
`t = selfShift ĉ (2·dose) T`. -/
def groupDose (p : Cell) (chat T : Nat) : Nat := selfShift chat (2 * p.dose) T / 2

/-- **Both, one group write: phase.** With a measurement within `ε`, the
group write `u = ⌊t/2⌋` gives the same stop and the phase
`T + c - ĉ + t % 2`, in `[T - ε, T + ε + 1]`: the rounding adds at most one
(`δ = ε + 1`, one-sided). Needs `T + ε + 1 ≤ 2·dose`. -/
theorem self_both_group_spec (p : Cell) (hd : 0 < p.dose) (chat T ε : Nat)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + 2 * p.dose ≤ p.threshold)
    (hm1 : chat ≤ bothCrossing p + ε) (hm2 : bothCrossing p ≤ chat + ε) (hT1 : ε < T)
    (hT2 : T + ε + 1 ≤ 2 * p.dose) :
    let s0 := p.help + p.initialGain 0 + p.initialGain 1
    let u := groupDose p chat T
    let n := selfStop chat (2 * p.dose) T
    0 < n ∧ IsFirstReach (s0 + (u + u)) (2 * p.dose) p.threshold n ∧
    phaseAt (s0 + (u + u)) (2 * p.dose) p.threshold n =
      T + bothCrossing p - chat + selfShift chat (2 * p.dose) T % 2 ∧
    T ≤ phaseAt (s0 + (u + u)) (2 * p.dose) p.threshold n + ε ∧
    phaseAt (s0 + (u + u)) (2 * p.dose) p.threshold n ≤ T + ε + 1 := by
  dsimp only
  unfold bothCrossing at *
  have ⟨_, hn, hf, hp, _, _⟩ := self_trim_spec (p.help + p.initialGain 0 + p.initialGain 1)
    (2 * p.dose) p.threshold chat T ε (by omega) (by omega) hm1 hm2 hT1 (by omega)
  have hu : groupDose p chat T + groupDose p chat T + selfShift chat (2 * p.dose) T % 2 =
      selfShift chat (2 * p.dose) T := by
    unfold groupDose; omega
  have hr := (isFirstReach_iff _ _ _ _ hn).1 hf
  have hmp := mul_pred_add (2 * p.dose) (selfStop chat (2 * p.dose) T) hn
  unfold phaseAt at hp ⊢
  have hlt : selfShift chat (2 * p.dose) T % 2 < 2 := Nat.mod_lt _ (by omega)
  refine ⟨hn, (isFirstReach_iff _ _ _ _ hn).2 ⟨by omega, by omega⟩, by omega, by omega, by omega⟩

/-- **Both, one group write: validity, exact per measurement.** The cell
trimmed by one group write of dose `u = ⌊t/2⌋` is valid iff the new stop is
within `maxWrites`, the window and anchor hold at the rounded phase, and the
rail and single-port silent clauses hold for the symmetric split `(u, u)`. -/
theorem self_both_group_valid_iff (p : Cell) (hgate : p.gate = .both) (hd : 0 < p.dose)
    (chat T ε : Nat)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + 2 * p.dose ≤ p.threshold)
    (hm1 : chat ≤ bothCrossing p + ε) (hm2 : bothCrossing p ≤ chat + ε) (hT1 : ε < T)
    (hT2 : T + ε + 1 ≤ 2 * p.dose) :
    let u := groupDose p chat T
    let n := selfStop chat (2 * p.dose) T
    let φ := T + bothCrossing p - chat + selfShift chat (2 * p.dose) T % 2
    (trimCell p (bothTrim u u)).Valid ↔
      n ≤ p.maxWrites ∧ MarginTrim.Window (2 * p.dose) p.trainError φ ∧
      φ + p.testError ≤ 2 * p.dose ∧
      (∀ a, p.initialGain a + bothTrim u u a + p.dose * n < p.rail) ∧
      ∀ a, p.help + (p.initialGain a + bothTrim u u a + p.dose * n) + p.testError < p.threshold := by
  intro u n φ
  have ⟨hn, hf, hp, _, _⟩ := self_both_group_spec p hd chat T ε hroom hm1 hm2 hT1 hT2
  exact trimmed_both_valid_iff p hgate hd u u n φ hn hf hp

/-- **Both, one group write: sufficient error condition.** For every
measurement within `ε`, window and anchor hold at the rounded phase when
`trainError + ε < T` and `T + ε + 1 + max(trainError, testError) ≤ 2·dose`.
With the target `T = dose`, the rounded phase lies in `Near (2·dose) (ε + 1)`. -/
theorem self_both_group_window (p : Cell) (hd : 0 < p.dose) (chat T ε : Nat)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + 2 * p.dose ≤ p.threshold)
    (hm1 : chat ≤ bothCrossing p + ε) (hm2 : bothCrossing p ≤ chat + ε) (hT1 : ε < T)
    (htr : p.trainError + ε < T) (hte : T + ε + 1 + max p.trainError p.testError ≤ 2 * p.dose) :
    let φ := T + bothCrossing p - chat + selfShift chat (2 * p.dose) T % 2
    MarginTrim.Window (2 * p.dose) p.trainError φ ∧ φ + p.testError ≤ 2 * p.dose ∧
      (T = p.dose → Near (2 * p.dose) (ε + 1) φ) := by
  intro φ
  have ⟨_, _, hp, h1, h2⟩ := self_both_group_spec p hd chat T ε hroom hm1 hm2 hT1 (by omega)
  rw [hp] at h1 h2
  refine ⟨⟨by omega, by omega⟩, by omega, fun hT => ?_⟩
  unfold Near; omega

/-! ## Counting corollary -/

/-- A group of `MarginUniform` with a measurement error bound and a
measurement for each start score. -/
structure TrimGroup extends Group where
  eps : Nat
  meas : Nat → Nat

/-- Every group has room after its self-trim (target `E + 1 + ε`, the best
target of `self_room_exists_iff` with equal errors). -/
def selfRoomAll : List TrimGroup → List Nat → Bool
  | [], [] => true
  | g :: gs, s :: ss =>
    decide (MarginTrim.Window g.D g.E
      (phaseOf (s + selfShift (g.meas s) g.D (g.E + 1 + g.eps)) g.D g.thr)) && selfRoomAll gs ss
  | _, _ => false

/-- Coordinate `i` of the vector lies in the interval of group `i`. -/
def InIntervals : List Group → List Nat → Prop
  | [], [] => True
  | g :: gs, s :: ss => (g.a ≤ s ∧ s < g.a + g.L) ∧ InIntervals gs ss
  | _, _ => False

theorem mem_startVectors : ∀ (gs : List Group) (v : List Nat), v ∈ startVectors gs →
    InIntervals gs v
  | [], v, h => by simp [startVectors] at h; subst h; trivial
  | g :: gs, v, h => by
    simp only [startVectors, List.mem_flatMap, List.mem_map, List.mem_range] at h
    obtain ⟨s, ⟨i, hi, rfl⟩, w, hw, rfl⟩ := h
    exact ⟨⟨by omega, by omega⟩, mem_startVectors gs w hw⟩

/-- One group has room after its self-trim for every start of its interval. -/
theorem self_group_room (g : TrimGroup) (hD : 0 < g.D) (s : Nat) (hroom : s + g.D ≤ g.thr)
    (hm1 : g.meas s ≤ g.thr - s + g.eps) (hm2 : g.thr - s ≤ g.meas s + g.eps)
    (herr : 2 * g.E + 2 * g.eps < g.D) :
    MarginTrim.Window g.D g.E (phaseOf (s + selfShift (g.meas s) g.D (g.E + 1 + g.eps)) g.D g.thr) := by
  have ⟨_, hn, hf, hp, h1, h2⟩ := self_trim_spec s g.D g.thr (g.meas s) (g.E + 1 + g.eps) g.eps hD
    hroom hm1 hm2 (by omega) (by omega)
  rw [← phaseAt_eq_phaseOf _ _ _ _ hD hn hf, hp]
  unfold MarginTrim.Window; omega

/-- **Counting corollary.** If every group has `2E + 2ε < D`, every start of
its interval at least one step below the threshold (`a + L + D ≤ thr + 1`),
and every measurement within `ε`, then after the self-trim every start vector
gives room to every group: the count is `∏ L_i`, the whole set (fraction 1),
instead of the `∏ roomStarts` of `roomAll_count` without trim. -/
theorem self_roomAll_count (gs : List TrimGroup)
    (h : ∀ g ∈ gs, 0 < g.D ∧ g.a + g.L + g.D ≤ g.thr + 1 ∧ 2 * g.E + 2 * g.eps < g.D ∧
      ∀ s, g.a ≤ s → s < g.a + g.L → g.meas s ≤ g.thr - s + g.eps ∧ g.thr - s ≤ g.meas s + g.eps) :
    ((startVectors (gs.map (·.toGroup))).filter (selfRoomAll gs)).length =
      prod (gs.map (·.L)) := by
  have all : ∀ v ∈ startVectors (gs.map (·.toGroup)), selfRoomAll gs v = true := by
    intro v hv
    have hf := mem_startVectors _ v hv
    clear hv
    induction gs generalizing v with
    | nil => cases v <;> simp_all [InIntervals, selfRoomAll]
    | cons g gs ih =>
      cases v with
      | nil => simp [InIntervals] at hf
      | cons s ss =>
        have ⟨hs0, hrest⟩ := hf
        have hs : g.a ≤ s ∧ s < g.a + g.L := hs0
        have ⟨hD, hL, herr, hm⟩ := h g (by simp)
        simp only [selfRoomAll, Bool.and_eq_true, decide_eq_true_eq]
        exact ⟨self_group_room g hD s (by omega)
          (hm s hs.1 hs.2).1 (hm s hs.1 hs.2).2 herr,
          ih (fun g hg => h g (by simp [hg])) ss hrest⟩
  rw [List.filter_eq_self.2 all, startVectors_length, List.map_map]
  rfl

end LearnedCoincidence.SelfTrim
