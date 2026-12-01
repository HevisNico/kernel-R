import MarginBridge

/-! The trim at `Cell` level, for the gates `copy`, `both` and `either`.

A trim raises the initial gain of ports: `trimCell p τ` adds `τ a` to
`initialGain a`. Raising `help` instead would raise every silent score,
including the empty mask, so the trim acts on initial gains only. -/
namespace LearnedCoincidence.MarginTrim

open LearnedCoincidence.Layered

/-! ## Abstract trim: explicit shift, new stop, exact precondition -/

/-- The shift that puts the phase on `target`. -/
def trimShift (s0 D thr target : Nat) : Nat := (thr - s0 - target) % D

/-- The stop after that shift. -/
def trimStop (s0 D thr target : Nat) : Nat := (thr - s0 - target) / D + 1

/-- The explicit trim: shift `< D`, positive least reaching stop
`trimStop`, phase exactly `target`, and the score at the new stop. The
precondition is `s0 + target ≤ thr` (see `trim_target_needed`). -/
theorem trim_spec (s0 D thr target : Nat) (hD : 0 < D) (h1 : 1 ≤ target)
    (h2 : target ≤ D) (hroom : s0 + target ≤ thr) :
    trimShift s0 D thr target < D ∧ 0 < trimStop s0 D thr target ∧
    IsFirstReach (s0 + trimShift s0 D thr target) D thr (trimStop s0 D thr target) ∧
    phaseAt (s0 + trimShift s0 D thr target) D thr (trimStop s0 D thr target) = target ∧
    s0 + trimShift s0 D thr target + D * trimStop s0 D thr target = thr - target + D := by
  unfold trimShift trimStop
  obtain ⟨x, hx⟩ : ∃ x, x = thr - s0 - target := ⟨_, rfl⟩
  rw [← hx]
  have hdm := Nat.div_add_mod x D
  have hmul : D * (x / D + 1) = D * (x / D) + D := Nat.mul_succ _ _
  have hs : x / D + 1 - 1 = x / D := Nat.add_sub_cancel _ _
  refine ⟨Nat.mod_lt _ hD, Nat.succ_pos _, ?_, ?_, ?_⟩
  · rw [isFirstReach_iff _ _ _ _ (Nat.succ_pos _), hs, hmul]
    omega
  · unfold phaseAt
    rw [hs]
    omega
  · rw [hmul]
    omega

/-- The phase never exceeds the distance from the initial score to the
threshold. -/
theorem phaseAt_le (s0 D thr n : Nat) : phaseAt s0 D thr n ≤ thr - s0 := by
  unfold phaseAt; omega

/-- The precondition of `trim_spec` is needed: a non-negative trim `t` that
yields a positive phase `target` satisfies `s0 + t + target ≤ thr`, hence
`s0 + target ≤ thr`. -/
theorem trim_target_needed (s0 D thr t n target : Nat) (h1 : 1 ≤ target)
    (hp : phaseAt (s0 + t) D thr n = target) : s0 + t + target ≤ thr := by
  have := phaseAt_le (s0 + t) D thr n
  omega

/-- A trim `t < D` moves the least reaching stop down by at most one. -/
theorem firstReach_shift (s0 D thr t m n : Nat) (ht : t < D)
    (hm : IsFirstReach s0 D thr m) (hn : IsFirstReach (s0 + t) D thr n) :
    n ≤ m ∧ m ≤ n + 1 := by
  constructor
  · apply Nat.le_of_not_lt
    intro h
    have := hn.2 m h
    have := hm.1
    omega
  · apply Nat.le_of_not_lt
    intro h
    have := hm.2 (n + 1) h
    have := hn.1
    have : D * (n + 1) = D * n + D := Nat.mul_succ _ _
    omega

/-- Splitting a total trim `t` between two ports under caps `c0`, `c1`
(each part strictly below its cap). -/
theorem split_exists_iff (t c0 c1 : Nat) :
    (∃ t0 t1, t0 + t1 = t ∧ t0 < c0 ∧ t1 < c1) ↔ 0 < c0 ∧ 0 < c1 ∧ t + 2 ≤ c0 + c1 := by
  constructor
  · intro ⟨t0, t1, h, h0, h1⟩; omega
  · intro ⟨h0, h1, h⟩
    exact ⟨min t (c0 - 1), t - min t (c0 - 1), by omega, by omega, by omega⟩

/-- The best phase when the training and test errors differ: some phase
satisfies the window with the training error and the anchor half-window with
the test error iff `trainError + max trainError testError < D`; the phase
`trainError + 1` then works. -/
theorem exists_phase_iff (D trE teE : Nat) :
    (∃ φ, Window D trE φ ∧ φ + teE ≤ D) ↔ trE + max trE teE < D := by
  constructor
  · intro ⟨φ, ⟨h1, h2⟩, h3⟩; omega
  · intro h; exact ⟨trE + 1, ⟨by omega, by omega⟩, by omega⟩

