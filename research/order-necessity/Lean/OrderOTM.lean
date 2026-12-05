import OrderNecessity
import Mathlib.Tactic.DeriveFintype
import Mathlib.Data.Fintype.Sigma
import Mathlib.Data.Fintype.Sum
import Mathlib.Data.Fintype.Prod

/-! # A one-time memory made of learning

On the unchanged model `OrderNecessity.Net`, for every key length `m` and every cap `C ≥ 1`,
we build a network `net m C` holding two keys `k₀, k₁ : Fin m → Bool`, read through two
external lines (`false`, `true`). Reading line `b` means presenting the lesson `{b}`.

Cells (topological order): an "any read" cell `E` (lines `false`, `true`; `θ = 1`); a
"both lines" cell `B` (same lines, gains at the cap, `θ = C + 1`); per key bit two key
cells `K b i r` in dual rail (port from `E`, `θ = 1`, rail `r` holds `1` iff `kᵦ(i) = r`);
an AND gate `G b i` (ports from `K b i true`, line `b`, and `B`; gains at the cap;
`θ = C + 1`); and the exposed output `O b i` (ports from `G b i` and `B`; gains at the cap;
`θ = 1`).

* `step_init`: any non-empty read sends every key state to the same state `erased`:
  every key cell is in error on its first read, learns, and reaches `1`. Both keys are gone.
* `erased_step`: `erased` never changes again.
* `balanced`: on that first read exactly one rail of each bit writes, whatever the keys.
* `honest`: reading line `b` from a fresh token, output `O b i` fires iff `kᵦ(i)`.
* `obs`: the exposed view of a read, the pulsed set of every output cell and its gain sum
  (so the analog margin, not only the firing bit).
* `one_time`: for every finite sequence of reads, the sequence of exposed views is
  the same for any two key pairs that agree on the key named by the first non-empty read
  (`revealed`). If that read presents both lines, or no read is non-empty, the views do not
  depend on the keys at all.

The capped cells never record what they see: a port at the cap is not written. This is the
saturation sink of `research/history-rewrite/EXPLORATION.md`. -/
namespace OrderNecessity
namespace OrderOTM

open Finset Net

/-- Cell kinds. -/
inductive Kind (m : ℕ) where
  | e
  | bb
  | k (b : Bool) (i : Fin m) (r : Bool)
  | g (b : Bool) (i : Fin m)
  | o (b : Bool) (i : Fin m)

/-- Number of cells. -/
def size (m : ℕ) : ℕ := 2 + 8 * m

/-- `0` or `1`. -/
def bit (b : Bool) : ℕ := if b then 1 else 0

theorem bit_le (b : Bool) : bit b ≤ 1 := by cases b <;> simp [bit]

variable {m : ℕ}

/-- Topological index: `E` 0, `B` 1, key cells `2 + 4i + 2b + r`, gates `2 + 4m + 2i + b`,
outputs `2 + 6m + 2i + b`. -/
def Kind.idx : Kind m → Fin (size m)
  | .e => ⟨0, by unfold size; omega⟩
  | .bb => ⟨1, by unfold size; omega⟩
  | .k b i r => ⟨2 + 4 * i.val + 2 * bit b + bit r, by
      have := i.isLt; have := bit_le b; have := bit_le r; unfold size; omega⟩
  | .g b i => ⟨2 + 4 * m + 2 * i.val + bit b, by
      have := i.isLt; have := bit_le b; unfold size; omega⟩
  | .o b i => ⟨2 + 6 * m + 2 * i.val + bit b, by
      have := i.isLt; have := bit_le b; unfold size; omega⟩

theorem bit_inj {a b : Bool} (h : bit a = bit b) : a = b := by
  cases a <;> cases b <;> simp_all [bit]

theorem Kind.idx_inj {a b : Kind m} (e : a.idx = b.idx) : a = b := by
  cases a <;> cases b <;> simp only [Kind.idx, Fin.mk.injEq, bit, Kind.k.injEq, Kind.g.injEq,
    Kind.o.injEq, reduceCtorEq] at e ⊢ <;> split_ifs at e <;> simp_all [Fin.ext_iff] <;> omega

/-- Ports. -/
inductive Port (m : ℕ) where
  | eL (l : Bool)
  | bL (l : Bool)
  | kE (b : Bool) (i : Fin m) (r : Bool)
  | gK (b : Bool) (i : Fin m)
  | gR (b : Bool) (i : Fin m)
  | gB (b : Bool) (i : Fin m)
  | oG (b : Bool) (i : Fin m)
  | oB (b : Bool) (i : Fin m)
  deriving DecidableEq, Fintype

