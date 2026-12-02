/-! Margin window of one affine training group, phase counting, and trim.

A group's score after `k` writes is `s0 + D * k`. The stop is the least `k`
whose score reaches the threshold. The phase is the distance from the score
one write before the stop to the threshold; it lies in `(0, D]`. All
arithmetic is on natural numbers. -/
namespace LearnedCoincidence.MarginTrim

/-- `n` is the least number of writes whose score reaches the threshold. -/
def IsFirstReach (s0 D thr n : Nat) : Prop :=
  thr ≤ s0 + D * n ∧ ∀ k, k < n → s0 + D * k < thr

/-- Phase at a stop `n`: threshold minus the score one write before the stop. -/
def phaseAt (s0 D thr n : Nat) : Nat := thr - (s0 + D * (n - 1))

/-- The two training clauses of `Cell.Valid` for one group with error `E`. -/
def TrainClauses (s0 D thr E n : Nat) : Prop :=
  (∀ k, k < n → s0 + D * k + E < thr) ∧ thr + E ≤ s0 + D * n

/-- The phase window: room `E` below and above the threshold. -/
def Window (D E φ : Nat) : Prop := E < φ ∧ φ + E ≤ D

instance (D E φ : Nat) : Decidable (Window D E φ) :=
  inferInstanceAs (Decidable (_ ∧ _))

theorem mul_pred_add (D n : Nat) (hn : 0 < n) : D * n = D * (n - 1) + D := by
  obtain ⟨m, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  simp [Nat.mul_succ]

/-- For a positive stop, being the least reaching write is the same as the
score one write before the stop being below the threshold. -/
theorem isFirstReach_iff (s0 D thr n : Nat) (hn : 0 < n) :
    IsFirstReach s0 D thr n ↔ s0 + D * (n - 1) < thr ∧ thr ≤ s0 + D * n := by
  constructor
  · intro h
    exact ⟨h.2 (n - 1) (by omega), h.1⟩
  · intro ⟨hlo, hhi⟩
    refine ⟨hhi, fun k hk => ?_⟩
    have : D * k ≤ D * (n - 1) := Nat.mul_le_mul_left D (by omega)
    omega

theorem phaseAt_pos_le (s0 D thr n : Nat) (hn : 0 < n) (h : IsFirstReach s0 D thr n) :
    0 < phaseAt s0 D thr n ∧ phaseAt s0 D thr n ≤ D := by
  have := (isFirstReach_iff s0 D thr n hn).1 h
  have := mul_pred_add D n hn
  unfold phaseAt
  omega

/-- **Item 1, exact window.** For a positive least reaching stop, the two
training clauses hold iff `E < φ ∧ φ + E ≤ D`. -/
theorem trainClauses_iff_window (s0 D thr E n : Nat) (hn : 0 < n)
    (h : IsFirstReach s0 D thr n) :
    TrainClauses s0 D thr E n ↔ Window D E (phaseAt s0 D thr n) := by
  have ⟨hlo, hhi⟩ := (isFirstReach_iff s0 D thr n hn).1 h
  have hs := mul_pred_add D n hn
  unfold TrainClauses Window phaseAt
  constructor
  · intro ⟨hk, hn'⟩
    have := hk (n - 1) (by omega)
    omega
  · intro ⟨h1, h2⟩
    refine ⟨fun k hk => ?_, by omega⟩
    have : D * k ≤ D * (n - 1) := Nat.mul_le_mul_left D (by omega)
    omega

/-! ## Item 2, counting -/

theorem count_interval (a b n : Nat) :
    ((List.range n).filter (fun i => decide (a ≤ i ∧ i < b))).length = min b n - a := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [List.range_succ, List.filter_append, List.length_append, ih]
    by_cases h : a ≤ n ∧ n < b
    · simp [h]; omega
    · simp only [List.filter_cons, List.filter_nil]
      simp [h]
      omega

/-- Phases are `1, …, D`, listed as `i + 1` for `i < D`. -/
def windowCount (D E : Nat) : Nat :=
  ((List.range D).filter (fun i => decide (Window D E (i + 1)))).length

/-- **Item 2.** Among the `D` integer phases of one step, exactly `D - 2E`
(truncated subtraction) satisfy the window. -/
theorem windowCount_eq (D E : Nat) : windowCount D E = D - 2 * E := by
  unfold windowCount
  have h : ∀ i, decide (Window D E (i + 1)) = decide (E ≤ i ∧ i < D - E) := fun i => by
    simp only [decide_eq_decide]; unfold Window; omega
  simp only [h, count_interval]
  omega

theorem windowCount_of_le (D E : Nat) (h : 2 * E ≤ D) : windowCount D E + 2 * E = D := by
  rw [windowCount_eq]; omega

theorem windowCount_zero (D E : Nat) (h : D ≤ 2 * E) : windowCount D E = 0 := by
  rw [windowCount_eq]; omega

