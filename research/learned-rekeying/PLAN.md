# Learned re-keying: plan of the 25 runs

Written in French at launch (17:32:46 UTC on 3 December 2026), after the predictions were written and hashed
(17:31:27 UTC) and before any run finished (the first ended at 18:06 UTC). Translated here. The French original was
`PLAN_FR.md` in commit 1f9e6e06 (sha256 `2642ce33ef0f8140…`); it is no longer in the folder, which is in English. The
binding record is [`PREDICTIONS.json`](PREDICTIONS.json) (sha256 `a7298cf6…`).
The driver was then called `exp_driver.py`; it is [`variant_run.py`](variant_run.py) here, with only its paths
made relative to the repository.

## The quantity

For each cell: **gap = u[port 1] − u[port 2]**, with u = v(vmem) − v(sum) the memory of a port. The bit is the
sign of the gap **at the end of training** (the last slot of the record).

## The prediction (calibration only)

    final gap = gap0 − n1·D1 + n2·D2

- gap0: `scans.u0` of the calibration (stage D, `D/record.json`);
- D_p: the dose of one write on port p (`scans.D`);
- n_p: the number of silent reads (`s`) in the calibration words of the training units that write port p
  (`both`: both ports; `either`: group 0 → port 1, group 1 → port 2; `copy`: port 1).

On all 492 cells of campaign v6, this model gives the calibration's own end gap within 1.2 µV, with no sign error.

## Variants (same instance, so the same mismatch draw)

| Variant | What changes | Prediction |
|---|---|---|
| `ref` | nothing: replays v6's N0 | identical to v6's N0 |
| `rev` | in each layer, the training units in reverse order | same words, same final sign |
| `rr` | in each layer, the units interleaved slot by slot | same words, same final sign |
| `xnor` | same circuit, trained for x0 xnor x1 ([`specs/xnor3.json`](specs/xnor3.json)) | same words, same final sign as XOR3 |
| `mask_or_g1` | the `or` cell is not trained on its group 1 (port 2 never written) | gap(or) lowered by n2·D2 |
| `mask_out` | the `out` cell is not trained | gap(out) = gap0 |

`rev` and `rr` test order independence (the network theorem) on the bit. `xnor` tests whether the bit depends on
the function learned. The masks test a bit that depends on which ports are trained.

## Instances (chosen on their calibration only, before any run)

XOR3 instances held without noise (K0) in campaign v6:

| Instance | Why | Predicted flips |
|---|---|---|
| XOR3_87342 | both masks flip a bit | `mask_or_g1`: c2_0 (+4.55 → −3.57 mV); `mask_out`: c3_0 (−2.00 → +3.41 mV) |
| XOR3_63563 | room under noise; `mask_out` flips a bit | `mask_out`: c3_0 (−2.74 → +2.68 mV) |
| XOR3_15785 | `mask_or_g1` flips a bit | `mask_or_g1`: c2_0 (+4.23 → −3.86 mV) |
| XOR3_10738 | control, room under noise | none |

On the 6 XOR3 instances with room under noise, the masks predict one flip among 12 masked cells. Of the 37 XOR3
instances held without noise, 17 have at least one predicted flip.

## Under noise

One noisy run (noise seed 10·seed + 4, not one of v6's rounds N1 to N3) for `rr` and `mask_out` on XOR3_63563, and
for `rr` and `xnor` on XOR3_10738. A sign is predicted only where |final gap| > 0.5 mV (twice the largest
noisy-vs-noiseless deviation of a gap seen in campaign v6, 0.23 mV); otherwise the prediction abstains.

## Verdicts

Per run: (1) the memories before any write are v6's N0 values bit for bit (same mismatch draw); (2) the training
words are the predicted ones; (3) each cell's final sign is the predicted one. A run is **held** when all three
hold, **refuted** otherwise.

## Not tested

Silicon; temperature, supply and process corners (27 °C, typical); transistor noise (the injected model only);
the security of a key (its predictability from calibration is what is tested here, and is also an attack surface).
