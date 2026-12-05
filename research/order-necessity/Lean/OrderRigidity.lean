import OrderNecessity

/-! # Trace rigidity and probe collapse

In the idealised network of `OrderNecessity`, take a state `g` bounded by the cap
and a lesson `L` that writes nothing (`step g L = g`). Then:

* `fires_of_silentRead` (**T1**): every cell fires iff its pulsed set is non-empty and
  `θ_c ≤ |P_c| · cap`. The gains enter only through the pulsed set: a silent
  pulsed cell that writes nothing has every pulsed port at the cap (sum `C·|P|`),
  and a firing cell has sum at most `C·|P|`.
* `rigid` (**T1, corollary**): the pulsed sets and the firing pattern of such a read
  do not depend on the state (induction along the DAG).
* `traces_eq` (**T2**): a fixed list of non-writing lessons gives the same traces
  on any two such states, so no non-writing read distinguishes them.
* `adaptive_eq`, `adaptive_is_fixed`: an adaptive strategy (next lesson chosen
  from the past traces) asks the same lessons and sees the same traces on both
  states, as long as no lesson it asks writes; its traces are those of the fixed
  lesson sequence it produces.

Unlike `OrderHidden.fires_final_eq`, no `CapSuffices` hypothesis is used: the
term `θ_c ≤ |P|·cap` stays in the statement. -/
namespace OrderNecessity.Rigidity

set_option linter.unusedSectionVars false

open Finset Net

variable {n : ℕ} {Port Line : Type} [Fintype Port] [DecidableEq Port] [DecidableEq Line]
variable {N : Net n Port Line}

/-- The read of `L` writes nothing in `g`. -/
def Silent (N : Net n Port Line) (g : State Port) (L : Lesson Line) : Prop := N.step g L = g

/-- Every gain of `g` is at most the cap. -/
def Bounded (N : Net n Port Line) (g : State Port) : Prop := ∀ p, g p ≤ N.cap

/-- **T1, trace rigidity.** On a bounded state, a read that writes nothing fires
cell `c` iff its pulsed set is non-empty and reaches `θ_c` at the cap. -/
theorem fires_of_silentRead {g : State Port} (hb : Bounded N g) {L : Lesson Line}
    (hs : Silent N g L) (c : Fin n) :
    N.fires g L c =
      decide ((N.pulsed g L c).Nonempty ∧ N.threshold c ≤ (N.pulsed g L c).card * N.cap) := by
  cases fz : N.fires g L c with
  | true =>
    obtain ⟨ne, hθ⟩ := (N.fires_iff g L c).1 fz
    have : ∑ p ∈ N.pulsed g L c, g p ≤ (N.pulsed g L c).card * N.cap := by
      calc ∑ p ∈ N.pulsed g L c, g p ≤ ∑ _p ∈ N.pulsed g L c, N.cap :=
            Finset.sum_le_sum fun p _ => hb p
        _ = (N.pulsed g L c).card * N.cap := by simp
    exact (decide_eq_true ⟨ne, le_trans hθ this⟩).symm
  | false =>
    refine (decide_eq_false ?_).symm
    rintro ⟨ne, hθ⟩
    have atCap : ∀ p ∈ N.pulsed g L c, N.cap ≤ g p := by
      intro p hp
      have own := N.owner_of_mem_pulsed hp
      have stay := congrFun hs p
      unfold Net.step at stay
      by_contra lt
      rw [not_le] at lt
      rw [own, ite_eq_left ⟨hp, fz, lt⟩] at stay
      omega
    have sum : N.threshold c ≤ ∑ p ∈ N.pulsed g L c, g p := by
      calc N.threshold c ≤ (N.pulsed g L c).card * N.cap := hθ
        _ = ∑ _p ∈ N.pulsed g L c, N.cap := by simp
        _ ≤ ∑ p ∈ N.pulsed g L c, g p := Finset.sum_le_sum atCap
    have := (N.fires_iff g L c).2 ⟨ne, sum⟩
    rw [fz] at this
    exact absurd this (by decide)

/-- **T1, corollary.** Two bounded states on which `L` writes nothing pulse and
fire identically at every cell. -/
theorem rigid {g h : State Port} (hg : Bounded N g) (hh : Bounded N h) {L : Lesson Line}
    (sg : Silent N g L) (sh : Silent N h L) :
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
  rw [fires_of_silentRead hg sg, fires_of_silentRead hh sh, pul]

