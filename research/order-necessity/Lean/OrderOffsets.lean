import OrderNecessity

/-! # Offsets: one firing test per pulsed set

The model of `OrderNecessity` with the fixed rule `θ_c ≤ ∑_{p ∈ S} g p`
replaced by an arbitrary firing test `test c S g` for each cell `c` and each
pulsed set `S`. The only requirement (`GNet.mono`) is that the test is monotone
in the gains of the ports of `S`; in particular it reads only those gains
(port independence). It need not be monotone in `S`. Examples:
* a threshold per pulsed set, `θ_c(S) ≤ ∑_{p ∈ S} g p` (`thresholdNet`);
* non-zero initial gains, bias and dose, `T ≤ help + ∑_{p ∈ S} (g₀ p + d · g p)`,
  which is the guarded cell of `research/learned-coincidence` (`OrderBridgeOffsets`).

The stop value of an occurring pulsed set is `kStop c S`, the least `k` at which
the test passes on the uniform state `k`, capped at `cap`.

Main results (all without competition):
* `GNet.final_eq_formula`: every reachable final is `formula`, i.e. `kStop c S`
  on the ports of the occurring pulsed set `S`, and 0 elsewhere;
* `GNet.fair_run_converges`, `GNet.fair_final_unique`: every fair run reaches
  the formula, so the final does not depend on the order;
* `GNet.order_trace_needs_competition`: the contrapositive;
* `thresholdNet_kStop`: with per-set thresholds, `kStop c S = min C ⌈θ_c(S)/|S|⌉`. -/
namespace OrderNecessity.Offsets

set_option linter.unusedSectionVars false

open Finset
open OrderNecessity (Source State Lesson ceilDiv ceilDiv_le_iff lt_ceilDiv_iff)

/-- A guarded network with one monotone firing test per cell and pulsed set. -/
structure GNet (n : ℕ) (Port Line : Type) where
  owner : Port → Fin n
  src : Port → Source n Line
  acyclic : ∀ p u, src p = .cell u → u < owner p
  test : Fin n → Finset Port → State Port → Bool
  /-- Monotone in the gains of the pulsed ports (hence reads only those). -/
  mono : ∀ c S (g h : State Port), (∀ p ∈ S, g p ≤ h p) → test c S g = true → test c S h = true
  cap : ℕ

variable {n : ℕ} {Port Line : Type} [Fintype Port] [DecidableEq Port] [DecidableEq Line]
variable (N : GNet n Port Line)

namespace GNet

/-- The test reads only the gains of the ports of `S`. -/
theorem test_congr {c : Fin n} {S : Finset Port} {g h : State Port}
    (e : ∀ p ∈ S, g p = h p) : N.test c S g = N.test c S h := by
  cases hg : N.test c S g <;> cases hh : N.test c S h <;> try rfl
  · exact absurd (N.mono c S h g (fun p hp => (e p hp).ge) hh) (by simp [hg])
  · exact absurd (N.mono c S g h (fun p hp => (e p hp).le) hg) (by simp [hh])

def srcActive (act : Fin n → Bool) (L : Lesson Line) : Source n Line → Bool
  | .line l => decide (l ∈ L)
  | .cell u => act u

def pulsedWith (act : Fin n → Bool) (L : Lesson Line) (c : Fin n) : Finset Port :=
  univ.filter fun p => N.owner p = c ∧ srcActive act L (N.src p) = true

def firesWith (act : Fin n → Bool) (g : State Port) (L : Lesson Line) (c : Fin n) : Bool :=
  decide ((N.pulsedWith act L c).Nonempty ∧ N.test c (N.pulsedWith act L c) g = true)

/-- Synchronous propagation in topological order. -/
def fires (g : State Port) (L : Lesson Line) (c : Fin n) : Bool :=
  N.firesWith (fun u => if _h : u < c then fires g L u else false) g L c
termination_by c.val
decreasing_by exact _h

def pulsed (g : State Port) (L : Lesson Line) (c : Fin n) : Finset Port :=
  N.pulsedWith (N.fires g L) L c

