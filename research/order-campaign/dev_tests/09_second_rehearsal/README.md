# 09. Second rehearsal (second freeze): procedure clean, one counted run misclassified

The full rehearsal under the second freeze, run on 15 fresh cloud machines as the campaign would be (PREDICTION.md
§9-§11). It tests the procedure, not the claim; by §11 any wrong class on a counted run stops the campaign.

| | commit / branch |
|---|---|
| freeze F | `613fada2` on `research/order-campaign-freeze` (first line moved to `superseded/1/`) |
| publishing P | `87c32981` (EXCLUDED_REHEARSAL.json) |
| draw D | `5fae9d80` (15 seeds, one per machine) |
| machine records | `research/order-campaign-rehearsal-87c32981-K01` ... `-K15` |
| cutoff | `bf810975` on `research/order-campaign-rehearsal-87c32981-cutoff` |
| regenerations | `research/order-campaign-rehearsal-87c32981-regen-K01` ... `-K15` |

This folder holds the outputs of `check_campaign.py check` (`CHECKS.json`) and `analyze_campaign.py` (`RESULTS.json`,
`CLASSES.json`), run on a fresh shallow clone of the cutoff branch. The runs and calibrations themselves are on the
machine branches.

## Procedure: clean

- 15 machines finished in about 50-65 min each, no restart, no error; every record pushed (the identity defect of
  the first rehearsal is fixed).
- Cutoff when all machines had finished; 15 regenerations on fresh hosts: every stage D repeated identically, every
  replayed run byte-identical, nothing exposed.
- Checks: no abort, no machine removed or lost, no barrier restoration, no failed restart check.
- Analysis: 0 runs not completed, 0 procedure anomalies, 0 interrupted writes; R's writes agree with the race
  history in every run (largest arrival gap 0.04 tu, R's window about +-0.3 tu); largest change of a stored voltage
  during the verify reads 1.19 uV.

## Result: 13 eligible circuits, 103 counted runs, one misclassified

- Eligible: 13 of 15 (39834 and 35182 not eligible: B's race boundary has a 12.8 uV transition zone, limit 10 uV).
- Counted owner runs: 103 (48 ties, 55 late losers); 12 instances with both stories. Control: 12 counted, PASSED.
- **Main claim: REFUTED by one run, `o75849_4`.** Story `tie` (A and B both landed one dose in slot 0, R blank);
  verify line `A:1,1,0.8679,0.9557 B:1,0,0.8926,- Ra:1,0,0.9887,- Rb:0,0,-,-`, class `OTHER` instead of `TIE`:
  B fired at level 1 but not at level 2.
- Diagnosis (confirmed by the independent audit): the writes are clean (landed cells wrote 0.984-1.015 dose, cells
  in air 0.000), so the miss is a read error. At level 2 (the 0.75-dose shift) a landed cell keeps only 0.20-0.26
  dose of noiseless margin, in all 222 such reads of the rehearsal (median about 0.22; o75849_4's B at 0.210, two
  other reads at 0.199 and 0.200 fired). The read noise is about 0.075-0.11 dose. This is a design flaw of the read
  levels, not a rare event: the campaign (about 600 such reads) would have had 0.8-2.4 expected misses, so it would
  very likely have been refuted by verifier noise rather than by the claim.

By the stop rule the campaign does not start from this freeze. The read levels are revised, and a new preregistration
is made (see `DEV_NOTES.md`).