def Port.kind : Port m → Kind m
  | .eL _ => .e
  | .bL _ => .bb
  | .kE b i r => .k b i r
  | .gK b i => .g b i
  | .gR b i => .g b i
  | .gB b i => .g b i
  | .oG b i => .o b i
  | .oB b i => .o b i

def Port.src : Port m → Source (size m) Bool
  | .eL l => .line l
  | .bL l => .line l
  | .kE _ _ _ => .cell Kind.e.idx
  | .gK b i => .cell (Kind.k b i true).idx
  | .gR b _ => .line b
  | .gB _ _ => .cell Kind.bb.idx
  | .oG b i => .cell (Kind.g b i).idx
  | .oB _ _ => .cell Kind.bb.idx

/-- Thresholds in write units: `C + 1` on `B` and on the gates, `1` elsewhere. -/
def thr (m C : ℕ) (c : Fin (size m)) : ℕ :=
  if c.val = 1 ∨ (2 + 4 * m ≤ c.val ∧ c.val < 2 + 6 * m) then C + 1 else 1

theorem thr_bb (C : ℕ) : thr m C (Kind.bb : Kind m).idx = C + 1 := by
  simp [thr, Kind.idx]

theorem thr_g (C : ℕ) (b : Bool) (i : Fin m) : thr m C (Kind.g b i).idx = C + 1 := by
  unfold thr Kind.idx; have := i.isLt; have := bit_le b
  split_ifs with h <;> simp only at h <;> first | rfl | omega

theorem thr_e (C : ℕ) : thr m C (Kind.e : Kind m).idx = 1 := by
  simp [thr, Kind.idx]

theorem thr_k (C : ℕ) (b : Bool) (i : Fin m) (r : Bool) : thr m C (Kind.k b i r).idx = 1 := by
  unfold thr Kind.idx; have := i.isLt; have := bit_le b; have := bit_le r
  split_ifs with h <;> simp only at h <;> first | rfl | omega

theorem thr_o (C : ℕ) (b : Bool) (i : Fin m) : thr m C (Kind.o b i).idx = 1 := by
  unfold thr Kind.idx; have := i.isLt; have := bit_le b
  split_ifs with h <;> simp only at h <;> first | rfl | omega

/-- The token network. -/
def net (m C : ℕ) : Net (size m) (Port m) Bool where
  owner p := p.kind.idx
  src := Port.src
  acyclic := by
    intro p u e
    cases p with
    | eL l => simp [Port.src] at e
    | bL l => simp [Port.src] at e
    | kE b i r =>
      simp only [Port.src, Source.cell.injEq] at e; subst e
      simp only [Port.kind, Kind.idx, Fin.mk_lt_mk]; omega
    | gK b i =>
      simp only [Port.src, Source.cell.injEq] at e; subst e
      simp only [Port.kind, Kind.idx, Fin.mk_lt_mk]
      have := i.isLt; have := bit_le b; have := bit_le true; omega
    | gR b i => simp [Port.src] at e
    | gB b i =>
      simp only [Port.src, Source.cell.injEq] at e; subst e
      simp only [Port.kind, Kind.idx, Fin.mk_lt_mk]; omega
    | oG b i =>
      simp only [Port.src, Source.cell.injEq] at e; subst e
      simp only [Port.kind, Kind.idx, Fin.mk_lt_mk]
      have := i.isLt; have := bit_le b; omega
    | oB b i =>
      simp only [Port.src, Source.cell.injEq] at e; subst e
      simp only [Port.kind, Kind.idx, Fin.mk_lt_mk]; omega
  threshold := thr m C
  cap := C

theorem net_threshold (c : Fin (size m)) : (net m C).threshold c = thr m C c := rfl

/-- States of the token: key-cell gains `kv`, every other port at its preset. -/
def st (C : ℕ) (kv : Bool → Fin m → Bool → ℕ) : State (Port m)
  | .eL _ => 1
  | .bL _ => C
  | .kE b i r => kv b i r
  | .gK _ _ => C
  | .gR _ _ => C
  | .gB _ _ => C
  | .oG _ _ => C
  | .oB _ _ => C

/-- A fresh token holding keys `key false`, `key true`, in dual rail. -/
def init (C : ℕ) (key : Bool → Fin m → Bool) : State (Port m) :=
  st C fun b i r => bit (key b i == r)

