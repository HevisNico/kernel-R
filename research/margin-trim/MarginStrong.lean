import MarginCellTrim
import LayeredMonotoneRecognition

/-! Imprecise trims at `Cell` level, a computable split for `both`, and the
carry-over of trimmed cells to a whole cascade and to the layered
recognition theorem. -/
namespace LearnedCoincidence.MarginTrim

open LearnedCoincidence.Layered

/-! ## Imprecise trim: robust window -/

/-- Every phase in `[1, D]` within `δ` of `D/2` satisfies the window with the
training error, the anchor half-window with the test error and a side
condition `S`, iff `2(trainError + δ) < D`, `2(testError + δ) ≤ D + D % 2`
and `S` holds on the band. The band must be non-empty (`D` even or
`δ > 0`) and inside `[1, D]` (`2δ < D`). -/
theorem near_window_all_iff (D trE teE δ : Nat) (hband : D % 2 = 0 ∨ 0 < δ) (h2δ : 2 * δ < D)
    (S : Nat → Prop) :
    (∀ φ, 1 ≤ φ → φ ≤ D → Near D δ φ → Window D trE φ ∧ φ + teE ≤ D ∧ S φ) ↔
    2 * (trE + δ) < D ∧ 2 * (teE + δ) ≤ D + D % 2 ∧
      (∀ φ, 1 ≤ φ → φ ≤ D → Near D δ φ → S φ) := by
  constructor
  · intro h
    have hlo := h ((D + 1 - 2 * δ) / 2) (by omega) (by omega) (by unfold Near; omega)
    have hhi := h ((D + 2 * δ) / 2) (by omega) (by omega) (by unfold Near; omega)
    unfold Window at hlo hhi
    refine ⟨by omega, by omega, fun φ h1 h2 hn => (h φ h1 h2 hn).2.2⟩
  · intro ⟨htr, hte, hS⟩ φ h1 h2 hn
    refine ⟨window_of_near D trE δ φ hn htr, ?_, hS φ h1 h2 hn⟩
    unfold Near at hn
    omega

/-- Side conditions of a copy cell trimmed to phase `φ` by the explicit trim. -/
def copySide (p : Cell) (φ : Nat) : Prop :=
  trimStop (p.help + p.initialGain 0) p.dose p.threshold φ ≤ p.maxWrites ∧
  (p.initialGain 0 + trimShift (p.help + p.initialGain 0) p.dose p.threshold φ +
      p.dose * trimStop (p.help + p.initialGain 0) p.dose p.threshold φ < p.rail ∧
    p.initialGain 1 < p.rail) ∧
  p.help + p.initialGain 1 + p.testError < p.threshold

/-- **Copy, imprecise trim, exact.** The cell trimmed to every phase of the
band `|φ - dose/2| ≤ δ` is valid iff `2(trainError + δ) < dose`,
`2(testError + δ) ≤ dose + dose % 2`, and the side conditions (new stop,
rail, unused-port silent clause) hold on the band. -/
theorem copy_near_valid_iff (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose) (δ : Nat)
    (hband : p.dose % 2 = 0 ∨ 0 < δ) (h2δ : 2 * δ < p.dose)
    (hroom : p.help + p.initialGain 0 + p.dose ≤ p.threshold) :
    (∀ φ, 1 ≤ φ → φ ≤ p.dose → Near p.dose δ φ →
      (trimCell p (copyTrim (trimShift (p.help + p.initialGain 0) p.dose p.threshold φ))).Valid) ↔
    2 * (p.trainError + δ) < p.dose ∧ 2 * (p.testError + δ) ≤ p.dose + p.dose % 2 ∧
      (∀ φ, 1 ≤ φ → φ ≤ p.dose → Near p.dose δ φ → copySide p φ) := by
  have key : ∀ φ, 1 ≤ φ → φ ≤ p.dose →
      ((trimCell p (copyTrim (trimShift (p.help + p.initialGain 0) p.dose p.threshold φ))).Valid ↔
        Window p.dose p.trainError φ ∧ φ + p.testError ≤ p.dose ∧ copySide p φ) := by
    intro φ h1 h2
    have ⟨_, hn, hf, hp, _⟩ := trim_spec (p.help + p.initialGain 0) p.dose p.threshold φ hd
      h1 h2 (by omega)
    rw [trimmed_copy_valid_iff p hgate hd _ _ φ hn hf hp]
    unfold copySide
    constructor
    · intro ⟨a, b, c, d, e⟩; exact ⟨b, c, a, d, e⟩
    · intro ⟨b, c, a, d, e⟩; exact ⟨a, b, c, d, e⟩
  rw [← near_window_all_iff p.dose p.trainError p.testError δ hband h2δ (copySide p)]
  constructor
  · intro h φ h1 h2 hn; exact (key φ h1 h2).1 (h φ h1 h2 hn)
  · intro h φ h1 h2 hn; exact (key φ h1 h2).2 (h φ h1 h2 hn)

