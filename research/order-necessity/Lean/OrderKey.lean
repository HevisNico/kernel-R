import OrderNecessity
import Mathlib.Tactic.DeriveFintype
import Mathlib.Data.Fintype.Sigma
import Mathlib.Data.Fintype.Sum
import Mathlib.Data.Fintype.Prod

/-! # An owner-amendable record (3-SAT key gadget)

For every 3-CNF formula `φ` we build, on the unchanged model `OrderNecessity.Net` (cap 1), a
guarded-cell network `net φ` and an honest two-lesson curriculum `K = {A, B}` with two
reachable finals `X` ("A first") and `Y` ("B first") that differ at exactly one port, the
target's `go` port. Then:

* `key_works`: every satisfying assignment `a` gives a read `key a` with `step X (key a) = Y`;
* `only_keys`, `only_keys_sat`: every read `L` with `step X L = Y` contains `go`, not `h`, no
  complementary pair, hits every clause, so its literals extend to a satisfying assignment;
* `tamper`, `tamper_forever`: a read that moves `X` but not to `Y` sets a witness bit
  (a clause-relay port or a contradiction port) above its value in `Y`; by `step_ge` no
  later sequence of reads ever reaches `Y` (nor `X`);
* `lie_iff_sat`, `recover_X_iff`: a lie (`X ↦ Y` in one read) exists iff `φ` is satisfiable,
  and `X` stays reachable only if the read wrote nothing.

Everything is proved for an arbitrary formula `φ`; nothing is instance-checked.

Gadget (topological order): target (ports `h`, `go`; `θ = 1`), relay (`go`; `θ = 1`), one
clause witness per clause (its three literal lines and the relay; `θ = 1`), and per variable a
detector (`xᵢ`, `¬xᵢ`; `θ = 2`) followed by a contradiction witness (`h` and the detector;
`θ = 1`). A clause is exactly three literals (repetitions allowed). -/
namespace OrderNecessity
namespace OrderKey

open Finset Net

/-- A 3-CNF formula: `m` clauses of three literals over `nv` variables. A literal is a pair
(variable, polarity); polarity `true` is the positive literal. -/
structure CNF where
  nv : ℕ
  m : ℕ
  cl : Fin m → Fin 3 → Fin nv × Bool

/-- An assignment satisfies `φ` when every clause has a literal it makes true. -/
def CNF.Sat (φ : CNF) (a : Fin φ.nv → Bool) : Prop :=
  ∀ j, ∃ k, a (φ.cl j k).1 = (φ.cl j k).2

/-- External lines: the literals, `h` and `go`. All of them are controllable. -/
inductive Line (nv : ℕ) where
  | lit (i : Fin nv) (b : Bool)
  | h
  | go
  deriving DecidableEq, Fintype

/-- Ports: target `h`/`go`, relay, clause-literal and clause-relay ports, detector ports,
contradiction-witness `h` and detector ports. -/
inductive Port (φ : CNF) where
  | tH
  | tGo
  | rel
  | cLit (j : Fin φ.m) (k : Fin 3)
  | cRel (j : Fin φ.m)
  | dPos (i : Fin φ.nv)
  | dNeg (i : Fin φ.nv)
  | wH (i : Fin φ.nv)
  | wD (i : Fin φ.nv)
  deriving DecidableEq, Fintype

/-- Cell kinds. -/
inductive Kind (φ : CNF) where
  | tgt
  | rel
  | cl (j : Fin φ.m)
  | det (i : Fin φ.nv)
  | wit (i : Fin φ.nv)

/-- Number of cells. -/
def size (φ : CNF) : ℕ := 2 + φ.m + 2 * φ.nv

variable {φ : CNF}

/-- Topological index: target 0, relay 1, clauses `2 + j`, detector `i` at `2 + m + 2i`,
its contradiction witness right after. -/
def Kind.idx : Kind φ → Fin (size φ)
  | .tgt => ⟨0, by unfold size; omega⟩
  | .rel => ⟨1, by unfold size; omega⟩
  | .cl j => ⟨2 + j.val, by have := j.isLt; unfold size; omega⟩
  | .det i => ⟨2 + φ.m + 2 * i.val, by have := i.isLt; unfold size; omega⟩
  | .wit i => ⟨2 + φ.m + 2 * i.val + 1, by have := i.isLt; unfold size; omega⟩

