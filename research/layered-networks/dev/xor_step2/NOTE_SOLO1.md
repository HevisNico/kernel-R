# XOR step 2: the calibration runs with solo=1. A documented change from PLAN_STEP2 §2

Dated 2026-11-28. Written before any m_cal of the new seeds was known.

solo=1 by the owner's decision on 2026-11-28, taken before any m_cal of the new seeds was known.
- **Step 1.** XOR3_88529 (K01, d4_audit) was calibrated with solo=1, and XOR3_27735 (K03, d4_audit = []) without it.
- **campaign.py.** It adds solo=1 only for d4_audit seeds, so the step-2 runs differ from it.
- **The slot-2 read.** At 5d02acce, solo=1 only adds scans after training() and mask_reads(), so the slot-2 read does not
  depend on it.

**The runs.**
- All five helpers run stage D with solo=1, started between 16:25:46Z and 16:26:43Z.
- The runs started earlier without solo=1 (H1, H4, H5) were all stopped before stage D. No slot-2 read was produced.
  Their outputs are kept in aborted_nosolo/ and go into no record.
