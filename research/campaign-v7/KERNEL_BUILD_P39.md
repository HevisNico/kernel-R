# The Lean kernel build pinned by P-39

`kernel-build-P39/` is the rehearsal's Lean kernel build, byte for byte: the 12 `.olean` files and `KERNEL_BUILD.json`.
Its `checks_v7.kernel_build_sha` is the P-39 pin, 95a1b57831fc52831dd2aa7d1a061a5fcb5c7cd98d843ddef987b2cf306b375a.

It is kept because a rebuild cannot reproduce that sha: `KERNEL_BUILD.json` records the build's wall time ("seconds"),
which the sha covers. A rebuild with the pinned Lean 4.35.0 and the pinned sources gives the same `.olean` files and a
different sha.

The analysis's seal regeneration (C.10) is given this folder: `analysis_v7.py published REMOTE campaign OUT
kernel_build=research/campaign-v7/kernel-build-P39 text_commit=…`, run from a checkout of this branch. Nothing else reads it.
