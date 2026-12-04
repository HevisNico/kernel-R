# Pilot of the extension: tooling check, not counted

Run on the coordinator's machine before any counted run, to check every step of [PLAN_EXT.md](../PLAN_EXT.md).
Nothing here enters the extension's counts.

## Phase 1

One job, `P1_XOR3_63563_mask_out_N1`, noise seed 6356350, went through `runner.py`, `bundle.py`, `ingest.py` and
`compare_ext.py`. It **held**: c3_0 flipped as predicted (+2.679 mV predicted, +2.673 mV observed), and the other
three signs were the predicted ones. Files: `phase1/`, `RESULTS_phase1.json`.

## Phase 2

Two groups on XOR3_63563, at 60 °C (tt) and at 27 °C (ss):
- the stage-D chain at the condition, then its predictions, then the runs `ref`, `mask_or_g1` and `mask_out`;
- the chains were run by `condchain.py` directly and then handed to `runner.py`, which ran the predictions and the
  runs.

**6 runs, 6 held.**
- Each started from that condition's stage-D memories bit for bit.
- Every word was the predicted one; at 60 °C three units need one write more than at 27 °C (`sssFF` for `ssFF`).
- Every final gap was within 1.4 µV of its prediction.
- The 13 decks of each chain carry the requested temperature and corner.
- The sign of every cell, before writing and at the end of training (`ref`), is the same as at 27 °C, tt.

Files: `phase2/`, `RESULTS_phase2.json`.

**A real container restart** happened during the pilot, at 00:37 UTC. All processes died; files survived.
- On its next call, `runner.py` recorded the two runs that were in progress (`T27_ss` `mask_or_g1` and `mask_out`)
  as interrupted.
- It kept their folders (`*.interrupted1`, not packed) and ran each once more; both held.
- History: `STATUS_phase2_final.json`.

## Defects found and fixed before any counted run

| Found | Fixed in |
|---|---|
| `runner.py` cut a phase-2 group name at the last underscore (`mask_or_g1`, `mask_out`) | `group` field in every phase-2 job (`jobs.py`), used by `runner.py` and `bundle.py` |
| `runner.py` did not follow a job still alive from an earlier call | jobs found running and alive are followed until their process ends |
| `ingest.py` took a chain's `seal/MANIFEST.json` for the bundle's own manifest | only the bundle's top-level manifest and status are special |
| the session of a run needs the SKY130 models in the repository clone itself | `setup_worker.sh` clones them into `research/circuit/pdk` |