/-- At the centre `⌈D/2⌉`, the anchor half-window holds iff `2E ≤ D`. -/
theorem centre_anchor_iff (D E : Nat) : centre D + E ≤ D ↔ 2 * E ≤ D := by
  unfold centre; omega

theorem centre_two_mul (d : Nat) : centre (2 * d) = d := by
  unfold centre; omega

/-! ## Trimmed cells -/

/-- Raise the initial gain of port `a` by `τ a`. -/
def trimCell (p : Cell) (τ : Fin 2 → Nat) : Cell :=
  { p with initialGain := fun a => p.initialGain a + τ a }

theorem trim_score (p : Cell) (τ : Fin 2 → Nat) (w : Writes) (x : Pattern 2) :
    (trimCell p τ).score w x =
      p.score w x + (if x 0 then τ 0 else 0) + (if x 1 then τ 1 else 0) := by
  cases h0 : x 0 <;> cases h1 : x 1 <;>
    simp [trimCell, Cell.score, Cell.gain, h0, h1] <;> omega

theorem trim_groupScore (p : Cell) (τ : Fin 2 → Nat) (g : Fin 2) (k : Nat) :
    (trimCell p τ).groupScore g k = p.groupScore g k +
      (if p.gate.groupMask g 0 then τ 0 else 0) + (if p.gate.groupMask g 1 then τ 1 else 0) :=
  trim_score p τ _ _

/-- On any studied cell: if the group's affine score reaches the threshold
first at `n > 0` with phase `φ`, then `stop ≤ maxWrites ↔ n ≤ maxWrites`,
and when `n ≤ maxWrites` the stop is `n` and the cell phase is `φ`. -/
theorem cell_stop_of_firstReach (q : Cell) (hs : Studied q.gate) (g : Fin 2)
    (hg : g.val < q.gate.groups) (n φ : Nat) (_hn : 0 < n)
    (hf : IsFirstReach (q.groupScore g 0) (cellStep q) q.threshold n)
    (hp : phaseAt (q.groupScore g 0) (cellStep q) q.threshold n = φ) :
    (q.stop g ≤ q.maxWrites ↔ n ≤ q.maxWrites) ∧
    (n ≤ q.maxWrites → q.stop g = n ∧ cellPhase q g = φ) := by
  have spec := cell_stop_spec q g
  have ha := cell_groupScore_affine q hs g hg
  have stop_ge : q.stop g ≤ q.maxWrites → n ≤ q.stop g := by
    intro hm
    apply Nat.le_of_not_lt
    intro hlt
    have h1 := spec.2.1 hm
    have h2 := hf.2 _ hlt
    rw [ha] at h1
    omega
  have stop_eq : n ≤ q.maxWrites → q.stop g = n := by
    intro hnm
    rcases Nat.lt_trichotomy (q.stop g) n with hlt | heq | hgt
    · have := stop_ge (by omega); omega
    · exact heq
    · have h1 := spec.2.2 n hgt
      have h2 := hf.1
      rw [ha] at h1
      omega
  refine ⟨⟨fun hm => Nat.le_trans (stop_ge hm) hm, fun hnm => by rw [stop_eq hnm]; exact hnm⟩,
    fun hnm => ⟨stop_eq hnm, ?_⟩⟩
  unfold cellPhase
  rw [stop_eq hnm, ha]
  exact hp

/-- The group conjunct of the `Cell.Valid` equivalences, rewritten with the
first reach `n` and phase `φ`. -/
theorem cell_group_iff (q : Cell) (hs : Studied q.gate) (g : Fin 2)
    (hg : g.val < q.gate.groups) (n φ : Nat) (hn : 0 < n)
    (hf : IsFirstReach (q.groupScore g 0) (cellStep q) q.threshold n)
    (hp : phaseAt (q.groupScore g 0) (cellStep q) q.threshold n = φ) (trE teE : Nat) :
    ((0 < q.stop g ∧ q.stop g ≤ q.maxWrites) ∧
      Window (cellStep q) trE (cellPhase q g) ∧ cellPhase q g + teE ≤ cellStep q) ↔
    (n ≤ q.maxWrites ∧ Window (cellStep q) trE φ ∧ φ + teE ≤ cellStep q) := by
  have ⟨hiff, heq⟩ := cell_stop_of_firstReach q hs g hg n φ hn hf hp
  constructor
  · intro ⟨⟨_, hm⟩, hw, ht⟩
    have hnm := hiff.1 hm
    rw [(heq hnm).2] at hw ht
    exact ⟨hnm, hw, ht⟩
  · intro ⟨hnm, hw, ht⟩
    have ⟨hst, hph⟩ := heq hnm
    rw [hst, hph]
    exact ⟨⟨hn, hnm⟩, hw, ht⟩

