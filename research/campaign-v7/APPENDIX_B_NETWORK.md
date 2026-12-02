# Appendix B. The network and its timing (DRAFT)

Part of the campaign-v7 draft preregistration (`PREDICTION.md`).

## B.1 Function and topology

y = ((((a ⊕ b) ∧ c) ∨ d) ∧ e) ∨ f, imposed topology **XOR3 → AND → OR → AND → OR**, six inputs, **seven R-cell
layers**:
- **XOR3** (layers 1–3): the v6 three-layer XOR block with its inverter front end, on inputs a and b, unchanged from
  campaign v6 except where B.2 says;
- **AND** (layer 4): a both cell taking XOR3's output and c;
- **OR** (layer 5): an either cell taking the previous output and d;
- **AND** (layer 6): a both cell taking the previous output and e;
- **OR** (layer 7): an either cell taking the previous output and f;
- **copy chains**: the later inputs c, d, e and f reach their layers through chains of copy cells, so that every input of a layer arrives in that layer's slot. Every signal passes through real cells; the
  router injects no signal directly into a deep layer. Every copy cell is a trainable cell, calibrated, trimmed and
  predicted like the others.

**Cell count** ⟨P-28: expected 26 R cells — 4 both, 3 either, 19 copy — from the deep-network design study⟩.
**Inverters**: only those of a and b (the XOR3 front end) count for eligibility; any other inverter present in the
deck is reported separately and not counted. The depth is seven R-cell layers ⟨P-6: confirmed by the design study⟩.
The exact schematic, the router's schedule and every slot timing are fixed in the deck before the freeze; this
appendix will carry the deck's SHA-256 ⟨P-7⟩.

## B.2 Training and test

- Training as in v6 (lessons per layer, fixed schedule) ⟨P-8: lesson schedule of the seven-layer network⟩.
- **Tests: all 64 input patterns** (a, b, c, d, e, f) ∈ {0,1}⁶, exhaustively, in a fixed order ⟨P-9⟩.

## B.3 Arrival windows

- Arrival dates are recorded **at every layer boundary** for every read, so that a wrong word can be told from a late
  one.
- **The windows.** Either a timing condition derived and proved before the freeze, which then fixes each boundary's
  window per instance from stage D; or, failing that, **one admitted window per boundary**, like v6's A.2–A.3 (a
  margin rule and sealed ranges with a guard), fixed before the freeze ⟨P-10: windows or the derived condition⟩.
- An arrival outside its window makes the run **not hold** for that arm (C.1). Unlike v6, it is not "premise violated,
  not counted": it is a failure, named with its boundary.

## B.4 Design-point validation (prerequisite, not done)

Before the freeze: the deck at the family design point, its inverter gate, its noiseless run on development seeds,
the margin and arrival checks at each boundary, and the cost per run. The zero-noise identity (v6 A.11) on this deck
runs in the rehearsal. None of this is done yet.

## B.5 No reference group

XOR3 alone is not run as a reference group (decided). A failure is located by the arrival dates at every layer
boundary and by the per-cell records, not by a separate group.
