# Appendix B. The network: v6's XOR3, unchanged [SET (completed text)]

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). "v6" is
`research/layered-networks/campaign-v6/PREDICTION.md`, cited by section.

## B.1 What is taken from v6, unchanged

- **The function and the network**: XOR3, y = x0 ⊕ x1, three R-cell layers with the inverter front end (v6 "In one
  page", §2), at 27 °C, typical corner, the family design point.
- **The deck, the schedule and the test patterns** of v6's XOR3 group, as frozen in v6 (v6 §7, A.15), with the
  self-trim's shared calibration session and the replayed trim plan added before training (Appendix A) and nothing else changed. The deck's
  SHA-256 and the cell count by gate type are ⟨P-28: deck SHA-256 28b8df4502b93e7a73ebd3ba6553f1d60e8fb46669029e0a2db58359a7301c9e, identical on all 3 rehearsal seeds; cells by gate type: both 2, either 1, copy 1, that is 5 read groups⟩.
- **Stage D, the gates and the seal** (v6 §2): every R cell measured alone, fitted and gated at K0 and K3 with the
  Lean kernel as the last word; the inverters gated in the network deck; the K3-budget refusal.
- **Eligibility** (v6 A.2): the kernel's K0 eligibility, the 1 580 ns margin rule on both cells of layer 1, and bound
  (a).
- **Arrival windows** (v6 A.3): the sealed ranges per port, latch ± 50 ns on the network's 400 ns grid, the direct
  port at T + 11 200 ns, the guard computed on N0 and applied as is to N1–N3; bound (b).
- **K3 and rule R1** (v6 A.4), **D4** (v6 A.9, with v7's sealed value, C.7), **the zero-noise identity** (v6 A.11, run
  in the rehearsal), **the controls U and S** (v6 A.5, A.10). **U** is designated per arm, on the first seed eligible
  in that arm in draw order. Like every network run (A.7), it starts with the sealed command stream replayed at the
  preset: the sham U is v6's untrained run preceded by that stream with every trim write gate closed; the self-trim
  U is the same with the gates as computed. Both are judged with v6's U rule and reported outside the claim. The skew
  slots of **S** also count in "holds" and in conformity (C.1, C.4.1), as in v6's verdict rule.
- **Noise**: the injected model of v6, unchanged (v6 §3).

## B.2 What v7 changes in the counting

- **An arrival out of its sealed range** is a failure of the arm, named with its port and round, not "premise
  violated, not counted" (v6 A.3). Every drawn seed stays in the denominator (`PREDICTION.md` §5).
- **An ineligible arm** has no prediction, as in v6, and that is a failure of the arm, not an abstention outside the
  count.

## B.3 No other network

v7 runs no other network: no deeper network and no descriptive annex (D-14, decided: no). The five- and seven-layer
design runs stay development work; their seeds are excluded (E.5).
