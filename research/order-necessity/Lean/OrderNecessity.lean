import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Algebra.Order.BigOperators.Group.Finset

/-! # No competition, no memory of order

The idealised guarded network of `research/order-necessity/THEOREM.md`.
Cells form a DAG (`Fin n`, sources strictly earlier). Each port holds an
integer write count, starting at 0 and capped at `cap`. A lesson is a set of
active external lines. A silent pulsed read adds one dose to every pulsed
port; a firing read writes nothing.

Main results:
* `final_eq_formula`: without competition, every reachable final equals the
  explicit `formula`.
* `fair_run_converges`: without competition, every fair run of the curriculum
  reaches `formula` and stays there; hence the final does not depend on the order.
* `order_trace_needs_competition`: the contrapositive. -/
namespace OrderNecessity

set_option linter.unusedSectionVars false

open Finset

/-- Integer ceiling division, `⌈θ / s⌉` for `0 < s`. -/
def ceilDiv (θ s : ℕ) : ℕ := (θ + s - 1) / s

theorem ceilDiv_le_iff {θ s k : ℕ} (hs : 0 < s) : ceilDiv θ s ≤ k ↔ θ ≤ s * k := by
  unfold ceilDiv
  rw [← Nat.lt_succ_iff, Nat.div_lt_iff_lt_mul hs, Nat.succ_mul, Nat.mul_comm k s]
  omega

theorem lt_ceilDiv_iff {θ s k : ℕ} (hs : 0 < s) : k < ceilDiv θ s ↔ s * k < θ := by
  rw [← not_le, ceilDiv_le_iff hs, not_le]

inductive Source (n : ℕ) (Line : Type) where
  | line (l : Line)
  | cell (u : Fin n)

/-- A guarded network. `owner p` is the cell of port `p`; `src p` feeds it. -/
structure Net (n : ℕ) (Port Line : Type) where
  owner : Port → Fin n
  src : Port → Source n Line
  acyclic : ∀ p u, src p = .cell u → u < owner p
  threshold : Fin n → ℕ
  cap : ℕ

abbrev State (Port : Type) := Port → ℕ
abbrev Lesson (Line : Type) := Finset Line

variable {n : ℕ} {Port Line : Type} [Fintype Port] [DecidableEq Port] [DecidableEq Line]
variable (N : Net n Port Line)

namespace Net

def srcActive (act : Fin n → Bool) (L : Lesson Line) : Source n Line → Bool
  | .line l => decide (l ∈ L)
  | .cell u => act u

/-- Ports of `c` whose source is active, given the firing of upstream cells. -/
def pulsedWith (act : Fin n → Bool) (L : Lesson Line) (c : Fin n) : Finset Port :=
  univ.filter fun p => N.owner p = c ∧ srcActive act L (N.src p) = true

def firesWith (act : Fin n → Bool) (g : State Port) (L : Lesson Line) (c : Fin n) : Bool :=
  decide ((N.pulsedWith act L c).Nonempty ∧ N.threshold c ≤ ∑ p ∈ N.pulsedWith act L c, g p)

/-- Synchronous propagation in topological order. -/
def fires (g : State Port) (L : Lesson Line) (c : Fin n) : Bool :=
  N.firesWith (fun u => if _h : u < c then fires g L u else false) g L c
termination_by c.val
decreasing_by exact _h

/-- The pulsed set `P_c(g, L)`. -/
def pulsed (g : State Port) (L : Lesson Line) (c : Fin n) : Finset Port :=
  N.pulsedWith (N.fires g L) L c

theorem mem_pulsed {g : State Port} {L : Lesson Line} {c : Fin n} {p : Port} :
    p ∈ N.pulsed g L c ↔ N.owner p = c ∧ srcActive (N.fires g L) L (N.src p) = true := by
  simp [pulsed, pulsedWith]

theorem owner_of_mem_pulsed {g : State Port} {L : Lesson Line} {c : Fin n} {p : Port}
    (h : p ∈ N.pulsed g L c) : N.owner p = c := ((N.mem_pulsed).1 h).1

/-- Unfolding: `c` fires iff its pulsed set is non-empty and reaches the threshold. -/
theorem fires_eq (g : State Port) (L : Lesson Line) (c : Fin n) :
    N.fires g L c =
      decide ((N.pulsed g L c).Nonempty ∧ N.threshold c ≤ ∑ p ∈ N.pulsed g L c, g p) := by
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
      (N.pulsed g L c).Nonempty ∧ N.threshold c ≤ ∑ p ∈ N.pulsed g L c, g p := by
  rw [fires_eq]; simp

