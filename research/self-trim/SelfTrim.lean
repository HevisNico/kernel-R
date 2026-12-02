import MarginStrong
import MarginUniform

/-! Self-trim of a guarded `Cell`: measure the crossing with read-only
probes, write one fractional dose computed from the measurement, then train
with the normal dose.

The crossing of a group with initial score `s0` is `c = thr - s0`: the
score the group still needs to reach the threshold. A measurement `ĉ` with
`|ĉ - c| ≤ ε` is written `ĉ ≤ c + ε ∧ c ≤ ĉ + ε`. -/
namespace LearnedCoincidence.SelfTrim

open LearnedCoincidence.Layered LearnedCoincidence.MarginTrim

/-! ## 1. Measurement with read-only probes

A read with the write gate closed returns one bit and writes nothing. A
probe offset `b` is added to the read score only, so the read fires iff
`thr ≤ s0 + b`, that is iff `c ≤ b`. The offset is the swept read
parameter; the `Cell` record has no such parameter, so the comparator is an
abstract hypothesis `∀ b, fires b = decide (c ≤ b)`. -/

/-- Ladder of probes spaced `r`, from probe `j` on, with `n` more probes:
the first probe that fires, or the last probe. -/
def ladder (fires : Nat → Bool) (r : Nat) : Nat → Nat → Nat
  | j, 0 => r * j
  | j, n + 1 => if fires (r * j) then r * j else ladder fires r (j + 1) n

theorem ladder_spec (fires : Nat → Bool) (r c : Nat) (hfires : ∀ b, fires b = decide (c ≤ b)) :
    ∀ n j, r * j < c + r → c ≤ r * (j + n) →
      c ≤ ladder fires r j n ∧ ladder fires r j n < c + r := by
  intro n
  induction n with
  | zero => intro j h1 h2; simp only [ladder]; simp at h2; omega
  | succ n ih =>
    intro j h1 h2
    simp only [ladder]
    by_cases hc : c ≤ r * j
    · have hf : fires (r * j) = true := by rw [hfires]; simpa using hc
      simp only [hf, ↓reduceIte]; omega
    · have hf : fires (r * j) = false := by rw [hfires]; simpa using hc
      simp only [hf, Bool.false_eq_true, ↓reduceIte]
      have : r * (j + 1) = r * j + r := Nat.mul_succ r j
      exact ih (j + 1) (by omega) (by rw [show j + 1 + n = j + (n + 1) by omega]; exact h2)

/-- **Ladder measurement.** Probes `0, r, 2r, …, rn` with `c ≤ rn` give a
measurement `ĉ` with `c ≤ ĉ < c + r`: the error is one-sided, at most
`r - 1`, so `|ĉ - c| ≤ ε` with `ε = r - 1`. At most `n + 1` reads. -/
theorem ladder_measure (fires : Nat → Bool) (r c n : Nat) (hr : 0 < r)
    (hfires : ∀ b, fires b = decide (c ≤ b)) (hrange : c ≤ r * n) :
    c ≤ ladder fires r 0 n ∧ ladder fires r 0 n ≤ c + (r - 1) := by
  have := ladder_spec fires r c hfires n 0 (by omega) (by simpa using hrange)
  omega

/-- Bisection: `lo` is the low end of an interval of width `2 ^ K` known to
contain `c` as `lo < c ≤ lo + 2 ^ K`; `k` more reads halve it `k` times;
the result is the high end of the final interval. -/
def bisect (fires : Nat → Bool) : Nat → Nat → Nat → Nat
  | lo, K, 0 => lo + 2 ^ K
  | lo, 0, _ + 1 => lo + 1
  | lo, K + 1, k + 1 =>
    if fires (lo + 2 ^ K) then bisect fires lo K k else bisect fires (lo + 2 ^ K) K k

theorem bisect_spec (fires : Nat → Bool) (c : Nat) (hfires : ∀ b, fires b = decide (c ≤ b)) :
    ∀ k lo K, lo < c → c ≤ lo + 2 ^ K →
      c ≤ bisect fires lo K k ∧ bisect fires lo K k < c + 2 ^ (K - k) := by
  intro k
  induction k with
  | zero => intro lo K h1 h2; simp only [bisect, Nat.sub_zero]; omega
  | succ k ih =>
    intro lo K h1 h2
    cases K with
    | zero => simp only [bisect]; simp at h2 ⊢; omega
    | succ K =>
      simp only [bisect]
      have hpow : 2 ^ (K + 1) = 2 ^ K + 2 ^ K := by rw [Nat.pow_succ]; omega
      have hsub : K + 1 - (k + 1) = K - k := by omega
      rw [hsub]
      by_cases hc : c ≤ lo + 2 ^ K
      · have hf : fires (lo + 2 ^ K) = true := by rw [hfires]; simpa using hc
        simp only [hf, ↓reduceIte]
        exact ih lo K h1 hc
      · have hf : fires (lo + 2 ^ K) = false := by rw [hfires]; simpa using hc
        simp only [hf, Bool.false_eq_true, ↓reduceIte]
        exact ih (lo + 2 ^ K) K (by omega) (by omega)

