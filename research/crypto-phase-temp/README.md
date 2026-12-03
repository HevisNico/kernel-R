# crypto-phase-temp: is the v7 calibration phase φ repeatable, and how does it move with temperature?

**Development only, exploratory, not preregistered.** Measurements only: no trim, no key extraction, no bit count.

Question: can the phase φ that the v7 terminal-only self-trim calibration measures (the fraction of the dose step,
φ = s* − (n − 1) of `research/self-trim-sim/termtrim.py`) serve as a PUF response? Two things decide it first:
(a) repeatability: the same instance re-calibrated from the preset under K independent noise seeds at 27 °C;
(b) temperature: the same instance (same mismatch, same preset) calibrated without noise at 0, 27 and 60 °C.

## What the scripts do

| File | Role |
|---|---|
| `tcal.py` | Runs `termtrim.cmd_calib` (unchanged, imported) at a chosen temperature. The temperature only goes through the config: `deck.py` writes its own `.option temp=T` line. Writes `TEMP_CHECK.json`, which confirms that the deck has exactly one such line, with the requested value. |
| `mmcheck.py` | Prints vth0, u0 and toxe of three transistors drawn by the mismatch (tt_mm, setseed) in the deck at one temperature (`MISMATCH_CHECK.json`). `analyze.py` reports whether they are identical at 0, 27 and 60 °C. |
| `run1.sh` | Runs one calibration into `OUTROOT/runs/NAME` (with the mismatch check for noiseless runs). |
| `run_instance.sh` | Runs one instance end to end: noiseless runs at 0, 27 and 60 °C, then K noisy runs at 27 °C, at most 4 at once. It skips runs that are already started, then calls `analyze.py`. |
| `analyze.py` | Per group: φ for each run; at 27 °C the circular spread around the noiseless φ (max and rms, wrapping at 1 step); the noiseless shift φ(T) − φ(27 °C), in steps and in steps per °C; the stop Q = n and the dose ln(X_{n−1}/X_n) at each T; the mismatch check. |

The noise is the branch's injected model (`research/self-trim-sim/noiseenv.py`: noise2/noise3 sources, with the FAKEPID
shim compiled into `OUTROOT/build`). A plain ngspice seed does not set the noise sample (`research/circuit/README.md`).
In a check on the XOR3 deck, the same FAKEPID gave identical values to 16 digits, and another FAKEPID gave different ones.

## Run one instance

Needs ngspice 42 (the pinned binary, sha256 8206583…; Ubuntu 24.04's `ngspice 42+ds-3build1` matches), the SKY130
models at commit 1232782c (`research/circuit/fetch_pdk.sh`, or a clone elsewhere given as `PT_PDK`), Python 3 with
numpy, gcc (for the shim).

    PT_PDK=/path/to/pdk research/crypto-phase-temp/run_instance.sh SEED OUTROOT [K=10] [JOBS=4]

Keep OUTROOT outside the repository tree. Noise seeds: 100 × SEED + j, with j = 1..K at 27 °C; j = 11..16 are kept
for later noisy runs at 0 and 60 °C. Never use the seeds 56047, 84439 or 91132 (reserved for campaign v7).

## Limits

- Temperature acts on the transistors only. The preset, the dose levels (vinit) and the bias current (idis) are ideal
  sources with no temperature coefficient; on silicon they drift too. A φ that is stable here does not show that it is
  stable on a chip. A φ that moves here is enough to close the track.
- Repeatability covers only the injected noise, which is about four times the in-band transistor noise
  (`research/network-noise-study/factor/REPORT.md`), so it errs on the pessimistic side. It does not cover supply voltage, ageing or
  power-up transients.
