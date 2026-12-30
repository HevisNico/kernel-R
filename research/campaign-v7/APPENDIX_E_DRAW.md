# Appendix E. Draw, integrity and exclusion list [SET (completed text)]

Part of the campaign-v7 draft preregistration (`PREDICTION.md`).

## E.1 Dated plan

The completed text (`PREDICTION.md` and Appendices A–E, placeholders filled from the rehearsal, by SHA-256) is dated
by the **announce commit**. That commit creates the dedicated branch `evidence/campaign-v7-announce`, and adds only
`research/campaign-v7/draws/ANNOUNCE_NET7.txt`, on top of the completion head. It is one push, single-use: the branch
is never force-pushed, never deleted, and gets no other push. Its push time as recorded by GitHub (GitHub's activity
log for that ref) is the third-party date. **Guarantee**: GitHub dates the plan; any later change is visible.
- **Manual audit**, since the frozen analysis does not check it: anyone can run
  `gh api "repos/{owner}/{repo}/activity?ref=evidence/campaign-v7-announce"` from a clone of this repository (`gh`
  fills in `{owner}/{repo}` from the clone). The push time it shows must equal
  the `announce_push_time` of `DRAW_CAMPAIGN.json`, and it must show no force push and no deletion. A mismatch voids
  the draw (C.8).
- This dating is a **post-rehearsal amendment** of the frozen text, made before the announce, at the owner's
  decision; it replaces an OSF registration. v6 used the same dating. The OSF registration is not used: ⟨P-15: not used: dated by the announce commit's GitHub push time (E.1)⟩.

## E.2 Unpredictable draw

- **Beacon**: drand quicknet, the only source allowed in campaign mode (the freeze-commit-hash source is for the
  rehearsal only, C.9) (scheme `bls-unchained-g1-rfc9380`, chain hash
  `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`), pinned and checked offline as in
  `research/layered-networks/beacon_chain.py`; each round verified as in `beacon_verify.py`.
- **The round, by the announce-commit rule**: an announce commit, adding one announce file ⟨P-16: branch evidence/campaign-v7-announce, created by the announce commit; file
  research/campaign-v7/draws/ANNOUNCE_NET7.txt⟩, is pushed once (E.1). The round is the **first drand quicknet round whose time is at least
  600 s after the GitHub push time of that commit**: round = ⌈(t + 600 − genesis) / period⌉ + 1, a round whose time
  equals t + 600 counting (`beacon_verify.round_after`). The announce file names the completed text's SHA-256. The
  draw itself, `DRAW_CAMPAIGN.json`, is committed on `research/campaign-v7-completion` in `draws/`.
- **Seeds**: for k = 0, 1, 2, …, H = SHA-256(randomness + "|" + round + "|" + label + "|" + k) as a big-endian
  integer, with the campaign draw label "NET7" ⟨P-38: NET7⟩; candidate S = 10 000 + (H mod 90 000) (the formula of `draw_seeds.draw`, with the randomness in place of
  the beacon); a candidate is kept if neither S nor any of **10 S + j, j = 0 to 4**, is in the exclusion list, and S
  is not already kept. The first N = 60 kept seeds are the campaign's, in draw order. The split across machines is
  ⟨P-19: 20 machines, K01 to K20, 3 seeds each, dealt in draw order; the D4 sample (the 6th, 12th, … 60th seed) is 10 seeds, one each on K02, K04, …, K20⟩.
- **The draw check** pins the label (P-38) and the size N = 60. The published draw is
  `research/campaign-v7/draws/DRAW_<MODE>.json`, committed in the completion commit after the announce (C.9).
- **Guarantee**: the seeds could not be known when the plan was dated; the draw is recomputable by anyone from the
  public round.

## E.3 What remains possible

Whoever pushes the announce commit chooses its time, but not the round's value, which drand publishes later; choosing
the time does not choose the seeds. Whoever runs the campaign could withhold it; the dated plan and the public
announce commit make a withheld campaign visible.

## E.4 Independent rerun

The frozen analysis runs from a fresh clone, from the published records alone, with one command ⟨P-20: `analysis_v7.py published REMOTE campaign OUT kernel_build=… text_commit=…`⟩, and
reproduces `RESULTS.json` byte for byte. Seal regeneration needs the pinned Lean kernel build (C.10); a check that
cannot be run lowers the claim to "not established". An outside person is invited to run it and to report the result, whatever it
is. **Guarantee**: the verdicts follow from the published data and the frozen code, not from the authors' machines.

## E.5 Exclusion list, by construction

Built by the frozen code from its sources before the announce commit, the rehearsal seeds and the feasibility instances
being listed in `PLACEHOLDERS.json`. The SHA-256 of the canonical built list ⟨P-21: aca39b385aaaa1014634c9e2f9bcc678aa2e32c1f3709c9b162977081e4e2964, 17 721 integers; the committed code rebuilds it and it matches⟩ is recorded in the completed
text and checked by the analysis.
It holds every seed S and its noise seeds 10 S + j (j = 0 to 4 for v7 seeds; as used for earlier ones) of:
- every earlier campaign and rehearsal: the v6 campaign list (`campaign-v6/EXCLUDED_CAMPAIGN.json`, 16 519 numbers)
  and every seed simulated since, including the v6 campaign's 168 seeds;
- every instance used to shape or test the self-trim rule:
  - the margin-trim-sim pilot, XOR3_42193;
  - the 19 margin-trim-sim step-2 instances: XOR3 12488, 32449, 39913, 41747, 45523, 80993, 99308; ANDOR3 24064,
    30894, 42002, 43479, 50458, 66884, 67258, 71509, 73070, 89486, 99597; NOT1 76342;
  - XOR3_32449 (also in step 2), ANDOR3_99597 (also in step 2), XOR3_36892, XOR3_34461;
  - the timing-family test instances XOR3_60616, XOR3_29811 and XOR3_33202 (v6 drawn instances, already excluded as
    such, named here);
  - every instance of the feasibility study, and any instance listed later, before the announce commit ⟨P-22: feasibility instances 29811, 32449, 33202, 34461, 36892, 42193, 60616, 99597, with the noise seeds 421931–421938, 332024, 606164 and 421934004–421934008 (research/self-trim-sim, ac82647f); v7 development seeds 36892, 75839, 84241, 75691, 758395, 758396, 758397, 758398, 758399 (end-to-end tests, the rehearsal, the follow-up calibrations and the τ_min sweep)⟩;
- every seed of the five-layer and seven-layer design runs, among them 56047, 84439 and 91132;
- every v7 rehearsal and development seed, under any freeze;
- **seeds of other tracks**: v7 excludes every seed used by any other track before the v7 draw, as listed at draw
  time. Today that is the crypto exploration's single mismatch seed, 56047, already in the design-seed line above.

A seed number is excluded whatever group it was used in. **Guarantee**: no instance seen during development can be
drawn.