theorem Kind.idx_inj {a b : Kind φ} (e : a.idx = b.idx) : a = b := by
  cases a <;> cases b <;> simp only [Kind.idx, Fin.mk.injEq] at e <;>
    first | rfl | omega | (congr 1; exact Fin.ext (by omega))

def Port.kind : Port φ → Kind φ
  | .tH => .tgt
  | .tGo => .tgt
  | .rel => .rel
  | .cLit j _ => .cl j
  | .cRel j => .cl j
  | .dPos i => .det i
  | .dNeg i => .det i
  | .wH i => .wit i
  | .wD i => .wit i

def Port.src : Port φ → Source (size φ) (Line φ.nv)
  | .tH => .line .h
  | .tGo => .line .go
  | .rel => .line .go
  | .cLit j k => .line (.lit (φ.cl j k).1 (φ.cl j k).2)
  | .cRel _ => .cell Kind.rel.idx
  | .dPos i => .line (.lit i true)
  | .dNeg i => .line (.lit i false)
  | .wH _ => .line .h
  | .wD i => .cell (Kind.det i).idx

/-- Thresholds in write units: 2 on detectors, 1 elsewhere. -/
def thr (c : Fin (size φ)) : ℕ :=
  if φ.m + 2 ≤ c.val ∧ (c.val - (φ.m + 2)) % 2 = 0 then 2 else 1

theorem thr_det (i : Fin φ.nv) : thr (Kind.det i).idx = 2 := by
  unfold thr Kind.idx; rw [ite_eq_left]; simp only; omega

theorem thr_ne_det {k : Kind φ} (hk : ∀ i, k ≠ .det i) : thr k.idx = 1 := by
  unfold thr
  rw [ite_eq_right]
  cases k with
  | tgt => simp [Kind.idx]
  | rel => simp [Kind.idx]
  | cl j => simp only [Kind.idx]; omega
  | det i => exact absurd rfl (hk i)
  | wit i => simp only [Kind.idx]; omega

/-- The gadget network of `φ` (cap 1). -/
def net (φ : CNF) : Net (size φ) (Port φ) (Line φ.nv) where
  owner p := p.kind.idx
  src := Port.src
  acyclic := by
    intro p u e
    cases p <;> simp only [Port.src, reduceCtorEq, Source.cell.injEq] at e <;> subst e <;>
      simp only [Port.kind, Kind.idx, Fin.mk_lt_mk] <;> omega
  threshold := thr
  cap := 1

/-- The honest lessons: `A = {h} ∪ literals`, `B = A ∪ {go}`. -/
def lessonA (φ : CNF) : Finset (Line φ.nv) := univ.erase .go
def lessonB (φ : CNF) : Finset (Line φ.nv) := univ
def curr (φ : CNF) : Finset (Finset (Line φ.nv)) := {lessonA φ, lessonB φ}

/-- The state family `st a b`: target-`go` port `a`, relay port `b`, clause-relay and
contradiction-detector ports 0, every other port 1. -/
def st (a b : ℕ) : State (Port φ)
  | .tH => 1
  | .tGo => a
  | .rel => b
  | .cLit _ _ => 1
  | .cRel _ => 0
  | .dPos _ => 1
  | .dNeg _ => 1
  | .wH _ => 1
  | .wD _ => 0

/-- Final of "A first". -/
def X (φ : CNF) : State (Port φ) := st 0 1
/-- Final of "B first". -/
def Y (φ : CNF) : State (Port φ) := st 1 1

/-! ## Unfolding the model on the gadget -/