theorem forall_fin2 (P : Fin 2 → Prop) : (∀ a, P a) ↔ P 0 ∧ P 1 := by
  constructor
  · intro h; exact ⟨h 0, h 1⟩
  · intro ⟨h0, h1⟩ a
    rcases a with ⟨_ | _ | _, ha⟩
    · exact h0
    · exact h1
    · omega

/-! ## Copy -/

/-- Copy: trim the used port 0 only. -/
def copyTrim (t : Nat) : Fin 2 → Nat := fun a => if a = 0 then t else 0

/-- **Copy, exact.** For any trim `t` of port 0 whose group (initial score
`help + initialGain 0 + t`, step `dose`) first reaches the threshold at
`n > 0` with phase `φ`, the trimmed cell is valid iff `n ≤ maxWrites`, the
window with the training error, the anchor half-window with the test error,
the rail at the new stop, and the unused-port silent clause (unchanged by
the trim). -/
theorem trimmed_copy_valid_iff (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose)
    (t n φ : Nat) (hn : 0 < n)
    (hf : IsFirstReach (p.help + p.initialGain 0 + t) p.dose p.threshold n)
    (hp : phaseAt (p.help + p.initialGain 0 + t) p.dose p.threshold n = φ) :
    (trimCell p (copyTrim t)).Valid ↔
      n ≤ p.maxWrites ∧ Window p.dose p.trainError φ ∧ φ + p.testError ≤ p.dose ∧
      (p.initialGain 0 + t + p.dose * n < p.rail ∧ p.initialGain 1 < p.rail) ∧
      p.help + p.initialGain 1 + p.testError < p.threshold := by
  let q := trimCell p (copyTrim t)
  have hqg : q.gate = .copy := hgate
  have hs : Studied q.gate := Or.inl hqg
  have hstep : cellStep q = p.dose := by simp [q, cellStep, hqg, gatePorts]; rfl
  have hg0 : (0 : Fin 2).val < q.gate.groups := by rw [hqg]; decide
  have hs0 : q.groupScore 0 0 = p.help + p.initialGain 0 + t := by
    rw [trim_groupScore]
    simp [Cell.groupScore, Cell.score, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
      MonotoneDNF.singleton, copyTrim]
  have hw0 : q.expectedWrites 0 = q.stop 0 := by
    simp [Cell.expectedWrites, hqg, Gate.groups, Cell.groupWrites, Gate.groupMask,
      MonotoneDNF.singleton]
  have hw1 : q.expectedWrites 1 = 0 := by
    simp [Cell.expectedWrites, hqg, Gate.groups, Cell.groupWrites, Gate.groupMask,
      MonotoneDNF.singleton]
  have hf' : IsFirstReach (q.groupScore 0 0) (cellStep q) q.threshold n := by
    rw [hs0, hstep]; exact hf
  have hp' : phaseAt (q.groupScore 0 0) (cellStep q) q.threshold n = φ := by
    rw [hs0, hstep]; exact hp
  have hgrp := cell_group_iff q hs 0 hg0 n φ hn hf' hp' q.trainError q.testError
  have ⟨_, heq⟩ := cell_stop_of_firstReach q hs 0 hg0 n φ hn hf' hp'
  rw [cell_valid_copy_iff q hqg, forall_fin2]
  rw [hstep] at hgrp
  have hrail : n ≤ p.maxWrites →
      ((q.gain q.expectedWrites 0 < q.rail ∧ q.gain q.expectedWrites 1 < q.rail) ↔
        (p.initialGain 0 + t + p.dose * n < p.rail ∧ p.initialGain 1 < p.rail)) := by
    intro hnm
    simp only [Cell.gain, hw0, hw1, (heq hnm).1]
    simp [q, trimCell, copyTrim]
  constructor
  · intro ⟨_, hgr, hw, ht, hr, hsil⟩
    have ⟨hnm, hw', ht'⟩ := hgrp.1 ⟨hgr, hw, ht⟩
    refine ⟨hnm, hw', ht', (hrail hnm).1 hr, ?_⟩
    simpa [q, trimCell, copyTrim] using hsil
  · intro ⟨hnm, hw, ht, hr, hsil⟩
    have ⟨hgr, hw', ht'⟩ := hgrp.2 ⟨hnm, hw, ht⟩
    refine ⟨hd, hgr, hw', ht', (hrail hnm).2 hr, ?_⟩
    simpa [q, trimCell, copyTrim] using hsil