/-- The token after its first read. -/
def erased (C : ℕ) : State (Port m) := st C fun _ _ _ => 1

variable {C : ℕ}

/-! ## Unfolding the model on the token -/

theorem mem_pulsed_iff {g : State (Port m)} {L : Lesson Bool} {c : Fin (size m)} {p : Port m} :
    p ∈ (net m C).pulsed g L c ↔
      p.kind.idx = c ∧ srcActive ((net m C).fires g L) L p.src = true :=
  (net m C).mem_pulsed

theorem step_eq (g : State (Port m)) (L : Lesson Bool) (p : Port m) :
    (net m C).step g L p =
      if srcActive ((net m C).fires g L) L p.src = true ∧
          (net m C).fires g L p.kind.idx = false ∧ g p < C then g p + 1 else g p := by
  show (if p ∈ (net m C).pulsed g L p.kind.idx ∧ _ ∧ _ then _ else _) = _
  simp only [mem_pulsed_iff, true_and]
  rfl

theorem fires_one_iff {g : State (Port m)} {L : Lesson Bool} {c : Fin (size m)}
    (hθ : (net m C).threshold c = 1) :
    (net m C).fires g L c = true ↔ ∃ p, p ∈ (net m C).pulsed g L c ∧ 0 < g p := by
  rw [fires_iff, hθ]
  constructor
  · rintro ⟨-, hs⟩
    by_contra H
    push Not at H
    have : ∑ p ∈ (net m C).pulsed g L c, g p = 0 :=
      Finset.sum_eq_zero fun p hp => by have := H p hp; omega
    omega
  · rintro ⟨p, hp, pos⟩
    exact ⟨⟨p, hp⟩, le_trans pos (Finset.single_le_sum (fun _ _ => Nat.zero_le _) hp)⟩

/-- `E` fires iff the read is non-empty. -/
theorem fires_e (kv : Bool → Fin m → Bool → ℕ) (L : Lesson Bool) :
    (net m C).fires (st C kv) L Kind.e.idx = decide L.Nonempty := by
  rw [Bool.eq_iff_iff, decide_eq_true_iff, fires_one_iff (thr_e C)]
  constructor
  · rintro ⟨p, hp, -⟩
    obtain ⟨hk, act⟩ := mem_pulsed_iff.1 hp
    have hk := Kind.idx_inj hk
    cases p with
    | eL l => exact ⟨l, by simpa [Port.src, srcActive] using act⟩
    | _ => simp [Port.kind] at hk
  · rintro ⟨l, hl⟩
    exact ⟨.eL l, mem_pulsed_iff.2 ⟨rfl, by simp [Port.src, srcActive, hl]⟩, by simp [st]⟩

theorem pulsed_bb (g : State (Port m)) (L : Lesson Bool) :
    (net m C).pulsed g L Kind.bb.idx =
      (if true ∈ L then {Port.bL true} else ∅) ∪ (if false ∈ L then {Port.bL false} else ∅) := by
  ext p
  rw [mem_pulsed_iff]
  constructor
  · rintro ⟨hk, act⟩
    have hk := Kind.idx_inj hk
    cases p with
    | bL l => cases l <;> simp_all [Port.src, srcActive]
    | _ => simp [Port.kind] at hk
  · intro hp
    rcases Finset.mem_union.1 hp with hp | hp <;> split_ifs at hp with hl <;> simp at hp <;>
      subst hp <;> exact ⟨rfl, by simp [Port.src, srcActive, hl]⟩

/-- `B` fires iff the read presents both lines. -/
theorem fires_bb (hC : 1 ≤ C) (kv : Bool → Fin m → Bool → ℕ) (L : Lesson Bool) :
    (net m C).fires (st C kv) L Kind.bb.idx = decide (true ∈ L ∧ false ∈ L) := by
  rw [fires_eq, pulsed_bb, net_threshold, thr_bb]
  by_cases h1 : true ∈ L <;> by_cases h2 : false ∈ L <;> simp [h1, h2, st, hC]

