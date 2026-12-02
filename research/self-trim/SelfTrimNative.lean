import MarginNative
import Search.SuccessiveSearch

/-! Self-trim of the native (real-valued) cell.

A port stores a log-gain `z`. A silent pulse writes the dose
`8·(upper - lower)` set by the ERROR threshold `upper` and the READY
threshold `lower`. The self-trim writes one fractional dose `t'` by
changing the two levels for one pulse, then training resumes with the
normal levels. The crossing is `c = F - z₀` with `F = firingLogGain level`;
the measurement `ĉ` is a hypothesis `|ĉ - c| ≤ ε` (the native model has no
closed write gate: a pulse that does not fire always writes). -/
namespace LearnedCoincidence.SelfTrim.Native

open RecursiveLearning.Native KernelR.Hybrid Set LearnedCoincidence.MarginTrim.Native

/-! ## 1. Which doses the level box allows -/

/-- **Dose range of one write.** With `7/100 ≤ upper ≤ 2/25` and
`1/200 ≤ lower < upper` (the domain of the native training theorems), one
write can have exactly the doses in `(0, 3/5]`. There is no positive minimum
dose; a zero shift needs no write. -/
theorem dose_range (t : ℝ) :
    (∃ upper lower : ℝ, (7 / 100 ≤ upper ∧ upper ≤ 2 / 25) ∧ (1 / 200 ≤ lower ∧ lower < upper) ∧
      8 * (upper - lower) = t) ↔ 0 < t ∧ t ≤ 3 / 5 := by
  constructor
  · rintro ⟨u, l, ⟨_, hu⟩, ⟨hl, hlu⟩, rfl⟩
    constructor <;> linarith
  · intro ⟨h0, h1⟩
    exact ⟨2 / 25, 2 / 25 - t / 8, ⟨by norm_num, le_rfl⟩, ⟨by linarith, by linarith⟩, by ring⟩

/-- **Levels for a fractional dose.** Keep `upper` and raise `lower` to
`lower' = upper - t'/8`. For every `t' ∈ (0, d)` with `d = 8·(upper - lower)`,
the levels stay in the domain and the dose of the write is exactly `t'`. So
one fractional write always realises the shift. -/
theorem trim_levels {upper lower t : ℝ} (exit : 1 / 200 ≤ lower ∧ lower < upper) (h0 : 0 < t)
    (ht : t < 8 * (upper - lower)) :
    (1 / 200 ≤ upper - t / 8 ∧ upper - t / 8 < upper) ∧ 8 * (upper - (upper - t / 8)) = t ∧
      lower < upper - t / 8 := by
  refine ⟨⟨by linarith, by linarith⟩, by ring, by linarith⟩

/-! ## 2. The self-trim in log-gain units -/

/-- The fractional dose computed from the measurement `ĉ`. -/
noncomputable def selfShiftR (chat d T : ℝ) : ℝ := (chat - T) - ⌊(chat - T) / d⌋₊ * d

/-- The stop of the self-trimmed port. -/
noncomputable def selfStopR (chat d T : ℝ) : ℕ := ⌊(chat - T) / d⌋₊ + 1

