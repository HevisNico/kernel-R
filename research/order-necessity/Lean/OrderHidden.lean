import OrderNecessity
import Mathlib.Data.Fin.VecNotation

/-! # Hidden memory: finals agree on the curriculum

In the idealised network of `OrderNecessity`, assume every non-empty pulsed
set can reach its threshold at the cap (`CapSuffices`: `θ_c ≤ |S| · cap`;
implied by `θ_c ≤ cap`). Then:

* `fires_of_final` (a): at a final, every non-empty pulsed set fires on every
  curriculum lesson.
* `final_behaviour_eq` (b): any two finals fire, and pulse, identically on
  every curriculum lesson, whatever the history.
* `behaviour_hides_history`: the corollary. Two reachable finals may differ
  only through competition (`order_trace_needs_competition`), and even then
  they agree on the curriculum: the order lives in the gains alone.
* `hidden_memory_needs_competition`: the restatement that distinct finals
  (hidden memory) need competition; without it the finals are equal outright.
* `Example`: a one-cell network with lessons `{1}` and `{1,2}` whose two
  reachable finals differ while their behaviour agrees. -/
namespace OrderNecessity.Hidden

set_option linter.unusedSectionVars false

open Finset Net

section General

variable {n : ℕ} {Port Line : Type} [Fintype Port] [DecidableEq Port] [DecidableEq Line]

/-- Every non-empty set of ports of a cell `c` reaches `θ_c` at the cap. -/
def CapSuffices (N : Net n Port Line) : Prop :=
  ∀ (c : Fin n) (S : Finset Port), S.Nonempty → (∀ p ∈ S, N.owner p = c) →
    N.threshold c ≤ S.card * N.cap

/-- The strong hypothesis `θ_c ≤ cap` implies `CapSuffices`. -/
theorem capSuffices_of_le {N : Net n Port Line} (h : ∀ c, N.threshold c ≤ N.cap) :
    CapSuffices N := by
  intro c S ne _
  have : 1 ≤ S.card := Finset.card_pos.2 ne
  calc N.threshold c ≤ N.cap := h c
    _ = 1 * N.cap := (one_mul _).symm
    _ ≤ S.card * N.cap := Nat.mul_le_mul_right _ this

variable {N : Net n Port Line} {K : Finset (Lesson Line)}

/-- **(a)** At a final, a non-empty pulsed set on a curriculum lesson fires.
A silent pulsed cell would write unless every pulsed port were at the cap, and at
the cap the pulsed sum reaches the threshold. -/
theorem fires_of_final (hc : CapSuffices N) {g : State Port} (fin : N.Final K g)
    {L : Lesson Line} (hL : L ∈ K) {c : Fin n} (ne : (N.pulsed g L c).Nonempty) :
    N.fires g L c = true := by
  cases fz : N.fires g L c with
  | true => rfl
  | false =>
    exfalso
    have atCap : ∀ p ∈ N.pulsed g L c, N.cap ≤ g p := by
      intro p hp
      have own := N.owner_of_mem_pulsed hp
      have stay := congrFun (fin L hL) p
      unfold Net.step at stay
      by_contra lt
      rw [not_le] at lt
      rw [own, ite_eq_left ⟨hp, fz, lt⟩] at stay
      omega
    have sum : N.threshold c ≤ ∑ p ∈ N.pulsed g L c, g p := by
      calc N.threshold c ≤ (N.pulsed g L c).card * N.cap :=
            hc c _ ne fun p hp => N.owner_of_mem_pulsed hp
        _ = ∑ _p ∈ N.pulsed g L c, N.cap := by simp
        _ ≤ ∑ p ∈ N.pulsed g L c, g p := Finset.sum_le_sum atCap
    have := (N.fires_iff g L c).2 ⟨ne, sum⟩
    rw [fz] at this
    exact absurd this (by decide)