/-- A key cell fires iff the read is non-empty and its gain is positive. -/
theorem fires_k (kv : Bool → Fin m → Bool → ℕ) (L : Lesson Bool) (b : Bool) (i : Fin m)
    (r : Bool) :
    (net m C).fires (st C kv) L (Kind.k b i r).idx = decide (L.Nonempty ∧ 0 < kv b i r) := by
  rw [Bool.eq_iff_iff, decide_eq_true_iff, fires_one_iff (thr_k C b i r)]
  constructor
  · rintro ⟨p, hp, pos⟩
    obtain ⟨hk, act⟩ := mem_pulsed_iff.1 hp
    have hk := Kind.idx_inj hk
    cases p with
    | kE b' i' r' =>
      simp only [Port.kind, Kind.k.injEq] at hk
      obtain ⟨rfl, rfl, rfl⟩ := hk
      simp only [Port.src, srcActive, fires_e, decide_eq_true_iff] at act
      exact ⟨act, by simpa [st] using pos⟩
    | _ => simp [Port.kind] at hk
  · rintro ⟨ne, pos⟩
    exact ⟨.kE b i r, mem_pulsed_iff.2 ⟨rfl, by simp [Port.src, srcActive, fires_e, ne]⟩,
      by simpa [st] using pos⟩

theorem pulsed_g (kv : Bool → Fin m → Bool → ℕ) (L : Lesson Bool) (b : Bool) (i : Fin m) :
    (net m C).pulsed (st C kv) L (Kind.g b i).idx =
      ((if (net m C).fires (st C kv) L (Kind.k b i true).idx = true then {Port.gK b i} else ∅) ∪
        (if b ∈ L then {Port.gR b i} else ∅)) ∪
        (if (net m C).fires (st C kv) L Kind.bb.idx = true then {Port.gB b i} else ∅) := by
  ext p
  rw [mem_pulsed_iff]
  constructor
  · rintro ⟨hk, act⟩
    have hk := Kind.idx_inj hk
    cases p with
    | gK b' i' => simp only [Port.kind, Kind.g.injEq] at hk; obtain ⟨rfl, rfl⟩ := hk; simp_all [Port.src, srcActive]
    | gR b' i' => simp only [Port.kind, Kind.g.injEq] at hk; obtain ⟨rfl, rfl⟩ := hk; simp_all [Port.src, srcActive]
    | gB b' i' => simp only [Port.kind, Kind.g.injEq] at hk; obtain ⟨rfl, rfl⟩ := hk; simp_all [Port.src, srcActive]
    | _ => simp [Port.kind] at hk
  · intro hp
    cases p <;> simp only [mem_union] at hp <;> split_ifs at hp <;>
      simp_all [Port.kind, Port.src, srcActive]

/-- A gate fires iff two of its three inputs are active (each at the cap, `θ = C + 1`). -/
theorem fires_g (hC : 1 ≤ C) (kv : Bool → Fin m → Bool → ℕ) (L : Lesson Bool) (b : Bool)
    (i : Fin m) :
    (net m C).fires (st C kv) L (Kind.g b i).idx =
      let kf := (net m C).fires (st C kv) L (Kind.k b i true).idx = true
      let bf := (net m C).fires (st C kv) L Kind.bb.idx = true
      decide ((kf ∧ b ∈ L) ∨ (kf ∧ bf) ∨ (b ∈ L ∧ bf)) := by
  rw [fires_eq, pulsed_g]
  rw [net_threshold, thr_g]
  by_cases h1 : (net m C).fires (st C kv) L (Kind.k b i true).idx = true <;>
    by_cases h2 : b ∈ L <;>
    by_cases h3 : (net m C).fires (st C kv) L Kind.bb.idx = true <;>
    simp [h1, h2, h3, st] <;> omega

theorem pulsed_o (g : State (Port m)) (L : Lesson Bool) (b : Bool) (i : Fin m) :
    (net m C).pulsed g L (Kind.o b i).idx =
      (if (net m C).fires g L (Kind.g b i).idx = true then {Port.oG b i} else ∅) ∪
        (if (net m C).fires g L Kind.bb.idx = true then {Port.oB b i} else ∅) := by
  ext p
  rw [mem_pulsed_iff]
  constructor
  · rintro ⟨hk, act⟩
    have hk := Kind.idx_inj hk
    cases p with
    | oG b' i' => simp only [Port.kind, Kind.o.injEq] at hk; obtain ⟨rfl, rfl⟩ := hk; simp_all [Port.src, srcActive]
    | oB b' i' => simp only [Port.kind, Kind.o.injEq] at hk; obtain ⟨rfl, rfl⟩ := hk; simp_all [Port.src, srcActive]
    | _ => simp [Port.kind] at hk
  · intro hp
    cases p <;> simp only [mem_union] at hp <;> split_ifs at hp <;>
      simp_all [Port.kind, Port.src, srcActive]

