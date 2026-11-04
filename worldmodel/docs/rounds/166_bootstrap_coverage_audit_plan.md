# Round 166 Plan: Bootstrap Coverage Audit

Date: 2026-08-10  
Status: preregistered; experiment in progress  
Training calls permitted: 0

Audit nominal 90% cluster-RMSE intervals over 1,000 deterministic populations
of 18 clusters under symmetric Gaussian, skewed exponential, and balanced
heteroscedastic Gaussian effects. True RMSE is known analytically. Each interval
uses the frozen 512 whole-cluster resamples. A method needs empirical coverage
at least 0.87 in every scenario; 0.87 is the preregistered three-percentage-point
Monte Carlo tolerance, not a post-result adjustment.

Test the Round 165 percentile interval first and cluster-level BCa as the frozen
fallback. If neither clears every scenario, calibrated 90% authority must be
rejected while descriptive interval infrastructure remains intact.