theorem mem_pulsed {g : State Port} {L : Lesson Line} {c : Fin n} {p : Port} :
    p ∈ N.pulsed g L c ↔ N.owner p = c ∧ srcActive (N.fires g L) L (N.src p) = true := by
  simp [pulsed, pulsedWith]

theorem owner_of_mem_pulsed {g : State Port} {L : Lesson Line} {c : Fin n} {p : Port}
    (h : p ∈ N.pulsed g L c) : N.owner p = c := ((N.mem_pulsed).1 h).1

theorem fires_eq (g : State Port) (L : Lesson Line) (c : Fin n) :
    N.fires g L c =
      decide ((N.pulsed g L c).Nonempty ∧ N.test c (N.pulsed g L c) g = true) := by
  have same : N.pulsedWith (fun u => if _h : u < c then N.fires g L u else false) L c =
      N.pulsed g L c := by
    unfold pulsed pulsedWith
    apply Finset.filter_congr
    intro p _
    constructor
    · rintro ⟨own, act⟩
      refine ⟨own, ?_⟩
      cases hs : N.src p with
      | line l => simpa [srcActive, hs] using act
      | cell u =>
        have lt : u < c := own ▸ N.acyclic p u hs
        simpa [srcActive, hs, lt] using act
    · rintro ⟨own, act⟩
      refine ⟨own, ?_⟩
      cases hs : N.src p with
      | line l => simpa [srcActive, hs] using act
      | cell u =>
        have lt : u < c := own ▸ N.acyclic p u hs
        simpa [srcActive, hs, lt] using act
  rw [fires, firesWith, same]

theorem fires_iff (g : State Port) (L : Lesson Line) (c : Fin n) :
    N.fires g L c = true ↔
      (N.pulsed g L c).Nonempty ∧ N.test c (N.pulsed g L c) g = true := by
  rw [fires_eq]; simp

/-- One lesson: a pulsed port of a silent cell below the cap gains one write. -/
def step (g : State Port) (L : Lesson Line) : State Port := fun p =>
  if p ∈ N.pulsed g L (N.owner p) ∧ N.fires g L (N.owner p) = false ∧ g p < N.cap then
    g p + 1
  else g p

def Final (K : Finset (Lesson Line)) (g : State Port) : Prop := ∀ L ∈ K, N.step g L = g

inductive Reach (K : Finset (Lesson Line)) : State Port → Prop
  | zero : Reach K (fun _ => 0)
  | step {g L} : Reach K g → L ∈ K → Reach K (N.step g L)

def Occurs (K : Finset (Lesson Line)) (c : Fin n) (S : Finset Port) : Prop :=
  ∃ g L, N.Reach K g ∧ L ∈ K ∧ N.pulsed g L c = S ∧ S.Nonempty

def Competition (K : Finset (Lesson Line)) (c : Fin n) : Prop :=
  ∃ S T, N.Occurs K c S ∧ N.Occurs K c T ∧ S ≠ T ∧ ¬ Disjoint S T

def NoCompetition (K : Finset (Lesson Line)) : Prop := ∀ c, ¬ N.Competition K c

/-! ## Stop values -/

theorem stop_exists (c : Fin n) (S : Finset Port) :
    ∃ k, k = N.cap ∨ N.test c S (fun _ => k) = true := ⟨N.cap, Or.inl rfl⟩

/-- The stop value of `S` at `c`: the least `k` at which the test passes on
the uniform state `k`, or `cap` if there is none below it. -/
def kStop (c : Fin n) (S : Finset Port) : ℕ := Nat.find (N.stop_exists c S)

theorem kStop_spec (c : Fin n) (S : Finset Port) :
    N.kStop c S = N.cap ∨ N.test c S (fun _ => N.kStop c S) = true :=
  Nat.find_spec (N.stop_exists c S)

theorem kStop_le_cap (c : Fin n) (S : Finset Port) : N.kStop c S ≤ N.cap :=
  Nat.find_min' _ (Or.inl rfl)

