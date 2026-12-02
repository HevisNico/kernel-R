# Why the injected noise is about 4 times the device noise: report

**Descriptive only.** This report changes no campaign, no verdict, no frozen file, and not `../../circuit/noise.py`.
It follows [`PLAN.md`](PLAN.md), which was pushed before any run. Nothing in it is preregistered.

## Result

At phase 0's hold point (nominal cell, output `v(xa.vmem1)`), **the folding (W) explains 96 % of the variance gap**.
`noise.py` spreads the op-amp block's whole integrated rms (267 µV, mostly above 1.25 MHz) as white noise below
1.25 MHz. The block's own in-band density gives 48 µV instead.

The flicker amplitude (F) adds 4 to 5 %. The allocation (L) slightly *increases* the variance (−1 to −2 %). The
mirror's shot noise (S) does nothing measurable. The order of the corrections hardly matters for the variance.

**For the drift of a read, which is what moves a run, the picture is different.** There F and W dominate, and F and
L overlap: both remove the excess flicker at low frequency.

Each configuration has 4 draws of 40 ms. The draws are common to all configurations (FAKEPID 101–104). The gap in
variance is 265.3² − 66.3² = 66 000 µV², and the gap in squared drift at 10 ms is 84.5² − 45.0² µV².

| Step (cumulative, order F W L S) | rms, µV | drift 10 ms, µV | Share of the variance gap: in order · alone · range over 24 orders | Share of the drift² gap: in order · alone · range over 24 orders |
|---|---|---|---|---|
| Injected model, as in campaigns 1 to 3 | 265.3 | 84.5 | | |
| + F, flicker amplitude | 259.1 | 57.5 | 4.9 % · 4.9 % · 4.0 to 4.9 % | 75 % · 75 % · 36 to 76 % |
| + W, folding | 61.3 | 44.6 | 96.1 % · 96.0 % · 96.0 to 96.1 % | 26 % · 25 % · 25 to 26 % |
| + L, allocation | 71.4 | 46.0 | −2.0 % · −1.1 % · −2.0 to −1.1 % | −3 % · 37 % · −3 to 38 % |
| + S, mirror shot noise off | 71.4 | 46.0 | 0.0 % · 0.0 % · 0.0 % | 0.0 % · 0.0 % · 0.0 % |
| **Unexplained** (all four against the device model) | | | **+1.1 %** | **+1.8 %** |
| Device model (reference) | 66.3 | 45.0 | | |

The Shapley means (the average over the 24 orders) are F 4.5 %, W 96.0 %, L −1.6 % and S 0 for the variance, and
F 56 %, W 25 %, L 17 % and S 0 for the drift². All 16 configurations and every lag are in `SUMMARY.json`.

## What explains it, and what does not

- **The factor of 4 in rms is the folding.** W alone takes 265 µV down to 84 µV. With F it reaches 61 µV, which is
  slightly *below* the device model.
- **The excess drift is the flicker.** F alone removes three quarters of it. W removes the rest, because the folded
  white noise also enters a 40 µs read. L removes the same low-frequency excess as F: done first it takes 37 %,
  done after F it takes nothing. The split between F and L therefore depends on the order. Their sum does not.
- **L raises the rms a little.** The device flicker has α = 0.84 and a corner near 500 kHz, so it carries more power
  at high frequency than `noise.py`'s k/f. That moves FW (61 µV) up to 71 µV.
- **The mirror's shot noise is not a cause.** Its transfer to the stored voltage is 47 to 304 Ω, so 0.49 nA gives
  well under 1 µV.
- **The remainder, +1.1 % of the variance gap (71.4 against 66.3 µV), is accounted for.** W uses the white density
  of the block alone (43.1 nV/√Hz, from `noise.py`). The device model, referred to `nzo` at this operating point,
  gives 36.0 nV/√Hz (`SUMMARY.json`, `referred`). That difference is worth (43.1² − 36.0²) nV²/Hz × 1.25 MHz ≈
  705 µV² on the stored voltage, and the measured remainder is 71.4² − 66.3² ≈ 702 µV². **No part of the gap is
  left unexplained at this point.**
- **What this study does not cover:** one operating point of the nominal cell, with no mismatch and no preset
  sample. It also leaves out the 172 µV that `.noise` puts above 1.25 MHz, which neither model can carry
  (FEASIBILITY.md §2.1 and §3).

## Checks

- The base reproduces phase 0: 265.3 µV here against 262 µV (8 other draws). The device model gives 66.3 µV here
  against 66.3 µV in phase 0.
