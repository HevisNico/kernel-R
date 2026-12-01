import Search.NeedTolerance
import MarginWindow

/-! The margin window in the native (real-valued) kernel.

A native port stores a log-gain `z`; a silent training pulse adds the dose
`d = 8·(upper - lower)` (set by the ERROR threshold `upper` and the READY
threshold `lower`), so the gain after `k` writes is `exp (z₀ + k·d)`. A pulse
from the exact rest charge `1/10` fires iff `z ≥ firingLogGain level`
(`pulseFires_rest_iff`). The training ladder is therefore affine in the
log-gain, and the window of `MarginWindow.lean` holds there with real
numbers, in log-gain units. -/
namespace LearnedCoincidence.MarginTrim.Native

open RecursiveLearning.Native KernelR.Hybrid Set

/-! ## Exact firing at the rest charge -/

/-- **Exact firing at the rest charge.** A pulse from the rest charge `1/10`
reaches `level > 1/10` iff the log-gain is at least `firingLogGain level`. -/
theorem pulseFires_rest_iff {z level : ℝ} (hl : 1 / 10 < level) :
    PulseFires (1 / 10) (Real.exp z) level ↔ firingLogGain level ≤ z := by
  have rPos := response_one_pos
  have aPos : 0 < (level - 1 / 10) / response 1 := div_pos (by linarith) rPos
  unfold firingLogGain
  rw [Real.log_le_iff_le_exp aPos, div_le_iff₀ rPos]
  constructor
  · rintro ⟨τ, hτ, reach⟩
    rw [readyPulse_from] at reach
    have rise := response_strictMono_pulse.monotoneOn hτ
      (show (1 : ℝ) ∈ Icc (0 : ℝ) 1 from ⟨zero_le_one, le_rfl⟩) hτ.2
    have drive := mul_le_mul_of_nonneg_left rise (Real.exp_pos z).le
    simp only [sub_self, zero_mul, add_zero] at reach
    linarith
  · intro h
    exact pulseFires_of_peak le_rfl (by linarith)

/-! ## The native ladder -/

/-- `m` is the least number of doses whose log-gain reaches `F`. -/
def RFirstReach (z₀ d F : ℝ) (m : ℕ) : Prop :=
  F ≤ z₀ + m * d ∧ ∀ k : ℕ, k < m → z₀ + k * d < F

/-- Native phase: `F` minus the log-gain one dose before the stop. -/
noncomputable def rphase (z₀ d F : ℝ) (m : ℕ) : ℝ := F - (z₀ + ((m - 1 : ℕ) : ℝ) * d)

theorem cast_pred (m : ℕ) (hm : 0 < m) : ((m - 1 : ℕ) : ℝ) = (m : ℝ) - 1 := by
  rw [Nat.cast_sub hm, Nat.cast_one]

/-- **Native stop.** At the rest charge, `m` is the number of silent pulses
before the first firing pulse iff the log-gain ladder reaches
`firingLogGain level` first at `m`. -/
theorem native_stop_iff {z₀ d level : ℝ} {m : ℕ} (hl : 1 / 10 < level) :
    RFirstReach z₀ d (firingLogGain level) m ↔
      PulseFires (1 / 10) (Real.exp (z₀ + m * d)) level ∧
      ∀ k : ℕ, k < m → ¬ PulseFires (1 / 10) (Real.exp (z₀ + k * d)) level := by
  unfold RFirstReach
  rw [pulseFires_rest_iff hl]
  constructor
  · intro ⟨h1, h2⟩
    exact ⟨h1, fun k hk => by rw [pulseFires_rest_iff hl]; exact not_le.mpr (h2 k hk)⟩
  · intro ⟨h1, h2⟩
    refine ⟨h1, fun k hk => ?_⟩
    have := h2 k hk
    rw [pulseFires_rest_iff hl] at this
    exact not_le.mp this

