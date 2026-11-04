# Round 127: Passive-Decay Receding-Horizon Control

Date: 2026-08-09  
Result: **rejected; 9/10 gates passed**  
Evidence: `data/round-127-passive-decay-receding-horizon.json`

Round 127 froze prefix `2` and the complete Round 121 controller protocol, then
executed the Round 126 predictor over 1,536 episodes. All four baselines were
reused from immutable Round 121 records. Supervision, initialization, bounds,
goal isolation, lineage, and fresh-process reproduction passed.

| Partition | Round 121 controller | Passive-decay controller | Improvement from repair | Old fixed | Passive over fixed |
|---|---:|---:|---:|---:|---:|
| Source | 0.30385 | 0.29570 | 2.68% | 0.60246 | 50.92% |
| Held-out friction | 0.27776 | 0.26935 | 3.03% | 0.26752 | -0.69% |
| Held-out velocity | 0.28960 | 0.25646 | 11.44% | 0.51404 | 50.11% |
| Joint held-out | 0.28533 | 0.24636 | 13.66% | 0.24090 | -2.27% |

The repair improves every partition and reduces the old-fixed deficits sharply,
but it does not meet the preregistered requirement to beat fixed by at least
`3%` on every transfer partition. Realized controller authority remains
rejected. Threshold proximity is not acceptance.