/-- **Copy, imprecise trim, sufficient**, for any trim landing in the band. -/
theorem copy_near_valid (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose) (t n φ δ : Nat)
    (hn : 0 < n) (hf : IsFirstReach (p.help + p.initialGain 0 + t) p.dose p.threshold n)
    (hp : phaseAt (p.help + p.initialGain 0 + t) p.dose p.threshold n = φ)
    (hnear : Near p.dose δ φ) (htr : 2 * (p.trainError + δ) < p.dose)
    (hte : 2 * (p.testError + δ) ≤ p.dose + p.dose % 2) (hmax : n ≤ p.maxWrites)
    (hrail : p.initialGain 0 + t + p.dose * n < p.rail ∧ p.initialGain 1 < p.rail)
    (hsil : p.help + p.initialGain 1 + p.testError < p.threshold) :
    (trimCell p (copyTrim t)).Valid := by
  rw [trimmed_copy_valid_iff p hgate hd t n φ hn hf hp]
  unfold Near at hnear
  exact ⟨hmax, window_of_near _ _ δ φ ⟨hnear.1, hnear.2⟩ htr, by omega, hrail, hsil⟩

/-- Side conditions of an either cell trimmed to phases `φ g`. -/
def eitherSide (p : Cell) (φ : Fin 2 → Nat) : Prop :=
  (∀ g, trimStop (p.help + p.initialGain g) p.dose p.threshold (φ g) ≤ p.maxWrites) ∧
  (∀ a, p.initialGain a + trimShift (p.help + p.initialGain a) p.dose p.threshold (φ a) +
    p.dose * trimStop (p.help + p.initialGain a) p.dose p.threshold (φ a) < p.rail) ∧
  p.help + p.testError < p.threshold