theorem kStop_le_of_test {c : Fin n} {S : Finset Port} {k : ℕ}
    (h : N.test c S (fun _ => k) = true) : N.kStop c S ≤ k :=
  Nat.find_min' _ (Or.inr h)

theorem test_false_of_lt {c : Fin n} {S : Finset Port} {k : ℕ} (h : k < N.kStop c S) :
    N.test c S (fun _ => k) = false := by
  have := Nat.find_min (N.stop_exists c S) h
  simpa using (not_or.1 this).2

/-- Below the stop value the test fails, at or above it it passes or the cap is reached. -/
theorem kStop_le_iff {c : Fin n} {S : Finset Port} {k : ℕ} (hk : k < N.cap) :
    N.kStop c S ≤ k ↔ N.test c S (fun _ => k) = true := by
  constructor
  · intro le
    rcases N.kStop_spec c S with e | t
    · omega
    · exact N.mono c S _ _ (fun _ _ => le) t
  · exact N.kStop_le_of_test

/-- On a state uniform on `S`, the test is the test on the uniform state. -/
theorem test_uniform {c : Fin n} {S : Finset Port} {g : State Port} {k : ℕ}
    (hg : ∀ p ∈ S, g p = k) : N.test c S g = N.test c S (fun _ => k) :=
  N.test_congr hg

open Classical in
/-- The explicit final: `kStop c S` on an occurring pulsed set `S`, else 0. -/
noncomputable def formula (K : Finset (Lesson Line)) (p : Port) : ℕ :=
  if h : ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S then N.kStop (N.owner p) h.choose else 0

variable {N}
variable {K : Finset (Lesson Line)}

/-! ## Elementary facts -/

theorem step_ge (g : State Port) (L : Lesson Line) (p : Port) : g p ≤ N.step g L p := by
  unfold step; split_ifs <;> omega

theorem step_le_cap {g : State Port} (hg : ∀ p, g p ≤ N.cap) (L : Lesson Line) (p : Port) :
    N.step g L p ≤ N.cap := by
  unfold step; split_ifs with h
  · omega
  · exact hg p

theorem reach_le_cap {g : State Port} (h : N.Reach K g) : ∀ p, g p ≤ N.cap := by
  induction h with
  | zero => intro p; exact Nat.zero_le _
  | step _ _ ih => exact step_le_cap ih _

theorem eq_of_competition_free (nc : N.NoCompetition K) {c : Fin n} {S T : Finset Port}
    (hS : N.Occurs K c S) (hT : N.Occurs K c T) {p : Port} (pS : p ∈ S) (pT : p ∈ T) :
    S = T := by
  by_contra ne
  exact nc c ⟨S, T, hS, hT, ne, Finset.not_disjoint_iff.2 ⟨p, pS, pT⟩⟩

theorem occurs_pulsed {g : State Port} {L : Lesson Line} {c : Fin n} {p : Port}
    (hg : N.Reach K g) (hL : L ∈ K) (hp : p ∈ N.pulsed g L c) :
    N.Occurs K c (N.pulsed g L c) :=
  ⟨g, L, hg, hL, rfl, ⟨p, hp⟩⟩

theorem occurs_owner {c : Fin n} {S : Finset Port} (h : N.Occurs K c S) {p : Port}
    (hp : p ∈ S) : N.owner p = c := by
  obtain ⟨g, L, -, -, rfl, -⟩ := h
  exact N.owner_of_mem_pulsed hp

theorem formula_of_mem (nc : N.NoCompetition K) {S : Finset Port} {p : Port}
    (hS : N.Occurs K (N.owner p) S) (hp : p ∈ S) : N.formula K p = N.kStop (N.owner p) S := by
  have ex : ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S := ⟨S, hS, hp⟩
  unfold formula
  rw [dite_eq_left_of_eq_true (eq_true ex)]
  rw [eq_of_competition_free nc ex.choose_spec.1 hS ex.choose_spec.2 hp]

