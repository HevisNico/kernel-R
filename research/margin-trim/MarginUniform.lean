import MarginWindow

/-! Phase uniformity as a counting theorem.

As the start score `s0` of a group runs over consecutive integers below the
threshold, its phase cycles through `1, …, D`. Counting starts over an
interval therefore counts residues modulo `D` over an interval, which is
done exactly here. Nothing is assumed about how start scores are
distributed: every statement counts starts. -/
namespace LearnedCoincidence.MarginTrim

/-- Phase of a group with start score `s0 < thr` and step `D`. -/
def phaseOf (s0 D thr : Nat) : Nat := (thr - s0 - 1) % D + 1

theorem firstReach_unique (s0 D thr n m : Nat) (hn : IsFirstReach s0 D thr n)
    (hm : IsFirstReach s0 D thr m) : n = m := by
  rcases Nat.lt_trichotomy n m with h | h | h
  · have := hm.2 n h; have := hn.1; omega
  · exact h
  · have := hn.2 m h; have := hm.1; omega

/-- `phaseOf` is the phase at the least reaching stop, which exists and is
positive for every start below the threshold. -/
theorem phaseOf_spec (s0 D thr : Nat) (hD : 0 < D) (h : s0 < thr) :
    0 < (thr - s0 - 1) / D + 1 ∧ IsFirstReach s0 D thr ((thr - s0 - 1) / D + 1) ∧
    phaseAt s0 D thr ((thr - s0 - 1) / D + 1) = phaseOf s0 D thr := by
  obtain ⟨x, hx⟩ : ∃ x, x = thr - s0 - 1 := ⟨_, rfl⟩
  rw [← hx]
  have hdm := Nat.div_add_mod x D
  have hlt := Nat.mod_lt x hD
  have hmul : D * (x / D + 1) = D * (x / D) + D := Nat.mul_succ _ _
  have hs : x / D + 1 - 1 = x / D := Nat.add_sub_cancel _ _
  refine ⟨Nat.succ_pos _, ?_, ?_⟩
  · rw [isFirstReach_iff _ _ _ _ (Nat.succ_pos _), hs, hmul]
    omega
  · unfold phaseAt phaseOf
    rw [hs, ← hx]
    omega