/-- **Copy, centred.** With the explicit trim to `⌈dose/2⌉` (precondition
`help + initialGain 0 + ⌈dose/2⌉ ≤ threshold`), the trimmed cell is valid iff
`n ≤ maxWrites`, `2·trainError < dose`, `2·testError ≤ dose`, the rail and
the unused-port silent clause; `n` is `trimStop`. -/
theorem copy_centred_valid_iff (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose)
    (hroom : p.help + p.initialGain 0 + centre p.dose ≤ p.threshold) :
    let s0 := p.help + p.initialGain 0
    let t := trimShift s0 p.dose p.threshold (centre p.dose)
    let n := trimStop s0 p.dose p.threshold (centre p.dose)
    (trimCell p (copyTrim t)).Valid ↔
      n ≤ p.maxWrites ∧ 2 * p.trainError < p.dose ∧ 2 * p.testError ≤ p.dose ∧
      (p.initialGain 0 + t + p.dose * n < p.rail ∧ p.initialGain 1 < p.rail) ∧
      p.help + p.initialGain 1 + p.testError < p.threshold := by
  intro s0 t n
  have ⟨_, hn, hf, hp, _⟩ := trim_spec s0 p.dose p.threshold (centre p.dose) hd
    (by unfold centre; omega) (by unfold centre; omega) hroom
  rw [trimmed_copy_valid_iff p hgate hd t n _ hn hf hp, window_centre_iff, centre_anchor_iff]

/-- **Copy, sufficient.** If `2·max trainError testError < dose` and the side
conditions hold after the centred trim, the trimmed cell is valid. -/
theorem copy_centred_valid (p : Cell) (hgate : p.gate = .copy) (hd : 0 < p.dose)
    (hroom : p.help + p.initialGain 0 + centre p.dose ≤ p.threshold)
    (herr : 2 * max p.trainError p.testError < p.dose)
    (hmax : trimStop (p.help + p.initialGain 0) p.dose p.threshold (centre p.dose) ≤ p.maxWrites)
    (hrail : p.initialGain 0 + trimShift (p.help + p.initialGain 0) p.dose p.threshold
        (centre p.dose) + p.dose * trimStop (p.help + p.initialGain 0) p.dose p.threshold
        (centre p.dose) < p.rail ∧ p.initialGain 1 < p.rail)
    (hsil : p.help + p.initialGain 1 + p.testError < p.threshold) :
    (trimCell p (copyTrim (trimShift (p.help + p.initialGain 0) p.dose p.threshold
      (centre p.dose)))).Valid :=
  (copy_centred_valid_iff p hgate hd hroom).2
    ⟨hmax, by omega, by omega, hrail, hsil⟩

/-! ## Either -/