/-- The stop exists, is positive, and the phase lies in `(0, d]`, for every
start log-gain below `F`. -/
theorem rfirstReach_exists {z₀ d F : ℝ} (hd : 0 < d) (h : z₀ < F) :
    0 < ⌈(F - z₀) / d⌉₊ ∧ RFirstReach z₀ d F ⌈(F - z₀) / d⌉₊ := by
  have xPos : 0 < (F - z₀) / d := div_pos (by linarith) hd
  refine ⟨Nat.ceil_pos.mpr xPos, ?_, fun k hk => ?_⟩
  · have := Nat.le_ceil ((F - z₀) / d)
    rw [div_le_iff₀ hd] at this
    linarith
  · have := Nat.lt_ceil.mp hk
    rw [lt_div_iff₀ hd] at this
    linarith

theorem rphase_pos_le {z₀ d F : ℝ} {m : ℕ} (hm : 0 < m) (h : RFirstReach z₀ d F m) :
    0 < rphase z₀ d F m ∧ rphase z₀ d F m ≤ d := by
  have h1 := h.2 (m - 1) (by omega)
  have h2 := h.1
  unfold rphase
  rw [cast_pred m hm] at h1 ⊢
  constructor <;> nlinarith

/-! ## The window, exactly -/

/-- **Native window, training-clause form.** For a positive least reaching
stop, the log-gain stays at least `E` below `F` on every silent write and
reaches `F + E` at the stop iff `E < φ ∧ φ + E ≤ d`. -/
theorem native_clauses_iff {z₀ d F E : ℝ} {m : ℕ} (hm : 0 < m) (h : RFirstReach z₀ d F m) :
    ((∀ k : ℕ, k < m → z₀ + k * d + E < F) ∧ F + E ≤ z₀ + m * d) ↔
      (E < rphase z₀ d F m ∧ rphase z₀ d F m + E ≤ d) := by
  have ⟨pPos, pLe⟩ := rphase_pos_le hm h
  have dPos : 0 < d := lt_of_lt_of_le pPos pLe
  unfold rphase at *
  rw [cast_pred m hm] at *
  constructor
  · intro ⟨h1, h2⟩
    have := h1 (m - 1) (by omega)
    rw [cast_pred m hm] at this
    constructor <;> nlinarith
  · intro ⟨h1, h2⟩
    refine ⟨fun k hk => ?_, by nlinarith⟩
    have : (k : ℝ) ≤ (m : ℝ) - 1 := by
      have : k ≤ m - 1 := by omega
      have := (Nat.cast_le (α := ℝ)).mpr this
      rwa [cast_pred m hm] at this
    nlinarith

/-- **Native window, robustness form.** Every start log-gain within `E` of
`z₀` has the same stop iff `E < φ ∧ φ + E ≤ d`: the window is exactly the
condition for log-gain margins larger than `E` on both sides. -/
theorem native_window_iff {z₀ d F E : ℝ} {m : ℕ} (hm : 0 < m) (h : RFirstReach z₀ d F m) :
    (∀ e : ℝ, |e| ≤ E → RFirstReach (z₀ + e) d F m) ↔
      (E < rphase z₀ d F m ∧ rphase z₀ d F m + E ≤ d) := by
  have ⟨pPos, pLe⟩ := rphase_pos_le hm h
  have dPos : 0 < d := lt_of_lt_of_le pPos pLe
  constructor
  · intro H
    by_cases hE : 0 ≤ E
    · have hp := (H E (by rw [abs_of_nonneg hE])).2 (m - 1) (by omega)
      have hn := (H (-E) (by rw [abs_neg, abs_of_nonneg hE])).1
      unfold rphase
      rw [cast_pred m hm] at hp ⊢
      constructor <;> nlinarith
    · constructor <;> linarith
  · intro ⟨h1, h2⟩ e he
    have ⟨elo, ehi⟩ := abs_le.mp he
    unfold rphase at h1 h2
    rw [cast_pred m hm] at h1 h2
    refine ⟨by nlinarith, fun k hk => ?_⟩
    have : (k : ℝ) ≤ (m : ℝ) - 1 := by
      have : k ≤ m - 1 := by omega
      have := (Nat.cast_le (α := ℝ)).mpr this
      rwa [cast_pred m hm] at this
    nlinarith