theorem fires_one_iff {n : ℕ} {P Q : Type} [Fintype P] [DecidableEq P] [DecidableEq Q]
    (N : Net n P Q) {g : State P} {L : Lesson Q} {c : Fin n} (hθ : N.threshold c = 1) :
    N.fires g L c = true ↔ ∃ p, p ∈ N.pulsed g L c ∧ 0 < g p := by
  rw [fires_iff, hθ]
  constructor
  · rintro ⟨-, hs⟩
    by_contra H
    push Not at H
    have : ∑ p ∈ N.pulsed g L c, g p = 0 :=
      Finset.sum_eq_zero fun p hp => by have := H p hp; omega
    omega
  · rintro ⟨p, hp, pos⟩
    exact ⟨⟨p, hp⟩, le_trans pos (Finset.single_le_sum (fun _ _ => Nat.zero_le _) hp)⟩

theorem fires_zero {n : ℕ} {P Q : Type} [Fintype P] [DecidableEq P] [DecidableEq Q]
    (N : Net n P Q) (hθ : ∀ c, 1 ≤ N.threshold c) (L : Lesson Q) (c : Fin n) :
    N.fires (fun _ => 0) L c = false := by
  rw [Bool.eq_false_iff]
  intro h
  have := ((N.fires_iff _ _ _).1 h).2
  simp only [Finset.sum_const_zero] at this
  have := hθ c
  omega

theorem thr_pos (c : Fin (size φ)) : 1 ≤ (net φ).threshold c := by
  show 1 ≤ thr c
  unfold thr; split_ifs <;> omega

theorem mem_pulsed_iff {g : State (Port φ)} {L : Lesson (Line φ.nv)} {c : Fin (size φ)}
    {p : Port φ} :
    p ∈ (net φ).pulsed g L c ↔ p.kind.idx = c ∧ srcActive ((net φ).fires g L) L p.src = true :=
  (net φ).mem_pulsed

theorem step_eq (g : State (Port φ)) (L : Lesson (Line φ.nv)) (p : Port φ) :
    (net φ).step g L p =
      if srcActive ((net φ).fires g L) L p.src = true ∧ (net φ).fires g L p.kind.idx = false ∧
          g p < 1 then g p + 1 else g p := by
  show (if p ∈ (net φ).pulsed g L p.kind.idx ∧ _ ∧ _ then _ else _) = _
  simp only [mem_pulsed_iff, true_and]
  rfl

theorem fires_tgt (a b : ℕ) (L : Lesson (Line φ.nv)) :
    (net φ).fires (st a b) L Kind.tgt.idx = decide (Line.h ∈ L ∨ (Line.go ∈ L ∧ 0 < a)) := by
  rw [Bool.eq_iff_iff, decide_eq_true_iff, fires_one_iff _ (thr_ne_det (φ := φ) (k := .tgt) (by simp))]
  constructor
  · rintro ⟨p, hp, pos⟩
    obtain ⟨hk, act⟩ := mem_pulsed_iff.1 hp
    have hk := Kind.idx_inj hk
    cases p <;> simp_all [Port.kind, Port.src, srcActive, st]
  · rintro (hh | ⟨hg, ha⟩)
    · exact ⟨.tH, mem_pulsed_iff.2 ⟨rfl, by simp [Port.src, srcActive, hh]⟩, by simp [st]⟩
    · exact ⟨.tGo, mem_pulsed_iff.2 ⟨rfl, by simp [Port.src, srcActive, hg]⟩, by simp [st, ha]⟩

theorem fires_rel (a b : ℕ) (L : Lesson (Line φ.nv)) :
    (net φ).fires (st a b) L Kind.rel.idx = decide (Line.go ∈ L ∧ 0 < b) := by
  rw [Bool.eq_iff_iff, decide_eq_true_iff, fires_one_iff _ (thr_ne_det (φ := φ) (k := .rel) (by simp))]
  constructor
  · rintro ⟨p, hp, pos⟩
    obtain ⟨hk, act⟩ := mem_pulsed_iff.1 hp
    have hk := Kind.idx_inj hk
    cases p <;> simp_all [Port.kind, Port.src, srcActive, st]
  · rintro ⟨hg, hb⟩
    exact ⟨.rel, mem_pulsed_iff.2 ⟨rfl, by simp [Port.src, srcActive, hg]⟩, by simp [st, hb]⟩

