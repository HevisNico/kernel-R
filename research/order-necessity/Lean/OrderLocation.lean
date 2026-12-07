import OrderOffsets

/-! # Lemma L (location): an unflagged cell has an order-independent final

Model: `Offsets.GNet` (one firing test per cell and pulsed set, monotone in the
gains of that set). A cell `c` is **flagged** when two distinct, intersecting
pulsed sets occur at `c` over the reachable states, transients included; this is
exactly `GNet.Competition K c`. No hypothesis is made on any other cell:
upstream cells may compete.

Main results:
* `location`: if `c` is not flagged, `g` is a reachable final, and no port of a
  cell `≤ c` is at the cap in `g`, then every port of `c` holds `formula K`:
  `kStop c S` for the unique occurring `S` containing it, 0 if there is none;
* `location_value`: the same in the wording of `final_value`;
* `location_eq`, `fair_location`: under the plan's no-cap premise (`NoCap`),
  all reachable finals, and the limits of all fair runs, agree on `c`'s ports;
* `diffCells_subset_flagged` (C3a): the cells whose gains differ between two
  reachable finals are flagged;
* structural witnesses: THEOREM.md's "smallest vs largest pulsed set" condition
  (`StructuralWitness`) and the campaign plan's §2.4 flag (`PlanFlagged`) are
  sound over-approximations of the flag (`structural_not_flagged`,
  `flagged_planFlagged`, `diffCells_subset_planFlagged`).

Paper steps, as proved:
* `fires_of_final_loc`: at a final, a pulsed cell whose ports are below the cap fires;
* `pulsed_sub_final`: hence every pulsed set (in any state, transient or not) is
  contained in the pulsed set of the same cell and lesson at an uncapped final,
  by induction along the DAG; `final_pulsed_eq`: the pulsed sets at uncapped
  finals depend only on the lesson;
* `transient_eq_final`: at an unflagged cell, every occurring pulsed set equals
  the final one of its lesson;
* `uniform_loc`, `le_formula_loc`: the single-cell lemmas of `OrderOffsets`,
  needing only that `c` itself is unflagged. -/
namespace OrderNecessity.Location

set_option linter.unusedSectionVars false

open Finset
open OrderNecessity (Source State Lesson)
open OrderNecessity.Offsets
open OrderNecessity.Net (FairOrder)

variable {n : ℕ} {Port Line : Type} [Fintype Port] [DecidableEq Port] [DecidableEq Line]
variable {N : GNet n Port Line} {K : Finset (Lesson Line)}

/-! ## Local forms of the single-cell lemmas -/

theorem eq_of_not_competition {c : Fin n} (nc : ¬ N.Competition K c) {S T : Finset Port}
    (hS : N.Occurs K c S) (hT : N.Occurs K c T) {p : Port} (pS : p ∈ S) (pT : p ∈ T) :
    S = T := by
  by_contra ne
  exact nc ⟨S, T, hS, hT, ne, Finset.not_disjoint_iff.2 ⟨p, pS, pT⟩⟩

/-- The ports of an occurring pulsed set of an unflagged cell hold equal gains
in every reachable state. -/
theorem uniform_loc {g : State Port} (hg : N.Reach K g) :
    ∀ {c S}, ¬ N.Competition K c → N.Occurs K c S → ∀ p ∈ S, ∀ q ∈ S, g p = g q := by
  induction hg with
  | zero => intros; rfl
  | @step g L hg hL ih =>
    intro c S nc hS p pS q qS
    have op := GNet.occurs_owner hS pS
    have oq := GNet.occurs_owner hS qS
    have key : ∀ {a b}, a ∈ S → b ∈ S → a ∈ N.pulsed g L c → b ∈ N.pulsed g L c := by
      intro a b aS bS aP
      have := eq_of_not_competition nc (GNet.occurs_pulsed hg hL aP) hS aP aS
      exact this ▸ bS
    have gpq := ih nc hS p pS q qS
    unfold GNet.step
    rw [op, oq]
    by_cases hp : p ∈ N.pulsed g L c
    · have hq := key pS qS hp
      simp only [hp, hq, true_and, gpq]
    · have hq : q ∉ N.pulsed g L c := fun hq => hp (key qS pS hq)
      simp only [hp, hq, false_and, ite_false, gpq]