theorem formula_of_not_mem {p : Port} (h : ¬ ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S) :
    N.formula K p = 0 := by
  unfold formula; rw [dite_eq_right_of_eq_false (eq_false h)]

/-! ## Monotonicity between reachable states

Without a set-monotone test, the old `fires_mono` needs the absence of
competition: a pulsed set can only grow into itself. -/

theorem fires_mono (nc : N.NoCompetition K) {g h : State Port} (hg : N.Reach K g)
    (hh : N.Reach K h) {L : Lesson Line} (hL : L ∈ K) :
    ∀ c : Fin n, (∀ p, N.owner p ≤ c → g p ≤ h p) →
      N.fires g L c = true → N.fires h L c = true ∧ N.pulsed g L c ⊆ N.pulsed h L c := by
  intro c
  obtain ⟨k, hc⟩ : ∃ k, c.val = k := ⟨_, rfl⟩
  induction k using Nat.strong_induction_on generalizing c
  rename_i k ih
  intro le fg
  have sub : N.pulsed g L c ⊆ N.pulsed h L c := by
    intro p hp
    rw [mem_pulsed] at hp ⊢
    obtain ⟨own, act⟩ := hp
    refine ⟨own, ?_⟩
    cases hs : N.src p with
    | line l => simpa [srcActive, hs] using act
    | cell u =>
      have lt : u < c := own ▸ N.acyclic p u hs
      have fu : N.fires g L u = true := by simpa [srcActive, hs] using act
      have := (ih u.val (hc ▸ lt) u rfl
        (fun q hq => le q (le_trans hq (le_of_lt lt))) fu).1
      simpa [srcActive, hs] using this
  refine ⟨?_, sub⟩
  rw [fires_iff] at fg ⊢
  obtain ⟨⟨p, hp⟩, t⟩ := fg
  have eq : N.pulsed g L c = N.pulsed h L c :=
    eq_of_competition_free nc (occurs_pulsed hg hL hp) (occurs_pulsed hh hL (sub hp)) hp (sub hp)
  refine ⟨⟨p, sub hp⟩, ?_⟩
  rw [← eq]
  exact N.mono c _ g h (fun q hq => le q (le_of_eq (N.owner_of_mem_pulsed hq))) t

theorem pulsed_mono (nc : N.NoCompetition K) {g h : State Port} (hg : N.Reach K g)
    (hh : N.Reach K h) {L : Lesson Line} (hL : L ∈ K) {c : Fin n}
    (le : ∀ p, N.owner p < c → g p ≤ h p) : N.pulsed g L c ⊆ N.pulsed h L c := by
  intro p hp
  rw [mem_pulsed] at hp ⊢
  obtain ⟨own, act⟩ := hp
  refine ⟨own, ?_⟩
  cases hs : N.src p with
  | line l => simpa [srcActive, hs] using act
  | cell u =>
    have lt : u < c := own ▸ N.acyclic p u hs
    have fu : N.fires g L u = true := by simpa [srcActive, hs] using act
    have := (fires_mono nc hg hh hL u (fun q hq => le q (lt_of_le_of_lt hq lt)) fu).1
    simpa [srcActive, hs] using this

/-! ## One pulsed set per port; its ports move together -/

theorem uniform (nc : N.NoCompetition K) {g : State Port} (hg : N.Reach K g) :
    ∀ {c S}, N.Occurs K c S → ∀ p ∈ S, ∀ q ∈ S, g p = g q := by
  induction hg with
  | zero => intros; rfl
  | @step g L hg hL ih =>
    intro c S hS p pS q qS
    have op := occurs_owner hS pS
    have oq := occurs_owner hS qS
    have key : ∀ {a b}, a ∈ S → b ∈ S → a ∈ N.pulsed g L c → b ∈ N.pulsed g L c := by
      intro a b aS bS aP
      have := eq_of_competition_free nc (occurs_pulsed hg hL aP) hS aP aS
      exact this ▸ bS
    have gpq := ih hS p pS q qS
    unfold step
    rw [op, oq]
    by_cases hp : p ∈ N.pulsed g L c
    · have hq := key pS qS hp
      simp only [hp, hq, true_and, gpq]
    · have hq : q ∉ N.pulsed g L c := fun hq => hp (key qS pS hq)
      simp only [hp, hq, false_and, ite_false, gpq]