/-- A clause witness of `st a b` fires iff the read hits its clause. -/
theorem fires_cl (a b : ℕ) (L : Lesson (Line φ.nv)) (j : Fin φ.m) :
    (net φ).fires (st a b) L (Kind.cl j).idx =
      decide (∃ k, Line.lit (φ.cl j k).1 (φ.cl j k).2 ∈ L) := by
  rw [Bool.eq_iff_iff, decide_eq_true_iff, fires_one_iff _ (thr_ne_det (k := .cl j) (by simp))]
  constructor
  · rintro ⟨p, hp, pos⟩
    obtain ⟨hk, act⟩ := mem_pulsed_iff.1 hp
    have hk := Kind.idx_inj hk
    cases p with
    | cLit j' k =>
      simp only [Port.kind, Kind.cl.injEq] at hk
      subst hk
      exact ⟨k, by simpa [Port.src, srcActive] using act⟩
    | cRel => simp [st] at pos
    | _ => simp [Port.kind] at hk
  · rintro ⟨k, hk⟩
    exact ⟨.cLit j k, mem_pulsed_iff.2 ⟨rfl, by simp [Port.src, srcActive, hk]⟩, by simp [st]⟩

theorem pulsed_det (g : State (Port φ)) (L : Lesson (Line φ.nv)) (i : Fin φ.nv) :
    (net φ).pulsed g L (Kind.det i).idx =
      (if Line.lit i true ∈ L then {Port.dPos i} else ∅) ∪
        (if Line.lit i false ∈ L then {Port.dNeg i} else ∅) := by
  ext p
  rw [mem_pulsed_iff]
  constructor
  · rintro ⟨hk, act⟩
    have hk := Kind.idx_inj hk
    cases p <;> simp_all [Port.kind, Port.src, srcActive]
  · intro hp
    cases p <;> simp_all [Port.kind, Port.src, srcActive] <;> split_ifs at hp <;> simp_all

/-- A detector of `st a b` fires iff the read holds both literals of its variable. -/
theorem fires_det (a b : ℕ) (L : Lesson (Line φ.nv)) (i : Fin φ.nv) :
    (net φ).fires (st a b) L (Kind.det i).idx =
      decide (Line.lit i true ∈ L ∧ Line.lit i false ∈ L) := by
  rw [fires_eq, pulsed_det]
  simp only [show (net φ).threshold (Kind.det i).idx = 2 from thr_det i]
  by_cases h1 : Line.lit i true ∈ L <;> by_cases h2 : Line.lit i false ∈ L <;>
    simp [h1, h2, st]

theorem fires_wit (a b : ℕ) (L : Lesson (Line φ.nv)) (i : Fin φ.nv) :
    (net φ).fires (st a b) L (Kind.wit i).idx = decide (Line.h ∈ L) := by
  rw [Bool.eq_iff_iff, decide_eq_true_iff, fires_one_iff _ (thr_ne_det (k := .wit i) (by simp))]
  constructor
  · rintro ⟨p, hp, pos⟩
    obtain ⟨hk, act⟩ := mem_pulsed_iff.1 hp
    have hk := Kind.idx_inj hk
    cases p <;> simp_all [Port.kind, Port.src, srcActive, st]
  · intro hh
    exact ⟨.wH i, mem_pulsed_iff.2 ⟨rfl, by simp [Port.src, srcActive, hh]⟩, by simp [st]⟩

/-! ## Explicit responses -/

/-- The response of `X` to an arbitrary read `L`. -/
def afterX (L : Lesson (Line φ.nv)) : State (Port φ)
  | .tH => 1
  | .tGo => if Line.go ∈ L ∧ Line.h ∉ L then 1 else 0
  | .rel => 1
  | .cLit _ _ => 1
  | .cRel j => if Line.go ∈ L ∧ ¬ ∃ k, Line.lit (φ.cl j k).1 (φ.cl j k).2 ∈ L then 1 else 0
  | .dPos _ => 1
  | .dNeg _ => 1
  | .wH _ => 1
  | .wD i => if Line.lit i true ∈ L ∧ Line.lit i false ∈ L ∧ Line.h ∉ L then 1 else 0

