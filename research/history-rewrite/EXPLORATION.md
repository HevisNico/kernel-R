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

## Trace rigidity (Lean: `OrderRigidity.lean`)

The setting is any net, any cap and any state whose gains are at most the cap. A read that writes nothing makes each
cell fire iff its pulsed set is non-empty and θ ≤ |pulsed|·cap (`fires_of_silentRead`).

So the full firing trace of a non-writing read does not depend on the state (`rigid`). No sequence of non-writing
probes distinguishes two states, even an adaptive one (`traces_eq`, `adaptive_eq`). This strictly generalises Thm A.

## Experiments on the record (discrete model and SKY130; development)

- **Secret in the wiring (v1).** When the record is gated by a formula, any solution opens it. Solvers break planted
  instances instantly, and non-writing probes rebuild the formula if internal firings are observable. Security there
  is physical only.
- **Secret in the lived order (v2).** The design uses a public wiring on a competition graph G and a secret order of
  an honest curriculum. The key is the orientation of G the order induced. Exhaustive checks over 9 graphs up to K4
  (all orders, all reads) show:
  - one key per history;
  - every failed write leaves an attributable witness;
  - non-writing probes are history-independent, as trace rigidity predicts;
  - capacity is at most the number of acyclic orientations of G (one bit per edge for a matching). This bound holds
    under episode semantics, where each lesson is trained to success before the next; interleaving can create more
    finals.
- **Stock SKY130 cell (design F).** The key cells work with the stock 2.7 mV dose and no latch. One theorem: without
  saturation, negation must cost a write. Otherwise go together with every honest key literal is a cheat, checked on
  175 of 175 formulas, including unsatisfiable ones. So each key read leaves a sub-threshold imprint and can be used
  once.
- **Audit of v2: four holes, each shown on a single edge.**
  1. **Fire latency.** It distinguishes clones, but it also leaks the order with no write. The read {h, s, a} has the
     same discrete trace under both orders and a different analog margin.
  2. **An attacker's marks are invisible to any verifier that does not write** (trace rigidity cuts both ways).
     Verification must be destructive.
  3. **Invisible amendment needs cap-1 saturation,** which design F removes. One must choose between invisibility
     and stock cells.
  4. **Latency fingerprints can be trimmed** through the presets.
  
  The coherent fix (history-independent timing cells, clocked outputs, an untrimmable fingerprint) moves towards a
  PUF. Verdict: solid, not revolutionary. What is new is that the key arises from lived order, its capacity is
  predicted from the wiring, it is invisible in behaviour, and wrong attempts are permanent by the learning law.

## A one-time memory made of learning (Lean: `research/order-necessity/Lean/OrderOTM.lean`)

A token holds two keys. A query reads one of them and makes the other unrecoverable: this is the one-time memory that
one-time programs assume (Goldwasser, Kalai and Rothblum, 2008). Here the erasure is the learning rule itself, and the
cells that must not remember sit at the cap.

- **Erasure by learning.** Every read pulses every key cell. A key cell holding 0 is in error, so it learns and reaches
  1. After the first non-empty read, both keys are erased and the full state is the same for every key pair
  (`step_init`). It never changes again (`erased_step`).
- **Saturation as a sink.** The gates and the outputs have every gain at the cap. They see the key cells but never
  record what they see, because a port at the cap is not written.
- **Dual rail.** Each bit is stored as (bit, not bit), so exactly one cell per bit writes on the first read, whatever
  the keys (`balanced`). The number of writes does not leak the keys.
- **One-time security, in the atomic model.** The exposed view includes each output's pulsed set and gain sum, hence
  its analog margin. Along any sequence of reads, this view depends only on the key named by the first non-empty read,
  and on neither key if that read presents both lines (`one_time`). Reading line `b` from a fresh token returns `kᵦ`
  (`honest`).
- **Behind the construction.** Under a write-on-error rule, every erasure is a read: a cell writes only when it is in
  error, so what it writes depends on what it held. The read can be poured into saturated cells, where it leaves no
  record.
- **Outside the statement.**
  - Internal margins during the first read; excluding them is the standard tamper-proof assumption.
  - Timing: two reads within one output pulse. The proposed fix is a memory in `B` or a latch armed by `E`.
  - The analog imprint of a write. The proposed fix is to preset the 1-bits at the cap and to clip the write onto
    the cap.
- **Prior art.** One-time programs rely on tamper-proof hardware tokens, and fuses and antifuses give the same
  function. No one-time memory whose erasure is a learning rule was found. Verdict: solid. A proof in the timed model
  and a SPICE check of the clipped dual-rail cell would make it major.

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
