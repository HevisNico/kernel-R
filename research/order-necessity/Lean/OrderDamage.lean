import OrderRigidity

/-! # The damage-map law

`OrderRigidity.fires_of_silentRead` (T1) handles a read that writes nothing. Here
every read is covered. For a state `g` bounded by the cap and a lesson `L`, the
**writer set** `writers N g L` is the set of cells that are pulsed, stay silent,
and have a pulsed port below the cap: by `mem_writers_iff_changes` these are
exactly the cells some port of which changes in `step g L`.

* `fires_damage` (**damage-map law**): `c` fires iff `c ∉ W`, its pulsed set is
  non-empty, and `θ_c ≤ |P_c| · cap`. A writing cell is silent; a non-writing cell
  either fires (`θ ≤ sum ≤ cap·|P|`) or is silent with every pulsed port at the cap
  (`sum = cap·|P| < θ`).
* `rigid_of_writers_eq`: two bounded states with the same writer set have the same
  pulsed sets and firing pattern at every cell (DAG induction, as in `rigid`).
* `trace_factors`, `card_traces_le`: on bounded states the trace is a function of the
  writer set, so a set of bounded states shows at most as many distinct traces of
  `L` as it has distinct writer sets.

`Rigidity.fires_of_silentRead` is the case `W = ∅` (`writers_eq_empty_iff`). -/
namespace OrderNecessity.Damage

set_option linter.unusedSectionVars false

open Finset Net Rigidity

variable {n : ℕ} {Port Line : Type} [Fintype Port] [DecidableEq Port] [DecidableEq Line]
variable {N : Net n Port Line}

/-- The writer set `W(g, L)`: cells that are pulsed, silent, and have a pulsed port
below the cap. -/
def writers (N : Net n Port Line) (g : State Port) (L : Lesson Line) : Finset (Fin n) :=
  univ.filter fun c =>
    (N.pulsed g L c).Nonempty ∧ N.fires g L c = false ∧ ∃ p ∈ N.pulsed g L c, g p < N.cap

theorem mem_writers {g : State Port} {L : Lesson Line} {c : Fin n} :
    c ∈ writers N g L ↔
      (N.pulsed g L c).Nonempty ∧ N.fires g L c = false ∧ ∃ p ∈ N.pulsed g L c, g p < N.cap := by
  simp [writers]

/-- The writer set is exactly the set of cells with a port that changes in `step g L`. -/
theorem mem_writers_iff_changes {g : State Port} {L : Lesson Line} {c : Fin n} :
    c ∈ writers N g L ↔ ∃ p, N.owner p = c ∧ N.step g L p ≠ g p := by
  rw [mem_writers]
  constructor
  · rintro ⟨-, fz, p, hp, lt⟩
    have own := N.owner_of_mem_pulsed hp
    refine ⟨p, own, ?_⟩
    unfold Net.step
    rw [own, ite_eq_left ⟨hp, fz, lt⟩]
    omega
  · rintro ⟨p, own, ne⟩
    unfold Net.step at ne
    split_ifs at ne with h
    · obtain ⟨hp, fz, lt⟩ := h
      rw [own] at hp fz
      exact ⟨⟨p, hp⟩, fz, p, hp, lt⟩
    · exact absurd rfl ne

/-- A read writes nothing iff its writer set is empty. -/
theorem writers_eq_empty_iff {g : State Port} {L : Lesson Line} :
    writers N g L = ∅ ↔ Silent N g L := by
  constructor
  · intro h
    funext p
    by_contra ne
    have : N.owner p ∈ writers N g L := mem_writers_iff_changes.2 ⟨p, rfl, ne⟩
    rw [h] at this
    exact absurd this (Finset.notMem_empty _)
  · intro hs
    apply Finset.eq_empty_of_forall_notMem
    intro c hc
    obtain ⟨p, -, ne⟩ := mem_writers_iff_changes.1 hc
    exact ne (congrFun hs p)