- The analytic variance (Σ ∫ S|H|² df, calibrated generator) agrees with every transient to within 1.5 % in rms
  (base 261.7, FW 60.7, FWLS 70.7 µV).
- The draws scatter by about ±1 % (base 263 to 267 µV, FWLS 70 to 73 µV). Because the draws are common to all
  configurations, the differences between them are tighter still. With S on or off, the rms are equal to 0.0003 µV.
- Referring the device sources to `nzo` is valid at this point: |H_k/H_nzo|² is flat over 10 Hz to 1.25 MHz to
  within 1.00003 (p95/p5).
- One departure from PLAN.md §2: the transfer analysis had to switch off the `ac 1` that `hold_deck` puts on
  `vcm`, so that each transfer is measured alone. The script does this (`alter @vcm[acmag]=0`).

## Environment and outputs

The simulator was ngspice 42 (`/usr/bin/ngspice`, Ubuntu `42+ds-3build1`, SHA-256 `820658317b0b…b821b7fc45`, the
pinned one). The PDK `skywater-pdk-libs-sky130_fd_pr` was at `1232782c1b9f…`, the pinned commit. Post-processing used
numpy 2.3.5 under Python 3.12.3. The Python binary is not the pinned one: it is Ubuntu build `3.12.3-1ubuntu0.18`,
SHA-256 `6aadb2fd…`, against the pinned `e50d468e…`. It does no simulation. There were 4 processes at a time, about
380 s per draw.

| File | SHA-256 |
|---|---|
| `decompose.py` | `ca75407065a55aa1ee54c71f04bd91190e3087b6d5c1a5211cc7efab839c85bc` |
| `TRANSFER.json` | `a434d39d4de609e259eb0045508f52bf203d37b0219f0551d76ceb378cd72fe8` |
| `SUMMARY.json` | `280f03efb8e99d4b554e2d179673dded06909e325025713fe788a4254b6fd19c` |
| `TRAN_base.json` | `596d00161c5f3820c249db9a7c440b13bd20e0811664311f407b05f284b65896` |
| `TRAN_device.json` | `12c4de6fcd4e4a928f2c0ce7df12f94b2fd2661afbe082fed5173247f2128c35` |
| `TRAN_F.json` | `76ff0c50e804fd634f875ad686afa16e54042ffdfd55ecf47cad97b807a196c5` |
| `TRAN_W.json` | `3614a3f88f357f540fcf71651284aaafbe97870005b5af1ee8e097558a335022` |
| `TRAN_L.json` | `40112f8fb57f8f4207973e076d23fe27540d74876c96b1ee10dd9a07b51527b1` |
| `TRAN_S.json` | `7df521a157a6b404887d3e0765c5e3c6c5781eca25011074dfe366e50c0f81b5` |
| `TRAN_FW.json` | `9a2e0287f0d5ce9e86f7f207a9802c807e8a845f356d6a80c698b6ffa779786e` |
| `TRAN_FL.json` | `bfe23607e3aca1ffeb4365838e6fa8b01d547b3d39efb27df24541f9312f534d` |
| `TRAN_FS.json` | `16113151a7212fdb51f853e76975508d8b76ded944ec1cf586161b98256874a3` |
| `TRAN_WL.json` | `bba269ae8ff7a88f3ffc6cb81a62d1eb59f9e19bce0a12af6070543942e08ed3` |
| `TRAN_WS.json` | `4aa456d959802cd8c8a5e2eac75a02375db9013afd9fdd34058af92c973814b9` |
| `TRAN_LS.json` | `67d4cae74b089a1edc762167c27597b10cd0e806698e40aa8ce1506a014839ae` |
| `TRAN_FWL.json` | `65b9da0551c5679c1157d1af75fd6d985563b16ea5ffe22abc635c53086b611d` |
| `TRAN_FWS.json` | `bd387a90d79f412d98de32a4f05d0ba3292e5dbaa844422117048ec87974fffc` |
| `TRAN_FLS.json` | `5c4a993fc048c02436acedff7558bfa7b351b0d1fa0bf41942848a516b75e600` |
| `TRAN_WLS.json` | `b7b2ff689b1bd3fac0b5657a332d27e72f83ff79483a81f847ee08b5141db42f` |
| `TRAN_FWLS.json` | `569d24efae45cf3eb6e566ec0c7ba48cc02a7ae004dff180fd10ed23b322eccd` |
