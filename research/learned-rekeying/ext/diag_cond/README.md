# Phase 2: diagnostics of the chain failures (coordinator's machine, not counted)

In phase 2, many chains failed at step D: ngspice non-convergence at the first lesson, or a cell output (`xc1_0.p`)
without the expected rising edge. These diagnostics ask whether the condition wrapper (`condwrap.py`) is at fault, or
the conditions themselves. They are not counted in any result. [DIAG.json](DIAG.json) holds the facts below.

| Diagnostic | Outcome |
|---|---|
| **Control:** chain at 27 °C, tt, through `condwrap.py`, for XOR3_36320 and XOR3_14328 (both fail at other conditions) | Both pass. Their step-D records equal campaign v6's in every field (status, words, lessons, cells, slots, scan memories u0, doses), all but computation time. The deck through the wrapper also equals the plain deck byte for byte (sha256 28b8df45…). |
| **Reproduction:** XOR3_36320 at -40 °C, ss (failed on worker W01) | Fails at step D after 34.5 s with the same ngspice message. A noiseless simulation is deterministic, and the failure does not depend on the machine or its load. |
| XOR3_63563 at -40 °C, ss | Passes; step D takes 6299 s. Its prediction ([XOR3_63563_Tm40_ss.PREDICTIONS.json](XOR3_63563_Tm40_ss.PREDICTIONS.json)) keeps all four end bits of 27 °C, tt. Each lesson takes one write fewer (sFF instead of ssFF), and the end gaps move by up to 2.2 mV. |

**Reading:**
- **The wrapper is not at fault.** At the baseline condition it reproduces campaign v6 exactly.
- **The failures belong to the condition.** Under the same deck, the same mismatch draw and the frozen simulator
  settings, they depend on the condition and on the instance:
  - at -40 °C, ss, XOR3_36320 fails while XOR3_63563 passes;
  - XOR3_15785 fails at 60 °C, tt but passes at 0 °C and at 85 °C, tt.
- **The two possible causes cannot be told apart here.** The circuit may stop working at those points, or ngspice may
  fail to converge there. Telling them apart would mean changing the simulator settings, which this study does not do.
  Such a group is reported "not completed (simulator failure at the condition)".