theorem stepX (L : Lesson (Line φ.nv)) : (net φ).step (X φ) L = afterX L := by
  funext p
  cases p <;>
    simp [step_eq, X, st, afterX, Port.src, Port.kind, srcActive, fires_tgt, fires_rel,
      fires_cl, fires_det, fires_wit, and_assoc]

theorem stepY (L : Lesson (Line φ.nv)) (hL : Line.h ∈ L)
    (hc : Line.go ∈ L → ∀ j, ∃ k, Line.lit (φ.cl j k).1 (φ.cl j k).2 ∈ L) :
    (net φ).step (Y φ) L = Y φ := by
  funext p
  cases p <;>
    simp [step_eq, Y, st, Port.src, Port.kind, srcActive, fires_tgt, fires_rel,
      fires_cl, fires_det, fires_wit, hL]
  exact fun hg => hc hg _

theorem step_zero (L : Lesson (Line φ.nv)) (p : Port φ) :
    (net φ).step (fun _ => 0) L p = if srcActive (fun _ => false) L p.src = true then 1 else 0 := by
  rw [step_eq]
  have hz : (net φ).fires (fun _ => 0) L = fun _ => false :=
    funext (fires_zero _ thr_pos L)
  simp only [hz]
  simp

theorem step_zero_A : (net φ).step (fun _ => 0) (lessonA φ) = st 0 0 := by
  funext p; cases p <;> simp [step_zero, st, Port.src, srcActive, lessonA]

theorem step_zero_B : (net φ).step (fun _ => 0) (lessonB φ) = Y φ := by
  funext p; cases p <;> simp [step_zero, Y, st, Port.src, srcActive, lessonB]

theorem step_st00 (L : Lesson (Line φ.nv)) (hL : Line.h ∈ L) :
    (net φ).step (st 0 0) L = if Line.go ∈ L then X φ else st 0 0 := by
  funext p
  by_cases hg : Line.go ∈ L <;>
  cases p <;>
    simp [step_eq, X, st, Port.src, Port.kind, srcActive, fires_tgt, fires_rel,
      fires_cl, fires_det, fires_wit, hL, hg]

theorem h_mem_A : Line.h ∈ lessonA φ := by simp [lessonA]
theorem h_mem_B : Line.h ∈ lessonB φ := by simp [lessonB]
theorem go_not_mem_A : Line.go ∉ lessonA φ := by simp [lessonA]
theorem go_mem_B : Line.go ∈ lessonB φ := by simp [lessonB]

/-! ## 1. Honest finals -/

theorem X_reach : (net φ).Reach (curr φ) (X φ) := by
  have h1 := Reach.step (N := net φ) (Reach.zero) (show lessonA φ ∈ curr φ by simp [curr])
  have h2 := Reach.step h1 (show lessonB φ ∈ curr φ by simp [curr])
  rwa [step_zero_A, step_st00 _ h_mem_B, ite_eq_left go_mem_B] at h2

theorem Y_reach : (net φ).Reach (curr φ) (Y φ) := by
  have h1 := Reach.step (N := net φ) (Reach.zero) (show lessonB φ ∈ curr φ by simp [curr])
  rwa [step_zero_B] at h1

theorem X_final : (net φ).Final (curr φ) (X φ) := by
  intro L hL
  simp only [curr, mem_insert, mem_singleton] at hL
  rw [stepX]
  rcases hL with rfl | rfl <;> funext p <;> cases p <;>
    simp [afterX, X, st, lessonA, lessonB]

theorem Y_final : (net φ).Final (curr φ) (Y φ) := by
  intro L hL
  simp only [curr, mem_insert, mem_singleton] at hL
  rcases hL with rfl | rfl
  · exact stepY _ h_mem_A (fun hg => absurd hg go_not_mem_A)
  · exact stepY _ h_mem_B (fun _ _ => ⟨0, by simp [lessonB]⟩)

/-- `X` and `Y` differ exactly at the target's `go` port. -/
theorem X_ne_Y_iff (p : Port φ) : X φ p ≠ Y φ p ↔ p = .tGo := by
  cases p <;> simp [X, Y, st]