/-- **Either, imprecise trim, exact.** Both groups trimmed to every pair of
phases of the band are valid iff the two error conditions hold and the side
conditions hold for every pair in the band. -/
theorem either_near_valid_iff (p : Cell) (hgate : p.gate = .either) (hd : 0 < p.dose) (δ : Nat)
    (hband : p.dose % 2 = 0 ∨ 0 < δ) (h2δ : 2 * δ < p.dose)
    (hroom : ∀ g, p.help + p.initialGain g + p.dose ≤ p.threshold) :
    (∀ φ : Fin 2 → Nat, (∀ g, 1 ≤ φ g ∧ φ g ≤ p.dose ∧ Near p.dose δ (φ g)) →
      (trimCell p (fun g => trimShift (p.help + p.initialGain g) p.dose p.threshold (φ g))).Valid) ↔
    2 * (p.trainError + δ) < p.dose ∧ 2 * (p.testError + δ) ≤ p.dose + p.dose % 2 ∧
      (∀ φ : Fin 2 → Nat, (∀ g, 1 ≤ φ g ∧ φ g ≤ p.dose ∧ Near p.dose δ (φ g)) → eitherSide p φ) := by
  have key : ∀ φ : Fin 2 → Nat, (∀ g, 1 ≤ φ g ∧ φ g ≤ p.dose) →
      ((trimCell p (fun g => trimShift (p.help + p.initialGain g) p.dose p.threshold (φ g))).Valid ↔
        (∀ g, Window p.dose p.trainError (φ g) ∧ φ g + p.testError ≤ p.dose) ∧ eitherSide p φ) := by
    intro φ hφ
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
  have win := near_window_all_iff p.dose p.trainError p.testError δ hband h2δ (fun _ => True)
  constructor
  · intro h
    have hw : ∀ ψ, 1 ≤ ψ → ψ ≤ p.dose → Near p.dose δ ψ →
        Window p.dose p.trainError ψ ∧ ψ + p.testError ≤ p.dose ∧ True := by
      intro ψ h1 h2 hn
      have := (key (fun _ => ψ) (fun _ => ⟨h1, h2⟩)).1 (h _ (fun _ => ⟨h1, h2, hn⟩))
      exact ⟨(this.1 0).1, (this.1 0).2, trivial⟩
    have ⟨htr, hte, _⟩ := win.1 hw
    exact ⟨htr, hte, fun φ hφ =>
      ((key φ (fun g => ⟨(hφ g).1, (hφ g).2.1⟩)).1 (h φ hφ)).2⟩
  · intro ⟨htr, hte, hS⟩ φ hφ
    have hw := win.2 ⟨htr, hte, fun _ _ _ _ => trivial⟩
    refine (key φ (fun g => ⟨(hφ g).1, (hφ g).2.1⟩)).2 ⟨fun g => ?_, hS φ hφ⟩
    have := hw (φ g) (hφ g).1 (hφ g).2.1 (hφ g).2.2
    exact ⟨this.1, this.2.1⟩

/-! ## A computable split for both -/

/-- Greedy split of a total trim `t` at stop `n`: fill port 0 up to just
below its cap, put the rest on port 1. -/
def bothGreedy (p : Cell) (n t : Nat) : Nat × Nat :=
  (min t (bothCap p n 0 - 1), t - min t (bothCap p n 0 - 1))

theorem bothGreedy_sum (p : Cell) (n t : Nat) : (bothGreedy p n t).1 + (bothGreedy p n t).2 = t := by
  unfold bothGreedy; omega

/-- Rail and single-port silent clauses at stop `n` for a split. -/
def BothSplitOk (p : Cell) (n t0 t1 : Nat) : Prop :=
  ∀ a, p.initialGain a + bothTrim t0 t1 a + p.dose * n < p.rail ∧
    p.help + (p.initialGain a + bothTrim t0 t1 a + p.dose * n) + p.testError < p.threshold

/-- **Both, greedy split, exact.** The greedy split keeps the rail and both
silent clauses iff the criterion of `both_split_iff` holds. -/
theorem bothGreedy_ok_iff (p : Cell) (n t : Nat) :
    BothSplitOk p n (bothGreedy p n t).1 (bothGreedy p n t).2 ↔
    0 < bothCap p n 0 ∧ 0 < bothCap p n 1 ∧ t + 2 ≤ bothCap p n 0 + bothCap p n 1 := by
  constructor
  · intro h
    exact (both_split_iff p t n).1 ⟨_, _, bothGreedy_sum p n t, h⟩
  · intro ⟨c0, c1, hc⟩
    unfold BothSplitOk
    rw [forall_fin2]
    simp only [bothTrim_zero, bothTrim_one, bothGreedy]
    unfold bothCap at *
    refine ⟨⟨?_, ?_⟩, ⟨?_, ?_⟩⟩ <;> omega

