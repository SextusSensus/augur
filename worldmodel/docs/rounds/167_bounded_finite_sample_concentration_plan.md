# Round 167 Plan: Bounded Finite-Sample Concentration

Date: 2026-08-10  
Status: preregistered; implementation in progress  
Training calls permitted: 0

Estimate equal-weight causal-program object-position RMSE. Every coordinate
error must be at most 0.2 m or evaluation abstains. Apply a two-sided Hoeffding
bound to 18 independent cluster mean-squared losses in `[0, 0.04]`, then map the
mean-loss interval through the square root.

Across 1,000 known populations in bounded uniform, skewed, and heteroscedastic
regimes, empirical coverage must be at least 0.90 and mean width at most 0.14 m
in every scenario. Success validates the mathematics under declared bounded-
independent-cluster assumptions only; physical cluster independence remains a
separate provenance claim.
