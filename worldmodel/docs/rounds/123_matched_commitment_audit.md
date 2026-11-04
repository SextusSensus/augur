# Round 123: Matched Commitment Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-123-matched-commitment-audit.json`

Round 123 changed only controller structure. Each committed episode used the
same Round 120 predictor and exactly the same first selected program as its
paired Round 121 replanning episode, then executed that program without
replanning. All 1,536 pairs, initializations, dispatches, bounds, lineage, and
fresh-process replay passed.

| Partition | Replanning cost | Matched commitment cost | Replanning minus commitment |
|---|---:|---:|---:|
| Source | 0.30385 | 0.33227 | -0.02843 |
| Held-out friction | 0.27776 | 0.28843 | -0.01067 |
| Held-out velocity | 0.28960 | 0.37910 | -0.08949 |
| Joint held-out | 0.28533 | 0.34432 | -0.05899 |

Replanning has lower mean cost on every partition, including both failed
friction populations. Commitment therefore does not reproduce the old fixed
advantage. The next causal boundary is the predictor-policy combination: compare
initial rankings and realized outcomes from the old local predictor and the
calibrated full-horizon predictor under identical committed execution.