theorem le_formula (nc : N.NoCompetition K) {g : State Port} (hg : N.Reach K g) :
    ∀ p, g p ≤ N.formula K p := by
  induction hg with
  | zero => intro p; exact Nat.zero_le _
  | @step g L hg hL ih =>
    intro p
    unfold step
    split_ifs with w
    · obtain ⟨pP, silent, below⟩ := w
      have occ := occurs_pulsed hg hL pP
      rw [formula_of_mem nc occ pP]
      by_contra hc
      have le : N.kStop (N.owner p) (N.pulsed g L (N.owner p)) ≤ g p := by omega
      have t := (N.kStop_le_iff below).1 le
      rw [← N.test_uniform fun q hq => uniform nc hg occ q hq p pP] at t
      have := (N.fires_iff g L (N.owner p)).2 ⟨⟨p, pP⟩, t⟩
      rw [silent] at this; exact absurd this (by decide)
    · exact ih p

theorem formula_le_final (nc : N.NoCompetition K) {g : State Port} (hg : N.Reach K g)
    (fin : N.Final K g) : ∀ c : Fin n, ∀ p, N.owner p = c → N.formula K p ≤ g p := by
  intro c
  obtain ⟨k, hc⟩ : ∃ k, c.val = k := ⟨_, rfl⟩
  induction k using Nat.strong_induction_on generalizing c
  rename_i k ih
  intro p own
  by_cases ex : ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S
  · obtain ⟨S, hS, pS⟩ := ex
    rw [formula_of_mem nc hS pS]
    obtain ⟨h, L, hh, hL, hP, ne⟩ := hS
    have up : ∀ q, N.owner q < N.owner p → h q ≤ g q := fun q hq =>
      le_trans (le_formula nc hh q)
        (ih (N.owner q).val (hc ▸ own ▸ hq) (N.owner q) rfl q rfl)
    have sub : S ⊆ N.pulsed g L (N.owner p) := hP ▸ pulsed_mono nc hh hg hL up
    have pP : p ∈ N.pulsed g L (N.owner p) := sub pS
    have occ := occurs_pulsed hg hL pP
    have eqS : N.pulsed g L (N.owner p) = S :=
      eq_of_competition_free nc occ ⟨h, L, hh, hL, hP, ne⟩ pP pS
    have stay := congrFun (fin L hL) p
    unfold step at stay
    cases fz : N.fires g L (N.owner p) with
    | false =>
      have : ¬ g p < N.cap := by
        intro below
        rw [ite_eq_left ⟨pP, fz, below⟩] at stay; omega
      have := N.kStop_le_cap (N.owner p) S
      omega
    | true =>
      obtain ⟨-, t⟩ := (N.fires_iff g L (N.owner p)).1 fz
      have occS : N.Occurs K (N.owner p) S := eqS ▸ occ
      rw [eqS, N.test_uniform fun q hq => uniform nc hg occS q hq p pS] at t
      exact N.kStop_le_of_test t
  · rw [formula_of_not_mem ex]; exact Nat.zero_le _

/-- **Theorem (offsets).** Without competition, every reachable final is the
explicit formula: `kStop c S` on the ports of the occurring pulsed set `S`. -/
theorem final_eq_formula (nc : N.NoCompetition K) {g : State Port} (hg : N.Reach K g)
    (fin : N.Final K g) : g = N.formula K :=
  funext fun p => le_antisymm (le_formula nc hg p) (formula_le_final nc hg fin _ p rfl)

theorem final_value (nc : N.NoCompetition K) {g : State Port} (hg : N.Reach K g)
    (fin : N.Final K g) (p : Port) :
    (∀ S, N.Occurs K (N.owner p) S → p ∈ S → g p = N.kStop (N.owner p) S) ∧
    ((¬ ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S) → g p = 0) := by
  rw [final_eq_formula nc hg fin]
  exact ⟨fun S hS pS => formula_of_mem nc hS pS, formula_of_not_mem⟩