/-- **Native self-trim.** Precondition `z₀ + d ≤ F`. With `|ĉ - (F - z₀)| ≤ ε`
and a target `T` with `ε < T`, `T + ε ≤ d`, the shift `t' = selfShiftR ĉ d T`
lies in `[0, d)`, the stop is `selfStopR ĉ d T`, and the phase is exactly
`T + (F - z₀) - ĉ`, within `ε` of `T` (no rounding with real levels). -/
theorem native_self_trim {z₀ d F chat T ε : ℝ} (hd : 0 < d) (hroom : z₀ + d ≤ F)
    (hm : |chat - (F - z₀)| ≤ ε) (hT1 : ε < T) (hT2 : T + ε ≤ d) :
    0 ≤ selfShiftR chat d T ∧ selfShiftR chat d T < d ∧
    RFirstReach (z₀ + selfShiftR chat d T) d F (selfStopR chat d T) ∧
    rphase (z₀ + selfShiftR chat d T) d F (selfStopR chat d T) = T + (F - z₀) - chat ∧
    |rphase (z₀ + selfShiftR chat d T) d F (selfStopR chat d T) - T| ≤ ε := by
  have ⟨m1, m2⟩ := abs_le.mp hm
  have h := native_trim_exists (z₀ := z₀) (F := F) (target := T + (F - z₀) - chat) hd
    (by linarith) (by linarith) (by linarith)
  have e : F - z₀ - (T + (F - z₀) - chat) = chat - T := by ring
  simp only [e] at h
  obtain ⟨a, b, c, d'⟩ := h
  refine ⟨a, b, c, d', ?_⟩
  unfold selfShiftR selfStopR
  rw [d', abs_le]
  constructor <;> linarith

/-- **Exact requirement on ε at the exact rest charge.** For every
measurement within `ε`, the self-trimmed port has the native window with
error `E` (`native_window_iff`: every start within `E` keeps the stop) iff
`E + ε < T` and `T + ε + E ≤ d`. -/
theorem native_self_window_iff {z₀ d F T ε E : ℝ} (hd : 0 < d) (hroom : z₀ + d ≤ F)
    (hε : 0 ≤ ε) (hT1 : ε < T) (hT2 : T + ε ≤ d) :
    (∀ chat, |chat - (F - z₀)| ≤ ε →
      E < rphase (z₀ + selfShiftR chat d T) d F (selfStopR chat d T) ∧
      rphase (z₀ + selfShiftR chat d T) d F (selfStopR chat d T) + E ≤ d) ↔
    E + ε < T ∧ T + ε + E ≤ d := by
  constructor
  · intro h
    have lo := h (F - z₀ + ε) (by rw [show F - z₀ + ε - (F - z₀) = ε by ring, abs_of_nonneg hε])
    have hi := h (F - z₀ - ε) (by
      rw [show F - z₀ - ε - (F - z₀) = -ε by ring, abs_neg, abs_of_nonneg hε])
    rw [(native_self_trim hd hroom (by
      rw [show F - z₀ + ε - (F - z₀) = ε by ring, abs_of_nonneg hε]) hT1 hT2).2.2.2.1] at lo
    rw [(native_self_trim hd hroom (by
      rw [show F - z₀ - ε - (F - z₀) = -ε by ring, abs_neg, abs_of_nonneg hε]) hT1 hT2).2.2.2.1]
      at hi
    constructor <;> linarith [lo.1, hi.2]
  · intro ⟨h1, h2⟩ chat hm
    have ⟨m1, m2⟩ := abs_le.mp hm
    rw [(native_self_trim hd hroom hm hT1 hT2).2.2.2.1]
    constructor <;> linarith

/-- **Best target.** Some target gives the native window for every
measurement within `ε` iff `2(E + ε) < d`; the centred target `d/2` works. So
the explicit bound at the exact rest charge is `ε < d/2 - E`. -/
theorem native_self_window_exists_iff {z₀ d F ε E : ℝ} (hd : 0 < d) (hroom : z₀ + d ≤ F)
    (hε : 0 ≤ ε) (hE : 0 ≤ E) :
    (∃ T, ε < T ∧ T + ε ≤ d ∧ ∀ chat, |chat - (F - z₀)| ≤ ε →
      E < rphase (z₀ + selfShiftR chat d T) d F (selfStopR chat d T) ∧
      rphase (z₀ + selfShiftR chat d T) d F (selfStopR chat d T) + E ≤ d) ↔
    2 * (E + ε) < d := by
  constructor
  · intro ⟨T, h1, h2, h⟩
    have := (native_self_window_iff hd hroom hε h1 h2).1 h
    linarith
  · intro h
    refine ⟨d / 2, by linarith, by linarith, ?_⟩
    exact (native_self_window_iff hd hroom hε (by linarith) (by linarith)).2
      ⟨by linarith, by linarith⟩

/-- **Native window over the rest-charge band (`native_window_needIs`).**
With `1/8000 + E + ε < T` and `T + ε + E ≤ d`, every start within `E` of the
self-trimmed start needs exactly `selfStopR ĉ d T` doses in the sense of
`NeedIs`, for every rest charge in `[1/10, 1/10 + 10⁻⁴]`. -/
theorem native_self_needIs {z₀ d level chat T ε E e : ℝ} (fire : 19 / 20 ≤ level)
    (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (hT1 : ε < T) (hT2 : T + ε ≤ d)
    (he : |e| ≤ E) (hlo : 1 / 8000 + E + ε < T) (hhi : T + ε + E ≤ d) :
    NeedIs level d (z₀ + selfShiftR chat d T + e) (selfStopR chat d T) := by
  have ⟨_, _, _, _, hp⟩ := native_self_trim hd hroom hm hT1 hT2
  have ⟨p1, p2⟩ := abs_le.mp hp
  exact native_window_needIs fire (by unfold selfStopR; omega) hd.le he (by linarith)
    (by linarith)

/-- **Centred target, explicit bound.** With `T = d/2`, the condition is
`1/8000 + E + ε < d/2`, that is `ε < d/2 - E - 1/8000`. -/
theorem native_self_needIs_centred {z₀ d level chat ε E e : ℝ} (fire : 19 / 20 ≤ level)
    (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (he : |e| ≤ E)
    (hbound : 1 / 8000 + E + ε < d / 2) :
    NeedIs level d (z₀ + selfShiftR chat d (d / 2) + e) (selfStopR chat d (d / 2)) := by
  have hE : 0 ≤ E := le_trans (abs_nonneg e) he
  exact native_self_needIs fire hd hroom hm (by linarith) (by linarith) he (by linarith)
    (by linarith)

/-- **Training count after the self-trim.** Under the centred bound, any
training record of `n` pulses from a start within `E` of the self-trimmed
start writes exactly `min n m` normal doses, `m = selfStopR ĉ d (d/2)`. -/
theorem native_self_trained {z₀ d level chat ε E e : ℝ} {n f : ℕ} {q₀ q z : ℝ}
    (fire : 19 / 20 ≤ level) (hd : 0 < d) (hroom : z₀ + d ≤ firingLogGain level)
    (hm : |chat - (firingLogGain level - z₀)| ≤ ε) (he : |e| ≤ E)
    (hbound : 1 / 8000 + E + ε < d / 2)
    (run : Trained level d n f q₀ (z₀ + selfShiftR chat d (d / 2) + e) q z)
    (qlo : 1 / 10 ≤ q₀) (qhi : q₀ ≤ 1 / 10 + 1 / 10000) :
    z = z₀ + selfShiftR chat d (d / 2) + e + ((min n (selfStopR chat d (d / 2)) : ℕ) : ℝ) * d ∧
      f = n - min n (selfStopR chat d (d / 2)) :=
  run.counts _ (native_self_needIs_centred fire hd hroom hm he hbound) qlo qhi

/-! ## 3. Measurement range of a FIRE-level sweep -/

/-- A higher FIRE level needs a higher log-gain. -/
theorem firingLogGain_lt {l₁ l₂ : ℝ} (h1 : 1 / 10 < l₁) (h : l₁ < l₂) :
    firingLogGain l₁ < firingLogGain l₂ := by
  have rPos := response_one_pos
  unfold firingLogGain
  exact Real.log_lt_log (div_pos (by linarith) rPos) (div_lt_div_of_pos_right (by linarith) rPos)

/-- **Range of a FIRE-level sweep.** At the exact rest charge a read at level
`ℓ` fires iff `z ≥ firingLogGain ℓ` (`pulseFires_rest_iff`). Over the native
FIRE levels `[19/20, 21/20]` the probed log-gain spans exactly
`log (19/17)`, between `2/19` and `2/17`. A full period of the phase is
covered only when `d ≤ log (19/17)`; the nominal dose `1/20` is inside, the
largest dose `3/5` of the level box is not. -/
theorem fireLevel_span :
    firingLogGain (21 / 20) - firingLogGain (19 / 20) = Real.log (19 / 17) ∧
    2 / 19 ≤ Real.log (19 / 17) ∧ Real.log (19 / 17) ≤ 2 / 17 ∧
    (1 / 20 : ℝ) < Real.log (19 / 17) ∧ Real.log (19 / 17) < 3 / 5 := by
  have rPos := response_one_pos
  have span : firingLogGain (21 / 20) - firingLogGain (19 / 20) = Real.log (19 / 17) := by
    unfold firingLogGain
    rw [← Real.log_div (div_pos (by norm_num) rPos).ne' (div_pos (by norm_num) rPos).ne']
    congr 1
    field_simp
    norm_num
  have up := Real.log_le_sub_one_of_pos (show (0 : ℝ) < 19 / 17 by norm_num)
  have low := Real.log_le_sub_one_of_pos (show (0 : ℝ) < 17 / 19 by norm_num)
  have inv : Real.log (17 / 19) = - Real.log (19 / 17) := by
    rw [show (17 / 19 : ℝ) = (19 / 17)⁻¹ by norm_num, Real.log_inv]
  rw [inv] at low
  refine ⟨span, by linarith, by linarith, by linarith, by linarith⟩

/-! ## 4. The fractional write at execution level -/

/-- A pulse from a charge at most `1/10 + 10⁻⁴` does not fire when the peak with
the largest rest charge stays under the FIRE level. -/
theorem quiet_of_peak {c z level : ℝ} (hi : c ≤ 1 / 10 + 1 / 10000)
    (below : 1 / 10 + 1 / 10000 + Real.exp z * response 1 < level) :
    ¬ PulseFires c (Real.exp z) level := by
  rintro ⟨τ, hτ, reach⟩
  rw [readyPulse_from] at reach
  have decay := decay_upper (show c - 1 / 10 ≤ 1 / 10000 by linarith) (by norm_num)
    (show (0 : ℝ) ≤ 1 / 2 by norm_num) hτ.1
  have rise := response_strictMono_pulse.monotoneOn hτ
    (show (1 : ℝ) ∈ Icc (0 : ℝ) 1 from ⟨zero_le_one, le_rfl⟩) hτ.2
  have drive := mul_le_mul_of_nonneg_left rise (Real.exp_pos z).le
  linarith

/-- Below the crossing by more than `1/8000`, no pulse from a charge at
most `1/10 + 10⁻⁴` fires. -/
theorem quiet_of_gap {c z level : ℝ} (fire : 19 / 20 ≤ level)
    (hi : c ≤ 1 / 10 + 1 / 10000) (gap : z + 1 / 8000 < firingLogGain level) :
    ¬ PulseFires c (Real.exp z) level := by
  have rPos := response_one_pos
  have g := firingLogGain_band_gap fire
  have xPos : (0 : ℝ) < level - 1 / 10 - 1 / 10000 := by linarith
  have under : z < Real.log ((level - 1 / 10 - 1 / 10000) / response 1) := by linarith
  have grow := Real.exp_lt_exp.mpr under
  rw [Real.exp_log (div_pos xPos rPos)] at grow
  have scaled := mul_lt_mul_of_pos_right grow rPos
  rw [div_mul_cancel₀ _ rPos.ne'] at scaled
  exact quiet_of_peak hi (by linarith)

/-- **The fractional write.** A rested cell whose port is below its crossing
by more than `1/8000` receives one pulse with the levels `(upper, lower')`
(parameters `θ'`). The pulse is silent and writes exactly
`8·(upper - lower')`; no other port changes. The end state is rested for
`θ'` and also for the normal parameters `θ`, as soon as `θ` and `θ'` have the
same caps (`RestState` reads `θ` only through the caps), so normal training
can resume with `θ`. -/
theorem native_trim_write {θ' θ : Fin 1 → Parameters} {ε : ℝ} {p : Port}
    {upper lower' level rest : ℝ} {s : Snapshot 1} {later : List (Delivery 1)}
    (box : @PhysicalBox 1 θ' ε) (config : PortConfig θ' p upper lower' level)
    (fire : 19 / 20 ≤ level ∧ level ≤ 21 / 20)
    (entry : 7 / 100 ≤ upper ∧ upper ≤ 2 / 25) (exit : 1 / 200 ≤ lower' ∧ lower' < upper)
    (state : RestState θ' s) (recovery : 7 / 100 ≤ s.x 0 .b ∧ s.x 0 .b ≤ 1 / 10)
    (queue : s.pending = (⟨0, p, s.time⟩ : Delivery 1) :: later)
    (wait : s.time + 22 ≤ rest) (laterDue : ∀ d ∈ later, rest ≤ d.due)
    (gap : s.x 0 (.z p) + 1 / 8000 < firingLogGain level)
    (caps : ∀ q, (θ 0).cap q = (θ' 0).cap q) :
    ∃ u, Runs θ' s u 0 ∧ RestState θ' u ∧ RestState θ u ∧ u.time = rest ∧ u.pending = later ∧
      u.x 0 (.z p) = s.x 0 (.z p) + 8 * (upper - lower') ∧
      (∀ q ≠ p, u.x 0 (.z q) = s.x 0 (.z q)) ∧ u.x 0 .b = s.x 0 .b := by
  obtain ⟨u, rested, date, pend, others, b, outcome⟩ :=
    training_step_exists box config fire entry exit state recovery queue wait laterDue
  rcases outcome with ⟨_, run, learned⟩ | ⟨fired, _, _, _⟩
  · refine ⟨u, run, rested, ⟨rested.main, rested.aux, rested.raw, rested.charge, rested.sensors,
      rested.recovery, rested.energy, fun q => by rw [caps]; exact rested.caps q⟩,
      date, pend, learned, others, b⟩
  · exact absurd fired (quiet_of_gap fire.1 state.charge.2 gap)

/-- **The self-trim write.** With the levels `(upper, upper - t'/8)` for one
pulse, the write adds exactly `t'` to the stored log-gain, for every
`t' ∈ (0, d)`, `d = 8·(upper - lower)`. -/
theorem native_self_trim_write {θ' θ : Fin 1 → Parameters} {ε : ℝ} {p : Port}
    {upper lower level rest t : ℝ} {s : Snapshot 1} {later : List (Delivery 1)}
    (exit : 1 / 200 ≤ lower ∧ lower < upper) (h0 : 0 < t) (ht : t < 8 * (upper - lower))
    (box : @PhysicalBox 1 θ' ε) (config : PortConfig θ' p upper (upper - t / 8) level)
    (fire : 19 / 20 ≤ level ∧ level ≤ 21 / 20)
    (entry : 7 / 100 ≤ upper ∧ upper ≤ 2 / 25)
    (state : RestState θ' s) (recovery : 7 / 100 ≤ s.x 0 .b ∧ s.x 0 .b ≤ 1 / 10)
    (queue : s.pending = (⟨0, p, s.time⟩ : Delivery 1) :: later)
    (wait : s.time + 22 ≤ rest) (laterDue : ∀ d ∈ later, rest ≤ d.due)
    (gap : s.x 0 (.z p) + 1 / 8000 < firingLogGain level)
    (caps : ∀ q, (θ 0).cap q = (θ' 0).cap q) :
    ∃ u, Runs θ' s u 0 ∧ RestState θ u ∧ u.time = rest ∧ u.pending = later ∧
      u.x 0 (.z p) = s.x 0 (.z p) + t ∧ (∀ q ≠ p, u.x 0 (.z q) = s.x 0 (.z q)) ∧
      u.x 0 .b = s.x 0 .b := by
  have ⟨lv, dose, _⟩ := trim_levels exit h0 ht
  obtain ⟨u, run, _, restedθ, date, pend, learned, others, b⟩ :=
    native_trim_write box config fire entry lv state recovery queue wait laterDue gap caps
  exact ⟨u, run, restedθ, date, pend, by rw [learned, dose], others, b⟩

/-- **The hypotheses are satisfiable.** The explicit cells
`doseParameters upper lower` (FIRE level 1) of the native search are in the
physical box and configured for any levels of the domain; two of them that
differ only in their levels have the same caps. -/
theorem doseParameters_ready {upper lower upper' lower' : ℝ} (p : Port)
    (entry : 7 / 100 ≤ upper ∧ upper ≤ 2 / 25) (exit : 1 / 200 ≤ lower ∧ lower < upper) :
    @PhysicalBox 1 (fun _ => doseParameters upper lower) (1 / 10) ∧
    PortConfig (fun _ => doseParameters upper lower) p upper lower 1 ∧
    ∀ q, ((fun _ => doseParameters upper' lower') (0 : Fin 1) : Parameters).cap q =
      ((fun _ => doseParameters upper lower) (0 : Fin 1) : Parameters).cap q := by
  have c := probeCell_band 1 (z := needCentre 1 (1 / 20) 1) (by simp; norm_num)
  refine ⟨c.box, ⟨rfl, rfl, rfl, fun _ => rfl, fun _ => rfl, rfl, rfl, fun _ => ⟨?_, ?_, ?_⟩⟩,
    fun _ => rfl⟩
  · show 0 < lower; linarith [exit.1]
  · show lower ≤ upper; linarith [exit.2]
  · show upper < 1; linarith [entry.2]

end LearnedCoincidence.SelfTrim.Native