/-- **Either, exact.** One trim per group: port `g` is raised by `t g`. If
group `g` (initial score `help + initialGain g + t g`, step `dose`) first
reaches the threshold at `n g > 0` with phase `φ g`, the trimmed cell is
valid iff for each group `n g ≤ maxWrites`, the window with the training
error and the anchor half-window with the test error; the rail at the new
stops; and the empty-mask silent clause (unchanged by the trim). -/
theorem trimmed_either_valid_iff (p : Cell) (hgate : p.gate = .either) (hd : 0 < p.dose)
    (t n φ : Fin 2 → Nat) (hn : ∀ g, 0 < n g)
    (hf : ∀ g, IsFirstReach (p.help + p.initialGain g + t g) p.dose p.threshold (n g))
    (hp : ∀ g, phaseAt (p.help + p.initialGain g + t g) p.dose p.threshold (n g) = φ g) :
    (trimCell p t).Valid ↔
      (∀ g, n g ≤ p.maxWrites ∧ Window p.dose p.trainError (φ g) ∧
        φ g + p.testError ≤ p.dose) ∧
      (∀ a, p.initialGain a + t a + p.dose * n a < p.rail) ∧
      p.help + p.testError < p.threshold := by
  let q := trimCell p t
  have hqg : q.gate = .either := hgate
  have hs : Studied q.gate := Or.inr (Or.inr hqg)
  have hstep : cellStep q = p.dose := by simp [q, cellStep, hqg, gatePorts]; rfl
  have hg : ∀ g : Fin 2, g.val < q.gate.groups := fun g => by rw [hqg]; exact g.isLt
  have hs0 : ∀ g, q.groupScore g 0 = p.help + p.initialGain g + t g := by
    intro g
    rw [trim_groupScore]
    rcases g with ⟨_ | _ | _, hg2⟩
    · simp [Cell.groupScore, Cell.score, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
        MonotoneDNF.singleton]
    · simp [Cell.groupScore, Cell.score, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
        MonotoneDNF.singleton]
    · omega
  have hw : ∀ g : Fin 2, q.expectedWrites g = q.stop g := by
    intro g
    rcases g with ⟨_ | _ | _, hg2⟩
    · simp [Cell.expectedWrites, hqg, Gate.groups, Cell.groupWrites, Gate.groupMask,
        MonotoneDNF.singleton]
    · simp [Cell.expectedWrites, hqg, Gate.groups, Cell.groupWrites, Gate.groupMask,
        MonotoneDNF.singleton]
    · omega
  have hf' : ∀ g, IsFirstReach (q.groupScore g 0) (cellStep q) q.threshold (n g) := by
    intro g; rw [hs0, hstep]; exact hf g
  have hp' : ∀ g, phaseAt (q.groupScore g 0) (cellStep q) q.threshold (n g) = φ g := by
    intro g; rw [hs0, hstep]; exact hp g
  have hgrp := fun g => cell_group_iff q hs g (hg g) (n g) (φ g) (hn g) (hf' g) (hp' g)
    q.trainError q.testError
  have heq := fun g => (cell_stop_of_firstReach q hs g (hg g) (n g) (φ g) (hn g) (hf' g) (hp' g)).2
  rw [cell_valid_either_iff q hqg]
  simp only [hstep] at hgrp
  have hrail : (∀ g, n g ≤ p.maxWrites) →
      ((∀ a, q.gain q.expectedWrites a < q.rail) ↔
        (∀ a, p.initialGain a + t a + p.dose * n a < p.rail)) := by
    intro hnm
    have : ∀ a, q.gain q.expectedWrites a = p.initialGain a + t a + p.dose * n a := by
      intro a
      rw [Cell.gain, hw, (heq a (hnm a)).1]
      rfl
    simp only [this]
    rfl
  constructor
  · intro ⟨_, hgr, hr, hsil⟩
    have h := fun g => (hgrp g).1 (hgr g)
    exact ⟨h, (hrail fun g => (h g).1).1 hr, hsil⟩
  · intro ⟨hgr, hr, hsil⟩
    exact ⟨hd, fun g => (hgrp g).2 (hgr g), (hrail fun g => (hgr g).1).2 hr, hsil⟩

/-- **Either, centred.** Each group trimmed to `⌈dose/2⌉` (precondition per
group `help + initialGain g + ⌈dose/2⌉ ≤ threshold`): valid iff both new stops
are at most `maxWrites`, `2·trainError < dose`, `2·testError ≤ dose`, the rail
and `help + testError < threshold`. -/
theorem either_centred_valid_iff (p : Cell) (hgate : p.gate = .either) (hd : 0 < p.dose)
    (hroom : ∀ g, p.help + p.initialGain g + centre p.dose ≤ p.threshold) :
    let t := fun g => trimShift (p.help + p.initialGain g) p.dose p.threshold (centre p.dose)
    let n := fun g => trimStop (p.help + p.initialGain g) p.dose p.threshold (centre p.dose)
    (trimCell p t).Valid ↔
      (∀ g, n g ≤ p.maxWrites) ∧ 2 * p.trainError < p.dose ∧ 2 * p.testError ≤ p.dose ∧
      (∀ a, p.initialGain a + t a + p.dose * n a < p.rail) ∧
      p.help + p.testError < p.threshold := by
  intro t n
  have spec := fun g => trim_spec (p.help + p.initialGain g) p.dose p.threshold (centre p.dose)
    hd (by unfold centre; omega) (by unfold centre; omega) (hroom g)
  rw [trimmed_either_valid_iff p hgate hd t n (fun _ => centre p.dose) (fun g => (spec g).2.1)
    (fun g => (spec g).2.2.1) (fun g => (spec g).2.2.2.1)]
  simp only [window_centre_iff, centre_anchor_iff]
  constructor
  · intro ⟨h, hr, hs⟩
    exact ⟨fun g => (h g).1, (h 0).2.1, (h 0).2.2, hr, hs⟩
  · intro ⟨h, h1, h2, hr, hs⟩
    exact ⟨fun g => ⟨h g, h1, h2⟩, hr, hs⟩

/-! ## Both -/

/-- Both: the single group reads ports 0 and 1; a total trim is split as
`t0` on port 0 and `t1` on port 1. -/
def bothTrim (t0 t1 : Nat) : Fin 2 → Nat := fun a => if a = 0 then t0 else t1

theorem bothTrim_zero (t0 t1 : Nat) : bothTrim t0 t1 0 = t0 := rfl
theorem bothTrim_one (t0 t1 : Nat) : bothTrim t0 t1 1 = t1 := rfl