/-- **Bisection measurement.** With `0 < c ≤ 2 ^ K`, `k` reads give a
measurement `ĉ` with `c ≤ ĉ < c + 2 ^ (K - k)`: the range `2 ^ K` is divided
by `2 ^ k` (for `k ≤ K`; `K` reads locate `c` exactly). -/
theorem bisect_measure (fires : Nat → Bool) (c K k : Nat)
    (hfires : ∀ b, fires b = decide (c ≤ b)) (hc : 0 < c) (hrange : c ≤ 2 ^ K) :
    c ≤ bisect fires 0 K k ∧ bisect fires 0 K k < c + 2 ^ (K - k) :=
  bisect_spec fires c hfires k 0 K hc (by omega)

/-! ## 2. Fractional writes are trims

A write is a vector of doses, one per port. The gain after a list of writes
is the initial gain plus the doses written on the port. -/

def doseGain (p : Cell) (ws : List (Fin 2 → Nat)) (a : Fin 2) : Nat :=
  p.initialGain a + (ws.map fun w => w a).sum

/-- One write of dose `u` on the ports of `mask`. -/
def maskWrite (mask : Pattern 2) (u : Nat) : Fin 2 → Nat := fun a => if mask a then u else 0

/-- `k` normal writes of group `g` (the normal dose on the group's ports). -/
def normalWrites (p : Cell) (g : Fin 2) (k : Nat) : List (Fin 2 → Nat) :=
  List.replicate k (maskWrite (p.gate.groupMask g) p.dose)

theorem sum_replicate_nat (k x : Nat) : (List.replicate k x).sum = k * x := by
  induction k with
  | zero => simp
  | succ k ih => rw [List.replicate_succ, List.sum_cons, ih, Nat.succ_mul]; omega

theorem normalWrites_sum (p : Cell) (g : Fin 2) (k : Nat) (a : Fin 2) :
    ((normalWrites p g k).map fun w => w a).sum = p.dose * p.groupWrites g k a := by
  unfold normalWrites Cell.groupWrites maskWrite
  rw [List.map_replicate, sum_replicate_nat]
  by_cases h : p.gate.groupMask g a = true <;> simp [h, Nat.mul_comm]

/-- **A fractional write on a group is the trim of `MarginCellTrim`.** One
write of dose `u` on the ports of group `g`, followed by `k` normal writes,
gives on every port the gain of `trimCell p τ` after `k` writes, with
`τ = maskWrite (groupMask g) u`. -/
theorem fracWrite_eq_trim (p : Cell) (g : Fin 2) (u k : Nat) (a : Fin 2) :
    doseGain p (maskWrite (p.gate.groupMask g) u :: normalWrites p g k) a =
      (trimCell p (maskWrite (p.gate.groupMask g) u)).gain (p.groupWrites g k) a := by
  unfold doseGain
  simp only [List.map_cons, List.sum_cons, normalWrites_sum, trimCell, Cell.gain]
  omega

/-- For a copy cell, the group write is the copy trim. -/
theorem copy_maskWrite (p : Cell) (hgate : p.gate = .copy) (g : Fin 2) (u : Nat) :
    maskWrite (p.gate.groupMask g) u = copyTrim u := by
  funext a
  rw [hgate]
  rcases a with ⟨_ | _ | _, ha⟩ <;> first | omega | rfl

/-- For an either cell, the write on group `g` is the trim of port `g`
alone. -/
theorem either_maskWrite (p : Cell) (hgate : p.gate = .either) (g : Fin 2) (u : Nat) :
    maskWrite (p.gate.groupMask g) u = fun a => if a = g then u else 0 := by
  funext a
  rw [hgate]
  simp [maskWrite, Gate.groupMask, MonotoneDNF.singleton]

/-- For a both cell, one group write of dose `u` adds `u` to both ports. -/
theorem both_maskWrite (p : Cell) (hgate : p.gate = .both) (g : Fin 2) (u : Nat) :
    maskWrite (p.gate.groupMask g) u = bothTrim u u := by
  funext a
  rw [hgate]
  rcases a with ⟨_ | _ | _, ha⟩ <;> first | omega | rfl

/-- Two per-port writes of doses `t0` (port 0) and `t1` (port 1), followed by
`k` normal writes of the both group, give the gains of `trimCell p (bothTrim
t0 t1)`. -/
theorem portWrites_eq_trim (p : Cell) (t0 t1 k : Nat) (a : Fin 2) :
    doseGain p (maskWrite (MonotoneDNF.singleton 0) t0 :: maskWrite (MonotoneDNF.singleton 1) t1 ::
        normalWrites p 0 k) a =
      (trimCell p (bothTrim t0 t1)).gain (p.groupWrites 0 k) a := by
  unfold doseGain
  simp only [List.map_cons, List.sum_cons, normalWrites_sum, trimCell, Cell.gain]
  have : maskWrite (MonotoneDNF.singleton 0) t0 a + maskWrite (MonotoneDNF.singleton 1) t1 a =
      bothTrim t0 t1 a := by
    rcases a with ⟨_ | _ | _, ha⟩ <;> first | omega | rfl | simp [maskWrite, bothTrim, MonotoneDNF.singleton]
  omega

/-! ## 3. The self-trim of one group -/

/-- The fractional dose computed from the measurement `ĉ`. -/
def selfShift (chat D T : Nat) : Nat := (chat - T) % D

/-- The stop of the self-trimmed group. -/
def selfStop (chat D T : Nat) : Nat := (chat - T) / D + 1

/-- The self-trim is the explicit trim of `MarginCellTrim` to the phase
`φ = T + c - ĉ`. -/
theorem selfShift_eq (s0 D thr chat T : Nat) (h : T ≤ chat) (h2 : chat ≤ thr - s0 + T) :
    selfShift chat D T = trimShift s0 D thr (T + (thr - s0) - chat) ∧
    selfStop chat D T = trimStop s0 D thr (T + (thr - s0) - chat) := by
  unfold selfShift selfStop trimShift trimStop
  have : thr - s0 - (T + (thr - s0) - chat) = chat - T := by omega
  rw [this]; exact ⟨rfl, rfl⟩

/-- **Self-trim, one group.** Precondition `s0 + D ≤ thr` (as in
`MarginStrong`). With a measurement `ĉ` within `ε` of `c = thr - s0` and a
target `T` with `ε < T` and `T + ε ≤ D`, the fractional dose
`selfShift ĉ D T < D` gives a positive least reaching stop `selfStop ĉ D T`
and phase exactly `φ = T + c - ĉ`, so `|φ - T| ≤ ε`. No rounding: `δ = ε`. -/
theorem self_trim_spec (s0 D thr chat T ε : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε) (hT1 : ε < T) (hT2 : T + ε ≤ D) :
    selfShift chat D T < D ∧ 0 < selfStop chat D T ∧
    IsFirstReach (s0 + selfShift chat D T) D thr (selfStop chat D T) ∧
    phaseAt (s0 + selfShift chat D T) D thr (selfStop chat D T) = T + (thr - s0) - chat ∧
    T ≤ T + (thr - s0) - chat + ε ∧ T + (thr - s0) - chat ≤ T + ε := by
  have ⟨e1, e2⟩ := selfShift_eq s0 D thr chat T (by omega) (by omega)
  rw [e1, e2]
  have ⟨a, b, c, d, _⟩ := trim_spec s0 D thr (T + (thr - s0) - chat) hD (by omega) (by omega)
    (by omega)
  exact ⟨a, b, c, d, by omega, by omega⟩

/-- The phase realised by the self-trim with measurement `ĉ`. -/
def selfPhase (s0 D thr chat T : Nat) : Nat :=
  phaseAt (s0 + selfShift chat D T) D thr (selfStop chat D T)

/-- Every phase of the band `[T - ε, T + ε]` is realised by some measurement
within `ε`, and only those: quantifying over measurements is quantifying over
the band. -/
theorem band_iff (c T ε : Nat) (hT : ε < T) (hc : ε ≤ c) (P : Nat → Prop) :
    (∀ chat, chat ≤ c + ε → c ≤ chat + ε → P (T + c - chat)) ↔
    (∀ φ, T ≤ φ + ε → φ ≤ T + ε → P φ) := by
  constructor
  · intro h φ h1 h2
    have := h (T + c - φ) (by omega) (by omega)
    rwa [show T + c - (T + c - φ) = φ by omega] at this
  · intro h chat h1 h2
    exact h _ (by omega) (by omega)

/-- Window and anchor half-window on the whole band, exactly. -/
theorem band_window_iff (D trE teE T ε : Nat) :
    (∀ φ, T ≤ φ + ε → φ ≤ T + ε → MarginTrim.Window D trE φ ∧ φ + teE ≤ D) ↔
    trE + ε < T ∧ T + ε + max trE teE ≤ D := by
  constructor
  · intro h
    have lo := h (T - ε) (by omega) (by omega)
    have hi := h (T + ε) (by omega) (by omega)
    unfold MarginTrim.Window at lo hi
    constructor
    · by_cases hT : ε ≤ T
      · omega
      · have lo0 := h 0 (by omega) (by omega); unfold MarginTrim.Window at lo0; omega
    · omega
  · intro ⟨h1, h2⟩ φ hφ1 hφ2
    unfold MarginTrim.Window; omega

/-- **Exact requirement on ε, fixed target.** For every measurement within
`ε`, the self-trimmed group has the window with the training error and the
anchor half-window with the test error iff `trainError + ε < T` and
`T + ε + max(trainError, testError) ≤ D`. -/
theorem self_room_iff (s0 D thr T ε trE teE : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hT1 : ε < T) (hT2 : T + ε ≤ D) :
    (∀ chat, chat ≤ thr - s0 + ε → thr - s0 ≤ chat + ε →
      MarginTrim.Window D trE (selfPhase s0 D thr chat T) ∧ selfPhase s0 D thr chat T + teE ≤ D) ↔
    trE + ε < T ∧ T + ε + max trE teE ≤ D := by
  rw [← band_window_iff D trE teE T ε]
  rw [← band_iff (thr - s0) T ε hT1 (by omega)]
  constructor
  · intro h chat h1 h2
    have := h chat h1 h2
    rwa [selfPhase, (self_trim_spec s0 D thr chat T ε hD hroom h1 h2 hT1 hT2).2.2.2.1] at this
  · intro h chat h1 h2
    rw [selfPhase, (self_trim_spec s0 D thr chat T ε hD hroom h1 h2 hT1 hT2).2.2.2.1]
    exact h chat h1 h2

/-- **Exact requirement on ε, best target.** Some target gives room for every
measurement within `ε` iff `trainError + max(trainError, testError) + 2ε < D`;
the target `T = trainError + 1 + ε` then works. With `ε = 0` this is
`exists_phase_iff`. -/
theorem self_room_exists_iff (s0 D thr ε trE teE : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr) :
    (∃ T, ε < T ∧ T + ε ≤ D ∧ ∀ chat, chat ≤ thr - s0 + ε → thr - s0 ≤ chat + ε →
      MarginTrim.Window D trE (selfPhase s0 D thr chat T) ∧ selfPhase s0 D thr chat T + teE ≤ D) ↔
    trE + max trE teE + 2 * ε < D := by
  constructor
  · intro ⟨T, h1, h2, h⟩
    have := (self_room_iff s0 D thr T ε trE teE hD hroom h1 h2).1 h
    omega
  · intro h
    refine ⟨trE + 1 + ε, by omega, by omega, ?_⟩
    exact (self_room_iff s0 D thr _ ε trE teE hD hroom (by omega) (by omega)).2
      ⟨by omega, by omega⟩

/-- Centred target `T = ⌈D/2⌉`: every self-trimmed phase lies in the band
`Near D (ε + D % 2)` of `MarginStrong` (`δ = ε` when `D` is even). -/
theorem selfPhase_near (s0 D thr chat ε : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr)
    (hm1 : chat ≤ thr - s0 + ε) (hm2 : thr - s0 ≤ chat + ε) (hT1 : ε < centre D)
    (hT2 : centre D + ε ≤ D) :
    Near D (ε + D % 2) (selfPhase s0 D thr chat (centre D)) := by
  have ⟨_, _, _, hp, h1, h2⟩ := self_trim_spec s0 D thr chat (centre D) ε hD hroom hm1 hm2 hT1 hT2
  unfold selfPhase; rw [hp]
  unfold Near centre at *
  rcases Nat.mod_two_eq_zero_or_one D with h | h <;> rw [h] <;> omega

/-! ## 4. Range: the shift depends only on the crossing modulo `D`

Two ways to measure: probe over the whole range `c` (up to `maxWrites · D`),
or first climb with `j` normal writes to within one period of the
crossing and probe over a range of at least `D`. Climbing does not change
the fractional dose. -/

/-- Adding whole steps to the measured crossing does not change the shift. -/
theorem selfShift_add_steps (chat D T j : Nat) (h : T ≤ chat) :
    selfShift (chat + D * j) D T = selfShift chat D T := by
  unfold selfShift
  rw [show chat + D * j - T = chat - T + D * j by omega, Nat.add_mul_mod_self_left]

/-- `trimShift` depends only on the crossing modulo `D`: after `j` normal
writes (start `s0 + D·j`), the shift for the same target is unchanged. -/
theorem trimShift_climb (s0 D thr T j : Nat) (h : s0 + D * j + T ≤ thr) :
    trimShift (s0 + D * j) D thr T = trimShift s0 D thr T := by
  unfold trimShift
  rw [show thr - s0 - T = thr - (s0 + D * j) - T + D * j by omega, Nat.add_mul_mod_self_left]

end LearnedCoincidence.SelfTrim
