# Round 166: Bootstrap Coverage Audit

Date: 2026-08-10  
Decision: accepted falsification, 9/9 gates  
Training calls: 0

## Question and protocol

Do nominal 90% whole-cluster RMSE intervals achieve acceptable repeated-
population coverage with 18 clusters? The frozen audit uses 1,000 populations,
512 resamples, and analytically known RMSE under symmetric Gaussian, skewed
exponential, and balanced heteroscedastic Gaussian cluster effects. Minimum
acceptable empirical coverage is 0.87. Percentile bootstrap is primary and BCa
is the preregistered fallback.

## Falsification result

| Scenario | Percentile | BCa |
|---|---:|---:|
| symmetric Gaussian | 0.820 | 0.832 |
| skewed exponential | 0.754 | 0.778 |
| heteroscedastic Gaussian | 0.835 | 0.864 |

Neither method clears 0.87 in every scenario. Every 95% Wilson upper endpoint
is also below nominal 0.90, so this is not explained by Monte Carlo ambiguity.
No method is accepted and the threshold is not changed after observation.

The audit is deterministic and user-runnable. Its 512 by 18 cluster-index array
has SHA-256 `78654955d69c3f370f12373d2e906c65f5b2b8e9d7b0a93726efb381e8153230`;
the stable audit ID is `f3244b0279d764df`. Threshold mutation and overwrite are
rejected. Round 165 reports now serialize `coverage_calibrated=false`.

## Boundary and next proof

Accepted claim: percentile and BCa cluster-bootstrap RMSE intervals are not
coverage-calibrated for the audited 18-cluster regimes. This does not prove
failure for every distribution or cluster count. Descriptive bounds remain
available, but they cannot be called validated confidence intervals.

Round 167 should preregister a physically bounded cluster-loss contract and test
a finite-sample concentration interval on the same known populations, including
its likely width and abstention behavior for out-of-bound predictions.
