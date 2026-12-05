import OrderNecessity
import Mathlib.Logic.Relation
import Mathlib.Algebra.BigOperators.Group.Finset.Piecewise
import Mathlib.Data.Fin.VecNotation
import Mathlib.Data.Fintype.Powerset

/-! # Sufficient conditions for a unique final

Formalises the sufficiency results of `../sufficiency/SUFFICIENCY.md` on the
model of `OrderNecessity.lean` (`Net`, `step`, `Reach`, `Final`, `pulsed`,
`fires`), which is reused unchanged.

Main results:
* `Net.final_unique_of_commute` (Thm 1, network form): if every two writing
  lessons commute at every reachable state, the reachable final is unique
  (Newman's lemma, `Net.final_unique_of_locallyConfluent`; termination from the cap).
* `Net.final_eq_anchoredFormula` (Thm 6): anchored writing families with
  saturation witnesses force every reachable final to `anchoredFormula`.
  `Net.anchoredCompetition_of_noCompetition` shows that no competition is a special
  case, and `Net.formula_eq_anchoredFormula` checks that the two formulas agree.
* Single cell (`Cell.net θ C`): `Cell.final_eq_formula` (Thm 2),
  `Cell.two_finals` (Thm 3(a)), `Cell.two_lessons_unique_iff` (Thm 4),
  `Cell.example_unique_final` (the counterexample `{012, 034}` at `t = 6`) and
  `Cell.example_competition_anchored` (`{a}, {b}, {a, b}`). -/
namespace OrderNecessity

set_option linter.unusedSectionVars false

open Finset

variable {n : ℕ} {Port Line : Type} [Fintype Port] [DecidableEq Port] [DecidableEq Line]

namespace Net

variable (N : Net n Port Line) (K : Finset (Lesson Line))

/-! ## Termination and the write relation -/

/-- One writing transition: a lesson of `K` that changes the state. -/
def Writes (g h : State Port) : Prop := ∃ L ∈ K, N.step g L = h ∧ h ≠ g

/-- Distance to the all-cap state; it drops at every writing transition. -/
def potential (g : State Port) : ℕ := ∑ p, (N.cap - g p)

variable {N K}

theorem step_eq_or_writes {g : State Port} {L : Lesson Line} (hL : L ∈ K) :
    N.step g L = g ∨ N.Writes K g (N.step g L) := by
  by_cases h : N.step g L = g
  · exact Or.inl h
  · exact Or.inr ⟨L, hL, rfl, h⟩

theorem final_iff_no_writes {g : State Port} : N.Final K g ↔ ∀ h, ¬ N.Writes K g h := by
  constructor
  · rintro fin h ⟨L, hL, rfl, ne⟩; exact ne (fin L hL)
  · intro none L hL
    by_contra ne
    exact none _ ⟨L, hL, rfl, ne⟩

theorem writes_le {g h : State Port} (w : N.Writes K g h) : ∀ p, g p ≤ h p := by
  obtain ⟨L, -, rfl, -⟩ := w; exact step_ge (N := N) g L

theorem potential_lt {g h : State Port} (hg : ∀ p, g p ≤ N.cap) (w : N.Writes K g h) :
    N.potential h < N.potential g := by
  obtain ⟨L, -, rfl, ne⟩ := w
  obtain ⟨p, hp⟩ := Function.ne_iff.1 ne
  have le := step_ge (N := N) g L
  have hcap := step_le_cap hg L
  have lt : g p < N.step g L p := lt_of_le_of_ne (le p) (Ne.symm hp)
  unfold potential
  apply Finset.sum_lt_sum
  · intro q _; have := le q; omega
  · exact ⟨p, mem_univ p, by have := hcap p; omega⟩

theorem reach_of_writes {g h : State Port} (hg : N.Reach K g) (w : N.Writes K g h) :
    N.Reach K h := by
  obtain ⟨L, hL, rfl, -⟩ := w; exact .step hg hL

theorem reach_of_rtc {g h : State Port} (hg : N.Reach K g)
    (w : Relation.ReflTransGen (N.Writes K) g h) : N.Reach K h := by
  induction w with
  | refl => exact hg
  | tail _ hw ih => exact reach_of_writes ih hw

theorem le_of_rtc {g h : State Port} (w : Relation.ReflTransGen (N.Writes K) g h) :
    ∀ p, g p ≤ h p := by
  induction w with
  | refl => intro p; exact le_rfl
  | tail _ hw ih => intro p; exact le_trans (ih p) (writes_le hw p)

/-- Every reachable state is reached by writing transitions alone. -/
theorem rtc_of_reach {g : State Port} (hg : N.Reach K g) :
    Relation.ReflTransGen (N.Writes K) (fun _ => 0) g := by
  induction hg with
  | zero => exact .refl
  | @step g L _ hL ih =>
    rcases step_eq_or_writes (N := N) (g := g) hL with e | w
    · rw [e]; exact ih
    · exact ih.tail w

/-- Termination: from every reachable state some reachable final is reached. -/
theorem exists_final {g : State Port} (hg : N.Reach K g) :
    ∃ f, Relation.ReflTransGen (N.Writes K) g f ∧ N.Final K f := by
  obtain ⟨m, hm⟩ : ∃ m, N.potential g = m := ⟨_, rfl⟩
  induction m using Nat.strong_induction_on generalizing g
  rename_i m ih
  by_cases fin : N.Final K g
  · exact ⟨g, .refl, fin⟩
  · obtain ⟨h, w⟩ : ∃ h, N.Writes K g h := by
      by_contra none
      exact fin (final_iff_no_writes.2 fun h w => none ⟨h, w⟩)
    obtain ⟨f, hf, ff⟩ := ih _ (hm ▸ potential_lt (reach_le_cap hg) w)
      (reach_of_writes hg w) rfl
    exact ⟨f, Relation.ReflTransGen.head w hf, ff⟩

theorem exists_reach_final : ∃ f, N.Reach K f ∧ N.Final K f := by
  obtain ⟨f, hf, ff⟩ := exists_final (N := N) (K := K) .zero
  exact ⟨f, reach_of_rtc .zero hf, ff⟩

theorem rtc_from_final {g h : State Port} (fin : N.Final K g)
    (w : Relation.ReflTransGen (N.Writes K) g h) : h = g := by
  rcases Relation.ReflTransGen.cases_head w with e | ⟨c, hc, -⟩
  · exact e.symm
  · exact absurd hc (final_iff_no_writes.1 fin c)

/-! ## Thm 1, network form: local confluence (Newman) -/

/-- Local confluence of the writing transitions at reachable states. -/
def LocallyConfluent (N : Net n Port Line) (K : Finset (Lesson Line)) : Prop :=
  ∀ g, N.Reach K g → ∀ h₁ h₂, N.Writes K g h₁ → N.Writes K g h₂ →
    ∃ k, Relation.ReflTransGen (N.Writes K) h₁ k ∧ Relation.ReflTransGen (N.Writes K) h₂ k

/-- Every two writing lessons commute at every reachable state. A second write
that has become a no-op (at the cap, or because the cell now fires) is allowed:
the equation is between states, not between transitions. -/
def Commute (N : Net n Port Line) (K : Finset (Lesson Line)) : Prop :=
  ∀ g, N.Reach K g → ∀ L₁ ∈ K, ∀ L₂ ∈ K, N.step g L₁ ≠ g → N.step g L₂ ≠ g →
    N.step (N.step g L₁) L₂ = N.step (N.step g L₂) L₁

/-- Commutation gives local confluence: each branch joins in at most one step. -/
theorem Commute.locallyConfluent (hc : Commute N K) : LocallyConfluent N K := by
  rintro g hg _ _ ⟨L₁, h₁, rfl, n₁⟩ ⟨L₂, h₂, rfl, n₂⟩
  refine ⟨N.step (N.step g L₁) L₂, ?_, ?_⟩
  · rcases step_eq_or_writes (N := N) (g := N.step g L₁) h₂ with e | w
    · rw [e]
    · exact .single w
  · rw [hc g hg L₁ h₁ L₂ h₂ n₁ n₂]
    rcases step_eq_or_writes (N := N) (g := N.step g L₂) h₁ with e | w
    · rw [e]
    · exact .single w

/-- Newman's lemma on the reachable states: all finals reached from a reachable
state coincide. Termination comes from the cap (`potential_lt`). -/
theorem final_unique_from (lc : LocallyConfluent N K) {g : State Port} (hg : N.Reach K g) :
    ∀ f₁ f₂, Relation.ReflTransGen (N.Writes K) g f₁ → N.Final K f₁ →
      Relation.ReflTransGen (N.Writes K) g f₂ → N.Final K f₂ → f₁ = f₂ := by
  obtain ⟨m, hm⟩ : ∃ m, N.potential g = m := ⟨_, rfl⟩
  induction m using Nat.strong_induction_on generalizing g
  rename_i m ih
  intro f₁ f₂ w₁ ff₁ w₂ ff₂
  rcases Relation.ReflTransGen.cases_head w₁ with e₁ | ⟨h₁, s₁, r₁⟩
  · subst e₁; exact (rtc_from_final ff₁ w₂).symm
  rcases Relation.ReflTransGen.cases_head w₂ with e₂ | ⟨h₂, s₂, r₂⟩
  · subst e₂; exact rtc_from_final ff₂ w₁
  obtain ⟨k, k₁, k₂⟩ := lc g hg h₁ h₂ s₁ s₂
  have rh₁ := reach_of_writes hg s₁
  have rh₂ := reach_of_writes hg s₂
  obtain ⟨f, kf, ff⟩ := exists_final (reach_of_rtc rh₁ k₁)
  have e₁ := ih _ (hm ▸ potential_lt (reach_le_cap hg) s₁) rh₁ rfl f₁ f r₁ ff₁ (k₁.trans kf) ff
  have e₂ := ih _ (hm ▸ potential_lt (reach_le_cap hg) s₂) rh₂ rfl f₂ f r₂ ff₂ (k₂.trans kf) ff
  rw [e₁, e₂]

/-- **Thm 1 (network form, Newman).** Under local confluence at reachable
states, the reachable final is unique. -/
theorem final_unique_of_locallyConfluent (lc : LocallyConfluent N K) {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h) : g = h :=
  final_unique_from lc .zero g h (rtc_of_reach hg) fg (rtc_of_reach hh) fh

/-- **Thm 1 (network form).** If every two writing lessons commute at every
reachable state, the reachable final is unique. -/
theorem final_unique_of_commute (hc : Commute N K) {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h) : g = h :=
  final_unique_of_locallyConfluent hc.locallyConfluent hg fg hh fh

/-- Under commutation, any two fair orders end at the same state. -/
theorem fair_final_unique_of_commute (hc : Commute N K) (σ τ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → N.run σ.lesson i = N.run τ.lesson i := by
  obtain ⟨a, ha, ra, fa⟩ := run_final (N := N) σ
  obtain ⟨b, hb, rb, fb⟩ := run_final (N := N) τ
  refine ⟨max a b, fun i hi => ?_⟩
  rw [ha i (le_of_max_le_left hi), hb i (le_of_max_le_right hi)]
  exact final_unique_of_commute hc ra fa rb fb

end Net

/-! ## Anchored families -/

/-- `B` is a minimal member of the family `F`. -/
def MinimalMember (F : Finset Port → Prop) (B : Finset Port) : Prop :=
  F B ∧ ∀ S, F S → S ⊆ B → S = B

/-- **Anchored family.** The minimal members (the *blocks*) are pairwise disjoint,
and every member is the union of the blocks it contains (stated pointwise:
each of its ports lies in a block contained in it). -/
def AnchoredFamily (F : Finset Port → Prop) : Prop :=
  (∀ A B, MinimalMember F A → MinimalMember F B → A ≠ B → Disjoint A B) ∧
    ∀ S, F S → ∀ p ∈ S, ∃ B, MinimalMember F B ∧ B ⊆ S ∧ p ∈ B

theorem AnchoredFamily.block_eq {F : Finset Port → Prop} (h : AnchoredFamily F)
    {A B : Finset Port} (hA : MinimalMember F A) (hB : MinimalMember F B) {p : Port}
    (pA : p ∈ A) (pB : p ∈ B) : A = B := by
  by_contra ne
  exact Finset.disjoint_left.1 (h.1 A B hA hB ne) pA pB

/-- A block meeting a member is contained in it. -/
theorem AnchoredFamily.block_sub {F : Finset Port → Prop} (h : AnchoredFamily F)
    {B S : Finset Port} (hB : MinimalMember F B) (hS : F S) {p : Port} (pB : p ∈ B) (pS : p ∈ S) :
    B ⊆ S := by
  obtain ⟨B', hB', sub, pB'⟩ := h.2 S hS p pS
  exact h.block_eq hB hB' pB pB' ▸ sub

/-- In a family of finite sets, every member contains a minimal member. -/
theorem exists_minimal_sub (F : Finset Port → Prop) :
    ∀ S, F S → ∃ B, MinimalMember F B ∧ B ⊆ S := by
  intro S
  obtain ⟨m, hm⟩ : ∃ m, S.card = m := ⟨_, rfl⟩
  induction m using Nat.strong_induction_on generalizing S
  rename_i m ih
  intro hS
  by_cases min : MinimalMember F S
  · exact ⟨S, min, subset_rfl⟩
  · have : ∃ T, F T ∧ T ⊆ S ∧ T ≠ S := by
      by_contra none
      exact min ⟨hS, fun T hT sub => by by_contra ne; exact none ⟨T, hT, sub, ne⟩⟩
    obtain ⟨T, hT, sub, ne⟩ := this
    obtain ⟨B, hB, BT⟩ := ih T.card (hm ▸ Finset.card_lt_card (ssubset_of_subset_of_ne sub ne))
      T rfl hT
    exact ⟨B, hB, BT.trans sub⟩

namespace Net

variable {N : Net n Port Line} {K : Finset (Lesson Line)}

/-! ## Thm 6: anchored competition -/

variable (N K) in
/-- `W_c`: the pulsed sets of `c` that write in some reachable state (transients
included): `c` is silent and some pulsed port is below the cap. -/
def W (c : Fin n) (S : Finset Port) : Prop :=
  ∃ g L, N.Reach K g ∧ L ∈ K ∧ N.pulsed g L c = S ∧ N.fires g L c = false ∧
    ∃ p ∈ S, g p < N.cap

variable (N K) in
/-- `Q_c`: the pulsed sets of `c` at reachable finals. -/
def Q (c : Fin n) (S : Finset Port) : Prop :=
  ∃ f L, N.Reach K f ∧ N.Final K f ∧ L ∈ K ∧ N.pulsed f L c = S

variable (N K) in
/-- A port is written if it lies in some member of `W` of its cell. -/
def Written (p : Port) : Prop := ∃ S, N.W K (N.owner p) S ∧ p ∈ S

variable (N K) in
open Classical in
/-- `written`: the union of the writing pulsed sets, over all cells and all
reachable runs. -/
noncomputable def written : Finset Port := univ.filter (N.Written K)

variable (N K) in
/-- The hypotheses of Thm 6. -/
structure AnchoredCompetition : Prop where
  anchored : ∀ c, AnchoredFamily (N.W K c)
  witness : ∀ c B, MinimalMember (N.W K c) B →
    ∃ S', N.Q K c S' ∧ B ⊆ S' ∧ S' ∩ N.written K = B

variable (N K) in
open Classical in
/-- The explicit final of Thm 6: `min(C, ⌈θ_c/|B|⌉)` on a block `B`, else 0. -/
noncomputable def anchoredFormula (p : Port) : ℕ :=
  if h : ∃ B, MinimalMember (N.W K (N.owner p)) B ∧ p ∈ B then
    min N.cap (ceilDiv (N.threshold (N.owner p)) h.choose.card)
  else 0

theorem step_apply (g : State Port) (L : Lesson Line) (p : Port) :
    N.step g L p = if p ∈ N.pulsed g L (N.owner p) ∧ N.fires g L (N.owner p) = false ∧
      g p < N.cap then g p + 1 else g p := rfl

theorem mem_written {p : Port} : p ∈ N.written K ↔ N.Written K p := by
  classical
  unfold written; simp

theorem W_owner {c : Fin n} {S : Finset Port} (h : N.W K c S) {p : Port} (hp : p ∈ S) :
    N.owner p = c := by
  obtain ⟨g, L, -, -, rfl, -⟩ := h
  exact N.owner_of_mem_pulsed hp

theorem sum_lt_of_silent {g : State Port} {L : Lesson Line} {c : Fin n} {p : Port}
    (hp : p ∈ N.pulsed g L c) (silent : N.fires g L c = false) :
    ∑ q ∈ N.pulsed g L c, g q < N.threshold c := by
  by_contra hθ
  have := (N.fires_iff g L c).2 ⟨⟨p, hp⟩, not_lt.1 hθ⟩
  rw [silent] at this; exact absurd this (by decide)

/-- The pulsed set of `c` depends only on the gains strictly upstream of `c`. -/
theorem pulsed_eq_of_agree {g h : State Port} {L : Lesson Line} {c : Fin n}
    (e : ∀ p, N.owner p < c → g p = h p) : N.pulsed g L c = N.pulsed h L c :=
  Finset.Subset.antisymm (pulsed_mono fun p hp => (e p hp).le)
    (pulsed_mono fun p hp => (e p hp).ge)

/-- A port that moves at a reachable state is written, through that pulsed set. -/
theorem writes_W {g : State Port} {L : Lesson Line} (hg : N.Reach K g) (hL : L ∈ K) {p : Port}
    (w : p ∈ N.pulsed g L (N.owner p) ∧ N.fires g L (N.owner p) = false ∧ g p < N.cap) :
    N.W K (N.owner p) (N.pulsed g L (N.owner p)) :=
  ⟨g, L, hg, hL, rfl, w.2.1, p, w.1, w.2.2⟩

/-- Ports outside `written` stay at 0. -/
theorem zero_of_not_written {g : State Port} (hg : N.Reach K g) {p : Port}
    (hp : ¬ N.Written K p) : g p = 0 := by
  induction hg with
  | zero => rfl
  | @step g L hg hL ih =>
    rw [step_apply, ite_eq_right, ih]
    intro w
    exact hp ⟨_, writes_W hg hL w, w.1⟩

/-- The ports of a block move together. -/
theorem uniform_block (anch : ∀ c, AnchoredFamily (N.W K c)) {g : State Port}
    (hg : N.Reach K g) : ∀ {c B}, MinimalMember (N.W K c) B → ∀ p ∈ B, ∀ q ∈ B, g p = g q := by
  induction hg with
  | zero => intros; rfl
  | @step g L hg hL ih =>
    intro c B hB p pB q qB
    have gpq := ih hB p pB q qB
    have op := W_owner hB.1 pB
    have oq := W_owner hB.1 qB
    have transfer : ∀ a ∈ B, ∀ b ∈ B, g a = g b →
        (a ∈ N.pulsed g L c ∧ N.fires g L c = false ∧ g a < N.cap) →
        (b ∈ N.pulsed g L c ∧ N.fires g L c = false ∧ g b < N.cap) := by
      intro a aB b bB e w
      have oa := W_owner hB.1 aB
      have hW : N.W K c (N.pulsed g L c) := ⟨g, L, hg, hL, rfl, w.2.1, a, w.1, w.2.2⟩
      exact ⟨(anch c).block_sub hB hW aB w.1 bB, w.2.1, e ▸ w.2.2⟩
    rw [step_apply, step_apply, op, oq]
    by_cases w : p ∈ N.pulsed g L c ∧ N.fires g L c = false ∧ g p < N.cap
    · rw [ite_eq_left w, ite_eq_left (transfer p pB q qB gpq w), gpq]
    · have w' : ¬ (q ∈ N.pulsed g L c ∧ N.fires g L c = false ∧ g q < N.cap) :=
        fun w' => w (transfer q qB p pB gpq.symm w')
      rw [ite_eq_right w, ite_eq_right w', gpq]

theorem sum_block (anch : ∀ c, AnchoredFamily (N.W K c)) {g : State Port} (hg : N.Reach K g)
    {c : Fin n} {B : Finset Port} (hB : MinimalMember (N.W K c) B) {p : Port} (pB : p ∈ B) :
    ∑ q ∈ B, g q = B.card * g p := by
  rw [Finset.sum_congr rfl fun q hq => uniform_block anch hg hB q hq p pB]
  simp

/-- Upper bound (as in Thm 2): a block never passes `⌈θ_c/|B|⌉`. -/
theorem le_ceilDiv_block (anch : ∀ c, AnchoredFamily (N.W K c)) {g : State Port}
    (hg : N.Reach K g) : ∀ {c B}, MinimalMember (N.W K c) B → ∀ p ∈ B,
      g p ≤ ceilDiv (N.threshold c) B.card := by
  induction hg with
  | zero => intros; exact Nat.zero_le _
  | @step g L hg hL ih =>
    intro c B hB p pB
    have op := W_owner hB.1 pB
    rw [step_apply, op]
    split_ifs with w
    · obtain ⟨pP, silent, below⟩ := w
      have hW : N.W K c (N.pulsed g L c) := ⟨g, L, hg, hL, rfl, silent, p, pP, below⟩
      have sub := (anch c).block_sub hB hW pB pP
      have lt := sum_lt_of_silent pP silent
      have le : ∑ q ∈ B, g q ≤ ∑ q ∈ N.pulsed g L c, g q := Finset.sum_le_sum_of_subset sub
      rw [sum_block anch hg hB pB] at le
      have card : 0 < B.card := Finset.card_pos.2 ⟨p, pB⟩
      have := (lt_ceilDiv_iff card).2 (lt_of_le_of_lt le lt)
      omega
    · exact ih hB p pB

theorem anchoredFormula_of_mem (anch : ∀ c, AnchoredFamily (N.W K c)) {B : Finset Port}
    {p : Port} (hB : MinimalMember (N.W K (N.owner p)) B) (pB : p ∈ B) :
    N.anchoredFormula K p = min N.cap (ceilDiv (N.threshold (N.owner p)) B.card) := by
  have ex : ∃ B, MinimalMember (N.W K (N.owner p)) B ∧ p ∈ B := ⟨B, hB, pB⟩
  unfold anchoredFormula
  rw [dite_eq_left_of_eq_true (eq_true ex),
    (anch _).block_eq ex.choose_spec.1 hB ex.choose_spec.2 pB]

theorem anchoredFormula_of_not_mem {p : Port}
    (h : ¬ ∃ B, MinimalMember (N.W K (N.owner p)) B ∧ p ∈ B) : N.anchoredFormula K p = 0 := by
  unfold anchoredFormula; rw [dite_eq_right_of_eq_false (eq_false h)]

/-- Induction along the DAG: every reachable final agrees with the formula. -/
theorem final_agrees (H : N.AnchoredCompetition K) :
    ∀ c : Fin n, ∀ f, N.Reach K f → N.Final K f → ∀ p, N.owner p = c →
      f p = N.anchoredFormula K p := by
  have anch := H.anchored
  intro c
  obtain ⟨k, hc⟩ : ∃ k, c.val = k := ⟨_, rfl⟩
  induction k using Nat.strong_induction_on generalizing c
  rename_i k ih
  intro f hf fin p own
  by_cases ex : ∃ B, MinimalMember (N.W K (N.owner p)) B ∧ p ∈ B
  · obtain ⟨B, hB, pB⟩ := ex
    rw [anchoredFormula_of_mem anch hB pB]
    apply le_antisymm
    · exact le_min (reach_le_cap hf p) (le_ceilDiv_block anch hf hB p pB)
    · obtain ⟨S', ⟨f', L, hf', fin', hL, hS'⟩, sub, inter⟩ := H.witness _ B hB
      -- Upstream, `f` and the witness's final `f'` both equal the formula.
      have agree : ∀ q, N.owner q < N.owner p → f q = f' q := fun q hq =>
        (ih (N.owner q).val (hc ▸ own ▸ hq) (N.owner q) rfl f hf fin q rfl).trans
          (ih (N.owner q).val (hc ▸ own ▸ hq) (N.owner q) rfl f' hf' fin' q rfl).symm
      have hP : N.pulsed f L (N.owner p) = S' := (pulsed_eq_of_agree agree).trans hS'
      have pP : p ∈ N.pulsed f L (N.owner p) := hP ▸ sub pB
      have stay := congrFun (fin L hL) p
      rw [step_apply] at stay
      by_cases below : f p < N.cap
      · have fz : N.fires f L (N.owner p) = true := by
          by_contra fz
          rw [Bool.not_eq_true] at fz
          rw [ite_eq_left ⟨pP, fz, below⟩] at stay; omega
        obtain ⟨-, hθ⟩ := (N.fires_iff f L (N.owner p)).1 fz
        -- Unwritten ports of the witness are at 0, so its sum is the block's.
        have sums : ∑ q ∈ B, f q = ∑ q ∈ S', f q := by
          apply Finset.sum_subset sub
          intro q qS qB
          apply zero_of_not_written hf
          intro wq
          apply qB
          rw [← inter]
          exact Finset.mem_inter.2 ⟨qS, mem_written.2 wq⟩
        rw [hP, ← sums, sum_block anch hf hB pB] at hθ
        have card : 0 < B.card := Finset.card_pos.2 ⟨p, pB⟩
        exact le_trans (min_le_right _ _) ((ceilDiv_le_iff card).2 hθ)
      · exact le_trans (min_le_left _ _) (not_lt.1 below)
  · rw [anchoredFormula_of_not_mem ex]
    apply zero_of_not_written hf
    rintro ⟨S, hS, pS⟩
    obtain ⟨B, hB, -, pB⟩ := (anch _).2 S hS p pS
    exact ex ⟨B, hB, pB⟩

/-- **Thm 6 (anchored competition).** Every reachable final equals
`min(C, ⌈θ_c/|B|⌉)` on the ports of each block `B` of `W_c`, and 0 elsewhere. -/
theorem final_eq_anchoredFormula (H : N.AnchoredCompetition K) {g : State Port}
    (hg : N.Reach K g) (fin : N.Final K g) : g = N.anchoredFormula K :=
  funext fun p => final_agrees H _ g hg fin p rfl

/-- Thm 6, port by port. -/
theorem anchored_final_value (H : N.AnchoredCompetition K) {g : State Port}
    (hg : N.Reach K g) (fin : N.Final K g) (p : Port) :
    (∀ B, MinimalMember (N.W K (N.owner p)) B → p ∈ B →
        g p = min N.cap (ceilDiv (N.threshold (N.owner p)) B.card)) ∧
    ((¬ ∃ B, MinimalMember (N.W K (N.owner p)) B ∧ p ∈ B) → g p = 0) := by
  rw [final_eq_anchoredFormula H hg fin]
  exact ⟨fun B hB pB => anchoredFormula_of_mem H.anchored hB pB, anchoredFormula_of_not_mem⟩

theorem final_unique_of_anchoredCompetition (H : N.AnchoredCompetition K) {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h) : g = h :=
  (final_eq_anchoredFormula H hg fg).trans (final_eq_anchoredFormula H hh fh).symm

/-! ### No competition is a special case -/

theorem occurs_of_W {c : Fin n} {S : Finset Port} (h : N.W K c S) : N.Occurs K c S := by
  obtain ⟨g, L, hg, hL, hS, -, p, pS, -⟩ := h
  exact ⟨g, L, hg, hL, hS, p, pS⟩

theorem minimal_of_noCompetition (nc : N.NoCompetition K) {c : Fin n} {S : Finset Port}
    (hS : N.W K c S) : MinimalMember (N.W K c) S := by
  refine ⟨hS, fun T hT sub => ?_⟩
  obtain ⟨-, -, -, -, -, -, p, pT, -⟩ := id hT
  exact eq_of_competition_free nc (occurs_of_W hT) (occurs_of_W hS) pT (sub pT)

/-- Without competition, each writing pulsed set is its own block and its own
saturation witness. -/
theorem anchoredCompetition_of_noCompetition (nc : N.NoCompetition K) :
    N.AnchoredCompetition K := by
  refine ⟨fun c => ⟨fun A B hA hB ne => ?_, fun S hS p pS => ⟨S, minimal_of_noCompetition nc hS,
    subset_rfl, pS⟩⟩, fun c B hB => ?_⟩
  · by_contra nd
    exact nc c ⟨A, B, occurs_of_W hA.1, occurs_of_W hB.1, ne, nd⟩
  · obtain ⟨h, L, hh, hL, hP, silent, p, pB, -⟩ := hB.1
    obtain ⟨f, hf, ff⟩ := exists_reach_final (N := N) (K := K)
    have up : ∀ q, N.owner q < c → h q ≤ f q := fun q _ =>
      le_trans (le_formula nc hh q) (formula_le_final nc hf ff (N.owner q) q rfl)
    have sub : B ⊆ N.pulsed f L c := hP ▸ pulsed_mono up
    have eq : N.pulsed f L c = B :=
      eq_of_competition_free nc (occurs_pulsed hf hL (sub pB)) (occurs_of_W hB.1) (sub pB) pB
    refine ⟨B, ⟨f, L, hf, ff, hL, eq⟩, subset_rfl, Finset.inter_eq_left.2 fun q qB => ?_⟩
    exact mem_written.2 ⟨B, (W_owner hB.1 qB).symm ▸ hB.1, qB⟩

/-- The no-competition theorem recovered from Thm 6. -/
theorem final_eq_anchoredFormula_of_noCompetition (nc : N.NoCompetition K) {g : State Port}
    (hg : N.Reach K g) (fin : N.Final K g) : g = N.anchoredFormula K :=
  final_eq_anchoredFormula (anchoredCompetition_of_noCompetition nc) hg fin

/-- Consistency check: without competition the two explicit finals coincide. -/
theorem formula_eq_anchoredFormula (nc : N.NoCompetition K) :
    N.formula K = N.anchoredFormula K := by
  obtain ⟨f, hf, ff⟩ := exists_reach_final (N := N) (K := K)
  exact (final_eq_formula nc hf ff).symm.trans (final_eq_anchoredFormula_of_noCompetition nc hf ff)

end Net

/-! ## Single cell -/

namespace Cell

variable (θ C : ℕ)

/-- One cell of threshold `θ` (= `t`) and cap `C`; each port is fed by its own
external line, so a lesson is a set of ports and is its own pulsed set. -/
def net : Net 1 Port Port where
  owner _ := 0
  src p := .line p
  acyclic p u h := by cases h
  threshold _ := θ
  cap := C

variable {θ C}
variable {K : Finset (Lesson Port)}

theorem pulsed_eq (g : State Port) (L : Lesson Port) (c : Fin 1) :
    (net (Port := Port) θ C).pulsed g L c = L := by
  ext p
  rw [Net.mem_pulsed]
  simp [net, Net.srcActive, Fin.fin_one_eq_zero c]

theorem fires_eq (g : State Port) (L : Lesson Port) (c : Fin 1) :
    (net (Port := Port) θ C).fires g L c = decide (L.Nonempty ∧ θ ≤ ∑ p ∈ L, g p) := by
  rw [Net.fires_eq, pulsed_eq]; rfl

/-- The step of a single cell: a port of the lesson gains a dose iff the lesson
is silent (`Σ_L g < θ`) and the port is below the cap. -/
theorem step_eq (g : State Port) (L : Lesson Port) (p : Port) :
    (net θ C).step g L p =
      if p ∈ L ∧ ∑ q ∈ L, g q < θ ∧ g p < C then g p + 1 else g p := by
  rw [Net.step_apply, pulsed_eq, fires_eq]
  by_cases pL : p ∈ L
  · have ne : L.Nonempty := ⟨p, pL⟩
    by_cases hθ : θ ≤ ∑ q ∈ L, g q
    · simp [pL, ne, hθ]
    · simp [pL, ne, hθ, net, lt_of_not_ge hθ]
  · simp [pL]

theorem step_of_le {g : State Port} {L : Lesson Port} (hθ : θ ≤ ∑ q ∈ L, g q) :
    (net θ C).step g L = g := by
  funext p; rw [step_eq, ite_eq_right]; omega

/-- With `θ = 0` or `C = 0` nothing ever writes. -/
theorem reach_eq_zero (h : θ = 0 ∨ C = 0) {g : State Port} (hg : (net θ C).Reach K g) :
    g = fun _ => 0 := by
  induction hg with
  | zero => rfl
  | @step g L _ _ ih =>
    subst ih
    funext p; rw [step_eq, ite_eq_right]; omega

theorem W_iff (hθ : 0 < θ) (hC : 0 < C) (hK : ∅ ∉ K) (c : Fin 1) (S : Finset Port) :
    (net θ C).W K c S ↔ S ∈ K := by
  constructor
  · rintro ⟨g, L, -, hL, hS, -⟩
    rw [pulsed_eq] at hS; exact hS ▸ hL
  · intro hS
    obtain ⟨p, pS⟩ := Finset.nonempty_iff_ne_empty.2 (fun e => hK (e ▸ hS))
    refine ⟨fun _ => 0, S, .zero, hS, pulsed_eq _ _ _, ?_, p, pS, hC⟩
    rw [fires_eq]; simp; omega

open Classical in
/-- The explicit final of Thm 2. -/
noncomputable def formula (θ C : ℕ) (K : Finset (Lesson Port)) (p : Port) : ℕ :=
  if h : ∃ B, MinimalMember (· ∈ K) B ∧ p ∈ B then min C (ceilDiv θ h.choose.card) else 0

theorem formula_of_mem (anch : AnchoredFamily (· ∈ K)) {B : Finset Port} {p : Port}
    (hB : MinimalMember (· ∈ K) B) (pB : p ∈ B) : formula θ C K p = min C (ceilDiv θ B.card) := by
  have ex : ∃ B, MinimalMember (· ∈ K) B ∧ p ∈ B := ⟨B, hB, pB⟩
  unfold formula
  rw [dite_eq_left_of_eq_true (eq_true ex), anch.block_eq ex.choose_spec.1 hB ex.choose_spec.2 pB]

/-- **Thm 2 (anchored ⇒ unique).** A single cell whose (non-empty) lessons form an
anchored family has a unique final: each block `B` ends at `min(C, ⌈t/|B|⌉)`,
ports in no lesson at 0. Any cap `C`; derived from Thm 6. -/
theorem final_eq_formula (hK : ∅ ∉ K) (anch : AnchoredFamily (· ∈ K)) {g : State Port}
    (hg : (net θ C).Reach K g) (fin : (net θ C).Final K g) : g = formula θ C K := by
  by_cases pos : 0 < θ ∧ 0 < C
  · have hW : ∀ c, (net θ C).W K c = (· ∈ K) := fun c =>
      funext fun S => propext (W_iff pos.1 pos.2 hK c S)
    have H : (net θ C).AnchoredCompetition K := by
      refine ⟨fun c => hW c ▸ anch, fun c B hB => ?_⟩
      rw [hW c] at hB
      obtain ⟨f, hf, ff⟩ := Net.exists_reach_final (N := net θ C) (K := K)
      refine ⟨B, ⟨f, B, hf, ff, hB.1, pulsed_eq _ _ _⟩, subset_rfl,
        Finset.inter_eq_left.2 fun q qB => Net.mem_written.2 ⟨B, ?_, qB⟩⟩
      rw [hW]; exact hB.1
    rw [Net.final_eq_anchoredFormula H hg fin]
    funext p
    by_cases ex : ∃ B, MinimalMember (· ∈ K) B ∧ p ∈ B
    · obtain ⟨B, hB, pB⟩ := ex
      have hB' : MinimalMember ((net θ C).W K ((net θ C).owner p)) B := by rw [hW]; exact hB
      rw [Net.anchoredFormula_of_mem H.anchored hB' pB, formula_of_mem anch hB pB]; rfl
    · have ex' : ¬ ∃ B, MinimalMember ((net θ C).W K ((net θ C).owner p)) B ∧ p ∈ B := by
        rw [hW]; exact ex
      rw [Net.anchoredFormula_of_not_mem ex']
      unfold formula; rw [dite_eq_right_of_eq_false (eq_false ex)]
  · have zero : θ = 0 ∨ C = 0 := by omega
    rw [reach_eq_zero zero hg]
    funext p
    unfold formula
    split_ifs with h
    · rcases zero with z | z
      · have card : 0 < h.choose.card := Finset.card_pos.2 ⟨p, h.choose_spec.2⟩
        have : ceilDiv θ h.choose.card = 0 := by
          rw [z]; exact Nat.le_zero.1 ((ceilDiv_le_iff card).2 (by simp))
        simp [this]
      · simp [z]
    · rfl

theorem final_unique (hK : ∅ ∉ K) (anch : AnchoredFamily (· ∈ K)) {g h : State Port}
    (hg : (net θ C).Reach K g) (fg : (net θ C).Final K g)
    (hh : (net θ C).Reach K h) (fh : (net θ C).Final K h) : g = h :=
  (final_eq_formula hK anch hg fg).trans (final_eq_formula hK anch hh fh).symm

/-! ### Thm 3(a): a port in no minimal lesson gives two finals -/

/-- Training one lesson from a reachable state until it fires: only its ports move. -/
theorem train (hC : θ ≤ C) {M : Lesson Port} (hM : M ∈ K) (ne : M.Nonempty) :
    ∀ {g : State Port}, (net θ C).Reach K g → ∃ h, (net θ C).Reach K h ∧
      (∀ q, g q ≤ h q) ∧ (∀ q ∉ M, h q = g q) ∧ θ ≤ ∑ q ∈ M, h q := by
  intro g hg
  obtain ⟨m, hm⟩ : ∃ m, θ - ∑ q ∈ M, g q = m := ⟨_, rfl⟩
  induction m using Nat.strong_induction_on generalizing g
  rename_i m ih
  by_cases done : θ ≤ ∑ q ∈ M, g q
  · exact ⟨g, hg, fun _ => le_rfl, fun _ _ => rfl, done⟩
  · have silent : ∑ q ∈ M, g q < θ := lt_of_not_ge done
    -- Some port of `M` is below the cap, else `Σ_M g ≥ C ≥ θ`.
    obtain ⟨p, pM, below⟩ : ∃ p ∈ M, g p < C := by
      by_contra none
      simp only [not_exists, not_and, not_lt] at none
      obtain ⟨p, pM⟩ := ne
      have := Finset.single_le_sum (f := g) (fun _ _ => Nat.zero_le _) pM
      have := none p pM
      omega
    let g' := (net θ C).step g M
    have le : ∀ q, g q ≤ g' q := Net.step_ge g M
    have off : ∀ q ∉ M, g' q = g q := fun q qM => by
      change (net θ C).step g M q = g q
      rw [step_eq, ite_eq_right]; exact fun h => qM h.1
    have up : g p < g' p := by
      change g p < (net θ C).step g M p
      rw [step_eq, ite_eq_left ⟨pM, silent, below⟩]; omega
    have grow : ∑ q ∈ M, g q < ∑ q ∈ M, g' q :=
      Finset.sum_lt_sum (fun q _ => le q) ⟨p, pM, up⟩
    obtain ⟨h, hh, le', off', fires⟩ := ih (θ - ∑ q ∈ M, g' q) (by omega) (.step hg hM) rfl
    exact ⟨h, hh, fun q => (le q).trans (le' q), fun q qM => (off' q qM).trans (off q qM),
      fires⟩

/-- Training a list of lessons in turn: they all fire, and ports outside them do not move. -/
theorem train_list (hC : θ ≤ C) (hK : ∅ ∉ K) :
    ∀ (Ms : List (Lesson Port)), (∀ M ∈ Ms, M ∈ K) → ∀ {g : State Port},
      (net θ C).Reach K g → ∃ h, (net θ C).Reach K h ∧ (∀ q, g q ≤ h q) ∧
        (∀ q, (∀ M ∈ Ms, q ∉ M) → h q = g q) ∧ ∀ M ∈ Ms, θ ≤ ∑ q ∈ M, h q
  | [], _, g, hg => ⟨g, hg, fun _ => le_rfl, fun _ _ => rfl, by simp⟩
  | M :: Ms, hMs, g, hg => by
    have hM := hMs M (by simp)
    have ne : M.Nonempty := Finset.nonempty_iff_ne_empty.2 fun e => hK (e ▸ hM)
    obtain ⟨h₁, r₁, le₁, off₁, f₁⟩ := train hC hM ne hg
    obtain ⟨h, r, le, off, f⟩ := train_list hC hK Ms (fun M' h' => hMs M' (by simp [h'])) r₁
    refine ⟨h, r, fun q => (le₁ q).trans (le q), fun q hq => ?_, ?_⟩
    · rw [off q fun M' h' => hq M' (by simp [h']), off₁ q (hq M (by simp))]
    · intro M' h'
      rcases List.mem_cons.1 h' with e | h'
      · subst e
        exact f₁.trans (Finset.sum_le_sum fun q _ => le q)
      · exact f M' h'

/-- **Thm 3(a).** With `1 ≤ t ≤ C` and non-empty lessons, a port lying in some
lesson but in no minimal lesson gives two distinct reachable finals. -/
theorem two_finals (hθ : 1 ≤ θ) (hC : θ ≤ C) (hK : ∅ ∉ K) {L : Lesson Port} {p : Port}
    (hL : L ∈ K) (pL : p ∈ L) (hp : ∀ M, MinimalMember (· ∈ K) M → p ∉ M) :
    ∃ g h, (net θ C).Reach K g ∧ (net θ C).Final K g ∧
      (net θ C).Reach K h ∧ (net θ C).Final K h ∧ g ≠ h := by
  classical
  -- First order: train every minimal lesson until it fires.
  let Ms := (K.filter (MinimalMember (· ∈ K))).toList
  have memMs : ∀ M, M ∈ Ms ↔ M ∈ K ∧ MinimalMember (· ∈ K) M := fun M => by simp [Ms]
  obtain ⟨g, rg, -, offg, fg⟩ := train_list hC hK Ms (fun M h => ((memMs M).1 h).1) .zero
  have finG : (net θ C).Final K g := by
    intro L' hL'
    obtain ⟨M, hM, sub⟩ := exists_minimal_sub (· ∈ K) L' hL'
    apply step_of_le
    exact (fg M ((memMs M).2 ⟨hM.1, hM⟩)).trans (Finset.sum_le_sum_of_subset sub)
  have g0 : g p = 0 := offg p fun M h => hp M ((memMs M).1 h).2
  -- Second order: present `L` at the zero state first.
  have h1 : (net θ C).step (fun _ => 0) L p = 1 := by
    rw [step_eq, ite_eq_left ⟨pL, by simp; omega, by omega⟩]
  obtain ⟨f, rf, ff⟩ := Net.exists_final (N := net θ C) (K := K) (.step .zero hL)
  have fp := Net.le_of_rtc rf p
  refine ⟨g, f, rg, finG, Net.reach_of_rtc (.step .zero hL) rf, ff, fun e => ?_⟩
  rw [← e, g0, h1] at fp
  omega

/-! ### Thm 4: two lessons -/

section Two

variable (S T : Finset Port)

/-- The state `x·1_S + y·1_T`. -/
def st (x y : ℕ) : State Port := fun p => (if p ∈ S then x else 0) + (if p ∈ T then y else 0)

/-- No kill in `D`: at every point of `D` (both lessons silent), neither write
makes the other lesson fire. -/
def NoKill (θ : ℕ) : Prop :=
  ∀ x y, S.card * x + (S ∩ T).card * y < θ → (S ∩ T).card * x + T.card * y < θ →
    (S ∩ T).card * (x + 1) + T.card * y < θ ∧ S.card * x + (S ∩ T).card * (y + 1) < θ

variable (θ C) in
/-- The reachable final of `net θ C` with curriculum `K` is unique. -/
def UniqueFinal (K : Finset (Lesson Port)) : Prop :=
  ∀ g h, (net θ C).Reach K g → (net θ C).Final K g → (net θ C).Reach K h →
    (net θ C).Final K h → g = h

variable {S T}

theorem st_swap (x y : ℕ) : st S T x y = st T S y x := funext fun p => by
  unfold st; omega

theorem st_zero : st S T 0 0 = fun _ => 0 := funext fun p => by simp [st]

theorem sum_st (x y : ℕ) : ∑ q ∈ S, st S T x y q = S.card * x + (S ∩ T).card * y := by
  simp [st, Finset.sum_add_distrib, Finset.sum_ite_mem]

theorem st_apply_left {x y : ℕ} {p : Port} (pS : p ∈ S) (pT : p ∉ T) : st S T x y p = x := by
  simp [st, pS, pT]

theorem st_apply_right {x y : ℕ} {p : Port} (pT : p ∈ T) (pS : p ∉ S) : st S T x y p = y := by
  simp [st, pS, pT]

theorem step_st (hC : θ ≤ C) (hc : (S ∩ T).Nonempty) (x y : ℕ) :
    (net θ C).step (st S T x y) S =
      if S.card * x + (S ∩ T).card * y < θ then st S T (x + 1) y else st S T x y := by
  have cS : 1 ≤ S.card := Finset.card_pos.2 (hc.mono Finset.inter_subset_left)
  have cc : 1 ≤ (S ∩ T).card := Finset.card_pos.2 hc
  have hx : x ≤ S.card * x := Nat.le_mul_of_pos_left x cS
  have hy : y ≤ (S ∩ T).card * y := Nat.le_mul_of_pos_left y cc
  funext p
  rw [step_eq, sum_st]
  by_cases sil : S.card * x + (S ∩ T).card * y < θ
  · rw [ite_eq_left sil]
    by_cases pS : p ∈ S
    · have below : st S T x y p < C := by
        have : st S T x y p ≤ x + y := by unfold st; split_ifs <;> omega
        omega
      rw [ite_eq_left ⟨pS, sil, below⟩]
      simp only [st, pS, ite_true]; omega
    · rw [ite_eq_right fun h => pS h.1]
      simp [st, pS]
  · rw [ite_eq_right sil, ite_eq_right fun h => sil h.2.1]

theorem step_st_right (hC : θ ≤ C) (hc : (S ∩ T).Nonempty) (x y : ℕ) :
    (net θ C).step (st S T x y) T =
      if (S ∩ T).card * x + T.card * y < θ then st S T x (y + 1) else st S T x y := by
  rw [st_swap, step_st hC (Finset.inter_comm S T ▸ hc), Finset.inter_comm T S]
  by_cases h : (S ∩ T).card * x + T.card * y < θ
  · rw [ite_eq_left (by omega), ite_eq_left h, st_swap (S := S) (T := T) x (y + 1)]
  · rw [ite_eq_right (by omega), ite_eq_right h]

variable {K : Finset (Lesson Port)}

theorem reach_st (hC : θ ≤ C) (hc : (S ∩ T).Nonempty) (hK : ∀ L ∈ K, L = S ∨ L = T)
    {g : State Port} (hg : (net θ C).Reach K g) : ∃ x y, g = st S T x y := by
  induction hg with
  | zero => exact ⟨0, 0, st_zero.symm⟩
  | @step g L _ hL ih =>
    obtain ⟨x, y, rfl⟩ := ih
    rcases hK L hL with rfl | rfl
    · rw [step_st hC hc]; split_ifs
      · exact ⟨_, _, rfl⟩
      · exact ⟨_, _, rfl⟩
    · rw [step_st_right hC hc]; split_ifs
      · exact ⟨_, _, rfl⟩
      · exact ⟨_, _, rfl⟩

/-- Every point of `D` is reachable (`D` is downward closed). -/
theorem st_reach (hC : θ ≤ C) (hc : (S ∩ T).Nonempty) (hSK : S ∈ K) (hTK : T ∈ K)
    {x y : ℕ} (d₁ : S.card * x + (S ∩ T).card * y < θ) (d₂ : (S ∩ T).card * x + T.card * y < θ) :
    (net θ C).Reach K (st S T x y) := by
  have row : ∀ i ≤ x, (net θ C).Reach K (st S T i 0) := by
    intro i
    induction i with
    | zero => intro; rw [st_zero]; exact .zero
    | succ i ih =>
      intro hi
      have lt : S.card * i + (S ∩ T).card * 0 < θ := by
        have := Nat.mul_le_mul_left S.card (show i ≤ x by omega)
        have := Nat.zero_le ((S ∩ T).card * y)
        simp only [Nat.mul_zero, Nat.add_zero]; omega
      have := Net.Reach.step (ih (by omega)) hSK
      rwa [step_st hC hc, ite_eq_left lt] at this
  have col : ∀ j ≤ y, (net θ C).Reach K (st S T x j) := by
    intro j
    induction j with
    | zero => intro; exact row x le_rfl
    | succ j ih =>
      intro hj
      have lt : (S ∩ T).card * x + T.card * j < θ := by
        have := Nat.mul_le_mul_left T.card (show j ≤ y by omega)
        omega
      have := Net.Reach.step (ih (by omega)) hTK
      rwa [step_st_right hC hc, ite_eq_left lt] at this
  exact col y le_rfl

/-- One kill in `D` gives two distinct reachable finals. -/
theorem two_finals_of_kill (hC : θ ≤ C) (hc : (S ∩ T).Nonempty) (hT : (T \ S).Nonempty)
    (hSK : S ∈ K) (hTK : T ∈ K) (hK : ∀ L ∈ K, L = S ∨ L = T) {x y : ℕ}
    (d₁ : S.card * x + (S ∩ T).card * y < θ) (d₂ : (S ∩ T).card * x + T.card * y < θ)
    (kill : θ ≤ (S ∩ T).card * (x + 1) + T.card * y) : ¬ UniqueFinal θ C K := by
  intro uniq
  have r := st_reach hC hc hSK hTK d₁ d₂
  obtain ⟨q, hq⟩ := hT
  rw [Finset.mem_sdiff] at hq
  -- Branch A: `S` first; `T` then fires for ever and its private ports stay at `y`.
  have rA : (net θ C).Reach K (st S T (x + 1) y) := by
    have := Net.Reach.step r hSK; rwa [step_st hC hc, ite_eq_left d₁] at this
  obtain ⟨fA, wA, finA⟩ := Net.exists_final rA
  have inv : ∀ h, Relation.ReflTransGen ((net θ C).Writes K) (st S T (x + 1) y) h →
      ∃ x', x + 1 ≤ x' ∧ h = st S T x' y := by
    intro h w
    induction w with
    | refl => exact ⟨x + 1, le_rfl, rfl⟩
    | tail _ hw ih =>
      obtain ⟨x', hx', rfl⟩ := ih
      obtain ⟨L, hL, rfl, ne⟩ := hw
      rcases hK L hL with e | e
      · rw [e, step_st hC hc]; split_ifs
        · exact ⟨x' + 1, by omega, rfl⟩
        · exact ⟨x', hx', rfl⟩
      · exfalso; apply ne
        rw [e, step_st_right hC hc, ite_eq_right]
        have := Nat.mul_le_mul_left (S ∩ T).card hx'
        omega
  obtain ⟨x', -, rfl⟩ := inv fA wA
  -- Branch B: `T` first; its private ports pass `y`.
  have rB : (net θ C).Reach K (st S T x (y + 1)) := by
    have := Net.Reach.step r hTK; rwa [step_st_right hC hc, ite_eq_left d₂] at this
  obtain ⟨fB, wB, finB⟩ := Net.exists_final rB
  have le := Net.le_of_rtc wB q
  rw [← uniq _ _ (Net.reach_of_rtc rA wA) finA (Net.reach_of_rtc rB wB) finB] at le
  rw [st_apply_right hq.1 hq.2, st_apply_right hq.1 hq.2] at le
  omega

/-- **Thm 4 (two lessons, exact).** For lessons `S`, `T` with `S ∩ T ≠ ∅`, both
differences non-empty and `t ≤ C`, the final is unique iff there is no kill in `D`. -/
theorem two_lessons_unique_iff (hC : θ ≤ C) (hc : (S ∩ T).Nonempty) (hS : (S \ T).Nonempty)
    (hT : (T \ S).Nonempty) : UniqueFinal θ C {S, T} ↔ NoKill S T θ := by
  have hK : ∀ L ∈ ({S, T} : Finset (Lesson Port)), L = S ∨ L = T := by simp
  have hSK : S ∈ ({S, T} : Finset (Lesson Port)) := by simp
  have hTK : T ∈ ({S, T} : Finset (Lesson Port)) := by simp
  constructor
  · intro uniq x y d₁ d₂
    refine ⟨?_, ?_⟩
    · by_contra k
      exact two_finals_of_kill hC hc hT hSK hTK hK d₁ d₂ (not_lt.1 k) uniq
    · by_contra k
      have hK' : ∀ L ∈ ({S, T} : Finset (Lesson Port)), L = T ∨ L = S :=
        fun L hL => (hK L hL).symm
      have e : T ∩ S = S ∩ T := Finset.inter_comm T S
      have hc' : (T ∩ S).Nonempty := e ▸ hc
      have d₁' : T.card * y + (T ∩ S).card * x < θ := by rw [e]; omega
      have d₂' : (T ∩ S).card * y + S.card * x < θ := by rw [e]; omega
      have k' : θ ≤ (T ∩ S).card * (y + 1) + S.card * x := by rw [e]; omega
      exact two_finals_of_kill hC hc' hS hTK hSK hK' d₁' d₂' k' uniq
  · intro nk g h hg fg hh fh
    refine Net.final_unique_of_commute ?_ hg fg hh fh
    intro g hg L₁ h₁ L₂ h₂ n₁ n₂
    obtain ⟨x, y, rfl⟩ := reach_st hC hc hK hg
    have silent : ∀ L ∈ ({S, T} : Finset (Lesson Port)), (net θ C).step (st S T x y) L ≠ st S T x y →
        (L = S ∧ S.card * x + (S ∩ T).card * y < θ) ∨
          (L = T ∧ (S ∩ T).card * x + T.card * y < θ) := by
      intro L hL ne
      rcases hK L hL with rfl | rfl
      · left; refine ⟨rfl, ?_⟩; by_contra k; rw [step_st hC hc, ite_eq_right k] at ne; exact ne rfl
      · right; refine ⟨rfl, ?_⟩; by_contra k; rw [step_st_right hC hc, ite_eq_right k] at ne
        exact ne rfl
    rcases silent L₁ h₁ n₁ with ⟨rfl, s₁⟩ | ⟨rfl, s₁⟩ <;>
      rcases silent L₂ h₂ n₂ with ⟨rfl, s₂⟩ | ⟨rfl, s₂⟩
    · rfl
    · obtain ⟨k₁, k₂⟩ := nk x y s₁ s₂
      simp only [step_st hC hc, step_st_right hC hc, s₁, s₂, k₁, k₂, ↓reduceIte]
    · obtain ⟨k₁, k₂⟩ := nk x y s₂ s₁
      simp only [step_st hC hc, step_st_right hC hc, s₁, s₂, k₁, k₂, ↓reduceIte]
    · rfl

end Two

/-! ### Examples -/

/-- The counterexample `{012, 034}` to the earlier conjecture. -/
def S₀ : Finset (Fin 5) := {0, 1, 2}
/-- The second lesson of the counterexample. -/
def T₀ : Finset (Fin 5) := {0, 3, 4}

theorem noKill_example : NoKill S₀ T₀ 6 := by
  have h1 : S₀.card = 3 := by decide
  have h2 : T₀.card = 3 := by decide
  have h3 : (S₀ ∩ T₀).card = 1 := by decide
  intro x y d₁ d₂
  simp only [h1, h2, h3] at *
  omega

/-- **Counterexample, `t = 6`.** With any cap `C ≥ 6`, the family `{012, 034}`
has the single reachable final `(4, 2, 2, 2, 2)`. Its two minimal lessons
intersect, so it is not anchored: this refutes the earlier conjecture. -/
theorem example_unique_final (hC : 6 ≤ C) {g : State (Fin 5)}
    (hg : (net 6 C).Reach {S₀, T₀} g) (fin : (net 6 C).Final {S₀, T₀} g) :
    g = ![4, 2, 2, 2, 2] := by
  have hc : (S₀ ∩ T₀).Nonempty := by decide
  have h1 : S₀.card = 3 := by decide
  have h2 : T₀.card = 3 := by decide
  have h3 : (S₀ ∩ T₀).card = 1 := by decide
  have hSK : S₀ ∈ ({S₀, T₀} : Finset (Lesson (Fin 5))) := by simp
  have hTK : T₀ ∈ ({S₀, T₀} : Finset (Lesson (Fin 5))) := by simp
  have uniq := (two_lessons_unique_iff hC hc (by decide) (by decide)).2 noKill_example
  -- The run `S, T, S, T` reaches `st 2 2`, which is final.
  have r : (net 6 C).Reach {S₀, T₀} (st S₀ T₀ 2 2) := by
    have := st_reach (K := {S₀, T₀}) hC hc hSK hTK (x := 1) (y := 1)
      (by rw [h1, h3]; omega) (by rw [h2, h3]; omega)
    have := Net.Reach.step this hSK
    rw [step_st hC hc, ite_eq_left (by rw [h1, h3]; omega)] at this
    have := Net.Reach.step this hTK
    rwa [step_st_right hC hc, ite_eq_left (by rw [h2, h3]; omega)] at this
  have f : (net 6 C).Final {S₀, T₀} (st S₀ T₀ 2 2) := by
    intro L hL
    rcases Finset.mem_insert.1 hL with e | e
    · rw [e, step_st hC hc, ite_eq_right (by rw [h1, h3]; omega)]
    · rw [Finset.mem_singleton.1 e, step_st_right hC hc, ite_eq_right (by rw [h2, h3]; omega)]
  rw [uniq g _ hg fin r f]
  decide

/-- **Strict extension.** Lessons `{a}`, `{b}`, `{a, b}` compete, yet the family
is anchored, so Thm 2 (hence Thm 6) gives a unique final. -/
theorem example_competition_anchored :
    (net (Port := Fin 2) θ C).Competition {{0}, {1}, {0, 1}} 0 ∧
      AnchoredFamily (· ∈ ({{0}, {1}, {0, 1}} : Finset (Lesson (Fin 2)))) := by
  refine ⟨⟨{0}, {0, 1}, ⟨fun _ => 0, {0}, .zero, by simp, pulsed_eq _ _ _, by simp⟩,
    ⟨fun _ => 0, {0, 1}, .zero, by simp, pulsed_eq _ _ _, by simp⟩, by decide, by decide⟩, ?_⟩
  unfold AnchoredFamily MinimalMember
  simp only []
  refine ⟨?_, ?_⟩ <;> decide

end Cell

end OrderNecessity