/-- **Both, greedy split is a witness.** Some split keeps the rail and both
silent clauses iff the greedy split does. -/
theorem bothGreedy_iff_exists (p : Cell) (n t : Nat) :
    (∃ t0 t1, t0 + t1 = t ∧ BothSplitOk p n t0 t1) ↔
    BothSplitOk p n (bothGreedy p n t).1 (bothGreedy p n t).2 := by
  rw [bothGreedy_ok_iff]
  exact both_split_iff p t n

/-- Greedy split for the silent clauses only: fill port 0 up to just below
its silent slack. -/
def bothSilentGreedy (p : Cell) (n t : Nat) : Nat × Nat :=
  (min t (p.threshold - (p.help + p.initialGain 0 + p.dose * n + p.testError) - 1),
    t - min t (p.threshold - (p.help + p.initialGain 0 + p.dose * n + p.testError) - 1))

/-- **Both, silent-only greedy split is a witness.** -/
theorem bothSilentGreedy_iff_exists (p : Cell) (n t : Nat) :
    (∃ t0 t1, t0 + t1 = t ∧ ∀ a,
      p.help + (p.initialGain a + bothTrim t0 t1 a + p.dose * n) + p.testError < p.threshold) ↔
    (∀ a, p.help + (p.initialGain a + bothTrim (bothSilentGreedy p n t).1
      (bothSilentGreedy p n t).2 a + p.dose * n) + p.testError < p.threshold) := by
  constructor
  · intro ⟨t0, t1, h, hs⟩
    rw [forall_fin2] at hs ⊢
    simp only [bothTrim_zero, bothTrim_one, bothSilentGreedy] at hs ⊢
    omega
  · intro h
    refine ⟨_, _, ?_, h⟩
    unfold bothSilentGreedy; omega

/-- Side conditions of a both cell trimmed to phase `φ` (total trim from
`trimShift`), with the greedy split. -/
def bothSide (p : Cell) (φ : Nat) : Prop :=
  let s0 := p.help + p.initialGain 0 + p.initialGain 1
  let n := trimStop s0 (2 * p.dose) p.threshold φ
  let t := trimShift s0 (2 * p.dose) p.threshold φ
  n ≤ p.maxWrites ∧ 0 < bothCap p n 0 ∧ 0 < bothCap p n 1 ∧ t + 2 ≤ bothCap p n 0 + bothCap p n 1

/-- The both cell trimmed to phase `φ` with the greedy split. -/
def bothTrimmed (p : Cell) (φ : Nat) : Cell :=
  let s0 := p.help + p.initialGain 0 + p.initialGain 1
  let n := trimStop s0 (2 * p.dose) p.threshold φ
  let t := trimShift s0 (2 * p.dose) p.threshold φ
  trimCell p (bothTrim (bothGreedy p n t).1 (bothGreedy p n t).2)

/-- **Both, exact trim with greedy split.** The cell trimmed to phase
`φ ∈ [1, 2·dose]` with the greedy split is valid iff the window, the anchor
half-window and the side conditions (new stop, caps criterion) hold. -/
theorem bothTrimmed_valid_iff (p : Cell) (hgate : p.gate = .both) (hd : 0 < p.dose) (φ : Nat)
    (h1 : 1 ≤ φ) (h2 : φ ≤ 2 * p.dose)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + φ ≤ p.threshold) :
    (bothTrimmed p φ).Valid ↔
      Window (2 * p.dose) p.trainError φ ∧ φ + p.testError ≤ 2 * p.dose ∧ bothSide p φ := by
  have ⟨_, hn, hf, hp, _⟩ := trim_spec (p.help + p.initialGain 0 + p.initialGain 1)
    (2 * p.dose) p.threshold φ (by omega) h1 h2 hroom
  have hs := bothGreedy_sum p (trimStop (p.help + p.initialGain 0 + p.initialGain 1)
    (2 * p.dose) p.threshold φ) (trimShift (p.help + p.initialGain 0 + p.initialGain 1)
    (2 * p.dose) p.threshold φ)
  rw [← hs] at hf hp
  unfold bothTrimmed bothSide
  rw [trimmed_both_valid_iff p hgate hd _ _ _ φ hn hf hp]
  have hok := bothGreedy_ok_iff p (trimStop (p.help + p.initialGain 0 + p.initialGain 1)
    (2 * p.dose) p.threshold φ) (trimShift (p.help + p.initialGain 0 + p.initialGain 1)
    (2 * p.dose) p.threshold φ)
  unfold BothSplitOk at hok
  constructor
  · intro ⟨hm, hw, ha, hr, hsil⟩
    have := hok.1 (fun a => ⟨hr a, hsil a⟩)
    exact ⟨hw, ha, hm, this⟩
  · intro ⟨hw, ha, hm, hc⟩
    have := hok.2 hc
    exact ⟨hm, hw, ha, fun a => (this a).1, fun a => (this a).2⟩