theorem formula_of_mem_loc {S : Finset Port} {p : Port} (nc : ¬ N.Competition K (N.owner p))
    (hS : N.Occurs K (N.owner p) S) (hp : p ∈ S) : N.formula K p = N.kStop (N.owner p) S := by
  have ex : ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S := ⟨S, hS, hp⟩
  unfold GNet.formula
  rw [dite_eq_left_of_eq_true (eq_true ex)]
  rw [eq_of_not_competition nc ex.choose_spec.1 hS ex.choose_spec.2 hp]

/-- Reachable states stay below the formula on the ports of unflagged cells. -/
theorem le_formula_loc {g : State Port} (hg : N.Reach K g) :
    ∀ p, ¬ N.Competition K (N.owner p) → g p ≤ N.formula K p := by
  induction hg with
  | zero => intro p _; exact Nat.zero_le _
  | @step g L hg hL ih =>
    intro p nc
    unfold GNet.step
    split_ifs with w
    · obtain ⟨pP, silent, below⟩ := w
      have occ := GNet.occurs_pulsed hg hL pP
      rw [formula_of_mem_loc nc occ pP]
      by_contra hc
      have le : N.kStop (N.owner p) (N.pulsed g L (N.owner p)) ≤ g p := by omega
      have t := (N.kStop_le_iff below).1 le
      rw [← N.test_uniform fun q hq => uniform_loc hg nc occ q hq p pP] at t
      have := (N.fires_iff g L (N.owner p)).2 ⟨⟨p, pP⟩, t⟩
      rw [silent] at this; exact absurd this (by decide)
    · exact ih p nc

/-! ## Uncapped finals: every pulsed cell fires; pulsed sets only grow into them -/

/-- At a final, a pulsed cell whose ports are below the cap fires: a silent pulsed
cell would write. -/
theorem fires_of_final_loc {g : State Port} (fin : N.Final K g) {L : Lesson Line} (hL : L ∈ K)
    {u : Fin n} (ne : (N.pulsed g L u).Nonempty) (unc : ∀ p, N.owner p = u → g p < N.cap) :
    N.fires g L u = true := by
  cases fz : N.fires g L u with
  | true => rfl
  | false =>
    exfalso
    obtain ⟨p, hp⟩ := ne
    have own := N.owner_of_mem_pulsed hp
    have stay := congrFun (fin L hL) p
    unfold GNet.step at stay
    rw [own, ite_eq_left ⟨hp, fz, unc p own⟩] at stay
    omega

/-- **Step (DAG induction).** If no port of a cell `≤ c` is at the cap in the final
`g`, then for every cell `u ≤ c` and every state `h` (transient or not), the
pulsed set of `u` in `h` is contained in that in `g`, and firing in `h` implies
firing in `g`. No hypothesis on competition. -/
theorem pulsed_sub_final {g : State Port} (fin : N.Final K g) {L : Lesson Line} (hL : L ∈ K)
    {c : Fin n} (unc : ∀ q, N.owner q ≤ c → g q < N.cap) (h : State Port) :
    ∀ u : Fin n, u ≤ c →
      N.pulsed h L u ⊆ N.pulsed g L u ∧ (N.fires h L u = true → N.fires g L u = true) := by
  intro u
  obtain ⟨k, hk⟩ : ∃ k, u.val = k := ⟨_, rfl⟩
  induction k using Nat.strong_induction_on generalizing u
  rename_i k ih
  intro hu
  have sub : N.pulsed h L u ⊆ N.pulsed g L u := by
    intro p hp
    rw [N.mem_pulsed] at hp ⊢
    obtain ⟨own, act⟩ := hp
    refine ⟨own, ?_⟩
    cases hs : N.src p with
    | line l => simpa [GNet.srcActive, hs] using act
    | cell v =>
      have lt : v < u := own ▸ N.acyclic p v hs
      have fv : N.fires h L v = true := by simpa [GNet.srcActive, hs] using act
      have := (ih v.val (hk ▸ lt) v rfl (le_trans (le_of_lt lt) hu)).2 fv
      simpa [GNet.srcActive, hs] using this
  refine ⟨sub, fun fh => ?_⟩
  obtain ⟨p, hp⟩ := ((N.fires_iff h L u).1 fh).1
  exact fires_of_final_loc fin hL ⟨p, sub hp⟩ fun q hq => unc q (hq ▸ hu)