/-! ## Fair runs -/

open OrderNecessity.Net (FairOrder)

def run (σ : ℕ → Lesson Line) : ℕ → State Port
  | 0 => fun _ => 0
  | i + 1 => N.step (run σ i) (σ i)

variable (N) in
theorem run_reach (σ : FairOrder K) : ∀ i, N.Reach K (N.run σ.lesson i)
  | 0 => .zero
  | i + 1 => .step (run_reach σ i) (σ.mem i)

private theorem nat_stabilises (B : ℕ) :
    ∀ f : ℕ → ℕ, Monotone f → (∀ i, f i ≤ B) → ∃ m, ∀ i, m ≤ i → f i = f m := by
  intro f
  obtain ⟨d, hd⟩ : ∃ d, B - f 0 = d := ⟨_, rfl⟩
  induction d using Nat.strong_induction_on generalizing f
  rename_i d ih
  intro mono bd
  by_cases all : ∀ i, f i = f 0
  · exact ⟨0, fun i _ => all i⟩
  · obtain ⟨j, hj⟩ := not_forall.1 all
    have gt : f 0 < f j := lt_of_le_of_ne (mono (Nat.zero_le j)) (Ne.symm hj)
    obtain ⟨m, hm⟩ := ih (B - f j) (by have := bd j; omega) (fun i => f (j + i)) rfl
      (fun a b hab => mono (by omega)) (fun i => bd _)
    refine ⟨j + m, fun i hi => ?_⟩
    have := hm (i - j) (by omega)
    simpa [Nat.add_sub_cancel' (show j ≤ i by omega)] using this

theorem run_stabilises (σ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = N.run σ.lesson m := by
  classical
  let Φ : ℕ → ℕ := fun i => ∑ p, N.run σ.lesson i p
  have stepLe : ∀ i p, N.run σ.lesson i p ≤ N.run σ.lesson (i + 1) p :=
    fun i p => step_ge _ _ p
  have mono : Monotone Φ := monotone_nat_of_le_succ fun i =>
    Finset.sum_le_sum fun p _ => stepLe i p
  have bd : ∀ i, Φ i ≤ Fintype.card Port * N.cap := fun i => by
    calc Φ i ≤ ∑ _p : Port, N.cap :=
          Finset.sum_le_sum fun p _ => reach_le_cap (run_reach N σ i) p
      _ = Fintype.card Port * N.cap := by simp
  obtain ⟨m, hm⟩ := nat_stabilises _ Φ mono bd
  refine ⟨m, fun i hi => ?_⟩
  induction i, hi using Nat.le_induction with
  | base => rfl
  | succ i hi ih =>
    rw [← ih]
    have eqΦ : Φ i = Φ (i + 1) := by rw [hm i hi, hm (i + 1) (by omega)]
    have := (Finset.sum_eq_sum_iff_of_le fun p _ => stepLe i p).1 eqΦ
    funext p
    exact (this p (Finset.mem_univ p)).symm

/-- Every fair run reaches a final and stays there (no hypothesis on competition). -/
theorem run_final (σ : FairOrder K) :
    ∃ m, (∀ i, m ≤ i → N.run σ.lesson i = N.run σ.lesson m) ∧
      N.Reach K (N.run σ.lesson m) ∧ N.Final K (N.run σ.lesson m) := by
  obtain ⟨m, hm⟩ := run_stabilises (N := N) σ
  refine ⟨m, hm, run_reach N σ m, fun L hL => ?_⟩
  obtain ⟨i, hi, hσ⟩ := σ.recurs L hL m
  have e1 := hm i hi
  have e2 := hm (i + 1) (by omega)
  change N.step (N.run σ.lesson i) (σ.lesson i) = _ at e2
  rw [e1, hσ] at e2
  exact e2

/-- If every reachable final is `w`, every fair run ends at `w`. -/
theorem fair_run_converges_of {w : State Port}
    (all : ∀ g, N.Reach K g → N.Final K g → g = w) (σ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = w := by
  obtain ⟨m, hm, hr, fin⟩ := run_final (N := N) σ
  exact ⟨m, fun i hi => (hm i hi).trans (all _ hr fin)⟩

/-- **Theorem (offsets, fair orders).** Without competition, every fair run ends at the formula. -/
theorem fair_run_converges (nc : N.NoCompetition K) (σ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = N.formula K :=
  fair_run_converges_of (fun _ hg fin => final_eq_formula nc hg fin) σ

theorem fair_final_unique (nc : N.NoCompetition K) (σ τ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = N.run τ.lesson i := by
  obtain ⟨a, ha⟩ := fair_run_converges nc σ
  obtain ⟨b, hb⟩ := fair_run_converges nc τ
  exact ⟨max a b, fun i hi =>
    (ha i (le_of_max_le_left hi)).trans (hb i (le_of_max_le_right hi)).symm⟩

theorem order_trace_needs_competition {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h)
    (ne : g ≠ h) : ∃ c, N.Competition K c := by
  by_contra none
  have none : N.NoCompetition K := fun c hc => none ⟨c, hc⟩
  exact ne ((final_eq_formula none hg fg).trans (final_eq_formula none hh fh).symm)

end GNet

/-! ## A threshold per pulsed set -/

/-- The network whose cell `c` fires on `S` iff `θ c S ≤ ∑_{p ∈ S} g p`. -/
def thresholdNet (owner : Port → Fin n) (src : Port → Source n Line)
    (acyclic : ∀ p u, src p = .cell u → u < owner p) (θ : Fin n → Finset Port → ℕ)
    (cap : ℕ) : GNet n Port Line where
  owner := owner
  src := src
  acyclic := acyclic
  test c S g := decide (θ c S ≤ ∑ p ∈ S, g p)
  mono c S g h le t := by
    simp only [decide_eq_true_eq] at t ⊢
    exact le_trans t (Finset.sum_le_sum le)
  cap := cap

/-- With per-set thresholds the stop value is `min C ⌈θ_c(S) / |S|⌉`. -/
theorem thresholdNet_kStop (owner : Port → Fin n) (src : Port → Source n Line)
    (acyclic : ∀ p u, src p = .cell u → u < owner p) (θ : Fin n → Finset Port → ℕ)
    (cap : ℕ) (c : Fin n) {S : Finset Port} (ne : S.Nonempty) :
    (thresholdNet (Line := Line) owner src acyclic θ cap).kStop c S =
      min cap (ceilDiv (θ c S) S.card) := by
  set N := thresholdNet (Line := Line) owner src acyclic θ cap
  have card : 0 < S.card := Finset.card_pos.2 ne
  have t : ∀ k, N.test c S (fun _ => k) = true ↔ ceilDiv (θ c S) S.card ≤ k := by
    intro k
    simp [N, thresholdNet, ceilDiv_le_iff card, Nat.mul_comm]
  have hcap : N.cap = cap := rfl
  apply le_antisymm
  · rcases le_total cap (ceilDiv (θ c S) S.card) with h | h
    · rw [min_eq_left h]; exact N.kStop_le_cap c S
    · rw [min_eq_right h]; exact N.kStop_le_of_test ((t _).2 le_rfl)
  · rcases N.kStop_spec c S with e | e
    · rw [e]; exact min_le_left _ _
    · exact le_trans (min_le_right _ _) ((t _).1 e)

/-- Offsets reduce to a per-set threshold: with a positive dose `d`, a bias
`H` (help plus initial gains of `S`) and threshold `T`,
`T ≤ H + d · s ↔ ⌈(T - H) / d⌉ ≤ s`. -/
theorem offset_iff {T H d s : ℕ} (hd : 0 < d) : T ≤ H + d * s ↔ ceilDiv (T - H) d ≤ s := by
  rw [ceilDiv_le_iff hd]; omega

end OrderNecessity.Offsets