/-! ## Erasure by learning -/

/-- One read on a token state: every key cell pulsed (non-empty read) and at `0` writes one
dose; nothing else changes (capped ports and firing cells write nothing). -/
theorem step_st (hC : 1 ≤ C) (kv : Bool → Fin m → Bool → ℕ) (L : Lesson Bool) :
    (net m C).step (st C kv) L =
      st C fun b i r => if L.Nonempty ∧ kv b i r = 0 then 1 else kv b i r := by
  funext p
  cases p with
  | eL l =>
    rw [step_eq, ite_eq_right_iff.2]; · rfl
    rintro ⟨act, sil, -⟩
    have hl : l ∈ L := by simpa [Port.src, srcActive] using act
    have ne : L.Nonempty := ⟨l, hl⟩
    simp [Port.kind, fires_e, ne] at sil
  | kE b i r =>
    rw [step_eq]
    have hC0 : C ≠ 0 := by omega
    by_cases ne : L.Nonempty <;> by_cases z : kv b i r = 0 <;>
      simp [st, Port.src, Port.kind, srcActive, fires_e, fires_k, ne, z, hC0]
  | _ => rw [step_eq]; simp [st]

theorem step_init (hC : 1 ≤ C) (key : Bool → Fin m → Bool) {L : Lesson Bool}
    (ne : L.Nonempty) : (net m C).step (init C key) L = erased C := by
  unfold init erased
  rw [step_st hC]
  congr 1
  funext b i r
  cases key b i <;> cases r <;> simp [bit, ne]

theorem step_empty (hC : 1 ≤ C) (kv : Bool → Fin m → Bool → ℕ) :
    (net m C).step (st C kv) ∅ = st C kv := by
  rw [step_st hC]; simp

theorem erased_step (hC : 1 ≤ C) (L : Lesson Bool) : (net m C).step (erased C) L = erased C := by
  unfold erased; rw [step_st hC]; simp

/-- **Dual rail balances the writes.** On the first non-empty read, rail `r` of bit `(b, i)`
writes iff `r ≠ kᵦ(i)`: exactly one rail of each bit writes, whatever the keys. -/
theorem balanced (hC : 1 ≤ C) (key : Bool → Fin m → Bool) {L : Lesson Bool} (ne : L.Nonempty)
    (b : Bool) (i : Fin m) (r : Bool) :
    (net m C).step (init C key) L (.kE b i r) ≠ init C key (.kE b i r) ↔ key b i ≠ r := by
  rw [step_init hC key ne]
  cases h : key b i <;> cases r <;> simp [init, erased, st, bit, h]

/-! ## The exposed view -/

/-- What an observer of the outputs sees on a read: for every output cell, its pulsed set and
the gain sum over it (hence its analog margin and whether it fires). -/
def obs (m C : ℕ) (g : State (Port m)) (L : Lesson Bool) : Bool → Fin m → Finset (Port m) × ℕ :=
  fun b i =>
    let P := (net m C).pulsed g L (Kind.o b i).idx
    (P, ∑ p ∈ P, g p)

/-- The view of a token state is a function of the gate and `B` firings. -/
theorem obs_st (kv : Bool → Fin m → Bool → ℕ) (L : Lesson Bool) (b : Bool) (i : Fin m) :
    obs m C (st C kv) L b i =
      let gf := (net m C).fires (st C kv) L (Kind.g b i).idx = true
      let bf := (net m C).fires (st C kv) L Kind.bb.idx = true
      ((if gf then {Port.oG b i} else ∅) ∪ (if bf then {Port.oB b i} else ∅),
        (if gf then C else 0) + (if bf then C else 0)) := by
  unfold obs
  rw [pulsed_o]
  by_cases h1 : (net m C).fires (st C kv) L (Kind.g b i).idx = true <;>
    by_cases h2 : (net m C).fires (st C kv) L Kind.bb.idx = true <;>
    simp [h1, h2, st]

/-- **Honest read.** Reading line `b` from a fresh token, output `O b i` fires iff `kᵦ(i)`. -/
theorem honest (hC : 1 ≤ C) (key : Bool → Fin m → Bool) (b : Bool) (i : Fin m) :
    (net m C).fires (init C key) {b} (Kind.o b i).idx = key b i := by
  have hb : (net m C).fires (init C key) {b} Kind.bb.idx = false := by
    unfold init; rw [fires_bb hC]; cases b <;> simp
  have hg : (net m C).fires (init C key) {b} (Kind.g b i).idx = key b i := by
    unfold init at hb ⊢
    rw [fires_g hC, fires_k, hb]
    cases h : key b i <;> simp [bit]
  rw [fires_eq, pulsed_o, hg, hb, net_threshold, thr_o]
  cases h : key b i <;> simp [init, st, hC]