/-- A state with no port at the cap. -/
def Uncapped (N : GNet n Port Line) (g : State Port) : Prop := ∀ p, g p < N.cap

/-- The campaign's no-cap premise: no reachable final has a port at the cap. -/
def NoCap (N : GNet n Port Line) (K : Finset (Lesson Line)) : Prop :=
  ∀ g, N.Reach K g → N.Final K g → Uncapped N g

/-- **The final pulsed sets depend only on the lesson.** Two uncapped finals fire
and pulse identically on every curriculum lesson (no hypothesis on competition). -/
theorem final_pulsed_eq {g h : State Port} (fg : N.Final K g) (ug : Uncapped N g)
    (fh : N.Final K h) (uh : Uncapped N h) {L : Lesson Line} (hL : L ∈ K) (u : Fin n) :
    N.pulsed g L u = N.pulsed h L u ∧ N.fires g L u = N.fires h L u := by
  have a := pulsed_sub_final fh hL (c := u) (fun q _ => uh q) g u le_rfl
  have b := pulsed_sub_final fg hL (c := u) (fun q _ => ug q) h u le_rfl
  refine ⟨Finset.Subset.antisymm a.1 b.1, ?_⟩
  cases e : N.fires g L u
  · cases e' : N.fires h L u
    · rfl
    · rw [b.2 e'] at e; exact absurd e (by decide)
  · exact (a.2 e).symm

/-- **Step (unflagged cell).** At an unflagged cell, a non-empty pulsed set seen in
any reachable state on lesson `L` is the pulsed set of `L` at an uncapped final. -/
theorem transient_eq_final {c : Fin n} (nc : ¬ N.Competition K c) {g : State Port}
    (hg : N.Reach K g) (fin : N.Final K g) (unc : ∀ q, N.owner q ≤ c → g q < N.cap)
    {h : State Port} (hh : N.Reach K h) {L : Lesson Line} (hL : L ∈ K)
    (ne : (N.pulsed h L c).Nonempty) : N.pulsed h L c = N.pulsed g L c := by
  obtain ⟨p, hp⟩ := ne
  have sub := (pulsed_sub_final fin hL unc h c le_rfl).1
  exact eq_of_not_competition nc (GNet.occurs_pulsed hh hL hp)
    (GNet.occurs_pulsed hg hL (sub hp)) hp (sub hp)

/-! ## Lemma L -/

/-- **Lemma L (location).** Let `c` be unflagged (`¬ Competition K c`: no two
distinct intersecting pulsed sets occur at `c`, transients included). Let `g` be
a reachable final in which no port of a cell `≤ c` is at the cap. Then every
port `p` of `c` holds `formula K p`. Nothing is assumed about other cells. -/
theorem location {c : Fin n} (nc : ¬ N.Competition K c) {g : State Port} (hg : N.Reach K g)
    (fin : N.Final K g) (unc : ∀ q, N.owner q ≤ c → g q < N.cap) {p : Port}
    (own : N.owner p = c) : g p = N.formula K p := by
  subst own
  apply le_antisymm (le_formula_loc hg p nc)
  by_cases ex : ∃ S, N.Occurs K (N.owner p) S ∧ p ∈ S
  · obtain ⟨S, hS, pS⟩ := ex
    rw [formula_of_mem_loc nc hS pS]
    obtain ⟨h, L, hh, hL, hP, ne⟩ := hS
    have sub : S ⊆ N.pulsed g L (N.owner p) :=
      hP ▸ (pulsed_sub_final fin hL unc h (N.owner p) le_rfl).1
    have pP := sub pS
    have occ := GNet.occurs_pulsed hg hL pP
    have eqS : N.pulsed g L (N.owner p) = S :=
      eq_of_not_competition nc occ ⟨h, L, hh, hL, hP, ne⟩ pP pS
    have fz := fires_of_final_loc fin hL ⟨p, pP⟩ fun q hq => unc q hq.le
    obtain ⟨-, t⟩ := (N.fires_iff g L (N.owner p)).1 fz
    have occS : N.Occurs K (N.owner p) S := eqS ▸ occ
    rw [eqS, N.test_uniform fun q hq => uniform_loc hg nc occS q hq p pS] at t
    exact N.kStop_le_of_test t
  · rw [GNet.formula_of_not_mem ex]; exact Nat.zero_le _

/-- Lemma L, port by port: `kStop c S` on the unique occurring `S ∋ p`, else 0. -/
theorem location_value {c : Fin n} (nc : ¬ N.Competition K c) {g : State Port}
    (hg : N.Reach K g) (fin : N.Final K g) (unc : ∀ q, N.owner q ≤ c → g q < N.cap)
    {p : Port} (own : N.owner p = c) :
    (∀ S, N.Occurs K c S → p ∈ S → g p = N.kStop c S) ∧
    ((¬ ∃ S, N.Occurs K c S ∧ p ∈ S) → g p = 0) := by
  rw [location nc hg fin unc own]
  subst own
  exact ⟨fun S hS pS => formula_of_mem_loc nc hS pS, GNet.formula_of_not_mem⟩

/-- Under the no-cap premise, all reachable finals agree on an unflagged cell. -/
theorem location_eq (nocap : NoCap N K) {c : Fin n} (nc : ¬ N.Competition K c)
    {g h : State Port} (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h)
    (fh : N.Final K h) : ∀ p, N.owner p = c → g p = h p := fun _ own =>
  (location nc hg fg (fun q _ => nocap g hg fg q) own).trans
    (location nc hh fh (fun q _ => nocap h hh fh q) own).symm

/-- Under the no-cap premise, every fair run ends, on an unflagged cell, at the formula. -/
theorem fair_location (nocap : NoCap N K) {c : Fin n} (nc : ¬ N.Competition K c)
    (σ : FairOrder K) :
    ∃ m, ∀ i, m ≤ i → ∀ p, N.owner p = c → N.run σ.lesson i p = N.formula K p := by
  obtain ⟨m, hm, hr, fin⟩ := GNet.run_final (N := N) σ
  refine ⟨m, fun i hi p own => ?_⟩
  rw [hm i hi]
  exact location nc hr fin (fun q _ => nocap _ hr fin q) own

/-- **Corollary (C3a).** Under the no-cap premise, the cells whose gains differ
between two reachable finals are flagged. -/
theorem diffCells_subset_flagged (nocap : NoCap N K) {g h : State Port} (hg : N.Reach K g)
    (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h) :
    {c : Fin n | ∃ p, N.owner p = c ∧ g p ≠ h p} ⊆ {c | N.Competition K c} := by
  rintro c ⟨p, own, ne⟩
  by_contra nc
  exact ne (location_eq nocap nc hg fg hh fh p own)

/-! ## Structural over-approximations of the flag -/

/-- Whether cell `c` can be pulsed under lesson `L` at all: some port reads an
active line of `L` or a cell that can itself be pulsed (firing ignored). -/
def canFire (N : GNet n Port Line) (L : Lesson Line) (c : Fin n) : Bool :=
  decide (N.pulsedWith (fun u => if _h : u < c then canFire N L u else false) L c).Nonempty
termination_by c.val
decreasing_by exact _h

theorem pulsedWith_restrict (act : Fin n → Bool) (L : Lesson Line) (c : Fin n) :
    N.pulsedWith (fun u => if _h : u < c then act u else false) L c = N.pulsedWith act L c := by
  unfold GNet.pulsedWith
  apply Finset.filter_congr
  intro p _
  refine and_congr_right fun own => ?_
  cases hs : N.src p with
  | line l => simp [GNet.srcActive]
  | cell u =>
    have lt : u < c := own ▸ N.acyclic p u hs
    simp [GNet.srcActive, lt]

theorem canFire_iff (L : Lesson Line) (c : Fin n) :
    canFire N L c = true ↔ (N.pulsedWith (canFire N L) L c).Nonempty := by
  rw [canFire, pulsedWith_restrict]; simp

theorem pulsedWith_mono {act act' : Fin n → Bool} (h : ∀ u, act u = true → act' u = true)
    (L : Lesson Line) (c : Fin n) : N.pulsedWith act L c ⊆ N.pulsedWith act' L c := by
  intro p hp
  simp only [GNet.pulsedWith, Finset.mem_filter, Finset.mem_univ, true_and] at hp ⊢
  obtain ⟨own, a⟩ := hp
  refine ⟨own, ?_⟩
  cases hs : N.src p with
  | line l => simpa [GNet.srcActive, hs] using a
  | cell u =>
    simp only [GNet.srcActive, hs] at a ⊢
    exact h u a

/-- A firing cell can be pulsed. -/
theorem fires_canFire (g : State Port) (L : Lesson Line) :
    ∀ u, N.fires g L u = true → canFire N L u = true := by
  intro u
  obtain ⟨k, hk⟩ : ∃ k, u.val = k := ⟨_, rfl⟩
  induction k using Nat.strong_induction_on generalizing u
  rename_i k ih
  intro fu
  obtain ⟨p, hp⟩ := ((N.fires_iff g L u).1 fu).1
  rw [canFire_iff]
  refine ⟨p, ?_⟩
  rw [N.mem_pulsed] at hp
  obtain ⟨own, a⟩ := hp
  simp only [GNet.pulsedWith, Finset.mem_filter, Finset.mem_univ, true_and]
  refine ⟨own, ?_⟩
  cases hs : N.src p with
  | line l => simpa [GNet.srcActive, hs] using a
  | cell v =>
    have lt : v < u := own ▸ N.acyclic p v hs
    have fv : N.fires g L v = true := by simpa [GNet.srcActive, hs] using a
    simpa [GNet.srcActive] using ih v.val (hk ▸ lt) v rfl fv

/-- THEOREM.md's smallest possible pulsed set: the ports on active external lines. -/
def minSet (N : GNet n Port Line) (c : Fin n) (L : Lesson Line) : Finset Port :=
  N.pulsedWith (fun _ => false) L c

/-- THEOREM.md's largest possible pulsed set: add every port whose source cell
can be pulsed under `L`. -/
def maxSet (N : GNet n Port Line) (c : Fin n) (L : Lesson Line) : Finset Port :=
  N.pulsedWith (canFire N L) L c

theorem pulsed_sub_maxSet (g : State Port) (L : Lesson Line) (c : Fin n) :
    N.pulsed g L c ⊆ maxSet N c L :=
  pulsedWith_mono (fires_canFire g L) L c

theorem minSet_sub_pulsed (g : State Port) (L : Lesson Line) (c : Fin n) :
    minSet N c L ⊆ N.pulsed g L c :=
  pulsedWith_mono (fun _ h => by cases h) L c

/-- Any sound cover of the occurring pulsed sets whose members are pairwise equal
or disjoint shows that `c` is not flagged. -/
theorem not_flagged_of_cover {c : Fin n} (P : Finset Port → Prop)
    (sound : ∀ S, N.Occurs K c S → P S) (sep : ∀ S T, P S → P T → S ≠ T → Disjoint S T) :
    ¬ N.Competition K c := by
  rintro ⟨S, T, hS, hT, ne, nd⟩
  exact nd (sep S T (sound S hS) (sound T hT) ne)

/-- THEOREM.md's structural witness at cell `c`: for each lesson the smallest and
largest possible pulsed sets coincide, or the smallest is empty and the largest
has at most one port; and the largest sets of any two lessons are equal or disjoint. -/
def StructuralWitness (N : GNet n Port Line) (K : Finset (Lesson Line)) (c : Fin n) : Prop :=
  (∀ L ∈ K, minSet N c L = maxSet N c L ∨ (minSet N c L = ∅ ∧ (maxSet N c L).card ≤ 1)) ∧
  ∀ L ∈ K, ∀ L' ∈ K, maxSet N c L = maxSet N c L' ∨ Disjoint (maxSet N c L) (maxSet N c L')

theorem occurs_eq_maxSet {c : Fin n}
    (w : ∀ L ∈ K, minSet N c L = maxSet N c L ∨ (minSet N c L = ∅ ∧ (maxSet N c L).card ≤ 1))
    {S : Finset Port} (hS : N.Occurs K c S) : ∃ L ∈ K, S = maxSet N c L := by
  obtain ⟨g, L, -, hL, rfl, ne⟩ := hS
  refine ⟨L, hL, ?_⟩
  have up := pulsed_sub_maxSet (N := N) g L c
  rcases w L hL with e | ⟨-, card⟩
  · refine Finset.Subset.antisymm up ?_
    rw [← e]; exact minSet_sub_pulsed (N := N) g L c
  · exact Finset.eq_of_subset_of_card_le up (le_trans card (Finset.card_pos.2 ne))

/-- THEOREM.md's structural witness implies that `c` is not flagged. -/
theorem structural_not_flagged {c : Fin n} (w : StructuralWitness N K c) :
    ¬ N.Competition K c := by
  refine not_flagged_of_cover (fun S => ∃ L ∈ K, S = maxSet N c L)
    (fun S hS => occurs_eq_maxSet w.1 hS) ?_
  rintro S T ⟨L, hL, rfl⟩ ⟨L', hL', rfl⟩ ne
  rcases w.2 L hL L' hL' with e | d
  · exact absurd e ne
  · exact d

/-- The campaign plan's possible pulsed sets (§2.4): `E ∪ U′`, the ports on active
external lines plus the ports whose source lies in a set `A` of cells that can
be pulsed under `L` (so ports with the same source move together). -/
def PlanPossible (N : GNet n Port Line) (c : Fin n) (L : Lesson Line) (S : Finset Port) : Prop :=
  ∃ A : Finset (Fin n), (∀ u ∈ A, canFire N L u = true) ∧
    S = N.pulsedWith (fun u => decide (u ∈ A)) L c

/-- The plan's flag: two distinct, intersecting possible sets over the curriculum. -/
def PlanFlagged (N : GNet n Port Line) (K : Finset (Lesson Line)) (c : Fin n) : Prop :=
  ∃ S T, (∃ L ∈ K, PlanPossible N c L S) ∧ (∃ L ∈ K, PlanPossible N c L T) ∧
    S ≠ T ∧ ¬ Disjoint S T

theorem occurs_planPossible {c : Fin n} {S : Finset Port} (hS : N.Occurs K c S) :
    ∃ L ∈ K, PlanPossible N c L S := by
  obtain ⟨g, L, -, hL, rfl, -⟩ := hS
  refine ⟨L, hL, univ.filter (fun u => N.fires g L u = true), ?_, ?_⟩
  · intro u hu
    exact fires_canFire g L u (by simpa using hu)
  · have e : (fun u => decide (u ∈ univ.filter fun u => N.fires g L u = true)) = N.fires g L := by
      funext u; simp
    rw [e]; rfl

/-- Flagged cells are plan-flagged: the plan's witness over-approximates the flag. -/
theorem flagged_planFlagged {c : Fin n} (h : N.Competition K c) : PlanFlagged N K c := by
  obtain ⟨S, T, hS, hT, ne, nd⟩ := h
  exact ⟨S, T, occurs_planPossible hS, occurs_planPossible hT, ne, nd⟩

/-- **Corollary (C3a, as predicted).** Under the no-cap premise, the cells whose
gains differ between two reachable finals are flagged by the plan's witness,
which reads only the wiring and the curriculum. -/
theorem diffCells_subset_planFlagged (nocap : NoCap N K) {g h : State Port}
    (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h) (fh : N.Final K h) :
    {c : Fin n | ∃ p, N.owner p = c ∧ g p ≠ h p} ⊆ {c | PlanFlagged N K c} :=
  fun _ hc => flagged_planFlagged (diffCells_subset_flagged nocap hg fg hh fh hc)

/-- THEOREM.md's structural witness at `c` gives an order-independent final at `c`. -/
theorem location_of_structural (nocap : NoCap N K) {c : Fin n} (w : StructuralWitness N K c)
    {g h : State Port} (hg : N.Reach K g) (fg : N.Final K g) (hh : N.Reach K h)
    (fh : N.Final K h) : ∀ p, N.owner p = c → g p = h p :=
  location_eq nocap (structural_not_flagged w) hg fg hh fh

end OrderNecessity.Location
