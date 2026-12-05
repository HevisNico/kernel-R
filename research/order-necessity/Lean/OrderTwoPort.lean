import OrderBridgeOffsets

/-! # Two-port lemmas for the campaign

One cell with two ports `0` and `1` (the campaign's ports 1 and 2), each fed by
its own external line, in the model with offsets (`Offsets.GNet`): one firing
test per pulsed set. Write `a = kStop {0}`, `b = kStop {1}`, `k = kStop {0,1}`.

Premises.
* (P) port independence: the test of `S` reads only the gains of `S`. This is
  built into `GNet` (`GNet.test_congr`, restated as `portIndependence`).
* (M) monotonicity (`Mono2`): a silent `{0,1}` implies a silent `{0}` and a
  silent `{1}`, at the same state.

Orders. A *block* of `S` of length `m` is `m` consecutive lessons `S`
(`pulses`). Lemma N is stated for block orders, with every sufficient block
length; Lemma A for every fair order (`Net.FairOrder`: each lesson recurs forever).

* `lemmaN_F`: `{0}` for `m₁ ≥ a` lessons, then `{0,1}` for any `m₂`, ends at
  `(a, 0)` (needs (M) and that `{0}` reaches its threshold at `a`);
* `lemmaN_R`: `{0,1}` for `m₁ ≥ k` lessons, then `{0}` for `m₂ ≥ a`, ends at
  `(max a k, k)` (needs nothing);
* `lemmaN_differ`: the two finals differ iff `1 ≤ k`; `lemmaN_competition`:
  both are finals of `{{0}, {0,1}}`, hence that curriculum has competition when `1 ≤ k`;
* `lemmaA_final`, `lemmaA_fair`: under (M), every reachable final of
  `{{0}, {1}, {0,1}}` is `(a, b)` and every fair order converges to it.
* `cell_mono2`: (M) holds for every guarded cell of `research/learned-coincidence`
  (any offsets); `threshold_mono2`: per-set thresholds satisfy (M) when
  `θ{0,1} ≤ θ{0}` and `θ{0,1} ≤ θ{1}`. -/
namespace OrderNecessity.TwoPort

open Finset
open OrderNecessity (State Lesson Source ceilDiv)
open OrderNecessity.Offsets

variable (N : GNet 1 (Fin 2) (Fin 2))

/-- (M): a silent `{0,1}` implies a silent `{0}` and a silent `{1}`. -/
def Mono2 : Prop :=
  ∀ g : State (Fin 2), N.test 0 univ g = false → N.test 0 {0} g = false ∧ N.test 0 {1} g = false

/-- (P): the score of a pulsed set depends only on its own ports' gains. -/
theorem portIndependence {S : Finset (Fin 2)} {g h : State (Fin 2)}
    (e : ∀ p ∈ S, g p = h p) : N.test 0 S g = N.test 0 S h := N.test_congr e

/-- `m` consecutive lessons `L` from `g`. -/
def pulses (g : State (Fin 2)) (L : Lesson (Fin 2)) : ℕ → State (Fin 2)
  | 0 => g
  | m + 1 => N.step (pulses g L m) L

variable {N}
variable (hsrc : ∀ a, N.src a = .line a)
include hsrc

theorem pulsed_eq (g : State (Fin 2)) (L : Lesson (Fin 2)) : N.pulsed g L 0 = L := by
  ext a
  simp [GNet.mem_pulsed, hsrc, GNet.srcActive, Subsingleton.elim (N.owner a) 0]

theorem step_eq (g : State (Fin 2)) (L : Lesson (Fin 2)) (i : Fin 2) :
    N.step g L i =
      if i ∈ L ∧ N.test 0 L g = false ∧ g i < N.cap then g i + 1 else g i := by
  unfold GNet.step
  rw [Subsingleton.elim (N.owner i) 0, GNet.fires_eq, pulsed_eq hsrc]
  by_cases hi : i ∈ L
  · have ne : L.Nonempty := ⟨i, hi⟩
    simp [hi, ne]
  · simp [hi]

theorem step_of_fires {g : State (Fin 2)} {L : Lesson (Fin 2)} (t : N.test 0 L g = true) :
    N.step g L = g := by
  funext i; rw [step_eq hsrc]; simp [t]

theorem pulses_of_fires {g : State (Fin 2)} {L : Lesson (Fin 2)} (t : N.test 0 L g = true) :
    ∀ m, pulses N g L m = g
  | 0 => rfl
  | m + 1 => by
    change N.step (pulses N g L m) L = g
    rw [pulses_of_fires t m, step_of_fires hsrc t]

/-- A block of the singleton `{i}`: port `i` climbs to `kStop {i}` and stays, the
other port does not move. -/
theorem pulses_single (g : State (Fin 2)) (i : Fin 2) :
    ∀ m, pulses N g {i} m i = max (g i) (min (g i + m) (N.kStop 0 {i})) ∧
      ∀ j, j ≠ i → pulses N g {i} m j = g j := by
  intro m
  induction m with
  | zero => simp [pulses]
  | succ m ih =>
    obtain ⟨hi, hj⟩ := ih
    change N.step (pulses N g {i} m) {i} i = _ ∧ ∀ j, j ≠ i → N.step (pulses N g {i} m) {i} j = _
    refine ⟨?_, fun j ne => ?_⟩
    · rw [step_eq hsrc]
      have tc : N.test 0 {i} (pulses N g {i} m) = N.test 0 {i} (fun _ => pulses N g {i} m i) :=
        N.test_uniform (by simp)
      have cap := N.kStop_le_cap 0 {i}
      by_cases lt : pulses N g {i} m i < N.kStop 0 {i}
      · rw [tc, N.test_false_of_lt lt]
        simp only [mem_singleton, true_and]
        rw [ite_eq_left (by omega)]; omega
      · rw [ite_eq_right]
        · omega
        · rintro ⟨-, t, below⟩
          rw [tc, (N.kStop_le_iff below).1 (by omega)] at t
          exact Bool.noConfusion t
    · rw [step_eq hsrc, hj j ne]; simp [ne]

/-- A block of `{0,1}` from zero: both ports climb together to `kStop {0,1}`. -/
theorem pulses_both : ∀ m, pulses N (fun _ => 0) univ m = fun _ => min m (N.kStop 0 univ) := by
  intro m
  induction m with
  | zero => funext; simp [pulses]
  | succ m ih =>
    change N.step (pulses N (fun _ => 0) univ m) univ = _
    rw [ih]
    funext i
    rw [step_eq hsrc]
    have cap := N.kStop_le_cap 0 univ
    by_cases lt : m < N.kStop 0 univ
    · rw [min_eq_left lt.le, N.test_false_of_lt lt]
      simp only [mem_univ, true_and]
      rw [ite_eq_left (by omega)]; omega
    · rw [min_eq_right (by omega), min_eq_right (by omega), ite_eq_right]
      rintro ⟨-, t, below⟩
      rw [(N.kStop_le_iff below).1 le_rfl] at t
      exact Bool.noConfusion t

/-! ## Lemma N: the nested pair `{0}` and `{0,1}` -/

omit hsrc in
/-- Under (M), if `{0}` reaches its threshold at `a`, then `{0,1}` fires at `(a, 0)`. -/
theorem test_F (M : Mono2 N) (reached : N.test 0 {0} (fun _ => N.kStop 0 {0}) = true) :
    N.test 0 univ ![N.kStop 0 {0}, 0] = true := by
  cases t : N.test 0 univ ![N.kStop 0 {0}, 0]
  · have := (M _ t).1
    rw [N.test_uniform (k := N.kStop 0 {0}) (by simp), reached] at this
    exact absurd this (by decide)
  · rfl

/-- **Lemma N, order F.** Under (M), and if `{0}` reaches its threshold at its stop
value `a`, the block order `{0}^m₁ {0,1}^m₂` with `m₁ ≥ a` ends at `(a, 0)`. -/
theorem lemmaN_F (M : Mono2 N) (reached : N.test 0 {0} (fun _ => N.kStop 0 {0}) = true)
    {m₁ : ℕ} (h₁ : N.kStop 0 {0} ≤ m₁) (m₂ : ℕ) :
    pulses N (pulses N (fun _ => 0) {0} m₁) univ m₂ = ![N.kStop 0 {0}, 0] := by
  have first : pulses N (fun _ => 0) {0} m₁ = ![N.kStop 0 {0}, 0] := by
    obtain ⟨h0, h1⟩ := pulses_single hsrc (fun _ => 0) 0 m₁
    funext i; fin_cases i
    · show pulses N _ {0} m₁ 0 = _
      rw [h0]; simp; omega
    · simpa using h1 1 (by decide)
  rw [first]
  exact pulses_of_fires hsrc (test_F M reached) m₂

/-- **Lemma N, order R.** The block order `{0,1}^m₁ {0}^m₂` with `m₁ ≥ k` and
`m₂ ≥ a` ends at `(max a k, k)`. No premise is needed. -/
theorem lemmaN_R {m₁ m₂ : ℕ} (h₁ : N.kStop 0 univ ≤ m₁) (h₂ : N.kStop 0 {0} ≤ m₂) :
    pulses N (pulses N (fun _ => 0) univ m₁) {0} m₂ =
      ![max (N.kStop 0 {0}) (N.kStop 0 univ), N.kStop 0 univ] := by
  rw [pulses_both hsrc, min_eq_right h₁]
  obtain ⟨h0, h1⟩ := pulses_single hsrc (fun _ => N.kStop 0 univ) 0 m₂
  funext i; fin_cases i
  · show pulses N _ {0} m₂ 0 = _
    rw [h0]; simp; omega
  · simpa using h1 1 (by decide)

omit hsrc in
/-- The two finals of Lemma N differ iff `k ≥ 1`. -/
theorem lemmaN_differ (a k : ℕ) : (![a, 0] : State (Fin 2)) ≠ ![max a k, k] ↔ 1 ≤ k := by
  constructor
  · intro ne
    by_contra h
    exact ne (by rw [show k = 0 by omega, Nat.max_zero])
  · intro h e
    have := congrFun e 1
    simp at this; omega

omit hsrc in
theorem reach_pulses {K : Finset (Lesson (Fin 2))} {g : State (Fin 2)} (hg : N.Reach K g)
    {L : Lesson (Fin 2)} (hL : L ∈ K) : ∀ m, N.Reach K (pulses N g L m)
  | 0 => hg
  | m + 1 => .step (reach_pulses hg hL m) hL

/-- Under the premises of order F, both endpoints of Lemma N are reachable finals of
`{{0}, {0,1}}`; when `k ≥ 1` they differ, so that curriculum has competition. -/
theorem lemmaN_competition (M : Mono2 N)
    (reached : N.test 0 {0} (fun _ => N.kStop 0 {0}) = true) (hk : 1 ≤ N.kStop 0 univ) :
    N.Final {{0}, univ} ![N.kStop 0 {0}, 0] ∧
    N.Final {{0}, univ} ![max (N.kStop 0 {0}) (N.kStop 0 univ), N.kStop 0 univ] ∧
    ∃ c, N.Competition {{0}, univ} c := by
  set a := N.kStop 0 {0}
  set k := N.kStop 0 univ
  have K0 : ({0} : Finset (Fin 2)) ∈ ({{0}, univ} : Finset (Finset (Fin 2))) := by simp
  have K1 : (univ : Finset (Fin 2)) ∈ ({{0}, univ} : Finset (Finset (Fin 2))) := by simp
  have rF := reach_pulses (reach_pulses (N := N) .zero K0 a) K1 0
  have rR := reach_pulses (reach_pulses (N := N) .zero K1 k) K0 a
  rw [lemmaN_F hsrc M reached le_rfl] at rF
  rw [lemmaN_R hsrc le_rfl le_rfl] at rR
  -- Each endpoint is fixed by every lesson.
  have fF : N.Final {{0}, univ} ![a, 0] := by
    intro L hL
    have t0 : N.test 0 {0} ![a, 0] = true := by
      rw [N.test_uniform (k := a) (by simp)]; exact reached
    rcases Finset.mem_insert.1 hL with rfl | hL
    · exact step_of_fires hsrc t0
    · rw [Finset.mem_singleton.1 hL]; exact step_of_fires hsrc (test_F M reached)
  have fR : N.Final {{0}, univ} ![max a k, k] := by
    intro L hL
    rcases Finset.mem_insert.1 hL with rfl | hL
    · have e1 := lemmaN_R hsrc (m₁ := k) (m₂ := a + 1) le_rfl (by omega)
      have e0 := lemmaN_R hsrc (m₁ := k) (m₂ := a) le_rfl le_rfl
      change N.step (pulses N (pulses N (fun _ => 0) univ k) {0} a) {0} = _ at e1
      rwa [e0] at e1
    · rw [Finset.mem_singleton.1 hL]
      -- A `{0,1}` lesson at `(max a k, k)`: both ports are at least `k`.
      funext i
      rw [step_eq hsrc]
      have cap := N.kStop_le_cap 0 univ
      by_cases kc : k < N.cap
      · have t : N.test 0 univ ![max a k, k] = true :=
          N.mono 0 univ (fun _ => k) _ (fun p _ => by fin_cases p <;> simp)
            ((N.kStop_le_iff kc).1 le_rfl)
        simp [t]
      · rw [ite_eq_right]
        rintro ⟨-, -, below⟩
        fin_cases i <;> simp at below <;> omega
  exact ⟨fF, fR, N.order_trace_needs_competition rF fF rR fR
    ((lemmaN_differ a k).2 hk)⟩

/-! ## Lemma A: the anchored triple `{0}`, `{1}`, `{0,1}` -/

/-- The anchored curriculum. -/
def anchored : Finset (Lesson (Fin 2)) := {{0}, {1}, univ}

omit hsrc in
theorem mono2_port (M : Mono2 N) {g : State (Fin 2)} (t : N.test 0 univ g = false) (i : Fin 2) :
    N.test 0 {i} g = false := by
  fin_cases i
  · exact (M g t).1
  · exact (M g t).2

/-- Port `i` is written by an anchored lesson only if `{i}` is silent and port `i` is below the cap. -/
theorem written (M : Mono2 N) {g : State (Fin 2)} {L : Lesson (Fin 2)} (hL : L ∈ anchored)
    {i : Fin 2} (w : N.step g L i ≠ g i) : N.test 0 {i} g = false ∧ g i < N.cap := by
  rw [step_eq hsrc] at w
  split_ifs at w with c
  · obtain ⟨iL, t, below⟩ := c
    refine ⟨?_, below⟩
    simp only [anchored, mem_insert, mem_singleton] at hL
    rcases hL with rfl | rfl | rfl
    · rw [Finset.mem_singleton.1 iL]; exact t
    · rw [Finset.mem_singleton.1 iL]; exact t
    · exact mono2_port M t i
  · exact absurd rfl w

/-- Along every anchored run, port `0` stays at most `a` and port `1` at most `b`. -/
theorem anchored_le (M : Mono2 N) {g : State (Fin 2)} (hg : N.Reach anchored g) :
    ∀ i : Fin 2, g i ≤ N.kStop 0 {i} := by
  induction hg with
  | zero => intro; exact Nat.zero_le _
  | @step g L hg hL ih =>
    intro i
    by_cases w : N.step g L i = g i
    · rw [w]; exact ih i
    · obtain ⟨t, below⟩ := written hsrc M hL w
      have ge := N.step_ge g L i
      have one : N.step g L i = g i + 1 := by
        rw [step_eq hsrc] at w ⊢; split_ifs at w ⊢ <;> omega
      rw [one]
      by_contra hc
      have le : N.kStop 0 {i} ≤ g i := by have := ih i; omega
      rw [N.test_uniform (k := g i) (by simp), (N.kStop_le_iff below).1 le] at t
      exact Bool.noConfusion t

/-- At a final of the anchored curriculum, port `i` is at least `kStop {i}`. -/
theorem anchored_ge {g : State (Fin 2)} (fin : N.Final anchored g) (i : Fin 2) :
    N.kStop 0 {i} ≤ g i := by
  have hL : ({i} : Lesson (Fin 2)) ∈ anchored := by
    fin_cases i <;> simp [anchored]
  have stay := congrFun (fin {i} hL) i
  rw [step_eq hsrc] at stay
  have cap := N.kStop_le_cap 0 {i}
  cases t : N.test 0 {i} g
  · by_cases below : g i < N.cap
    · rw [ite_eq_left (by simp [t, below])] at stay; omega
    · omega
  · rw [N.test_uniform (k := g i) (by simp)] at t
    exact N.kStop_le_of_test t

/-- **Lemma A.** Under (M), every reachable final of `{{0}, {1}, {0,1}}` is `(a, b)`. -/
theorem lemmaA_final (M : Mono2 N) {g : State (Fin 2)} (hg : N.Reach anchored g)
    (fin : N.Final anchored g) : g = ![N.kStop 0 {0}, N.kStop 0 {1}] := by
  have l0 := anchored_le hsrc M hg 0
  have l1 := anchored_le hsrc M hg 1
  have g0 := anchored_ge hsrc fin 0
  have g1 := anchored_ge hsrc fin 1
  funext i; fin_cases i
  · show g 0 = _; simp; omega
  · show g 1 = _; simp; omega

/-- **Lemma A, fair orders.** Under (M), every fair order of `{{0}, {1}, {0,1}}`
converges to `(a, b)`. -/
theorem lemmaA_fair (M : Mono2 N) (σ : OrderNecessity.Net.FairOrder anchored) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = ![N.kStop 0 {0}, N.kStop 0 {1}] :=
  GNet.fair_run_converges_of (fun _ hg fin => lemmaA_final hsrc M hg fin) σ

end OrderNecessity.TwoPort

/-! ## Instances: the guarded cell and per-set thresholds -/

namespace OrderNecessity.TwoPort

open Finset LearnedCoincidence LearnedCoincidence.Layered
open OrderNecessity.Offsets OrderNecessity.BridgeOffsets

/-- (M) holds for every guarded cell, whatever its initial gains, bias and dose:
the score of `{0,1}` dominates the score of each singleton. -/
theorem cell_mono2 (p : Cell) : Mono2 (cellNet p) := by
  intro g t
  have le : ∀ i : Fin 2, p.score g (patternOf {i}) ≤ p.score g (patternOf univ) := by
    intro i
    fin_cases i <;> simp [Cell.score, patternOf]
  simp only [cellNet, decide_eq_false_iff_not, not_le] at t ⊢
  exact ⟨lt_of_le_of_lt (le 0) t, lt_of_le_of_lt (le 1) t⟩

theorem cell_src (p : Cell) : ∀ a, (cellNet p).src a = .line a := fun _ => rfl

/-- The two-port network with one threshold per pulsed set. -/
def thresholdTwoPort (θ : Finset (Fin 2) → ℕ) (cap : ℕ) : GNet 1 (Fin 2) (Fin 2) :=
  thresholdNet (fun _ => 0) (fun a => .line a) (by intro _ _ h; cases h) (fun _ => θ) cap

theorem threshold_src (θ : Finset (Fin 2) → ℕ) (cap : ℕ) :
    ∀ a, (thresholdTwoPort θ cap).src a = .line a := fun _ => rfl

/-- Per-set thresholds satisfy (M) when `θ{0,1} ≤ θ{0}` and `θ{0,1} ≤ θ{1}`. -/
theorem threshold_mono2 {θ : Finset (Fin 2) → ℕ} {cap : ℕ} (h0 : θ univ ≤ θ {0})
    (h1 : θ univ ≤ θ {1}) : Mono2 (thresholdTwoPort θ cap) := by
  intro g t
  simp only [thresholdTwoPort, thresholdNet, decide_eq_false_iff_not, not_le, Fin.sum_univ_two,
    sum_singleton] at t ⊢
  omega

/-- Stop values with per-set thresholds: `a = min C θ{0}`, `b = min C θ{1}`,
`k = min C ⌈θ{0,1} / 2⌉`. -/
theorem threshold_stops (θ : Finset (Fin 2) → ℕ) (cap : ℕ) :
    (thresholdTwoPort θ cap).kStop 0 {0} = min cap (θ {0}) ∧
    (thresholdTwoPort θ cap).kStop 0 {1} = min cap (θ {1}) ∧
    (thresholdTwoPort θ cap).kStop 0 univ = min cap (ceilDiv (θ univ) 2) := by
  refine ⟨?_, ?_, ?_⟩
  · rw [thresholdTwoPort, thresholdNet_kStop _ _ _ _ _ _ (singleton_nonempty 0)]
    simp [ceilDiv]
  · rw [thresholdTwoPort, thresholdNet_kStop _ _ _ _ _ _ (singleton_nonempty 1)]
    simp [ceilDiv]
  · rw [thresholdTwoPort, thresholdNet_kStop _ _ _ _ _ _ univ_nonempty]
    simp

end OrderNecessity.TwoPort
