# Who can rewrite a learner's past: exploration

Development, not preregistered. This builds on `research/order-necessity/`, in the same idealised guarded-cell model:
cells learn forward only, write only while silent, and stop on success. Only the parts marked "Lean" are
machine-checked; the rest are paper arguments and exhaustive checks.

## Question

Before learning, can one compute how far the history of a learning circuit can be rewritten after learning, and by
whom? The aim is a construction for each possible lie and a proof for each protected testimony.

- **The adversary.** A holder who can only teach: after the fact, it presents any subset of the lines it controls,
  as many times as it likes. It cannot write ports directly.
- **A lie.** A teaching sequence that turns the final X of the true history into the final Y of another honest
  history. Since gains only rise, every lie stays inside the box [X, Y].

## Results

- **Single cell, line control.** A lie exists iff X ≤ Y and every port with X_p < Y_p is on a controlled line.
  Checked exhaustively, with 0 mismatches.
  - For a nested pair S ⊂ T, "S first" is protected: the certificate is a port of T∖S that is virgin under S-first.
  - "T first" can be faked by presenting T∖S ⌈θ/|T|⌉ times.
- **The race.** If the holder controls A's line, a lie can be constructed. If it controls only B's line, no lie
  exists, because R's A port is locked.
- **One-bit lies, without saturation.** The legal reads are closed under union, so the largest one exists, and a
  pruning fixpoint decides in polynomial time. Checked on 144,581 instances with 0 mismatches.
- **One-bit lies, with saturation.** Deciding is NP-complete. Three honest reductions are given; in each, two finals of a
  two-lesson curriculum differ in one bit:
  - **3-SAT with contradiction detectors** (`red.py`): 600 runs, 0 mismatches.
  - **Vertex cover** (`vc.py`): every labelled graph on 2–5 vertices with every k < n, 5,404 pairs, 0 mismatches.
  - **3-SAT with local saturation slack at most 1** (`slack.py`): 400 formulas, 0 mismatches. With 2-literal clauses
    the same gadget gives 2-SAT, which is polynomial.
- **What makes it hard.** The difficulty of forging lives in the silent witnesses: cells that recorded nothing
  different between the two histories, but that a lie must keep unchanged. A witness protects history precisely
  because it recorded nothing.
  - Without saturation, the witnesses impose only union-closed constraints.
  - Saturation lets a cell tolerate each part of a combination yet forbid the whole ("not both", "at most k").
  - The witness constraints are tractable after renaming when they are renamable-Horn or 2-CNF. The hard core is
    cardinality constraints and genuine 3-clauses.
- **Multi-bit lies.** These are NP-hard even without saturation, through exact counts, between arbitrary endpoints.
  The honest-endpoint version is open.

## The owner-amendable record (Lean: `research/order-necessity/Lean/OrderKey.lean`)

For every 3-CNF formula φ, a cap-1 network is built from φ. Its honest curriculum is A = h + all literals and
B = A + go. These theorems are proved for all φ, with no `sorry`:

- `finals_iff`: the only reachable finals are X (A first) and Y (B first). `X_ne_Y_iff`: they differ only at the
  target's go port.
- `key_works`: for every satisfying assignment, its single read turns X into Y exactly.
- `stepX_eq_Y_iff` and `only_keys_sat`: only such reads do.
- `tamper` and `tamper_forever`: every other read that writes leaves a witness port above Y, so neither Y nor X is ever
  reachable again.
- `lie_iff_sat`: a lie exists iff φ is satisfiable.

So the owner, who holds a satisfying assignment, can amend the record once and leave no trace. Any other attempt
destroys the possibility of amending it and leaves permanent evidence.

## Open

- **Free probes.** Reads that write nothing leave no evidence. Do they leak the key through firing patterns?
- **Average-case hardness** of planted instances, and offline attacks by a holder who knows the wiring.
- **Transistor level.** A real saturation cap in the SKY130 cell. Detecting a clone, i.e. a copy with a different
  mismatch draw living the same history, with the learning-cost readout.
- **Prior art to confront.** Attempt-limited, tamper-evident locks and physically unclonable functions. Here the
  attempt limit is the learning law itself.

## Files

`red.py`, `vc.py` and `slack.py` reproduce the three reductions. Each enumerates honest finals and adversary reads
exhaustively.
