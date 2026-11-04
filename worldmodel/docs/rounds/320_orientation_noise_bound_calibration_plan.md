# Round 320 preregistration: orientation-noise bound calibration

Round 319 is conditional on a declared geodesic orientation-error bound. Calibrate
that bound from paired reference and observed orientations before using it in jerk
extraction.

Compute each residual as the geodesic norm of
`Log(R_observed R_reference^T)`. Use exact integer microradian quanta and grouped
split conformal calibration by sensor device, orientation-estimator version, and
motion regime. Calibration and sealed evaluation pairs must be disjoint. Unknown
groups abstain. Reference provenance must state whether it is synthetic truth,
metrology, motion capture, or another estimator; only the declared provenance may
be claimed.

The sealed harness must test:

1. analytic geodesic residuals, sign symmetry, and global-frame invariance;
2. exact upward microradian quantization and finite-sample conformal rank;
3. held-out marginal coverage with exact binomial confidence intervals;
4. calibration/evaluation isolation and canonical integer serialization;
5. group dispatch and abstention for unknown device/version/regime;
6. unchanged propagation of the calibrated bound through Round 319 jerk scores;
7. explicit provenance in every calibration artifact;
8. malformed rotations, overlaps, hashes, finite work, and non-granting authority.

Passing may establish synthetic or declared-reference marginal orientation-error
coverage for supported exchangeable groups. It cannot establish reference truth,
real deployment exchangeability, partial-view correctness, hardware safety, or
authority.