/-- All phase vectors for groups with steps `ds`: coordinate `j` is `i + 1`
with `i < ds[j]`. -/
def phaseVectors : List Nat → List (List Nat)
  | [] => [[]]
  | d :: ds => (List.range d).flatMap fun i => (phaseVectors ds).map ((i + 1) :: ·)

/-- Every group has room: groups are `(D, E)` pairs, matched coordinatewise. -/
def allRoom : List (Nat × Nat) → List Nat → Bool
  | [], [] => true
  | (D, E) :: gs, φ :: φs => decide (Window D E φ) && allRoom gs φs
  | _, _ => false

theorem length_flatMap_const {α β : Type} (l : List α) (f : α → List β) (c : Nat)
    (h : ∀ a ∈ l, (f a).length = c) : (l.flatMap f).length = l.length * c := by
  induction l with
  | nil => simp
  | cons a l ih =>
    simp only [List.flatMap_cons, List.length_append, List.length_cons]
    rw [h a (by simp), ih (fun b hb => h b (by simp [hb]))]
    rw [Nat.succ_mul, Nat.add_comm]

theorem phaseVectors_length (ds : List Nat) :
    (phaseVectors ds).length = (ds.map id).foldr (· * ·) 1 := by
  induction ds with
  | nil => simp [phaseVectors]
  | cons d ds ih =>
    simp only [phaseVectors, List.map_cons, List.foldr_cons]
    rw [length_flatMap_const _ _ (phaseVectors ds).length (fun _ _ => by simp)]
    simp [ih]

theorem filter_flatMap_length {α β : Type} (l : List α) (f : α → List β) (p : β → Bool) :
    ((l.flatMap f).filter p).length = (l.map fun a => ((f a).filter p).length).sum := by
  induction l with
  | nil => simp
  | cons a l ih => simp [List.filter_append, ih]

/-- Product of a list of naturals. -/
def prod (l : List Nat) : Nat := l.foldr (· * ·) 1

/-- Total number of phase vectors: the product of the steps. -/
theorem phaseVectors_total (gs : List (Nat × Nat)) :
    (phaseVectors (gs.map Prod.fst)).length = prod (gs.map Prod.fst) := by
  rw [phaseVectors_length]; simp [prod]

theorem sum_map_ite_const (l : List Nat) (p : Nat → Bool) (c : Nat) :
    (l.map fun i => if p i then c else 0).sum = (l.filter p).length * c := by
  induction l with
  | nil => simp
  | cons a l ih =>
    by_cases h : p a
    · simp [h, ih, Nat.succ_mul, Nat.add_comm]
    · simp [h, ih]

/-- **Item 2, independent groups.** The number of phase vectors giving room to
every group is the product of the `D_i - 2 E_i`. -/
theorem allRoom_count (gs : List (Nat × Nat)) :
    ((phaseVectors (gs.map Prod.fst)).filter (allRoom gs)).length =
      prod (gs.map fun g => g.1 - 2 * g.2) := by
  induction gs with
  | nil => rfl
  | cons g gs ih =>
    obtain ⟨D, E⟩ := g
    simp only [List.map_cons, phaseVectors]
    rw [filter_flatMap_length]
    have : (fun i => (((phaseVectors (gs.map Prod.fst)).map ((i + 1) :: ·)).filter
        (allRoom ((D, E) :: gs))).length) =
        (fun i => if decide (Window D E (i + 1)) then prod (gs.map fun g => g.1 - 2 * g.2) else 0) := by
      funext i
      rw [List.filter_map, List.length_map]
      by_cases h : Window D E (i + 1)
      · have hf : (allRoom ((D, E) :: gs) ∘ ((i + 1) :: ·)) = allRoom gs := by
          funext v; simp [allRoom, h]
        rw [hf, ih]; simp [h]
      · have hf : (allRoom ((D, E) :: gs) ∘ ((i + 1) :: ·)) = fun _ => false := by
          funext v; simp [allRoom, h]
        rw [hf]; simp [h]
    rw [this, sum_map_ite_const]
    have := windowCount_eq D E
    unfold windowCount at this
    rw [this]
    simp [prod]

/-- **Item 2, fraction form**, cross-multiplied: (vectors with room) times
the product of the steps equals the total number of vectors times the product
of the `D_i - 2 E_i`. Each group's factor `(D_i - 2E_i) / D_i` is then the
fraction of its phases with room, and the network fraction is their product. -/
theorem allRoom_fraction (gs : List (Nat × Nat)) :
    ((phaseVectors (gs.map Prod.fst)).filter (allRoom gs)).length * prod (gs.map Prod.fst) =
      (phaseVectors (gs.map Prod.fst)).length * prod (gs.map fun g => g.1 - 2 * g.2) := by
  rw [allRoom_count, phaseVectors_total, Nat.mul_comm]

/-! ## Item 3, trim -/

