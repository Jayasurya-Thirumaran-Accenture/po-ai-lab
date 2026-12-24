# Capstone dataset: Mobile Key Sharing (Section 8.1)
Synthetic data for running all four stages on a second feature without step-by-step help.

Switch the agents to this dataset by setting `LAB_DATASET=capstone` in `.env`. Outputs are then
saved as `C1-…` to `C4-…` so they never overwrite the core lab results.

| Stage | Command |
|---|---|
| 1 | `python -m lab.cli discover "mobile key sharing"` then `python -m lab.cli verify C1-discovery.json` |
| 2 | `python -m lab.cli stories FRD-MKS-001` then `python tools/validate_stories.py out/C2-stories.json --frs 7` |
| 3 | `python -m lab.cli ux-audit "Frames Share, Shared, Revoke; states default, limit-reached"` (offline captures only) |
| 4 | `python -m lab.cli trace "Missing Requirement"` |

There is no running capstone app; Stage 3 uses the offline captures in `app-capture/`.