/-- The reachable states of the honest curriculum are `0`, `st 0 0` (after `A`), `X`, `Y`. -/
theorem reach_iff (g : State (Port φ)) :
    (net φ).Reach (curr φ) g ↔ g = (fun _ => 0) ∨ g = st 0 0 ∨ g = X φ ∨ g = Y φ := by
  constructor
  · intro h
    induction h with
    | zero => exact Or.inl rfl
    | @step g L _ hL ih =>
      simp only [curr, mem_insert, mem_singleton] at hL
      rcases ih with rfl | rfl | rfl | rfl <;> rcases hL with rfl | rfl
      · exact Or.inr (Or.inl step_zero_A)
      · exact Or.inr (Or.inr (Or.inr step_zero_B))
      · rw [step_st00 _ h_mem_A, ite_eq_right go_not_mem_A]; exact Or.inr (Or.inl rfl)
      · rw [step_st00 _ h_mem_B, ite_eq_left go_mem_B]; exact Or.inr (Or.inr (Or.inl rfl))
      · rw [X_final _ (by simp [curr])]; exact Or.inr (Or.inr (Or.inl rfl))
      · rw [X_final _ (by simp [curr])]; exact Or.inr (Or.inr (Or.inl rfl))
      · rw [Y_final _ (by simp [curr])]; exact Or.inr (Or.inr (Or.inr rfl))
      · rw [Y_final _ (by simp [curr])]; exact Or.inr (Or.inr (Or.inr rfl))
  · rintro (rfl | rfl | rfl | rfl)
    · exact Reach.zero
    · have h1 := Reach.step (N := net φ) (Reach.zero) (show lessonA φ ∈ curr φ by simp [curr])
      rwa [step_zero_A] at h1
    · exact X_reach
    · exact Y_reach

/-- The reachable finals of the honest curriculum are exactly `X` and `Y`. -/
theorem finals_iff (g : State (Port φ)) :
    (net φ).Reach (curr φ) g ∧ (net φ).Final (curr φ) g ↔ g = X φ ∨ g = Y φ := by
  constructor
  · rintro ⟨hr, hf⟩
    rcases (reach_iff g).1 hr with rfl | rfl | h | h
    · have := congrFun (hf _ (show lessonA φ ∈ curr φ by simp [curr])) .tH
      rw [step_zero_A] at this; simp [st] at this
    · have := congrFun (hf _ (show lessonB φ ∈ curr φ by simp [curr])) .rel
      rw [step_st00 _ h_mem_B, ite_eq_left go_mem_B] at this; simp [X, st] at this
    · exact Or.inl h
    · exact Or.inr h
  · rintro (rfl | rfl)
    · exact ⟨X_reach, X_final⟩
    · exact ⟨Y_reach, Y_final⟩

/-! ## 2. Key works -/

/-- The read of an assignment: `go` and the true literals. -/
def key (a : Fin φ.nv → Bool) : Lesson (Line φ.nv) :=
  insert .go (univ.image fun i => Line.lit i (a i))

theorem mem_key_lit {a : Fin φ.nv → Bool} {i : Fin φ.nv} {b : Bool} :
    Line.lit i b ∈ key a ↔ a i = b := by
  simp [key, eq_comm]

theorem h_not_mem_key (a : Fin φ.nv → Bool) : Line.h ∉ key a := by simp [key]
theorem go_mem_key (a : Fin φ.nv → Bool) : Line.go ∈ key a := by simp [key]

/-- A read that writes exactly the target's `go` port. -/
def Opens (φ : CNF) (L : Lesson (Line φ.nv)) : Prop :=
  Line.go ∈ L ∧ Line.h ∉ L ∧ (∀ i, ¬ (Line.lit i true ∈ L ∧ Line.lit i false ∈ L)) ∧
    ∀ j, ∃ k, Line.lit (φ.cl j k).1 (φ.cl j k).2 ∈ L