/-- **Both, exact.** For a split `t0 + t1` whose group (initial score
`help + initialGain 0 + initialGain 1 + t0 + t1`, step `2·dose`) first
reaches the threshold at `n > 0` with phase `φ`, the trimmed cell is valid
iff `n ≤ maxWrites`, the window with the training error, the anchor
half-window with the test error, the rail at the new stop for each port, and
the two single-port silent clauses, which depend on the split. -/
theorem trimmed_both_valid_iff (p : Cell) (hgate : p.gate = .both) (hd : 0 < p.dose)
    (t0 t1 n φ : Nat) (hn : 0 < n)
    (hf : IsFirstReach (p.help + p.initialGain 0 + p.initialGain 1 + (t0 + t1)) (2 * p.dose)
      p.threshold n)
    (hp : phaseAt (p.help + p.initialGain 0 + p.initialGain 1 + (t0 + t1)) (2 * p.dose)
      p.threshold n = φ) :
    (trimCell p (bothTrim t0 t1)).Valid ↔
      n ≤ p.maxWrites ∧ Window (2 * p.dose) p.trainError φ ∧ φ + p.testError ≤ 2 * p.dose ∧
      (∀ a, p.initialGain a + bothTrim t0 t1 a + p.dose * n < p.rail) ∧
      ∀ a, p.help + (p.initialGain a + bothTrim t0 t1 a + p.dose * n) + p.testError <
        p.threshold := by
  let q := trimCell p (bothTrim t0 t1)
  have hqg : q.gate = .both := hgate
  have hs : Studied q.gate := Or.inr (Or.inl hqg)
  have hstep : cellStep q = 2 * p.dose := by
    show q.dose * gatePorts q.gate = 2 * p.dose
    rw [hqg]
    show p.dose * 2 = 2 * p.dose
    omega
  have hg0 : (0 : Fin 2).val < q.gate.groups := by rw [hqg]; decide
  have hs0 : q.groupScore 0 0 = p.help + p.initialGain 0 + p.initialGain 1 + (t0 + t1) := by
    rw [trim_groupScore]
    simp [Cell.groupScore, Cell.score, Cell.groupWrites, Cell.gain, Gate.groupMask, hgate,
      fullMask, bothTrim]
    omega
  have hw : ∀ a, q.expectedWrites a = q.stop 0 := by
    intro a
    simp [Cell.expectedWrites, hqg, Gate.groups, Cell.groupWrites, Gate.groupMask, fullMask]
  have hf' : IsFirstReach (q.groupScore 0 0) (cellStep q) q.threshold n := by
    rw [hs0, hstep]; exact hf
  have hp' : phaseAt (q.groupScore 0 0) (cellStep q) q.threshold n = φ := by
    rw [hs0, hstep]; exact hp
  have hgrp := cell_group_iff q hs 0 hg0 n φ hn hf' hp' q.trainError q.testError
  have ⟨_, heq⟩ := cell_stop_of_firstReach q hs 0 hg0 n φ hn hf' hp'
  rw [cell_valid_both_iff q hqg]
  rw [hstep] at hgrp
  have hgain : n ≤ p.maxWrites → ∀ a,
      q.gain q.expectedWrites a = p.initialGain a + bothTrim t0 t1 a + p.dose * n := by
    intro hnm a
    rw [Cell.gain, hw, (heq hnm).1]
    rfl
  have hsilq : n ≤ p.maxWrites → ∀ a,
      q.initialGain a + q.dose * q.stop 0 = p.initialGain a + bothTrim t0 t1 a + p.dose * n := by
    intro hnm a
    rw [(heq hnm).1]
    rfl
  constructor
  · intro ⟨_, hgr, hw', ht, hr, hsil⟩
    have ⟨hnm, hw'', ht'⟩ := hgrp.1 ⟨hgr, hw', ht⟩
    refine ⟨hnm, hw'', ht', fun a => ?_, fun a => ?_⟩
    · rw [← hgain hnm a]; exact hr a
    · rw [← hsilq hnm a]; exact hsil a
  · intro ⟨hnm, hw', ht, hr, hsil⟩
    have ⟨hgr, hw'', ht'⟩ := hgrp.2 ⟨hnm, hw', ht⟩
    refine ⟨hd, hgr, hw'', ht', fun a => ?_, fun a => ?_⟩
    · rw [hgain hnm a]; exact hr a
    · have := hsilq hnm a
      show q.help + (q.initialGain a + q.dose * q.stop 0) + q.testError < q.threshold
      rw [this]; exact hsil a

