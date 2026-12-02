# Appendix B. The network and its timing (DRAFT)

Part of the campaign-v7 draft preregistration (`PREDICTION.md`).

## B.1 Function and topology

y = ((a ⊕ b) ∧ c) ∨ d, imposed topology **XOR3 → AND → OR**:
- **XOR3**: the v6 three-layer XOR block with its inverter front end, on inputs a and b, unchanged from campaign v6
  except where B.2 says;
- **AND**: a both cell taking XOR3's output and c;
- **OR**: an either cell taking AND's output and d;
- **delay cells**: copy cells carrying c to the AND layer and d to the OR layer, so that every input of a layer
  arrives in that layer's slot.

The depth is ⟨P-6: number of R-cell layers, expected 5⟩. The exact schematic, cell count by gate type, the router's
schedule and every slot timing are fixed in the deck before the freeze; this appendix will carry the deck's SHA-256
⟨P-7⟩. Every trainable cell, delay cells included, is calibrated and trimmed (Appendix A).

## B.2 Training and test

- Training as in v6 (lessons per layer, fixed schedule) ⟨P-8: lesson schedule of the five-layer network⟩.
- **Tests: all 16 input patterns** (a, b, c, d) ∈ {0,1}⁴, exhaustively, in a fixed order ⟨P-9⟩.

## B.3 Arrival windows

- Arrival dates are recorded **at every layer boundary** for every read, so that a wrong word can be told from a late
  one.
- **The windows.** Either a timing condition derived and proved before the freeze, which then fixes each boundary's
  window per instance from stage D; or, failing that, **one admitted window per boundary**, like v6's A.2–A.3 (a
  margin rule and sealed ranges with a guard), fixed before the draw ⟨P-10: windows or the derived condition⟩.
- An arrival outside its window makes the run **not hold** for that arm (C.1). Unlike v6, it is not "premise violated,
  not counted": it is a failure, named with its boundary.

## B.4 Design-point validation (prerequisite, not done)

Before the freeze: the deck at the family design point, its inverter gate, its noiseless run on development seeds,
the margin and arrival checks at each boundary, the zero-noise identity (v6 A.11) on this deck, and the cost per run.
None of this is done yet.

## B.5 Reference group

[OPEN D-1]: whether XOR3 alone, with the same controller and two arms, is kept as a reference group (it would
separate a failure of the trim from a failure of the composition, at the cost of compute and of a second claim to
state).
