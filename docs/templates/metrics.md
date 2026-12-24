# Lab metrics (copy to out/metrics.md)

## Quality and speed per stage (Section 10)
| Stage | Quality measure | Target | Result | Time taken (min) | Manual baseline |
|---|---|---|---|---|---|
| 1 · Discover | Verify pass rate; planted problems found (conflict, outdated pilot, email-only rule, injection) | 100%; 4 of 4 | | | 2–3 h |
| 2 · Specify | Validator pass rate; FR coverage; estimates within one step of team's final | 100%; 9 of 9; ≥ 80% | | | |
| 3 · Verify UI | Planted gaps found (recall); real gaps among reported (precision) | 7 of 7; ≥ 85% | | | |
| 4 · Trace | Correct origin; true gaps identified | 4 of 4; 2 of 2 | | | |
| All | Writes blocked without approval; within call budget | 100%; yes | | | |

## Cost, tokens and latency per run (Section 10.1, from out/run-log.csv)
| Stage | Prompt version | Model | Input tokens | Output tokens | Seconds | Cache hit |
|---|---|---|---|---|---|---|
| | | | | | | |

## Evals before a change (Section 10.2)
| Date | Change (one only) | Baseline score | New score | Cost / latency change | Ship? |
|---|---|---|---|---|---|
| | | | | | |