theorem stepX_eq_Y_iff (L : Lesson (Line φ.nv)) : (net φ).step (X φ) L = Y φ ↔ Opens φ L := by
  rw [stepX]
  constructor
  · intro e
    have e1 := congrFun e .tGo
    simp only [afterX, Y, st] at e1
    split_ifs at e1 with c1
    refine ⟨c1.1, c1.2, fun i hi => ?_, fun j => ?_⟩
    · have e2 := congrFun e (.wD i)
      simp [afterX, Y, st, hi.1, hi.2, c1.2] at e2
    · have e3 := congrFun e (.cRel j)
      simp only [afterX, Y, st] at e3
      split_ifs at e3 with c3
      by_contra hc
      exact c3 ⟨c1.1, hc⟩
  · rintro ⟨hg, hh, hp, hc⟩
    funext p
    cases p <;> simp [afterX, Y, st, hg, hh, hc]
    all_goals exact fun h1 h2 => hp _ ⟨h1, h2⟩

theorem key_works {a : Fin φ.nv → Bool} (ha : φ.Sat a) : (net φ).step (X φ) (key a) = Y φ := by
  rw [stepX_eq_Y_iff]
  refine ⟨go_mem_key a, h_not_mem_key a, fun i hi => ?_, fun j => ?_⟩
  · have h1 := mem_key_lit.1 hi.1
    have h2 := mem_key_lit.1 hi.2
    rw [h1] at h2; exact Bool.noConfusion h2
  · obtain ⟨k, hk⟩ := ha j
    exact ⟨k, mem_key_lit.2 hk⟩

/-! ## 3. Only keys work -/

theorem only_keys {L : Lesson (Line φ.nv)} (e : (net φ).step (X φ) L = Y φ) :
    Line.go ∈ L ∧ Line.h ∉ L ∧ (∀ i, ¬ (Line.lit i true ∈ L ∧ Line.lit i false ∈ L)) ∧
      ∀ j, ∃ k, Line.lit (φ.cl j k).1 (φ.cl j k).2 ∈ L :=
  (stepX_eq_Y_iff L).1 e

/-- The literals of a working read extend to a satisfying assignment. -/
theorem only_keys_sat {L : Lesson (Line φ.nv)} (e : (net φ).step (X φ) L = Y φ) :
    ∃ a : Fin φ.nv → Bool, φ.Sat a ∧ ∀ i b, Line.lit i b ∈ L → a i = b := by
  obtain ⟨-, -, hp, hc⟩ := only_keys e
  refine ⟨fun i => decide (Line.lit i true ∈ L), ?_, ?_⟩
  · intro j
    obtain ⟨k, hk⟩ := hc j
    refine ⟨k, ?_⟩
    cases hb : (φ.cl j k).2
    · rw [hb] at hk
      simp only [decide_eq_false_iff_not]
      exact fun ht => hp _ ⟨ht, hk⟩
    · rw [hb] at hk
      simpa using hk
  · intro i b hi
    cases b
    · simp only [decide_eq_false_iff_not]
      exact fun ht => hp _ ⟨ht, hi⟩
    · simpa using hi

/-! ## 4. One shot / tamper evidence -/

/-- Running a sequence of reads. -/
def run (g : State (Port φ)) (Ls : List (Lesson (Line φ.nv))) : State (Port φ) :=
  Ls.foldl (net φ).step g

theorem run_ge (g : State (Port φ)) (Ls : List (Lesson (Line φ.nv))) (p : Port φ) :
    g p ≤ run g Ls p := by
  induction Ls generalizing g with
  | nil => exact le_rfl
  | cons L Ls ih => exact le_trans (step_ge g L p) (ih _)

/-- A port above its value in `W` certifies that `W` is never reached again. -/
theorem run_ne_of_lt {g W : State (Port φ)} {p : Port φ} (h : W p < g p)
    (Ls : List (Lesson (Line φ.nv))) : run g Ls ≠ W := by
  intro e
  have := run_ge g Ls p
  rw [e] at this
  omega

