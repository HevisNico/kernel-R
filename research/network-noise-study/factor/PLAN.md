# Why the injected noise is about 4 times the device noise: plan

**Descriptive only.** This study changes no campaign, no verdict, no frozen file, and not
`../../circuit/noise.py`. Nothing in it is preregistered. Written and pushed before any run.

## 1. The question

At the hold point of phase 0, the injected model of campaigns 1 to 3 gives **262 µV rms** on the stored voltage. The
device model gives **66 µV** ([`../phase0/FEASIBILITY.md`](../phase0/FEASIBILITY.md) §2.2). In variance that is a
gap of 262² − 66² ≈ 64 000 µV². Four causes are written in the repository. This study measures how much of the gap
each one explains.

## 2. What is fixed

- **Deck**: phase 0's pilot deck, `pilot.hold_deck("tt")` of [`../phase0/pilot.py`](../phase0/pilot.py), unchanged.
  This is the nominal cell, with no mismatch, no pulse, and the preset ended.
- **Output and measures**: those of FEASIBILITY.md §2.2, computed by the same code. The output is `v(xa.vmem1)`. The
  rms is taken over a draw after dropping its first 50 µs, sources are sampled every 0.4 µs, and each draw lasts
  40 ms. The drift is the drift of a 40 µs read over the lags 0.36, 2, 5, 10 and 19 ms. The table reports the drift
  at 10 ms.
- **Draws**: 4 draws per configuration, each in its own simulator process, 4 at a time. Draw n runs with
  FAKEPID = 101, 102, 103 or 104 (the shim `../../circuit/repetition/fakepid.c`, the same one the campaigns use).
  All configurations keep the same sources in the same order, so they share their random numbers, and differences
  between them are measured on the same draws. The mismatch seed is none, because the cell is nominal.
- **Toolchain**: ngspice 42 (`/usr/bin/ngspice`, SHA-256 `820658317b0b…b821b7fc45`) and the PDK at
  `1232782c1b9fab3aacda74d67ce7c92bf7da8105`. Both were checked here and are identical to the pinned ones. Python
  3.12.3 with numpy 2.3.5 is used for post-processing only. This container's `python3.12` binary is a later Ubuntu
  build (`3.12.3-1ubuntu0.18`, SHA-256 `6aadb2fd…`) than the pinned `e50d468e…`, and the report states this.
- **Reference**: the device model of phase 0 (`pilot.device_sources`), run again with the same 4 FAKEPIDs.

## 3. The corrections, in this order

Every correction acts only on the sources that `net.deck(noise=True)` injects. It is applied to every source of
that kind, on both ports and on the FIRE comparator.

| | Candidate | Injected model (as in the campaigns) | Corrected |
|---|---|---|---|
| **F** | 1. Flicker amplitude | `trnoise` NAMP = rms of B/f^α between 100 Hz and 1.25 MHz | NAMP = √(B / c(α)), with c(α) from the generator calibration ([`GENERATOR.json`](../phase0/GENERATOR.json)) |
| **W** | 2. Folding | white NA = the block's whole integrated rms (op-amp: 267 µV) | NA = the block's in-band white density, as `noise.py` itself computes it (`white_density_nV`, op-amp 43.1 nV/√Hz), × √1.25 MHz (op-amp: 48 µV) |
| **L** | 3. Allocation | op-amp flicker on `nzo` = noise.py's k/f (14 % of the block's rms) | the device model's flicker referred to `nzo`: Σ B_k \|H_k\|²/\|H_nzo\|², split into an α = 0.84 part (NMOS loads) and an α = 0.88 part (PMOS inputs) on two sources |
| **S** | 4. Mirror shot noise | 2qI at 300 nA, through the VCCS `gnm` | `gnm` set to 0 |

- In **F**, B is the density that `noise.py` intended. Without L, that is k/f with k = (37.66 µV)² / ln(12 500).
  With L, it is the referred device flicker. So F and L combine: L sets the density and F sets how that density
  is turned into NAMP.
- The transfers H come from one AC analysis of the same deck (`decompose.py transfer`). That run also checks that
  |H_k/H_nzo|² is flat over the band, which is needed for a source on `nzo` to stand in for the devices.

Configurations: all 16 subsets of {F, W, L, S}, plus the device model, giving 17 × 4 draws.

## 4. How the shares are computed

Independent sources add in variance, so shares are taken on the **variance** of the stored voltage. Let V(X) be the
variance with the set of corrections X (mean over the 4 draws), and let gap = V(∅) − V(device).

- **Alone**: share(c) = (V(∅) − V({c})) / gap.
- **Cumulative, in the order F, W, L, S**: share(c) = (V(before c) − V(before c, plus c)) / gap. These four shares
  plus the remainder add up to 1.
- **Order dependence**: the share of each correction over all 24 orders, giving its minimum, maximum and mean (the
  Shapley value).
- **Unexplained**: (V(F, W, L, S) − V(device)) / gap, reported whatever its sign.

The same is computed for the squared drift at 10 ms. As a check that is not a result, every configuration also gets
an analytic variance, Σ ∫ S |H|² df from 25 Hz to 1.25 MHz using the calibrated generator.

## 5. Outputs

[`decompose.py`](decompose.py), `TRANSFER.json`, `TRAN_<config>.json` (17 files), `SUMMARY.json`, and `REPORT.md`
with one table (correction, rms, drift, share of the gap) and the remainder. The SHA-256 of every output is in
`SUMMARY.json` and in REPORT.md.