/-- **Both, imprecise trim, exact.** The cell trimmed with the greedy split
to every phase of the band `|φ - dose| ≤ δ` (the centre of the step
`2·dose`) is valid iff `2(trainError + δ) < 2·dose`,
`2(testError + δ) ≤ 2·dose`, and the side conditions hold on the band. By
`bothGreedy_iff_exists`, the side condition fails at a phase exactly when no
split at all works there. -/
theorem both_near_valid_iff (p : Cell) (hgate : p.gate = .both) (hd : 0 < p.dose) (δ : Nat)
    (h2δ : 2 * δ < 2 * p.dose)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + 2 * p.dose ≤ p.threshold) :
    (∀ φ, 1 ≤ φ → φ ≤ 2 * p.dose → Near (2 * p.dose) δ φ → (bothTrimmed p φ).Valid) ↔
    2 * (p.trainError + δ) < 2 * p.dose ∧ 2 * (p.testError + δ) ≤ 2 * p.dose ∧
      (∀ φ, 1 ≤ φ → φ ≤ 2 * p.dose → Near (2 * p.dose) δ φ → bothSide p φ) := by
  have hmod : 2 * p.dose % 2 = 0 := by omega
  have win := near_window_all_iff (2 * p.dose) p.trainError p.testError δ (Or.inl hmod) h2δ
    (bothSide p)
  rw [hmod, Nat.add_zero] at win
  rw [← win]
  constructor
  · intro h φ h1 h2 hn
    exact (bothTrimmed_valid_iff p hgate hd φ h1 h2 (by omega)).1 (h φ h1 h2 hn)
  · intro h φ h1 h2 hn
    exact (bothTrimmed_valid_iff p hgate hd φ h1 h2 (by omega)).2 (h φ h1 h2 hn)

/-! ## Whole cascade -/

/-- One trim per node of every layer. -/
def TrimPlan : Cascade M L N → Type
  | .input => Unit
  | .layer lower _ _ => TrimPlan lower × (Fin N → Fin 2 → Nat)

/-- Replace every cell by its trimmed cell; gates, sources, delays, stimuli
and timings are kept. -/
def cascadeTrim : (c : Cascade M L N) → TrimPlan c → Cascade M L N
  | .input, _ => .input
  | .layer lower timing nodes, plan =>
    .layer (cascadeTrim lower plan.1) timing
      (fun i => { nodes i with cell := trimCell (nodes i).cell (plan.2 i) })

/-- Every trimmed cell is valid. -/
def TrimValid : (c : Cascade M L N) → TrimPlan c → Prop
  | .input, _ => True
  | .layer lower _ nodes, plan =>
    TrimValid lower plan.1 ∧ ∀ i, (trimCell (nodes i).cell (plan.2 i)).Valid

theorem cascadeTrim_predict (c : Cascade M L N) :
    ∀ plan : TrimPlan c, (cascadeTrim c plan).predict = c.predict := by
  induction c with
  | input => intro _; rfl
  | layer lower timing nodes ih =>
    intro plan
    funext x i
    simp only [cascadeTrim, Cascade.predict, ih plan.1]
    rfl