/-- At a final, a cell fires on a curriculum lesson iff it is pulsed. -/
theorem fires_final_eq (hc : CapSuffices N) {g : State Port} (fin : N.Final K g)
    {L : Lesson Line} (hL : L ∈ K) (c : Fin n) :
    N.fires g L c = decide (N.pulsed g L c).Nonempty := by
  by_cases ne : (N.pulsed g L c).Nonempty
  · rw [fires_of_final hc fin hL ne]; simp [ne]
  · have : N.fires g L c ≠ true := fun h => ne ((N.fires_iff g L c).1 h).1
    simpa [ne] using this

/-- **(b)** Any two finals fire and pulse identically on every curriculum lesson.
Induction along the DAG: a port is pulsed iff its source is active, upstream
sources agree by induction, and pulsed cells fire by (a). -/
theorem final_behaviour_eq (hc : CapSuffices N) {g h : State Port}
    (fg : N.Final K g) (fh : N.Final K h) {L : Lesson Line} (hL : L ∈ K) :
    ∀ c : Fin n, N.fires g L c = N.fires h L c ∧ N.pulsed g L c = N.pulsed h L c := by
  intro c
  obtain ⟨k, hk⟩ : ∃ k, c.val = k := ⟨_, rfl⟩
  induction k using Nat.strong_induction_on generalizing c
  rename_i k ih
  have pul : N.pulsed g L c = N.pulsed h L c := by
    ext p
    rw [Net.mem_pulsed, Net.mem_pulsed]
    refine and_congr_right fun own => ?_
    cases hs : N.src p with
    | line l => simp [Net.srcActive]
    | cell u =>
      have lt : u < c := own ▸ N.acyclic p u hs
      simp [Net.srcActive, (ih u.val (hk ▸ lt) u rfl).1]
  refine ⟨?_, pul⟩
  rw [fires_final_eq hc fg hL, fires_final_eq hc fh hL, pul]

/-- (b), for reachable finals, as stated. -/
theorem reachable_finals_behave_alike (hc : CapSuffices N) {g h : State Port}
    (_hg : N.Reach K g) (fg : N.Final K g) (_hh : N.Reach K h) (fh : N.Final K h) :
    ∀ L ∈ K, ∀ c, N.fires g L c = N.fires h L c ∧ N.pulsed g L c = N.pulsed h L c :=
  fun _ hL c => final_behaviour_eq hc fg fh hL c

/-- **Corollary.** Behaviour on the curriculum cannot distinguish histories:
two reachable finals agree on every lesson of `K`, and when their gains differ
it is only because some cell saw competition (`order_trace_needs_competition`). -/
theorem behaviour_hides_history (hc : CapSuffices N) {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h) :
    (∀ L ∈ K, ∀ c, N.fires g L c = N.fires h L c ∧ N.pulsed g L c = N.pulsed h L c) ∧
      (g ≠ h → ∃ c, N.Competition K c) :=
  ⟨reachable_finals_behave_alike hc hg fg hh fh,
    fun ne => order_trace_needs_competition hg fg hh fh ne⟩

/-- Without competition, reachable finals are equal outright (`final_eq_formula`). -/
theorem finals_eq_of_noCompetition (nc : N.NoCompetition K) {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h) : g = h :=
  (final_eq_formula nc hg fg).trans (final_eq_formula nc hh fh).symm

/-- **Hidden memory needs competition.** Two reachable finals whose gains differ
(memory of the history invisible on the curriculum, under `CapSuffices`)
force competition at some cell. -/
theorem hidden_memory_needs_competition {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h)
    (ne : g ≠ h) : ∃ c, N.Competition K c :=
  order_trace_needs_competition hg fg hh fh ne

end General

/-! ## Example: one cell, lessons `{1}` and `{1,2}`

Port 0 reads line 1, port 1 reads line 2; `θ = cap = 2`. Training `{1}` first
ends at `(2,0)`; training `{1,2}` first ends at `(2,1)`. -/
namespace Example

def net : Net 1 (Fin 2) ℕ where
  owner _ := 0
  src p := .line (p.val + 1)
  acyclic _ _ h := by cases h
  threshold _ := 2
  cap := 2