/-- One lesson. A port gains one dose iff it is pulsed, its cell stays silent,
and it is below the cap. Firing writes nothing. -/
def step (g : State Port) (L : Lesson Line) : State Port := fun p =>
  if p ∈ N.pulsed g L (N.owner p) ∧ N.fires g L (N.owner p) = false ∧ g p < N.cap then
    g p + 1
  else g p

def Final (K : Finset (Lesson Line)) (g : State Port) : Prop := ∀ L ∈ K, N.step g L = g

inductive Reach (K : Finset (Lesson Line)) : State Port → Prop
  | zero : Reach K (fun _ => 0)
  | step {g L} : Reach K g → L ∈ K → Reach K (N.step g L)

/-- `S` occurs at `c`: it is a non-empty pulsed set of `c` in a reachable state. -/
def Occurs (K : Finset (Lesson Line)) (c : Fin n) (S : Finset Port) : Prop :=
  ∃ g L, N.Reach K g ∧ L ∈ K ∧ N.pulsed g L c = S ∧ S.Nonempty

/-- Competition at `c`: two distinct, intersecting pulsed sets occur. -/
def Competition (K : Finset (Lesson Line)) (c : Fin n) : Prop :=
  ∃ S T, N.Occurs K c S ∧ N.Occurs K c T ∧ S ≠ T ∧ ¬ Disjoint S T

def NoCompetition (K : Finset (Lesson Line)) : Prop := ∀ c, ¬ N.Competition K c

open Classical in
/-- The explicit final: `min(C, ⌈θ_c / |S|⌉)` on an occurring pulsed set `S`, else 0. -/
noncomputable def formula (K : Finset (Lesson Line)) (p : Port) : ℕ :=
  if h : ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S then
    min N.cap (ceilDiv (N.threshold (N.owner p)) h.choose.card)
  else 0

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
    (hg : N.Reach K g) (hL : L ∈ K) (hp : p ∈ N.pulsed g L c) : N.Occurs K c (N.pulsed g L c) :=
  ⟨g, L, hg, hL, rfl, ⟨p, hp⟩⟩

theorem occurs_owner {c : Fin n} {S : Finset Port} (h : N.Occurs K c S) {p : Port}
    (hp : p ∈ S) : N.owner p = c := by
  obtain ⟨g, L, -, -, rfl, -⟩ := h
  exact N.owner_of_mem_pulsed hp

theorem formula_of_mem (nc : N.NoCompetition K) {S : Finset Port} {p : Port}
    (hS : N.Occurs K (N.owner p) S) (hp : p ∈ S) :
    N.formula K p = min N.cap (ceilDiv (N.threshold (N.owner p)) S.card) := by
  have ex : ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S := ⟨S, hS, hp⟩
  unfold formula
  rw [dite_eq_left_of_eq_true (eq_true ex)]
  rw [eq_of_competition_free nc ex.choose_spec.1 hS ex.choose_spec.2 hp]

theorem formula_of_not_mem {p : Port} (h : ¬ ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S) :
    N.formula K p = 0 := by
  unfold formula; rw [dite_eq_right_of_eq_false (eq_false h)]

/-! ## Step 1: monotonicity -/

/-- Firing is monotone in the gains of the cell and of everything upstream. -/
theorem fires_mono {g h : State Port} {L : Lesson Line} :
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
  obtain ⟨ne, sum⟩ := fg
  refine ⟨ne.mono sub, le_trans sum ?_⟩
  calc ∑ p ∈ N.pulsed g L c, g p ≤ ∑ p ∈ N.pulsed g L c, h p :=
        Finset.sum_le_sum fun p hp => le (p) (le_of_eq (N.owner_of_mem_pulsed hp))
    _ ≤ ∑ p ∈ N.pulsed h L c, h p := Finset.sum_le_sum_of_subset sub

/-- The pulsed set of `c` grows with the gains strictly upstream of `c`. -/
theorem pulsed_mono {g h : State Port} {L : Lesson Line} {c : Fin n}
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
    have := (fires_mono u (fun q hq => le q (lt_of_le_of_lt hq lt)) fu).1
    simpa [srcActive, hs] using this

/-! ## Steps 2 and 3: one pulsed set per port; its ports move together -/

/-- In every reachable state, the ports of an occurring pulsed set hold equal gains. -/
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