/-! ## Score margins -/

/-- Peak of a pulse from the exact rest charge (reached at the end of the
pulse, since the response increases on `[0, 1]`). -/
noncomputable def restPeak (z : ℝ) : ℝ := 1 / 10 + Real.exp z * response 1

/-- **Score margins from the phase.** With `A = level - 1/10` and
`φ = firingLogGain level - z_{m-1}`, the last silent read peaks at
`level - A·(1 - e^{-φ})` and the first firing read at
`level + A·(e^{d - φ} - 1)`. -/
theorem restPeak_margins {z₀ d level : ℝ} {m : ℕ} (hl : 1 / 10 < level) (hm : 0 < m) :
    restPeak (z₀ + ((m - 1 : ℕ) : ℝ) * d) =
        level - (level - 1 / 10) * (1 - Real.exp (-rphase z₀ d (firingLogGain level) m)) ∧
    restPeak (z₀ + m * d) =
        level + (level - 1 / 10) * (Real.exp (d - rphase z₀ d (firingLogGain level) m) - 1) := by
  have rPos := response_one_pos
  have aPos : 0 < (level - 1 / 10) / response 1 := div_pos (by linarith) rPos
  have hF : Real.exp (firingLogGain level) * response 1 = level - 1 / 10 := by
    unfold firingLogGain
    rw [Real.exp_log aPos, div_mul_cancel₀ _ rPos.ne']
  have hF' : Real.exp (firingLogGain level) = (level - 1 / 10) / response 1 := by
    unfold firingLogGain; rw [Real.exp_log aPos]
  unfold restPeak rphase
  rw [cast_pred m hm]
  obtain ⟨φ, hφ⟩ : ∃ φ, φ = firingLogGain level - (z₀ + ((m : ℝ) - 1) * d) := ⟨_, rfl⟩
  rw [← hφ]
  have expPos := Real.exp_pos φ
  constructor
  · rw [show z₀ + ((m : ℝ) - 1) * d = firingLogGain level - φ by linarith, Real.exp_sub,
      Real.exp_neg, hF']
    field_simp
    ring
  · rw [show z₀ + (m : ℝ) * d = firingLogGain level + (d - φ) by linarith, Real.exp_add, hF']
    field_simp
    ring

/-! ## The need over the whole rest-charge band, and the training count -/

/-- The firing log-gain of the largest rest charge is at most `1/8000` below
that of the exact rest charge (same estimate as in `needIs_of_tolerance`). -/
theorem firingLogGain_band_gap {level : ℝ} (fire : 19 / 20 ≤ level) :
    firingLogGain level - Real.log ((level - 1 / 10 - 1 / 10000) / response 1) ≤ 1 / 8000 := by
  have rPos := response_one_pos
  have xPos : (0 : ℝ) < level - 1 / 10 - 1 / 10000 := by linarith
  unfold firingLogGain
  rw [Real.log_div (by linarith) rPos.ne', Real.log_div xPos.ne' rPos.ne']
  have ratio := Real.log_le_sub_one_of_pos
    (div_pos (show (0 : ℝ) < level - 1 / 10 by linarith) xPos)
  rw [Real.log_div (by linarith) xPos.ne'] at ratio
  have bound : (level - 1 / 10) / (level - 1 / 10 - 1 / 10000) - 1 ≤ 1 / 8000 := by
    rw [div_sub_one xPos.ne', div_le_iff₀ xPos]
    linarith
  linarith

/-- **Window with the charge band.** If the phase leaves `1/8000 + E` of
room below and `E` above, every start log-gain within `E` of `z₀` needs
exactly `m` doses in the sense of `NeedIs` (silent below `m`, firing from
`m` on, for every rest charge in `[1/10, 1/10 + 10⁻⁴]`). -/
theorem native_window_needIs {z₀ d level E e : ℝ} {m : ℕ} (fire : 19 / 20 ≤ level)
    (hm : 0 < m) (hd : 0 ≤ d) (he : |e| ≤ E)
    (hlo : 1 / 8000 + E < rphase z₀ d (firingLogGain level) m)
    (hhi : rphase z₀ d (firingLogGain level) m + E ≤ d) :
    NeedIs level d (z₀ + e) m := by
  have rPos := response_one_pos
  have ⟨elo, ehi⟩ := abs_le.mp he
  have gap := firingLogGain_band_gap fire
  unfold rphase at hlo hhi
  rw [cast_pred m hm] at hlo hhi
  apply needIs_of_peaks hd
  · intro k hk
    have mk : (k : ℝ) = (m : ℝ) - 1 := by
      rw [← cast_pred m hm]; exact_mod_cast (by omega : k = m - 1)
    have xPos : (0 : ℝ) < level - 1 / 10 - 1 / 10000 := by linarith
    have under : z₀ + e + k * d < Real.log ((level - 1 / 10 - 1 / 10000) / response 1) := by
      rw [mk]; linarith
    have grow := Real.exp_lt_exp.mpr under
    rw [Real.exp_log (div_pos xPos rPos)] at grow
    have scaled := mul_lt_mul_of_pos_right grow rPos
    rw [div_mul_cancel₀ _ rPos.ne'] at scaled
    linarith
  · have reachGain : firingLogGain level ≤ z₀ + e + m * d := by nlinarith
    have xPos : (0 : ℝ) < level - 1 / 10 := by linarith
    have grow := Real.exp_le_exp.mpr reachGain
    unfold firingLogGain at grow
    rw [Real.exp_log (div_pos xPos rPos)] at grow
    have scaled := mul_le_mul_of_nonneg_right grow rPos.le
    rw [div_mul_cancel₀ _ rPos.ne'] at scaled
    linarith

/-- **Training count.** Under the same window, any native training record
(`Trained`) of `n` pulses from a start log-gain within `E` of `z₀` and a rest
charge in the band writes exactly `min n m` doses, and the other pulses fire
(`Trained.counts`). -/
theorem native_window_trained {level d E e : ℝ} {z₀ : ℝ} {m n f : ℕ} {q₀ q z : ℝ}
    (fire : 19 / 20 ≤ level) (hm : 0 < m) (hd : 0 ≤ d) (he : |e| ≤ E)
    (hlo : 1 / 8000 + E < rphase z₀ d (firingLogGain level) m)
    (hhi : rphase z₀ d (firingLogGain level) m + E ≤ d)
    (run : Trained level d n f q₀ (z₀ + e) q z) (qlo : 1 / 10 ≤ q₀) (qhi : q₀ ≤ 1 / 10 + 1 / 10000) :
    z = z₀ + e + ((min n m : ℕ) : ℝ) * d ∧ f = n - min n m :=
  run.counts m (native_window_needIs fire hm hd he hlo hhi) qlo qhi

/-! ## The trim in physical terms -/

/-- **Trim effect on the stop.** Raising the stored log-gain by `t ∈ [0, d)`
lowers the stop by at most one. -/
theorem native_trim_shift {z₀ d F t : ℝ} {m n : ℕ} (ht0 : 0 ≤ t) (ht : t < d)
    (hm : RFirstReach z₀ d F m) (hn : RFirstReach (z₀ + t) d F n) : n ≤ m ∧ m ≤ n + 1 := by
  constructor
  · by_contra hc
    have := hn.2 m (by omega)
    have := hm.1
    linarith
  · by_contra hc
    have := hm.2 (n + 1) (by omega)
    have := hn.1
    push_cast at *
    linarith

/-- **Explicit trim.** For a target phase `target ∈ (0, d]` with
`z₀ + target ≤ F`, the shift `t = x - ⌊x/d⌋·d` (`x = F - z₀ - target`) lies
in `[0, d)`, the new stop is `⌊x/d⌋ + 1`, and the new phase is `target`. -/
theorem native_trim_exists {z₀ d F target : ℝ} (hd : 0 < d) (h1 : 0 < target)
    (h2 : target ≤ d) (hroom : z₀ + target ≤ F) :
    let x := F - z₀ - target
    let t := x - ⌊x / d⌋₊ * d
    0 ≤ t ∧ t < d ∧ RFirstReach (z₀ + t) d F (⌊x / d⌋₊ + 1) ∧
      rphase (z₀ + t) d F (⌊x / d⌋₊ + 1) = target := by
  intro x t
  have xNon : 0 ≤ x / d := div_nonneg (by simp only [x]; linarith) hd.le
  have fl := Nat.floor_le xNon
  have lt := Nat.lt_floor_add_one (x / d)
  rw [le_div_iff₀ hd] at fl
  rw [div_lt_iff₀ hd] at lt
  have ht : t = x - ⌊x / d⌋₊ * d := rfl
  refine ⟨by linarith, by linarith, ⟨?_, fun k hk => ?_⟩, ?_⟩
  · push_cast; simp only [x] at *; nlinarith
  · have : (k : ℝ) ≤ ⌊x / d⌋₊ := by exact_mod_cast (by omega : k ≤ ⌊x / d⌋₊)
    simp only [x] at *
    nlinarith
  · unfold rphase
    simp only [Nat.add_sub_cancel]
    simp only [x] at *
    linarith

/-- **The precondition is needed.** A trim `t ≥ 0` giving a positive phase
`target` at any stop satisfies `z₀ + t + target ≤ F` (for `d ≥ 0`). -/
theorem native_trim_needed {z₀ d F t target : ℝ} {n : ℕ} (hd : 0 ≤ d)
    (hp : rphase (z₀ + t) d F n = target) : z₀ + t + target ≤ F := by
  unfold rphase at hp
  have : (0 : ℝ) ≤ ((n - 1 : ℕ) : ℝ) * d := mul_nonneg (Nat.cast_nonneg _) hd
  linarith

/-- **Centred trim.** At the phase `d/2` the window holds iff `2E < d`. -/
theorem native_centre_iff (d E : ℝ) : (E < d / 2 ∧ d / 2 + E ≤ d) ↔ 2 * E < d := by
  constructor
  · intro ⟨h, _⟩; linarith
  · intro h; constructor <;> linarith

/-- **The native search already centres.** A start log-gain at
`needCentre level d m` (used by `probeCell_dose` and `needIs_of_tolerance`)
has stop `m` and phase exactly `d/2` at the rest charge. -/
theorem needCentre_phase (level : ℝ) {d : ℝ} {m : ℕ} (hd : 0 < d) (hm : 0 < m) :
    RFirstReach (needCentre level d m) d (firingLogGain level) m ∧
      rphase (needCentre level d m) d (firingLogGain level) m = d / 2 := by
  unfold needCentre
  refine ⟨⟨by nlinarith, fun k hk => ?_⟩, ?_⟩
  · have : (k : ℝ) ≤ (m : ℝ) - 1 := by
      have : k ≤ m - 1 := by omega
      have := (Nat.cast_le (α := ℝ)).mpr this
      rwa [cast_pred m hm] at this
    nlinarith
  · unfold rphase
    rw [cast_pred m hm]
    ring

/-! ## The physical domain -/

/-- The gain cap of a port of a cell in the physical fabrication box is at
least `18/5`. -/
theorem cap_lower {n : ℕ} {θ : Fin n → Parameters} {ε : ℝ} (box : PhysicalBox θ ε)
    (i : Fin n) (p : Port) : 18 / 5 ≤ (θ i).cap p := by
  have h := ((box.2 i p).1).1
  rcases box.1 with rfl | rfl <;> linarith

/-- The firing log-gain of a FIRE level at most `21/20` is below the log of
every cap of at least `18/5`. -/
theorem firingLogGain_le_log_cap {level cap : ℝ} (fire : 19 / 20 ≤ level)
    (fire' : level ≤ 21 / 20) (hcap : 18 / 5 ≤ cap) :
    firingLogGain level ≤ Real.log cap := by
  have r1 := response_one_lower
  have rPos := response_one_pos
  unfold firingLogGain
  apply Real.log_le_log (div_pos (by linarith) rPos)
  rw [div_le_iff₀ rPos]
  nlinarith

/-- **The trimmed start stays in the domain.** A trimmed start log-gain below
the firing log-gain satisfies the cap clause `z ≤ log cap` of `RestState`
for every cell in the physical box. -/
theorem trimmed_start_below_cap {n : ℕ} {θ : Fin n → Parameters} {ε level z : ℝ}
    (box : PhysicalBox θ ε) (i : Fin n) (p : Port) (fire : 19 / 20 ≤ level)
    (fire' : level ≤ 21 / 20) (below : z < firingLogGain level) :
    z ≤ Real.log ((θ i).cap p) :=
  le_trans below.le (firingLogGain_le_log_cap fire fire' (cap_lower box i p))

/-- **The trained gain stays below the cap.** For the dose `8·(upper - lower)`
with the thresholds of `stop_training_exists`, the log-gain at the stop of
any start (trimmed or not) with a positive stop is strictly below the log of
every cap of at least `18/5`, so the memory never saturates. -/
theorem trained_below_cap {z₀ level upper lower cap : ℝ} {m : ℕ}
    (fire : 19 / 20 ≤ level) (fire' : level ≤ 21 / 20)
    (bounds : 1 / 200 ≤ lower ∧ lower < upper ∧ upper ≤ 2 / 25) (hcap : 18 / 5 ≤ cap)
    (hm : 0 < m) (h : RFirstReach z₀ (8 * (upper - lower)) (firingLogGain level) m) :
    z₀ + m * (8 * (upper - lower)) < Real.log cap := by
  have silentGain := h.2 (m - 1) (by omega)
  rw [cast_pred m hm] at silentGain
  have silent : ¬ PulseFires (1 / 10) (Real.exp (z₀ + ((m : ℝ) - 1) * (8 * (upper - lower))))
      level := by
    rw [pulseFires_rest_iff (by linarith)]
    exact not_le.mpr silentGain
  have room := silent_room le_rfl fire' bounds silent
  have e : z₀ + ((m : ℝ) - 1) * (8 * (upper - lower)) + 8 * (upper - lower) =
      z₀ + m * (8 * (upper - lower)) := by ring
  rw [e] at room
  rw [Real.lt_log_iff_exp_lt (by linarith)]
  linarith

/-! ## The guarded model is the integer instance -/

/-- **Integer instance.** The least reaching stop and the phase of the
guarded model (`IsFirstReach`, `phaseAt` on natural numbers) are those of
the native ladder read with real numbers. -/
theorem isFirstReach_cast (s0 D thr n : ℕ) :
    IsFirstReach s0 D thr n ↔ RFirstReach s0 D thr n := by
  unfold IsFirstReach RFirstReach
  constructor
  · intro ⟨h1, h2⟩
    refine ⟨?_, fun k hk => ?_⟩
    · rw [mul_comm]; exact_mod_cast h1
    · rw [mul_comm]; exact_mod_cast h2 k hk
  · intro ⟨h1, h2⟩
    refine ⟨?_, fun k hk => ?_⟩
    · rw [mul_comm] at h1; exact_mod_cast h1
    · have := h2 k hk; rw [mul_comm] at this; exact_mod_cast this

theorem phaseAt_cast (s0 D thr n : ℕ) (hn : 0 < n) (h : IsFirstReach s0 D thr n) :
    (phaseAt s0 D thr n : ℝ) = rphase s0 D thr n := by
  have ⟨hlo, _⟩ := (isFirstReach_iff s0 D thr n hn).1 h
  unfold phaseAt rphase
  rw [Nat.cast_sub hlo.le]
  push_cast
  ring

end LearnedCoincidence.MarginTrim.Native