/-- Per-port cap on the trim of a `both` cell at stop `n`: the part of the
trim on port `a` must stay strictly below both the silent slack and the rail
slack. -/
def bothCap (p : Cell) (n : Nat) (a : Fin 2) : Nat :=
  min (p.threshold - (p.help + p.initialGain a + p.dose * n + p.testError))
    (p.rail - (p.initialGain a + p.dose * n))

/-- **Both, split with rail.** A split of the total trim `t` keeping the
rail and both single-port silent clauses at stop `n` exists iff both caps are
positive and `t + 2 ≤ cap 0 + cap 1`. -/
theorem both_split_iff (p : Cell) (t n : Nat) :
    (∃ t0 t1, t0 + t1 = t ∧ ∀ a,
      p.initialGain a + bothTrim t0 t1 a + p.dose * n < p.rail ∧
      p.help + (p.initialGain a + bothTrim t0 t1 a + p.dose * n) + p.testError < p.threshold) ↔
    0 < bothCap p n 0 ∧ 0 < bothCap p n 1 ∧ t + 2 ≤ bothCap p n 0 + bothCap p n 1 := by
  rw [← split_exists_iff]
  apply exists_congr; intro t0; apply exists_congr; intro t1
  rw [forall_fin2]
  simp only [bothTrim_zero, bothTrim_one, bothCap]
  constructor
  · intro ⟨h, ⟨r0, s0⟩, ⟨r1, s1⟩⟩; refine ⟨h, ?_, ?_⟩ <;> omega
  · intro ⟨h, c0, c1⟩
    refine ⟨h, ⟨?_, ?_⟩, ⟨?_, ?_⟩⟩ <;> omega

/-- **Both, split for the silent clauses, exact obstruction.** After a trim
of total `t` with first reach `n` and phase `φ`, a split keeping both
single-port silent clauses exists iff each clause holds with no trim on its
port and `help + 2·dose + 2·testError + 2 ≤ threshold + φ`. The second
condition does not depend on the gains or on the split: the two single-port
scores sum to `help + (threshold - φ + 2·dose)`. -/
theorem both_silent_split_iff (p : Cell) (t n φ : Nat) (hn : 0 < n)
    (hf : IsFirstReach (p.help + p.initialGain 0 + p.initialGain 1 + t) (2 * p.dose)
      p.threshold n)
    (hp : phaseAt (p.help + p.initialGain 0 + p.initialGain 1 + t) (2 * p.dose)
      p.threshold n = φ) :
    (∃ t0 t1, t0 + t1 = t ∧ ∀ a,
      p.help + (p.initialGain a + bothTrim t0 t1 a + p.dose * n) + p.testError < p.threshold) ↔
    (∀ a, p.help + p.initialGain a + p.dose * n + p.testError < p.threshold) ∧
    p.help + 2 * p.dose + 2 * p.testError + 2 ≤ p.threshold + φ := by
  have ⟨hlo, hhi⟩ := (isFirstReach_iff _ _ _ _ hn).1 hf
  have hs := mul_pred_add (2 * p.dose) n hn
  have h2 : 2 * p.dose * n = p.dose * n + p.dose * n := by
    rw [Nat.mul_assoc, Nat.two_mul]
  unfold phaseAt at hp
  simp only [forall_fin2, bothTrim_zero, bothTrim_one]
  constructor
  · intro ⟨t0, t1, h, s0, s1⟩; omega
  · intro ⟨⟨s0, s1⟩, hsum⟩
    let c0 := p.threshold - (p.help + p.initialGain 0 + p.dose * n + p.testError)
    exact ⟨min t (c0 - 1), t - min t (c0 - 1), by omega, by omega, by omega⟩

/-- **Both, centred.** With target `⌈2·dose/2⌉ = dose`, the window and
anchor conditions become `2·trainError < 2·dose` and `2·testError ≤ 2·dose`,
and a split keeping both single-port silent clauses exists iff each clause
holds with no trim on its port and `help + dose + 2·testError + 2 ≤
threshold`. -/
theorem both_centred_silent_split_iff (p : Cell) (hd : 0 < p.dose)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + p.dose ≤ p.threshold) :
    let s0 := p.help + p.initialGain 0 + p.initialGain 1
    let t := trimShift s0 (2 * p.dose) p.threshold p.dose
    let n := trimStop s0 (2 * p.dose) p.threshold p.dose
    (Window (2 * p.dose) p.trainError (centre (2 * p.dose)) ↔ 2 * p.trainError < 2 * p.dose) ∧
    (centre (2 * p.dose) + p.testError ≤ 2 * p.dose ↔ 2 * p.testError ≤ 2 * p.dose) ∧
    ((∃ t0 t1, t0 + t1 = t ∧ ∀ a,
      p.help + (p.initialGain a + bothTrim t0 t1 a + p.dose * n) + p.testError < p.threshold) ↔
    (∀ a, p.help + p.initialGain a + p.dose * n + p.testError < p.threshold) ∧
    p.help + p.dose + 2 * p.testError + 2 ≤ p.threshold) := by
  intro s0 t n
  have ⟨_, hn, hf, hp, _⟩ := trim_spec s0 (2 * p.dose) p.threshold p.dose (by omega)
    (by omega) (by omega) hroom
  refine ⟨window_centre_iff _ _, centre_anchor_iff _ _, ?_⟩
  rw [both_silent_split_iff p t n p.dose hn hf hp]
  constructor
  · intro ⟨h, h2⟩; exact ⟨h, by omega⟩
  · intro ⟨h, h2⟩; exact ⟨h, by omega⟩