/-- **Damage-map law.** On a bounded state, any read fires cell `c` iff `c` is not a
writer, its pulsed set is non-empty, and it reaches `θ_c` at the cap. -/
theorem fires_damage {g : State Port} (hb : Bounded N g) (L : Lesson Line) (c : Fin n) :
    N.fires g L c =
      decide (c ∉ writers N g L ∧ (N.pulsed g L c).Nonempty ∧
        N.threshold c ≤ (N.pulsed g L c).card * N.cap) := by
  cases fz : N.fires g L c with
  | true =>
    obtain ⟨ne, hθ⟩ := (N.fires_iff g L c).1 fz
    have notW : c ∉ writers N g L := fun hc => by
      rw [mem_writers, fz] at hc
      exact absurd hc.2.1 (by decide)
    have : ∑ p ∈ N.pulsed g L c, g p ≤ (N.pulsed g L c).card * N.cap := by
      calc ∑ p ∈ N.pulsed g L c, g p ≤ ∑ _p ∈ N.pulsed g L c, N.cap :=
            Finset.sum_le_sum fun p _ => hb p
        _ = (N.pulsed g L c).card * N.cap := by simp
    exact (decide_eq_true ⟨notW, ne, le_trans hθ this⟩).symm
  | false =>
    refine (decide_eq_false ?_).symm
    rintro ⟨notW, ne, hθ⟩
    have atCap : ∀ p ∈ N.pulsed g L c, N.cap ≤ g p := by
      intro p hp
      by_contra lt
      rw [not_le] at lt
      exact notW (mem_writers.2 ⟨ne, fz, p, hp, lt⟩)
    have sum : N.threshold c ≤ ∑ p ∈ N.pulsed g L c, g p := by
      calc N.threshold c ≤ (N.pulsed g L c).card * N.cap := hθ
        _ = ∑ _p ∈ N.pulsed g L c, N.cap := by simp
        _ ≤ ∑ p ∈ N.pulsed g L c, g p := Finset.sum_le_sum atCap
    have := (N.fires_iff g L c).2 ⟨ne, sum⟩
    rw [fz] at this
    exact absurd this (by decide)

/-- **Rigidity under equal writer sets.** Two bounded states with the same writer set
for `L` pulse and fire identically at every cell. -/
theorem rigid_of_writers_eq {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    {L : Lesson Line} (hw : writers N g L = writers N h L) :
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
  rw [fires_damage hg, fires_damage hh, pul, hw]

theorem trace_eq_of_writers_eq {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    {L : Lesson Line} (hw : writers N g L = writers N h L) : trace N g L = trace N h L :=
  funext fun c => (rigid_of_writers_eq hg hh hw c).1

/-- **Factorisation.** On bounded states, `g ↦ trace N g L` factors through
`g ↦ writers N g L`. -/
theorem trace_factors (N : Net n Port Line) (L : Lesson Line) :
    ∃ F : Finset (Fin n) → (Fin n → Bool),
      ∀ g : State Port, Bounded N g → trace N g L = F (writers N g L) := by
  classical
  refine ⟨fun S => if hS : ∃ g : State Port, Bounded N g ∧ writers N g L = S
    then trace N hS.choose L else fun _ => false, ?_⟩
  intro g hg
  have hS : ∃ g' : State Port, Bounded N g' ∧ writers N g' L = writers N g L := ⟨g, hg, rfl⟩
  dsimp only
  rw [dite_eq_left_of_eq_true (eq_true hS)]
  exact trace_eq_of_writers_eq hg hS.choose_spec.1 hS.choose_spec.2.symm

/-- **Counting corollary.** Over any finite set of bounded states, `L` produces at most
as many distinct traces as there are distinct writer sets. -/
theorem card_traces_le (L : Lesson Line) (S : Finset (State Port))
    (hS : ∀ g ∈ S, Bounded N g) :
    (S.image fun g => trace N g L).card ≤ (S.image fun g => writers N g L).card := by
  obtain ⟨F, hF⟩ := trace_factors N L
  calc (S.image fun g => trace N g L).card
      ≤ ((S.image fun g => writers N g L).image F).card := by
        apply Finset.card_le_card
        intro t ht
        obtain ⟨g, hg, rfl⟩ := Finset.mem_image.1 ht
        exact Finset.mem_image.2
          ⟨writers N g L, Finset.mem_image.2 ⟨g, hg, rfl⟩, (hF g (hS g hg)).symm⟩
    _ ≤ (S.image fun g => writers N g L).card := Finset.card_image_le

/-- T1 is the case of an empty writer set. -/
theorem fires_of_silentRead' {g : State Port} (hb : Bounded N g) {L : Lesson Line}
    (hs : Silent N g L) (c : Fin n) :
    N.fires g L c =
      decide ((N.pulsed g L c).Nonempty ∧ N.threshold c ≤ (N.pulsed g L c).card * N.cap) := by
  rw [fires_damage hb, writers_eq_empty_iff.2 hs]
  simp

end OrderNecessity.Damage