/-- Structural validity of a cascade: everything in `Cascade.Valid` except
the validity of the cells themselves (lower layers, slot timings, routing
of every node). -/
def StructValid : Cascade M L N → Prop
  | .input => True
  | .layer lower timing nodes =>
    StructValid lower ∧ timing.Valid ∧ ∀ i, NodeStructValid (nodes i) lower.predict

/-- Every cell of the cascade is valid. -/
def CellsValid : Cascade M L N → Prop
  | .input => True
  | .layer lower _ nodes => CellsValid lower ∧ ∀ i, (nodes i).cell.Valid

/-- `Cascade.Valid` splits into structural validity and valid cells. -/
theorem cascade_valid_iff (c : Cascade M L N) : c.Valid ↔ StructValid c ∧ CellsValid c := by
  induction c with
  | input => exact ⟨fun _ => ⟨trivial, trivial⟩, fun _ => trivial⟩
  | layer lower timing nodes ih =>
    show (lower.Valid ∧ timing.Valid ∧ ∀ i, (nodes i).Valid lower.predict) ↔
      (StructValid lower ∧ timing.Valid ∧ ∀ i, NodeStructValid (nodes i) lower.predict) ∧
      (CellsValid lower ∧ ∀ i, (nodes i).cell.Valid)
    rw [ih]
    constructor
    · intro ⟨⟨hs, hc⟩, ht, hn⟩
      exact ⟨⟨hs, ht, fun i => (hn i).2⟩, ⟨hc, fun i => (hn i).1⟩⟩
    · intro ⟨⟨hs, ht, hn⟩, ⟨hc, hcell⟩⟩
      exact ⟨⟨hs, hc⟩, ht, fun i => ⟨hcell i, hn i⟩⟩

/-- **Cascade carry-over.** A structurally valid cascade whose trimmed cells
are all valid is valid after the trim. The untrimmed cells need not be
valid. -/
theorem cascadeTrim_valid (c : Cascade M L N) :
    ∀ plan : TrimPlan c, StructValid c → TrimValid c plan → (cascadeTrim c plan).Valid := by
  induction c with
  | input => intro _ _ _; trivial
  | layer lower timing nodes ih =>
    intro plan hv ht
    have ⟨hlow, htime, hnodes⟩ := hv
    refine ⟨ih plan.1 hlow ht.1, htime, fun i => ?_⟩
    rw [cascadeTrim_predict lower plan.1]
    exact node_valid_trim (nodes i) lower.predict (plan.2 i) (hnodes i) (ht.2 i)

/-- The earlier form, from a valid cascade. -/
theorem cascadeTrim_valid_of_valid (c : Cascade M L N) (plan : TrimPlan c) (hv : c.Valid)
    (ht : TrimValid c plan) : (cascadeTrim c plan).Valid :=
  cascadeTrim_valid c plan ((cascade_valid_iff c).1 hv).1 ht

/-- **End to end.** For a structurally valid cascade and a plan of valid
trimmed cells (the untrimmed cells need not be valid), any run records of the
trimmed cascade that satisfy the record premises of
`layered_monotone_recognition_one_sided` (training separation, training
calibration, read calibration) give its conclusion: the trimmed cascade is
trained, and every test read equals the prediction of the original
cascade. -/
theorem trimmed_recognition (c : Cascade M L N) (plan : TrimPlan c) (hv : StructValid c)
    (ht : TrimValid c plan) (train : TrainingTrace (cascadeTrim c plan))
    (test : Pattern M → ReadTrace (cascadeTrim c plan))
    (hsep : TrainingSeparation (cascadeTrim c plan) train test)
    (htrain : TrainingCalibration (cascadeTrim c plan) train)
    (hread : ∀ x, ReadCalibration (cascadeTrim c plan) train x (test x)) :
    (cascadeTrim c plan).Trained train ∧ ∀ x, observed (cascadeTrim c plan) (test x) = c.predict x := by
  have h := layered_monotone_recognition_one_sided M L N (cascadeTrim c plan)
    (cascadeTrim_valid c plan hv ht) train test hsep htrain hread
  rw [cascadeTrim_predict c plan] at h
  exact h