theorem fires_rigid {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    {L : Lesson Line} (sg : Silent N g L) (sh : Silent N h L) (c : Fin n) :
    N.fires g L c = N.fires h L c := (rigid hg hh sg sh c).1

theorem pulsed_rigid {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    {L : Lesson Line} (sg : Silent N g L) (sh : Silent N h L) (c : Fin n) :
    N.pulsed g L c = N.pulsed h L c := (rigid hg hh sg sh c).2

/-! ## T2: probe collapse -/

/-- The trace of a read: which cells fire. -/
def trace (N : Net n Port Line) (g : State Port) (L : Lesson Line) : Fin n → Bool :=
  fun c => N.fires g L c

theorem trace_eq {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    {L : Lesson Line} (sg : Silent N g L) (sh : Silent N h L) : trace N g L = trace N h L :=
  funext (fires_rigid hg hh sg sh)

/-- **T2, probe collapse.** A list of lessons, none of which writes from `g` or
from `h`, produces the same sequence of traces on both. -/
theorem traces_eq {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    (Ls : List (Lesson Line)) (hs : ∀ L ∈ Ls, Silent N g L ∧ Silent N h L) :
    Ls.map (trace N g) = Ls.map (trace N h) :=
  List.map_congr_left fun L hL => trace_eq hg hh (hs L hL).1 (hs L hL).2

/-- No non-writing read distinguishes two bounded states. -/
theorem no_silent_probe_distinguishes {g h : State Port} (hg : Bounded N g)
    (hh : Bounded N h) : ∀ L, Silent N g L → Silent N h L → trace N g L = trace N h L :=
  fun _ sg sh => trace_eq hg hh sg sh

/-! ## Adaptive probing -/

/-- A strategy picks the next lesson from the traces seen so far (oldest first). -/
abbrev Strategy (n : ℕ) (Line : Type) := List (Fin n → Bool) → Lesson Line

/-- The traces seen after `k` rounds of strategy `σ` on state `g`. Reads do not
change the state here; the hypotheses below require that no asked lesson writes. -/
def history (N : Net n Port Line) (σ : Strategy n Line) (g : State Port) : ℕ → List (Fin n → Bool)
  | 0 => []
  | k + 1 => history N σ g k ++ [trace N g (σ (history N σ g k))]

/-- The lessons asked in the first `m` rounds. -/
def asked (N : Net n Port Line) (σ : Strategy n Line) (g : State Port) (m : ℕ) :
    List (Lesson Line) :=
  (List.range m).map fun k => σ (history N σ g k)

/-- **Adaptive probing collapses.** If no lesson asked in the first `m` rounds
writes (on `g`, along `g`'s run, and on `h`, along `h`'s run), the two runs ask the
same lessons and see the same traces. -/
theorem adaptive_eq {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    (σ : Strategy n Line) (m : ℕ)
    (hs : ∀ k < m, Silent N g (σ (history N σ g k)) ∧ Silent N h (σ (history N σ h k))) :
    history N σ g m = history N σ h m ∧ asked N σ g m = asked N σ h m := by
  have hist : ∀ k ≤ m, history N σ g k = history N σ h k := by
    intro k
    induction k with
    | zero => intro; rfl
    | succ k ih =>
      intro hk
      have e := ih (by omega)
      obtain ⟨sg, sh⟩ := hs k (by omega)
      rw [e] at sg
      simp only [history, e, trace_eq hg hh sg sh]
  refine ⟨hist m le_rfl, ?_⟩
  unfold asked
  exact List.map_congr_left fun k hk => by
    rw [hist k (le_of_lt (List.mem_range.1 hk))]

/-- The history after `m` rounds is the trace sequence of the lessons asked. -/
theorem history_eq_map (σ : Strategy n Line) (g : State Port) (m : ℕ) :
    history N σ g m = (asked N σ g m).map (trace N g) := by
  induction m with
  | zero => rfl
  | succ m ih => simp [history, asked, List.range_succ, ih]

/-- **Adaptive reduces to fixed.** Under the hypotheses of `adaptive_eq`, the
strategy's traces on `h` are those of the fixed lesson list `asked N σ g m`, read
on `h`: running the strategy on `g` (or on any such state) fixes the sequence. -/
theorem adaptive_is_fixed {g h : State Port} (hg : Bounded N g) (hh : Bounded N h)
    (σ : Strategy n Line) (m : ℕ)
    (hs : ∀ k < m, Silent N g (σ (history N σ g k)) ∧ Silent N h (σ (history N σ h k))) :
    history N σ h m = (asked N σ g m).map (trace N h) := by
  rw [history_eq_map, (adaptive_eq hg hh σ m hs).2]

end OrderNecessity.Rigidity
