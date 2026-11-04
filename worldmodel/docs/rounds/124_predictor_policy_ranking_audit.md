# Round 124: Predictor-Policy Ranking Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-124-predictor-policy-ranking-audit.json`

Round 124 exactly reconstructed both initial rankings for all 1,536 matched
committed episodes. Selection agreement is low (`14.17%` to `28.70%`), so the
two predictors induce materially different policies.

| Partition | Old/new realized cost | Old/new preference accuracy | Old/new two-program regret |
|---|---|---|---|
| Source | 0.60246 / 0.33227 | 0.4583 / 0.3859 | 0.36239 / 0.09220 |
| Held-out friction | 0.26752 / 0.28843 | 0.4968 / 0.2922 | 0.07418 / 0.09509 |
| Held-out velocity | 0.51404 / 0.37910 | 0.5583 / 0.3641 | 0.27711 / 0.14216 |
| Joint held-out | 0.24090 / 0.34432 | 0.6942 / 0.2314 | 0.04834 / 0.15176 |

The old short-horizon predictor has lower regret and higher preference accuracy
on both failed friction partitions. For zero-displacement goals there, old/new
preference accuracy is `61.90%/7.14%`, realized cost is `0.00368/0.07539`, and
the old model selects `idle_constant` far more often. This localizes a
transferable short-horizon cue but does not yet identify its physical mechanism.