/-- Any positive least reaching stop has phase `phaseOf`. -/
theorem phaseAt_eq_phaseOf (s0 D thr n : Nat) (hD : 0 < D) (hn : 0 < n)
    (hf : IsFirstReach s0 D thr n) : phaseAt s0 D thr n = phaseOf s0 D thr := by
  have hlt : s0 < thr := by
    have := (isFirstReach_iff _ _ _ _ hn).1 hf; omega
  have ⟨_, hf', hp⟩ := phaseOf_spec s0 D thr hD hlt
  rw [firstReach_unique _ _ _ _ _ hf hf']
  exact hp

/-! ## Residues of an interval -/

theorem div_mod_unique (D A B m m' : Nat) (hm : m < D) (hm' : m' < D)
    (h : D * A + m = D * B + m') : A = B ∧ m = m' := by
  have hAB : A = B := by
    rcases Nat.lt_trichotomy A B with hlt | heq | hgt
    · have : D * (A + 1) ≤ D * B := Nat.mul_le_mul_left D hlt
      have : D * (A + 1) = D * A + D := Nat.mul_succ _ _
      omega
    · exact heq
    · have : D * (B + 1) ≤ D * A := Nat.mul_le_mul_left D hgt
      have : D * (B + 1) = D * B + D := Nat.mul_succ _ _
      omega
  subst hAB
  exact ⟨rfl, by omega⟩

/-- Number of `j < L` with `(b + j) % D ∈ [lo, hi)`. -/
def resCount (D lo hi b L : Nat) : Nat :=
  ((List.range L).filter (fun j => decide (lo ≤ (b + j) % D ∧ (b + j) % D < hi))).length

/-- Number of `m < N` with `m % D ∈ [lo, hi)`. -/
def resBelow (D lo hi N : Nat) : Nat := N / D * (hi - lo) + (min (N % D) hi - lo)

theorem resBelow_succ (D lo hi N : Nat) (hD : 0 < D) (hhi : hi ≤ D) :
    resBelow D lo hi (N + 1) =
      resBelow D lo hi N + (if lo ≤ N % D ∧ N % D < hi then 1 else 0) := by
  have hdm := Nat.div_add_mod N D
  have hlt := Nat.mod_lt N hD
  have hdm1 := Nat.div_add_mod (N + 1) D
  have hlt1 := Nat.mod_lt (N + 1) hD
  unfold resBelow
  by_cases hc : N % D + 1 < D
  · have ⟨hq, hr⟩ := div_mod_unique D (N / D) ((N + 1) / D) (N % D + 1) ((N + 1) % D) hc hlt1
      (by omega)
    rw [← hq, ← hr]
    split <;> omega
  · have ⟨hq, hr⟩ := div_mod_unique D (N / D + 1) ((N + 1) / D) 0 ((N + 1) % D) hD hlt1
      (by rw [Nat.mul_succ]; omega)
    rw [← hq, ← hr, Nat.succ_mul]
    split <;> omega

theorem resCount_add (D lo hi b L : Nat) (hD : 0 < D) (hhi : hi ≤ D) :
    resCount D lo hi b L + resBelow D lo hi b = resBelow D lo hi (b + L) := by
  induction L with
  | zero => simp [resCount]
  | succ L ih =>
    unfold resCount at *
    rw [List.range_succ, List.filter_append, List.length_append, ← Nat.add_assoc b L 1,
      resBelow_succ D lo hi (b + L) hD hhi, ← ih]
    by_cases h : lo ≤ (b + L) % D ∧ (b + L) % D < hi
    · simp [h]; omega
    · simp [h]

/-- **Exact residue count bounds.** With `L = D·q + s` (`q = L / D`,
`s = L % D`) and `w = hi - lo`, the count over any interval of length `L`
lies between `q·w + (s + w - D)` (truncated) and `q·w + min s w`. -/
theorem resCount_bounds (D lo hi b L : Nat) (hD : 0 < D) (hhi : hi ≤ D) :
    L / D * (hi - lo) + (L % D + (hi - lo) - D) ≤ resCount D lo hi b L ∧
    resCount D lo hi b L ≤ L / D * (hi - lo) + min (L % D) (hi - lo) := by
  have hc := resCount_add D lo hi b L hD hhi
  unfold resBelow at hc
  have hb := Nat.div_add_mod b D
  have hbl := Nat.mod_lt b hD
  have hL := Nat.div_add_mod L D
  have hLl := Nat.mod_lt L hD
  have hbL := Nat.div_add_mod (b + L) D
  have hbLl := Nat.mod_lt (b + L) hD
  have hmul : D * (b / D + L / D) = D * (b / D) + D * (L / D) := Nat.mul_add _ _ _
  by_cases hcase : b % D + L % D < D
  · have ⟨hq, hr⟩ := div_mod_unique D (b / D + L / D) ((b + L) / D) (b % D + L % D)
      ((b + L) % D) hcase hbLl (by omega)
    rw [← hq, ← hr, Nat.add_mul] at hc
    omega
  · have hmul1 : D * (b / D + L / D + 1) = D * (b / D) + D * (L / D) + D := by
      rw [Nat.mul_succ, hmul]
    have ⟨hq, hr⟩ := div_mod_unique D (b / D + L / D + 1) ((b + L) / D) (b % D + L % D - D)
      ((b + L) % D) (by omega) hbLl (by omega)
    rw [← hq, ← hr, Nat.add_mul, Nat.add_mul, Nat.one_mul] at hc
    omega

/-! ## Reversal of an interval -/

theorem count_reverse (L : Nat) : ∀ P : Nat → Bool,
    ((List.range L).filter (fun i => P (L - 1 - i))).length =
      ((List.range L).filter P).length := by
  induction L with
  | zero => intro P; simp
  | succ L ih =>
    intro P
    have hR : ((List.range (L + 1)).filter P).length =
        ((List.range L).filter (fun j => P (j + 1))).length + (if P 0 then 1 else 0) := by
      rw [List.range_succ_eq_map, List.filter_cons, List.filter_map]
      cases h : P 0
      · simp [Function.comp_def]
      · simp [Function.comp_def]
    rw [hR, List.range_succ, List.filter_append, List.length_append]
    have hc : (List.range L).filter (fun i => P (L + 1 - 1 - i)) =
        (List.range L).filter (fun i => P (L - 1 - i + 1)) := by
      apply List.filter_congr
      intro i hi
      have := List.mem_range.1 hi
      have : L + 1 - 1 - i = L - 1 - i + 1 := by omega
      simp only [this]
    have ih' : ((List.range L).filter (fun i => P (L - 1 - i + 1))).length =
        ((List.range L).filter (fun j => P (j + 1))).length := ih (fun j => P (j + 1))
    rw [hc, ih']
    simp only [Nat.add_sub_cancel]
    cases h : P 0 <;> simp [h]

/-! ## Starts over an interval -/

/-- Number of starts `s0 ∈ [a, a + L)` whose phase has the window. -/
def roomStarts (D E thr a L : Nat) : Nat :=
  ((List.range L).filter (fun i => decide (Window D E (phaseOf (a + i) D thr)))).length

/-- Number of starts `s0 ∈ [a, a + L)` with phase `v`. -/
def phaseStarts (D thr a L v : Nat) : Nat :=
  ((List.range L).filter (fun i => decide (phaseOf (a + i) D thr = v))).length

theorem starts_as_residues (D thr a L lo hi : Nat) (h : a + L ≤ thr) (P : Nat → Prop)
    [DecidablePred P] (hP : ∀ m, P (m % D + 1) ↔ lo ≤ m % D ∧ m % D < hi) :
    ((List.range L).filter (fun i => decide (P (phaseOf (a + i) D thr)))).length =
      resCount D lo hi (thr - a - L) L := by
  unfold resCount
  rw [← count_reverse L (fun j => decide (lo ≤ (thr - a - L + j) % D ∧
    (thr - a - L + j) % D < hi))]
  congr 1
  apply List.filter_congr
  intro i hi'
  have := List.mem_range.1 hi'
  unfold phaseOf
  have e : thr - (a + i) - 1 = thr - a - L + (L - 1 - i) := by omega
  rw [e]
  exact decide_eq_decide.2 (hP _)

theorem roomStarts_eq (D E thr a L : Nat) (h : a + L ≤ thr) :
    roomStarts D E thr a L = resCount D E (D - E) (thr - a - L) L :=
  starts_as_residues D thr a L E (D - E) h (Window D E) (fun m => by unfold Window; omega)

theorem phaseStarts_eq (D thr a L v : Nat) (h : a + L ≤ thr) (hv : 1 ≤ v) :
    phaseStarts D thr a L v = resCount D (v - 1) v (thr - a - L) L :=
  starts_as_residues D thr a L (v - 1) v h (fun φ => φ = v) (fun m => by omega)

/-- **Uniformity, one period.** Over any `D` consecutive starts below the
threshold, each phase `v ∈ [1, D]` occurs exactly once. -/
theorem phaseStarts_period (D thr a v : Nat) (hD : 0 < D) (h : a + D ≤ thr) (hv1 : 1 ≤ v)
    (hvD : v ≤ D) : phaseStarts D thr a D v = 1 := by
  rw [phaseStarts_eq D thr a D v h hv1]
  have b := resCount_bounds D (v - 1) v (thr - a - D) D hD hvD
  rw [Nat.div_self hD, Nat.mod_self] at b
  omega

/-- **Uniformity, any interval.** Over `L` consecutive starts below the
threshold, each phase `v ∈ [1, D]` occurs `⌊L/D⌋` or `⌈L/D⌉` times; the
upper bound is written `L / D + min (L % D) 1`. -/
theorem phaseStarts_bounds (D thr a L v : Nat) (hD : 0 < D) (h : a + L ≤ thr) (hv1 : 1 ≤ v)
    (hvD : v ≤ D) :
    L / D ≤ phaseStarts D thr a L v ∧ phaseStarts D thr a L v ≤ L / D + min (L % D) 1 := by
  rw [phaseStarts_eq D thr a L v h hv1]
  have b := resCount_bounds D (v - 1) v (thr - a - L) L hD hvD
  have : v - (v - 1) = 1 := by omega
  rw [this, Nat.mul_one] at b
  omega

/-- **Starts with room, exact bounds.** With `L = D·q + s` and
`w = D - 2E`: `q·w + (s + w - D) ≤ roomStarts ≤ q·w + min s w`. -/
theorem roomStarts_bounds (D E thr a L : Nat) (hD : 0 < D) (h : a + L ≤ thr) :
    L / D * (D - 2 * E) + (L % D + (D - 2 * E) - D) ≤ roomStarts D E thr a L ∧
    roomStarts D E thr a L ≤ L / D * (D - 2 * E) + min (L % D) (D - 2 * E) := by
  rw [roomStarts_eq D E thr a L h]
  have b := resCount_bounds D E (D - E) (thr - a - L) L hD (by omega)
  have : D - E - E = D - 2 * E := by omega
  rw [this] at b
  exact b

/-- **Starts with room, whole periods.** If `D` divides `L`, exactly
`(L / D)·(D - 2E)` starts have room. -/
theorem roomStarts_periods (D E thr a L : Nat) (hD : 0 < D) (h : a + L ≤ thr)
    (hdiv : L % D = 0) : roomStarts D E thr a L = L / D * (D - 2 * E) := by
  have b := roomStarts_bounds D E thr a L hD h
  rw [hdiv] at b
  omega

/-- **Starts with room, distance to the proportional count**, cross-multiplied:
`|D·roomStarts - L·(D - 2E)| ≤ D·(D - 2E)`, i.e. the count is within
`D - 2E` of `(L/D)·(D - 2E)`. -/
theorem roomStarts_near_fraction (D E thr a L : Nat) (hD : 0 < D) (h : a + L ≤ thr) :
    D * roomStarts D E thr a L ≤ L * (D - 2 * E) + D * (D - 2 * E) ∧
    L * (D - 2 * E) ≤ D * roomStarts D E thr a L + D * (D - 2 * E) := by
  have ⟨lo, hi⟩ := roomStarts_bounds D E thr a L hD h
  obtain ⟨w, hw⟩ : ∃ w, w = D - 2 * E := ⟨_, rfl⟩
  obtain ⟨q, hq⟩ : ∃ q, q = L / D := ⟨_, rfl⟩
  obtain ⟨s, hs⟩ : ∃ s, s = L % D := ⟨_, rfl⟩
  rw [← hw] at lo hi ⊢
  rw [← hq, ← hs] at lo
  rw [← hq, ← hs] at hi
  have hL : L = D * q + s := by rw [hq, hs]; exact (Nat.div_add_mod L D).symm
  have hsD : s < D := by rw [hs]; exact Nat.mod_lt L hD
  have hLw : L * w = D * (q * w) + s * w := by
    rw [hL, Nat.add_mul, Nat.mul_assoc]
  have hsw : s * w ≤ D * w := Nat.mul_le_mul_right w (Nat.le_of_lt hsD)
  have hlo : D * (q * w) ≤ D * roomStarts D E thr a L :=
    Nat.mul_le_mul_left D (by omega)
  have hhi : D * roomStarts D E thr a L ≤ D * (q * w) + D * w := by
    rw [← Nat.mul_add]; exact Nat.mul_le_mul_left D (by omega)
  constructor <;> omega

/-! ## Independent groups over a product of intervals -/

/-- A group: step `D`, error `E`, threshold `thr`, starts `[a, a + L)`. -/
structure Group where
  D : Nat
  E : Nat
  thr : Nat
  a : Nat
  L : Nat

/-- All start vectors: coordinate `i` ranges over `[a_i, a_i + L_i)`. -/
def startVectors : List Group → List (List Nat)
  | [] => [[]]
  | g :: gs => ((List.range g.L).map (g.a + ·)).flatMap fun s => (startVectors gs).map (s :: ·)

/-- Every group has room at its start. -/
def roomAll : List Group → List Nat → Bool
  | [], [] => true
  | g :: gs, s :: ss => decide (Window g.D g.E (phaseOf s g.D g.thr)) && roomAll gs ss
  | _, _ => false

theorem startVectors_length (gs : List Group) :
    (startVectors gs).length = prod (gs.map (·.L)) := by
  induction gs with
  | nil => rfl
  | cons g gs ih =>
    simp only [startVectors, List.map_cons]
    rw [length_flatMap_const _ _ (startVectors gs).length (fun _ _ => by simp)]
    simp [ih, prod]

/-- **Independent groups, exact.** The number of start vectors giving room
to every group is the product of the per-group counts. -/
theorem roomAll_count (gs : List Group) :
    ((startVectors gs).filter (roomAll gs)).length =
      prod (gs.map fun g => roomStarts g.D g.E g.thr g.a g.L) := by
  induction gs with
  | nil => rfl
  | cons g gs ih =>
    simp only [startVectors, List.map_cons]
    rw [filter_flatMap_length]
    have : (fun s => (((startVectors gs).map (s :: ·)).filter (roomAll (g :: gs))).length) =
        (fun s => if decide (Window g.D g.E (phaseOf s g.D g.thr))
          then prod (gs.map fun g => roomStarts g.D g.E g.thr g.a g.L) else 0) := by
      funext s
      rw [List.filter_map, List.length_map]
      by_cases h : Window g.D g.E (phaseOf s g.D g.thr)
      · have hf : (roomAll (g :: gs) ∘ (s :: ·)) = roomAll gs := by
          funext v; simp [roomAll, h]
        rw [hf, ih]; simp [h]
      · have hf : (roomAll (g :: gs) ∘ (s :: ·)) = fun _ => false := by
          funext v; simp [roomAll, h]
        rw [hf]; simp [h]
    rw [this, sum_map_ite_const, List.filter_map, List.length_map]
    simp [prod, roomStarts, Function.comp_def]

theorem prod_map_congr (gs : List Group) (f h : Group → Nat) (hfh : ∀ g ∈ gs, f g = h g) :
    prod (gs.map f) = prod (gs.map h) := by
  induction gs with
  | nil => rfl
  | cons g gs ih =>
    simp only [List.map_cons, prod, List.foldr_cons] at *
    rw [hfh g (by simp), ih (fun x hx => hfh x (by simp [hx]))]

theorem prod_map_le (gs : List Group) (f h : Group → Nat) (hfh : ∀ g ∈ gs, f g ≤ h g) :
    prod (gs.map f) ≤ prod (gs.map h) := by
  induction gs with
  | nil => exact Nat.le_refl _
  | cons g gs ih =>
    simp only [List.map_cons, prod, List.foldr_cons] at *
    exact Nat.mul_le_mul (hfh g (by simp)) (ih (fun x hx => hfh x (by simp [hx])))

/-- **Independent groups, whole periods.** If every interval lies below its
threshold and has a length divisible by its step, the number of start
vectors with room for every group is `∏ (L_i / D_i)·(D_i - 2E_i)`, out of
`∏ L_i` vectors (`startVectors_length`). -/
theorem roomAll_periods (gs : List Group)
    (h : ∀ g ∈ gs, 0 < g.D ∧ g.a + g.L ≤ g.thr ∧ g.L % g.D = 0) :
    ((startVectors gs).filter (roomAll gs)).length =
      prod (gs.map fun g => g.L / g.D * (g.D - 2 * g.E)) := by
  rw [roomAll_count]
  apply prod_map_congr
  intro g hg
  have ⟨h1, h2, h3⟩ := h g hg
  exact roomStarts_periods g.D g.E g.thr g.a g.L h1 h2 h3

/-- **Independent groups, bounds.** In general the count lies between the
products of the per-group bounds of `roomStarts_bounds`. -/
theorem roomAll_bounds (gs : List Group) (h : ∀ g ∈ gs, 0 < g.D ∧ g.a + g.L ≤ g.thr) :
    prod (gs.map fun g => g.L / g.D * (g.D - 2 * g.E) + (g.L % g.D + (g.D - 2 * g.E) - g.D)) ≤
      ((startVectors gs).filter (roomAll gs)).length ∧
    ((startVectors gs).filter (roomAll gs)).length ≤
      prod (gs.map fun g => g.L / g.D * (g.D - 2 * g.E) + min (g.L % g.D) (g.D - 2 * g.E)) := by
  rw [roomAll_count]
  constructor
  · apply prod_map_le
    intro g hg
    exact (roomStarts_bounds g.D g.E g.thr g.a g.L (h g hg).1 (h g hg).2).1
  · apply prod_map_le
    intro g hg
    exact (roomStarts_bounds g.D g.E g.thr g.a g.L (h g hg).1 (h g hg).2).2

/-! Sanity check with campaign v6 numbers: one period of 8292 starts, error
1360, gives 5572 starts with room. -/
example : roomStarts 8292 1360 10000 0 8292 = 5572 := by
  rw [roomStarts_periods 8292 1360 10000 0 8292 (by decide) (by decide) (by decide)]

end LearnedCoincidence.MarginTrim