/-- Raising the initial score by a trim `t < D` can place the phase at any
target in `[1, D]`, provided the untrimmed score is at least one full step
below the threshold. The trimmed group then has a positive least reaching
stop. -/
theorem trim_exists (s0 D thr target : Nat) (hD : 0 < D) (h1 : 1 ≤ target)
    (h2 : target ≤ D) (hroom : s0 + D ≤ thr) :
    ∃ t, t < D ∧ ∃ n, 0 < n ∧ IsFirstReach (s0 + t) D thr n ∧
      phaseAt (s0 + t) D thr n = target := by
  obtain ⟨x, hx⟩ : ∃ x, x = thr - s0 - target := ⟨_, rfl⟩
  have hdm := Nat.div_add_mod x D
  have hmul : D * (x / D + 1) = D * (x / D) + D := Nat.mul_succ _ _
  refine ⟨x % D, Nat.mod_lt _ hD, x / D + 1, Nat.succ_pos _, ?_, ?_⟩
  · rw [isFirstReach_iff _ _ _ _ (Nat.succ_pos _)]
    have hs : (x / D).succ - 1 = x / D := rfl
    rw [hs, Nat.succ_eq_add_one, hmul]
    omega
  · unfold phaseAt
    simp only [Nat.add_sub_cancel]
    omega

/-- The centre phase used by the trim: `⌈D/2⌉ = (D + 1) / 2`. -/
def centre (D : Nat) : Nat := (D + 1) / 2

/-- **Item 3, centred trim.** At the phase `⌈D/2⌉`, the window holds iff
`2E < D` (that is, `E < D/2` exactly). -/
theorem window_centre_iff (D E : Nat) : Window D E (centre D) ↔ 2 * E < D := by
  unfold Window centre; omega

/-- No phase does better than the centre: a window exists at some phase iff
`2E < D`. -/
theorem window_exists_iff (D E : Nat) : (∃ φ, Window D E φ) ↔ 2 * E < D := by
  constructor
  · intro ⟨φ, h⟩; unfold Window at h; omega
  · intro h; exact ⟨centre D, (window_centre_iff D E).2 h⟩

/-- Trim to the centre, then the training clauses hold iff `2E < D`. -/
theorem trim_centre (s0 D thr E : Nat) (hD : 0 < D) (hroom : s0 + D ≤ thr) :
    ∃ t, t < D ∧ ∃ n, 0 < n ∧ IsFirstReach (s0 + t) D thr n ∧
      (TrainClauses (s0 + t) D thr E n ↔ 2 * E < D) := by
  obtain ⟨t, ht, n, hn, hf, hp⟩ :=
    trim_exists s0 D thr (centre D) hD (by unfold centre; omega) (by unfold centre; omega) hroom
  refine ⟨t, ht, n, hn, hf, ?_⟩
  rw [trainClauses_iff_window _ _ _ _ _ hn hf, hp, window_centre_iff]

/-- Precision `δ`: `|φ - D/2| ≤ δ`, written without halves as
`2φ ≤ D + 2δ ∧ D ≤ 2φ + 2δ`. -/
def Near (D δ φ : Nat) : Prop := 2 * φ ≤ D + 2 * δ ∧ D ≤ 2 * φ + 2 * δ

/-- **Item 3, imprecise trim, sufficiency.** If `|φ - D/2| ≤ δ` and
`E + δ < D/2` (that is `2(E + δ) < D`), the window holds. -/
theorem window_of_near (D E δ φ : Nat) (hn : Near D δ φ) (h : 2 * (E + δ) < D) :
    Window D E φ := by
  unfold Near at hn; unfold Window; omega

/-- **Item 3, imprecise trim, exact bound.** Over the phases `1, …, D`, when
the band of phases within `δ` of `D/2` is non-empty (`D` even or `δ > 0`) and
inside `[1, D]` (`2δ < D`), every phase in that band has a window iff
`2(E + δ) < D`. (For odd `D` and `δ = 0` the band is empty.) -/
theorem window_all_near_iff (D E δ : Nat) (hband : D % 2 = 0 ∨ 0 < δ) (h2δ : 2 * δ < D) :
    (∀ φ, 1 ≤ φ → φ ≤ D → Near D δ φ → Window D E φ) ↔ 2 * (E + δ) < D := by
  constructor
  · intro h
    have := h ((D + 1 - 2 * δ) / 2) (by omega) (by omega) (by unfold Near; omega)
    unfold Window at this
    omega
  · intro h φ _ _ hn
    exact window_of_near D E δ φ hn h

/-! ## Item 5, sanity check with campaign v6 numbers -/

example : windowCount 8292 1360 = 5572 := by rw [windowCount_eq]

/-- `5572 / 8292` lies in `(0.671, 0.673)`. -/
example : 671 * 8292 < 5572 * 1000 ∧ 5572 * 1000 < 673 * 8292 := by decide

#eval windowCount 8292 1360
#eval (5572 : Float) / 8292

end LearnedCoincidence.MarginTrim
