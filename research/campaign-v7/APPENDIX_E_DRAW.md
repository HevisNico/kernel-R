# Appendix E. Draw, integrity and exclusion list (DRAFT)

Part of the campaign-v7 draft preregistration (`PREDICTION.md`).

## E.1 Dated plan

The frozen text (`PREDICTION.md` and Appendices A–E, by SHA-256) is registered on OSF before the drand round of E.2.
**Guarantee**: a third party dates the plan; any later change is visible. The OSF registration identifier and its
time are ⟨P-15⟩.

## E.2 Unpredictable draw

- **Beacon**: drand quicknet (scheme `bls-unchained-g1-rfc9380`, chain hash
  `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`), pinned and checked offline as in
  `research/layered-networks/beacon_chain.py`; each round verified as in `beacon_verify.py`.
- **The round**: ⟨P-16: round number⟩, fixed in the frozen text, whose time (genesis + (round − 1) · period) is later
  than the OSF timestamp by at least ⟨P-17: margin⟩ [OPEN D-10: a fixed round number, or the combined campaign's
  rule "first round at least 600 s after the push time of an announce commit"].
- **Seeds**: for k = 0, 1, 2, …, H = SHA-256(randomness + "|" + round + "|" + "NET7" + "|" + k) as a big-endian
  integer, candidate S = 10 000 + (H mod 90 000) (the formula of `draw_seeds.draw`, with the randomness in place of
  the beacon); a candidate is kept if neither S nor any of 10 S + j, j = 0 to ⟨P-18: 3, or more if the calibration
  sessions need their own noise seeds⟩, is in the exclusion list, and S is not already kept. The first 60 kept seeds
  are the campaign's, in draw order. The split across machines is ⟨P-19⟩.
- **Guarantee**: the seeds could not be known when the plan was dated; the draw is recomputable by anyone from the
  public round.

## E.3 What remains possible

Whoever writes the plan could, in principle, choose the round; the round's value is unknown at that time, so choosing
it does not choose the seeds. Whoever runs the campaign could withhold it; the dated plan makes a withheld campaign
visible.

## E.4 Independent rerun

The frozen analysis runs from a fresh clone, from the published records alone, with one command ⟨P-20⟩, and
reproduces `RESULTS.json` byte for byte. An outside person is invited to run it and to report the result, whatever it
is. **Guarantee**: the verdicts follow from the published data and the frozen code, not from the authors' machines.

## E.5 Exclusion list, by construction

Built before the freeze and listed in a file inside the frozen commit ⟨P-21: file name and count⟩. It holds every
seed S and its noise seeds 10 S + j of:
- every earlier campaign and rehearsal: the v6 campaign list (`campaign-v6/EXCLUDED_CAMPAIGN.json`, 16 519 numbers)
  and every seed simulated since, including the v6 campaign's 168 seeds;
- every instance used to shape or test the self-trim rule:
  - the margin-trim-sim pilot, XOR3_42193;
  - the 19 margin-trim-sim step-2 instances: XOR3 12488, 32449, 39913, 41747, 45523, 80993, 99308; ANDOR3 24064,
    30894, 42002, 43479, 50458, 66884, 67258, 71509, 73070, 89486, 99597; NOT1 76342;
  - XOR3_32449 (also in step 2), ANDOR3_99597 (also in step 2), XOR3_36892, XOR3_34461;
  - any instance listed later, before the freeze ⟨P-22⟩;
- every v7 rehearsal and development seed, on the five-layer deck or any other.

A seed number is excluded whatever group it was used in. **Guarantee**: no instance seen during development can be
drawn.