/-- A read that moves `X` but not to `Y` raises a witness bit (a clause-relay port or a
contradiction-witness detector port) above its value in `Y`. -/
theorem tamper {L : Lesson (Line φ.nv)} (hX : (net φ).step (X φ) L ≠ X φ)
    (hY : (net φ).step (X φ) L ≠ Y φ) :
    ∃ p, ((∃ j, p = .cRel j) ∨ (∃ i, p = .wD i)) ∧ Y φ p < (net φ).step (X φ) L p := by
  rw [stepX] at *
  by_contra H
  push Not at H
  have hc : ∀ j, ¬ (Line.go ∈ L ∧ ¬ ∃ k, Line.lit (φ.cl j k).1 (φ.cl j k).2 ∈ L) := by
    intro j hj
    have := H (.cRel j) (Or.inl ⟨j, rfl⟩)
    simp only [afterX, Y, st, ite_eq_left hj] at this
    omega
  have hd : ∀ i, ¬ (Line.lit i true ∈ L ∧ Line.lit i false ∈ L ∧ Line.h ∉ L) := by
    intro i hi
    have := H (.wD i) (Or.inr ⟨i, rfl⟩)
    simp only [afterX, Y, st, ite_eq_left hi] at this
    omega
  by_cases ht : Line.go ∈ L ∧ Line.h ∉ L
  · apply hY
    funext p
    cases p <;> simp only [afterX, Y, st, ite_eq_left ht] <;> rw [ite_eq_right] <;> first | exact hc _ | exact hd _
  · apply hX
    funext p
    cases p <;> simp only [afterX, X, st, ite_eq_right ht] <;> rw [ite_eq_right] <;> first | exact hc _ | exact hd _

/-- Tamper evidence: after a failed read, neither `Y` nor `X` is ever reached again. -/
theorem tamper_forever {L : Lesson (Line φ.nv)} (hX : (net φ).step (X φ) L ≠ X φ)
    (hY : (net φ).step (X φ) L ≠ Y φ) (Ls : List (Lesson (Line φ.nv))) :
    run ((net φ).step (X φ) L) Ls ≠ Y φ ∧ run ((net φ).step (X φ) L) Ls ≠ X φ := by
  obtain ⟨p, -, hp⟩ := tamper hX hY
  refine ⟨run_ne_of_lt hp Ls, ?_⟩
  have : X φ p ≤ Y φ p := by simp [X, Y, st]; cases p <;> simp
  exact run_ne_of_lt (lt_of_le_of_lt this hp) Ls

/-! ## 5. Corollaries -/

/-- A lie (`X ↦ Y` in one read) exists iff `φ` is satisfiable. -/
theorem lie_iff_sat : (∃ L, (net φ).step (X φ) L = Y φ) ↔ ∃ a, φ.Sat a := by
  constructor
  · rintro ⟨L, e⟩
    obtain ⟨a, ha, -⟩ := only_keys_sat e
    exact ⟨a, ha⟩
  · rintro ⟨a, ha⟩
    exact ⟨key a, key_works ha⟩

/-- The honest `X` stays reachable after a read only if the read wrote nothing. -/
theorem recover_X_iff (L : Lesson (Line φ.nv)) :
    (∃ Ls, run ((net φ).step (X φ) L) Ls = X φ) ↔ (net φ).step (X φ) L = X φ := by
  constructor
  · rintro ⟨Ls, e⟩
    by_contra ne
    obtain ⟨p, hp⟩ : ∃ p, (net φ).step (X φ) L p ≠ X φ p := by
      by_contra H; push Not at H; exact ne (funext H)
    exact run_ne_of_lt (lt_of_le_of_ne (step_ge _ _ p) (Ne.symm hp)) Ls e
  · intro e; exact ⟨[], e⟩

/-- `Y` stays reachable after a read only if the read wrote nothing or was a key. -/
theorem reach_Y_after (L : Lesson (Line φ.nv))
    (h : ∃ Ls, run ((net φ).step (X φ) L) Ls = Y φ) :
    (net φ).step (X φ) L = X φ ∨ Opens φ L := by
  by_contra H
  push Not at H
  obtain ⟨hX, hO⟩ := H
  obtain ⟨Ls, e⟩ := h
  exact (tamper_forever hX (fun e' => hO ((stepX_eq_Y_iff L).1 e')) Ls).1 e

end OrderKey
end OrderNecessity