/-! ## A cell rescued by the trim -/

/-- A copy cell that is not valid: its phase `9` leaves no room above for
the error `2` with dose `10`. -/
def exCell : Cell :=
  { gate := .copy, initialGain := fun a => if a = 0 then 1 else 0, help := 0,
    threshold := 100, trainError := 2, testError := 2, dose := 10, maxWrites := 20,
    rail := 1000 }

def exNode : Node 1 1 :=
  { cell := exCell, source := fun a => if a = 0 then some 0 else none,
    delay := fun _ => 0, stimulus := fun _ _ => true }

def exTiming : TwoLayer.SlotTiming := ⟨0, 1, 2⟩

/-- One layer with the cell `exCell` reading the single input line. -/
def exCascade : Cascade 1 1 1 := .layer .input exTiming (fun _ => exNode)

/-- Trim port 0 by `4`: phase `5`, the centre of the dose `10`. -/
def exPlan : TrimPlan exCascade := ((), fun _ => copyTrim 4)

theorem exCell_not_valid : ¬ exCell.Valid := by
  rw [cell_valid_copy_iff exCell rfl]
  have hs : exCell.stop 0 = 10 := by decide
  have hp : cellPhase exCell 0 = 9 := by unfold cellPhase; rw [hs]; decide
  rw [hp]
  intro ⟨_, _, ⟨_, h⟩, _⟩
  exact absurd h (by decide)

theorem exTrim_valid : (trimCell exCell (copyTrim 4)).Valid := by
  rw [trimmed_copy_valid_iff exCell rfl (by decide) 4 10 5 (by decide)
    (by unfold IsFirstReach; decide) (by decide)]
  unfold Window
  decide

/-- **Rescue example.** The cascade `exCascade` is not valid (its cell is
not), but it is structurally valid and its trimmed cell is valid, so
`trimmed_recognition` applies to it. -/
theorem rescue_example : ¬ exCascade.Valid ∧ StructValid exCascade ∧ TrimValid exCascade exPlan := by
  refine ⟨fun h => exCell_not_valid (h.2.2 0).1, ⟨trivial, ?_, fun _ => ⟨?_, ?_⟩⟩,
    ⟨trivial, fun _ => exTrim_valid⟩⟩
  · show TwoLayer.SlotTiming.Valid ⟨0, 1, 2⟩
    unfold TwoLayer.SlotTiming.Valid
    decide
  · intro a
    rcases a with ⟨_ | _ | _, h⟩
    · exact ⟨rfl, show (0 : Rat) ≤ 0 by decide⟩
    · exact ⟨rfl, show (0 : Rat) ≤ 0 by decide⟩
    · omega
  · intro g _
    funext a
    rcases a with ⟨_ | _ | _, h⟩
    · rfl
    · rfl
    · omega

/-- `trimmed_recognition` instantiated on the rescue example. -/
theorem rescue_recognition (train : TrainingTrace (cascadeTrim exCascade exPlan))
    (test : Pattern 1 → ReadTrace (cascadeTrim exCascade exPlan))
    (hsep : TrainingSeparation (cascadeTrim exCascade exPlan) train test)
    (htrain : TrainingCalibration (cascadeTrim exCascade exPlan) train)
    (hread : ∀ x, ReadCalibration (cascadeTrim exCascade exPlan) train x (test x)) :
    (cascadeTrim exCascade exPlan).Trained train ∧
      ∀ x, observed (cascadeTrim exCascade exPlan) (test x) = exCascade.predict x :=
  trimmed_recognition exCascade exPlan rescue_example.2.1 rescue_example.2.2 train test hsep
    htrain hread

end LearnedCoincidence.MarginTrim