/-- **Both, sufficient.** After the centred trim split as `t0 + t1`, if
`2·max trainError testError < 2·dose`, the new stop is at most `maxWrites`,
and the rail and single-port silent clauses hold for that split, the trimmed
cell is valid. -/
theorem both_centred_valid (p : Cell) (hgate : p.gate = .both) (hd : 0 < p.dose)
    (hroom : p.help + p.initialGain 0 + p.initialGain 1 + p.dose ≤ p.threshold)
    (t0 t1 : Nat)
    (hsplit : t0 + t1 = trimShift (p.help + p.initialGain 0 + p.initialGain 1) (2 * p.dose)
      p.threshold p.dose)
    (herr : 2 * max p.trainError p.testError < 2 * p.dose)
    (hmax : trimStop (p.help + p.initialGain 0 + p.initialGain 1) (2 * p.dose) p.threshold
      p.dose ≤ p.maxWrites)
    (hrail : ∀ a, p.initialGain a + bothTrim t0 t1 a + p.dose * trimStop (p.help +
      p.initialGain 0 + p.initialGain 1) (2 * p.dose) p.threshold p.dose < p.rail)
    (hsil : ∀ a, p.help + (p.initialGain a + bothTrim t0 t1 a + p.dose * trimStop (p.help +
      p.initialGain 0 + p.initialGain 1) (2 * p.dose) p.threshold p.dose) + p.testError <
        p.threshold) :
    (trimCell p (bothTrim t0 t1)).Valid := by
  have ⟨_, hn, hf, hp, _⟩ := trim_spec (p.help + p.initialGain 0 + p.initialGain 1)
    (2 * p.dose) p.threshold p.dose (by omega) (by omega) (by omega) hroom
  rw [← hsplit] at hf hp
  rw [trimmed_both_valid_iff p hgate hd t0 t1 _ _ hn hf hp]
  exact ⟨hmax, ⟨by omega, by omega⟩, by omega, hrail, hsil⟩

/-! ## Per-node premise of the layered recognition theorem -/

/-- The structural part of `Node.Valid`: everything except the validity of
the node's own cell (sources match the gate's used ports, delays are
nonnegative, and each training stimulus presents the group mask). -/
def NodeStructValid {M N : Nat} (d : Node M N) (predict : Pattern M → Pattern N) : Prop :=
  (∀ a, (d.source a).isSome = d.cell.gate.uses a ∧ 0 ≤ d.delay a) ∧
  ∀ g : Fin 2, g.val < d.cell.gate.groups →
    d.inputs (predict (d.stimulus g)) = d.cell.gate.groupMask g

theorem node_valid_iff {M N : Nat} (d : Node M N) (predict : Pattern M → Pattern N) :
    d.Valid predict ↔ d.cell.Valid ∧ NodeStructValid d predict := Iff.rfl

/-- A trim changes only the cell's initial gains; gate, sources, delays and
stimuli are unchanged. So a node whose structural part is valid and whose
trimmed cell is valid is a valid node (`Node.Valid`, the per-node part of
`Cascade.Valid`). The untrimmed cell need not be valid. -/
theorem node_valid_trim {M N : Nat} (d : Node M N) (predict : Pattern M → Pattern N)
    (τ : Fin 2 → Nat) (hd : NodeStructValid d predict) (hq : (trimCell d.cell τ).Valid) :
    ({ d with cell := trimCell d.cell τ } : Node M N).Valid predict :=
  ⟨hq, hd⟩

/-- The earlier form, from a valid node. -/
theorem node_valid_trim_of_valid {M N : Nat} (d : Node M N) (predict : Pattern M → Pattern N)
    (τ : Fin 2 → Nat) (hd : d.Valid predict) (hq : (trimCell d.cell τ).Valid) :
    ({ d with cell := trimCell d.cell τ } : Node M N).Valid predict :=
  node_valid_trim d predict τ hd.2 hq

end LearnedCoincidence.MarginTrim
