"""Skip the tests that call Lean through `lake` when `lake` is not on PATH (run them with pytest).

The test files themselves are not changed: their SHA-256 are recorded in the campaigns' metadata and validation files,
and each folder's `source_hashes()` covers every .py file next to them, so this file sits one level up.

With `lake` on PATH, build the Lean package these tests call first, or they fail with a "bridge failed ... readiness" error:
`lake build` in research/self-certifying-learning (the refresh experiments and refresh-contract-rupture), in
research/refusal-recovery (refusal-recovery and recovery-v4) and in research/fixed-boundary-v5.
"""
from pathlib import Path
import shutil

import pytest

HERE = Path(__file__).resolve().parent

# test file (relative to research/) -> the tests in it that run `lake env lean`; "*" means every test in the file
NEEDS_LAKE = {
    "fixed-boundary-v5/test_synthetic.py": {
        "test_independent_observation_kernels",
        "test_rate_violation_discards_carry_without_false_fresh_claim",
    },
    "adaptive-refresh-experiment/test_synthetic.py": {
        "test_ambiguous_exceedance_is_not_violation",
        "test_demonstrated_violation_discards_carry_and_refuses",
        "test_native_adaptive_handoff_and_reopening",
        "test_unknown_high_rate_or_negative_reserve_is_not_accepted",
    },
    "discrete-refresh-experiment/test_synthetic.py": {"test_native_lean_decisions_and_reopening"},
    "refresh-contract-rupture/test_synthetic.py": {
        "test_ambiguous_is_not_proven",
        "test_violation_refuses_even_with_ample_reserve",
    },
    "refusal-recovery/test_synthetic.py": "*",
    "recovery-v4/test_synthetic.py": {
        "test_admission_after_delivery_does_not_claim_predelivery_safety",
        "test_root_alone_does_not_authorize_insufficient_entry",
    },
}


def pytest_collection_modifyitems(config, items):
    if shutil.which("lake"):
        return
    skip = pytest.mark.skip(reason="needs Lean: `lake` is not on PATH")
    for item in items:
        try:
            rel = item.path.resolve().relative_to(HERE).as_posix()
        except ValueError:
            continue
        names = NEEDS_LAKE.get(rel)
        if names == "*" or (names and item.name in names):
            item.add_marker(skip)
