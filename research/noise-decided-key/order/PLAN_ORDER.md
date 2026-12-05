# Race-order test: can a blind verifier tell a natural tie from a late landing of the loser?

Development, not preregistered. Written on 4 December 2026, with the owner's go, and committed **before any noisy
run of this test**. Context: [../RESULTS.md](../RESULTS.md) (the coin in the air, the race, the four stories) and
the owner's question in [../QUESTION.md](../QUESTION.md).

## Question

After a race, A and B are both landed in two different histories:
- **tie:** both were silent on the same race read;
- **late loser:** one landed and won, the loop stopped and wrote the record cell R on the loser's side, and then,
  after the freeze, the owner sent learning reads to the loser until it landed too.

A perfect snapshot of A and B cannot tell these apart. **Using only the reads allowed after the freeze, on A, B and
R, can a blind verifier tell them apart?** If it can, R keeps order information that the final states of A and B
have lost.

## Set-up

Deck and driver by worker 1: [`ordeck.py`](ordeck.py), [`ordrive.py`](ordrive.py). Three cells from
`research/circuit/cell.spice` through `research/layered-networks/deck.py`, unchanged. A and B race (joint reads,
port 1). R is the AND/record: each FIRE of A (B) is routed, by the repository's software router, as a 0.49-amplitude
pulse to R port 1 (2) at latch + 0.12 tu. The race stops at the first read where R is silent. Mismatch seed 56047,
27 °C, injected noise, `FAKEPID` 560473000 + J.

- Calendar, the same for every run: 3 race slots, 3 owner slots, 4 verify slots (22 tu apart).
- Owner (story "late" in the config): whenever exactly one cell won, the loser alone gets learning reads at
  amplitude `amp_owner`, gate open, until it is silent once.
- Verify reads: write gate sealed closed for every port (worker 2's gate), global vfire stepped by `dvf1`
  (level 1, about −0.25 dose) then `dvf2` (level 2, about −0.75 dose); A, B and each R port read alone.
- **Blindness.** Every run uses one shared configuration; whether a run ends as a tie or a late loser is decided by
  noise on the race read. Run names (`ord_rNNN`, NNN = J) therefore carry no information. The verifier reads only the VERIFY
  lines; the TRUTH lines (full traces) are kept in a separate file and opened only by the scoring step.

The shared configuration ([`order.json`](order.json)) and its calibration (boundaries, R port amplitudes, the two
levels) are those worker 1 measured noiselessly on this deck before this commit; they are listed in the
"Calibration" section below.

## Blind verifier (fixed now): [`verify_blind.py`](verify_blind.py)

- Race cell: landed if it fires at level 2; in air if silent at both levels; intermediate if it fires at level 1
  only. R port: written if it fires at level 2, blank if silent at level 2.
- Classes: TIE (A, B landed; R blank); LATE_A / LATE_B (A, B landed; exactly one R port written, on the loser's
  side); WIN_A / WIN_B (the loser still in air); INCOMPLETE; OTHER.
- On the two noiseless runs of worker 1 it gives TIE and LATE_A, as their traces say.

## Runs

40 noisy runs, J = 301 to 340 (`FAKEPID` 560473301–560473340), with [`order.json`](order.json) and
[`runbatch.sh`](runbatch.sh): J 301–320 on worker 1's machine, J 321–340 on worker 2's. About 3.7 min per run on one
core. Each machine sends back its VERIFY lines and, separately, its TRUTH lines; the verifier is run on all VERIFY
lines before the TRUTH lines are opened.

## Prediction

Among the runs whose truth is a tie or a late loser, the verifier classes **every** tie as TIE and **every** late
loser as LATE with the right winner: R written on the loser's side, blank in a tie.

## Kill criteria (fixed now)

- **R fails to keep the order** if, among tie and late-loser runs, the verifier's accuracy is below 90 %, or if two or
  more runs are confused between "tie" and "late".
- **Inconclusive** if fewer than 10 ties or fewer than 10 late-loser runs occur. Then more runs (J = 341 onward) may
  be added under the same rules, and this is stated.
- Runs of other stories (incomplete, AND miss, loser not landed) are reported, not scored for the verdict.
- A run the simulator aborts is run once more with the same `FAKEPID`; if it fails again it is excluded and reported.

## What it would and would not show

A pass shows, for one mismatch sample in simulation with the injected noise and the repository's ideal router, that
R's record distinguishes the two histories after the freeze with the write gate closed. It does not show: a real
routing path, the atomicity of the record (the 44 µs window measured by worker 1), other dies, temperature, or a
retention time.

## Calibration (worker 1, noiseless, before this commit)

Noiseless, tt_mm, seed 56047; A and B read on port 1 at amplitude 1.0 in slot 0 (the race read date), R ports in
slot 1. Fire boundaries in `vinit` (highest value that fires):
- A: 0.384293 V at dvf = 0; shifted by 0.253 dose at dvf = −0.00487 V and 0.749 dose at −0.0146 V (A's dose 1.3445 mV);
- B: 0.384793 V at dvf = 0; shifted by 0.255 and 0.756 dose (B's dose 1.3575 mV). One dose ≈ 19.5 mV of vfire here.
- So dvf1 = −0.00487 V (−0.25 dose), dvf2 = −0.0146 V (−0.75 dose).
- R ports (vinit 0.383, read alone): amplitude at which a blank port sits on its boundary at dvf1 (+0.25 dose at
  dvf = 0): port 1 between 1.00047 and 1.00117, port 2 between 0.95875 and 0.95953; amp_r1 = 1.0008, amp_r2 = 0.9592.
- Shared configuration: A and B each 30 µV on the silent side of their boundary (0.384323, 0.384823 V), R at 0.383 V
  (about one dose of joint reserve), owner amplitude 0.95 (lands the loser on its first owner read).

Checks (noiseless, full runs): tie, A wins with the loser left in air, A wins with a late loser all give the expected
VERIFY lines (blank R ports silent at level 2, a written port fires at level 2, landed cells fire at both levels,
an in-air cell is silent at both); the verify reads change no stored voltage by more than 0.6 µV. A blank R port
sits on its boundary at level 1, so its level-1 read is a knife edge; the verifier uses level 2 for R only.
Replay: `FAKEPID` 560473201 and 560473202, each run twice: VERIFY and TRUTH lines byte-identical. Under noise the
stored voltages at the race read sit up to about 0.25 mV from their noiseless values, so the actual placements
spread by about ±0.2 dose around the shared configuration.

Exploratory runs of worker 1 before this commit, not counted: noiseless checks, 16 noisy runs of R alone
(560473001–034), one noisy timing run (560473101), the four replay runs (560473201–202).
