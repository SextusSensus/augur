# Round 145: Anchor Fit/Calibration Role Assignment

Date: 2026-08-09  
Result: **accepted manifest; 7/7 gates passed**  
Evidence: `data/round-145-anchor-fit-calibration-role-assignment.json`  
Evidence SHA-256: `16e487e8dd7de3dd9caa5ac06f3735c981a1f882c47e93c5495ee330028db2f4`

Round 145 seals disjoint roles for every Round 144 source anchor without
semantically parsing the 114.6 MB population. The harness hashes that immutable
artifact for lineage but consumes physical geometry only from the Round 142
probe records selected in Round 143. It reads zero rollout targets, post-states,
contacts, residuals, or reserved validation outcomes.

The manifest assigns 9,720 complete programs to model fit and 7,560 to
conformal calibration. Roles are constant across all three solver iteration
settings and preserve the inherited program, geometry, and reflection
factorials. The independently reproduced manifest SHA-256 is
`cdb14ab9865ce9aa879c59b1e83a40348045179b2b76f719f94b24ec1e450dd7`.

The split is deliberately a regime stress rather than a random IID partition.
Maximum nearest opposite-role distance is `2.80191` fit-to-calibration and
`2.78758` calibration-to-fit for cone-off. For cone-on it is `5.26295` and
`3.35528`. These large gaps do not invalidate role authority, but they prohibit
assuming local interpolation or treating calibration success as trivial.

No model has yet been fitted or calibrated. Accepted authority covers only the
immutable row-role manifest.