/-- On a fresh token, a read of line `b` alone shows only key `b`. -/
theorem obs_single (hC : 1 ≤ C) (key key' : Bool → Fin m → Bool) (b : Bool)
    (h : ∀ i, key b i = key' b i) : obs m C (init C key) {b} = obs m C (init C key') {b} := by
  funext b' i
  unfold init
  rw [obs_st, obs_st]
  simp only [fires_g hC, fires_k, fires_bb hC]
  by_cases hb : b' = b
  · subst hb; simp [h i]
  · have : b' ∉ ({b} : Finset Bool) := by simpa using hb
    simp [this]

/-- A read of both lines shows nothing of either key: `B` forces every gate. -/
theorem obs_both (hC : 1 ≤ C) (key key' : Bool → Fin m → Bool) {L : Lesson Bool}
    (h1 : true ∈ L) (h2 : false ∈ L) : obs m C (init C key) L = obs m C (init C key') L := by
  funext b i
  unfold init
  rw [obs_st, obs_st]
  have : b ∈ L := by cases b <;> assumption
  simp [fires_g hC, fires_bb hC, h1, h2, this]

/-! ## One-time security -/

/-- The views seen along a sequence of reads. -/
def run (m C : ℕ) : State (Port m) → List (Lesson Bool) → List (Bool → Fin m → Finset (Port m) × ℕ)
  | _, [] => []
  | g, L :: Ls => obs m C g L :: run m C ((net m C).step g L) Ls

/-- The key named by the first non-empty read, if that read is a single line. -/
def revealed : List (Lesson Bool) → Option Bool
  | [] => none
  | L :: Ls => if L = ∅ then revealed Ls else if L = {true} then some true
      else if L = {false} then some false else none

/-- **One-time memory.** Along any sequence of reads, the exposed views from two fresh tokens
coincide as soon as their keys agree on the key named by the first non-empty read. In
particular, an observer of the outputs learns at most one of the two keys, and nothing at all
if the first non-empty read presents both lines. After that read the token is `erased`,
whichever keys it held. -/
theorem one_time (hC : 1 ≤ C) (key key' : Bool → Fin m → Bool) (Ls : List (Lesson Bool))
    (h : ∀ b, revealed Ls = some b → ∀ i, key b i = key' b i) :
    run m C (init C key) Ls = run m C (init C key') Ls := by
  induction Ls with
  | nil => rfl
  | cons L Ls ih =>
    by_cases e : L = ∅
    · subst e
      have h' : ∀ b, revealed Ls = some b → ∀ i, key b i = key' b i := by
        intro b hb; exact h b (by simp [revealed, hb])
      have s1 := step_empty (m := m) hC (fun b i r => bit (key b i == r))
      have s2 := step_empty (m := m) hC (fun b i r => bit (key' b i == r))
      have o : obs m C (init C key) ∅ = obs m C (init C key') ∅ := by
        funext b i; unfold init; rw [obs_st, obs_st]
        simp [fires_g hC, fires_k, fires_bb hC]
      simp only [run]
      unfold init at o ih ⊢
      rw [s1, s2, o, ih h']
    · have ne : L.Nonempty := Finset.nonempty_iff_ne_empty.2 e
      have rest : run m C ((net m C).step (init C key) L) Ls =
          run m C ((net m C).step (init C key') L) Ls := by
        rw [step_init hC key ne, step_init hC key' ne]
      simp only [run, rest]
      congr 1
      by_cases ht : true ∈ L <;> by_cases hf : false ∈ L
      · exact obs_both hC key key' ht hf
      · have hL : L = {true} := by
          ext x; cases x <;> simp [ht, hf]
        subst hL
        exact obs_single hC key key' true (h true (by simp [revealed]))
      · have hL : L = {false} := by
          ext x; cases x <;> simp [ht, hf]
        subst hL
        exact obs_single hC key key' false (h false (by simp [revealed]))
      · exact absurd (by obtain ⟨x, hx⟩ := ne; cases x <;> simp_all) e

end OrderOTM
end OrderNecessity
