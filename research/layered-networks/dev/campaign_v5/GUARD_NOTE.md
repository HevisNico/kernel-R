# Plan v5: the 50 ns guard on the inverter latch (justification note)

**Decision of 2026-11-29, before the freeze:** "The 50 ns guard is computed on N0 and applied as is to N1–N3."

**The rule.** guard = max(50 ns, 5 × the largest |network latch − pre-network latch|) over the inverters of rehearsal 1.
- The pre-network latch is inv/inverter_gate.json `measures.K0.emit` × 20 µs, unrounded.
- The network latch is the noisy record's `inv[j].latch − T`, in integer ns.
- The guard is set without noise.

**Data known when the choice was made** (dev/campaign_v5/regress_rehearsal1.py on the 7 rehearsal-1 roots):
- N0 largest gap: 5.94 ns (XOR3_88529 N0, slot 12, n1). So guard = max(50, 29.7) = 50 ns.
- Under noise, for information: a 13.96 ns gap on one instance (XOR3_75255 N1, slot 16, n1). The same rule applied to it would have given 69.8 ns.
- Every noisy arrival of rehearsal 1 (75255, N1–N3) fell inside the 50 ns sealed ranges.
- 50 ns and 70 ns give the same statuses on all known data.

**How it is applied.**
- N1–N3 are compared with the SAME sealed ranges as N0. No guard is widened afterwards.
- An out-of-range arrival under noise stays in the report with its observed time and symbol, even when that symbol is correct.
- The constant is defined once, `arrival_bound.GUARD_NS = 50`. eligibility_v5.py reads it from there.
