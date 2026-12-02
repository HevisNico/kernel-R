# Dedicated noise study

The commitment is in [`COMMITMENT.md`](COMMITMENT.md): a separate claim, which neither strengthens nor weakens
campaigns 1 to 3.

| Phase | Status | Where |
|---|---|---|
| 0, feasibility of a noise model drawn from the device models | done, no claim, for the owner's review; section 6 of the report closes it | [`phase0/FEASIBILITY.md`](phase0/FEASIBILITY.md) |
| 1, validation of the model by criteria fixed in advance | run (attempt 2 and amendment 3): **not validated**. V1, V2, V2b and V2c pass; V3, V4, V6, V7 and V8 fail. By item 6 of amendment 1, the injected model of [`../circuit/noise.py`](../circuit/noise.py) stays the default | [`VALIDATION_CRITERIA.md`](VALIDATION_CRITERIA.md) · [`validation/REPORT_A2.md`](validation/REPORT_A2.md) |
| 2, preregistered campaign under the model | **not done.** It was to be campaign 4 (amendment 1). Campaign 4 stopped at its cell measures on a time limit, before any network run, and did not test its claim. No campaign has run under the device model | [`AMENDMENT_1.md`](AMENDMENT_1.md) · [campaigns 4 and 5](../learned-dnf-circuit/CAMPAIGNS_4_AND_5.md) |
| Why the injected noise is about four times the device noise (descriptive, outside the commitment) | done: at phase 0's hold point, the high-frequency noise that `noise.py` folds into the band explains 96 % of the variance gap | [`factor/REPORT.md`](factor/REPORT.md) |
