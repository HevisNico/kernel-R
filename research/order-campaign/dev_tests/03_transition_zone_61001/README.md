# Test 3: the non-monotonic transition zone on 61001

**What happened.** On 61001, the bisection of R's coincidence boundary went non-monotonic in its last round: probes
from 0.3867184 to 0.3867248 V, 1.28 µV apart, gave `F F s s F s` (F fires, s silent).

**Diagnostic** (`diag_monotone.py`: same probes and bounds, nominal options, then reltol 1e-6 and maximum step 20 ns
substituted in memory; the campaign deck is not modified):

| options | 0.3867184 | 0.3867197 | 0.3867210 | 0.3867222 | 0.3867235 | 0.3867248 |
|---|---|---|---|---|---|---|
| nominal | F | F | s | s | F | s |
| tight | s | s | s | s | s | s |

With tight options a scan in 2 µV steps from 0.386702 to 0.386724 V is monotonic (fires up to 0.386716): the
boundary moves by 3 to 6 µV with the numerical settings. This indicates sensitivity to the settings; it does not by
itself settle the origin. Recorded as a transition zone of 6.4 µV (nominal options); the campaign keeps the nominal
options.

**Rule adopted** (before the freeze, Nicolas): zone bounded by its outer probes; up to 20 µV on R's coincidence
boundary and 10 µV on the A and B scans (boundary at the midpoint; A and B placed 30 µV above, with a silent check);
for R's read amplitudes any non-monotonicity makes the instance ineligible. With it, 61001 is eligible (test 2).
