# Round 317 preregistration: angular-jerk bound calibration

Round 316 proves conditional safety given `J_max`; the next scientific question
is how that bound is estimated and audited rather than hand-authored.

Implement a split-conformal upper bound over episode-level maximum angular-jerk
residuals. Calibration episodes and sealed evaluation episodes must be disjoint.
Use the finite-sample order statistic `ceil((n+1)(1-alpha))`, capped at `n`, and
report the resulting marginal episode coverage with an exact binomial confidence
interval. Keep groups by embodiment and motion regime; a deployment request with
no supported group must abstain rather than borrow an unrelated bound.

The sealed harness must test:

1. the exact conformal rank and deterministic bound on a declared calibration set;
2. held-out marginal coverage at the preregistered miscoverage level;
3. no reads from sealed evaluation while fitting the bound;
4. monotonic bounds as requested confidence increases;
5. group-conditional calibration and abstention for unseen embodiment/regime;
6. a safety fixture showing the calibrated bound reaches Round 316 unchanged;
7. replay, permutation invariance, malformed contracts, source/data hashes,
   finite work, and non-granting authority.

Passing may establish finite-sample marginal coverage for the declared exchangeable
episode populations. It cannot establish exchangeability in deployment, universal
conditional coverage, adversarial robustness, hardware safety, or authority.