def curriculum : Finset (Lesson ℕ) := {{1}, {1, 2}}

theorem capSuffices : CapSuffices net := capSuffices_of_le fun _ => le_refl 2

theorem pulsed_eq (g : State (Fin 2)) (L : Lesson ℕ) (c : Fin 1) :
    net.pulsed g L c = univ.filter fun p : Fin 2 => p.val + 1 ∈ L := by
  ext p
  simp [Net.mem_pulsed, net, Net.srcActive, Fin.fin_one_eq_zero c]

theorem fires_eq' (g : State (Fin 2)) (L : Lesson ℕ) (c : Fin 1) :
    net.fires g L c = decide ((univ.filter fun p : Fin 2 => p.val + 1 ∈ L).Nonempty ∧
      2 ≤ ∑ p ∈ univ.filter (fun p : Fin 2 => p.val + 1 ∈ L), g p) := by
  rw [Net.fires_eq, pulsed_eq]; rfl

theorem step_eq (g : State (Fin 2)) (L : Lesson ℕ) :
    net.step g L = fun p =>
      if p.val + 1 ∈ L ∧ ¬ (2 ≤ ∑ q ∈ univ.filter (fun q : Fin 2 => q.val + 1 ∈ L), g q) ∧
          g p < 2 then g p + 1 else g p := by
  funext p
  unfold Net.step
  rw [pulsed_eq, fires_eq']
  by_cases hp : p.val + 1 ∈ L
  · have ne : (univ.filter fun q : Fin 2 => q.val + 1 ∈ L).Nonempty := ⟨p, by simp [hp]⟩
    simp [hp, ne, net]
  · simp [hp]

def gA : State (Fin 2) := ![2, 0]
def gB : State (Fin 2) := ![2, 1]

theorem reach_A : net.Reach curriculum gA := by
  have h1 : net.Reach curriculum (net.step (fun _ => 0) {1}) := .step .zero (by decide)
  have h2 := Net.Reach.step h1 (show ({1} : Lesson ℕ) ∈ curriculum by decide)
  convert h2 using 1
  rw [step_eq, step_eq]; funext p; revert p; decide

theorem reach_B : net.Reach curriculum gB := by
  have h1 : net.Reach curriculum (net.step (fun _ => 0) {1, 2}) := .step .zero (by decide)
  have h2 := Net.Reach.step h1 (show ({1} : Lesson ℕ) ∈ curriculum by decide)
  convert h2 using 1
  rw [step_eq, step_eq]; funext p; revert p; decide

theorem final_A : net.Final curriculum gA := by
  intro L hL
  simp only [curriculum, mem_insert, mem_singleton] at hL
  rcases hL with rfl | rfl <;> rw [step_eq] <;> funext p <;> revert p <;> decide

theorem final_B : net.Final curriculum gB := by
  intro L hL
  simp only [curriculum, mem_insert, mem_singleton] at hL
  rcases hL with rfl | rfl <;> rw [step_eq] <;> funext p <;> revert p <;> decide

theorem finals_differ : gA ≠ gB := by
  intro h
  have := congrFun h 1
  simp [gA, gB] at this

/-- The two finals differ, yet behave identically on the curriculum, and
the difference is witnessed by competition. -/
theorem example_hidden :
    net.Reach curriculum gA ∧ net.Final curriculum gA ∧ net.Reach curriculum gB ∧ net.Final curriculum gB ∧ gA ≠ gB ∧
      (∀ L ∈ curriculum, ∀ c, net.fires gA L c = net.fires gB L c ∧
        net.pulsed gA L c = net.pulsed gB L c) ∧ ∃ c, net.Competition curriculum c :=
  ⟨reach_A, final_A, reach_B, final_B, finals_differ,
    (behaviour_hides_history capSuffices reach_A final_A reach_B final_B).1,
    hidden_memory_needs_competition reach_A final_A reach_B final_B finals_differ⟩

end Example

end OrderNecessity.Hidden