/-- Gains never exceed the formula along any reachable state. -/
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
      have card : 0 < (N.pulsed g L (N.owner p)).card := Finset.card_pos.2 ⟨p, pP⟩
      have sum_eq : ∑ q ∈ N.pulsed g L (N.owner p), g q =
          (N.pulsed g L (N.owner p)).card * g p := by
        rw [Finset.sum_congr rfl fun q hq => uniform nc hg occ q hq p pP]
        simp
      have lt : (N.pulsed g L (N.owner p)).card * g p < N.threshold (N.owner p) := by
        have : ¬ (N.threshold (N.owner p) ≤ ∑ q ∈ N.pulsed g L (N.owner p), g q) := by
          intro hθ
          have := (N.fires_iff g L (N.owner p)).2 ⟨⟨p, pP⟩, hθ⟩
          rw [silent] at this; exact absurd this (by decide)
        omega
      have := (lt_ceilDiv_iff card).2 lt
      omega
    · exact ih p

/-! ## Step 4: induction along the DAG -/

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
    -- Upstream, the transient state `h` is below the final `g`.
    have up : ∀ q, N.owner q < N.owner p → h q ≤ g q := fun q hq =>
      le_trans (le_formula nc hh q)
        (ih (N.owner q).val (hc ▸ own ▸ hq) (N.owner q) rfl q rfl)
    have sub : S ⊆ N.pulsed g L (N.owner p) := hP ▸ pulsed_mono up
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
      omega
    | true =>
      obtain ⟨-, hθ⟩ := (N.fires_iff g L (N.owner p)).1 fz
      have occS : N.Occurs K (N.owner p) S := eqS ▸ occ
      have sum_eq : ∑ q ∈ N.pulsed g L (N.owner p), g q = S.card * g p := by
        rw [eqS, Finset.sum_congr rfl fun q hq => uniform nc hg occS q hq p pS]
        simp
      have card : 0 < S.card := Finset.card_pos.2 ne
      have := (ceilDiv_le_iff card).2 (sum_eq ▸ hθ)
      omega
  · rw [formula_of_not_mem ex]; exact Nat.zero_le _

/-- **Theorem.** Without competition, every reachable final is the explicit formula. -/
theorem final_eq_formula (nc : N.NoCompetition K) {g : State Port} (hg : N.Reach K g)
    (fin : N.Final K g) : g = N.formula K :=
  funext fun p => le_antisymm (le_formula nc hg p) (formula_le_final nc hg fin _ p rfl)

/-- The same statement, port by port, as in `THEOREM.md`. -/
theorem final_value (nc : N.NoCompetition K) {g : State Port} (hg : N.Reach K g)
    (fin : N.Final K g) (p : Port) :
    (∀ S, N.Occurs K (N.owner p) S → p ∈ S →
        g p = min N.cap (ceilDiv (N.threshold (N.owner p)) S.card)) ∧
    ((¬ ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S) → g p = 0) := by
  rw [final_eq_formula nc hg fin]
  exact ⟨fun S hS pS => formula_of_mem nc hS pS, formula_of_not_mem⟩

/-! ## Fair runs -/

/-- Lessons drawn from the curriculum, each lesson recurring forever. -/
structure FairOrder (K : Finset (Lesson Line)) where
  lesson : ℕ → Lesson Line
  mem : ∀ i, lesson i ∈ K
  recurs : ∀ L ∈ K, ∀ m, ∃ i, m ≤ i ∧ lesson i = L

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

/-- Every fair run reaches a final and stays there. -/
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

/-- **Theorem (fair orders).** Without competition, every fair run ends at the formula. -/
theorem fair_run_converges (nc : N.NoCompetition K) (σ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = N.formula K := by
  obtain ⟨m, hm, hr, fin⟩ := run_final (N := N) σ
  exact ⟨m, fun i hi => (hm i hi).trans (final_eq_formula nc hr fin)⟩

/-- Order independence: two fair orders end at the same final. -/
theorem fair_final_unique (nc : N.NoCompetition K) (σ τ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = N.run τ.lesson i := by
  obtain ⟨a, ha⟩ := fair_run_converges nc σ
  obtain ⟨b, hb⟩ := fair_run_converges nc τ
  exact ⟨max a b, fun i hi =>
    (ha i (le_of_max_le_left hi)).trans (hb i (le_of_max_le_right hi)).symm⟩

/-- **Equivalently.** If two reachable finals differ, some cell saw competition. -/
theorem order_trace_needs_competition {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h)
    (ne : g ≠ h) : ∃ c, N.Competition K c := by
  by_contra none
  have none : N.NoCompetition K := fun c hc => none ⟨c, hc⟩
  exact ne ((final_eq_formula none hg fg).trans (final_eq_formula none hh fh).symm)

end Net

end OrderNecessity
