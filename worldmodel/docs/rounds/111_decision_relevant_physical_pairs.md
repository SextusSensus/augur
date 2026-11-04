# Round 111: Decision-Relevant Physical Pair Learning

Date: 2026-08-09  
Result: **not accepted (10/11 gates)**  
Evidence: `data/round-111-decision-relevant-physical-pairs.json`

Round 111 weights source physical pair equations by analytic relevance across
the frozen goal suite while preserving the same goal-independent inference
schema. All four alpha candidates pass physical and whole-system state/mechanism
dependence constraints. Isolation, exact state crossing, lineage, and
fresh-process reproduction pass.

The selected alpha is `1`. Source/untouched physical error is
`0.30855/0.19027`; state/mechanism degradation is `14.99%/13.60%`. Source and
untouched regret are `0.16237/0.08208`, and untouched Spearman is `0.69478`.
The mildest alpha `0.5` reaches source regret `0.16048`, still worse than Round
110's unweighted `0.15232`; larger weights degrade monotonically overall.

Decision-relevance weighting is therefore rejected. It overemphasizes large
oracle separations rather than correcting the calibration of predicted local
physical effects. Round 112 should return to the unweighted Round 110 fit and
test a small preregistered gain on the goal-independent residual correction.

Evidence SHA-256:
`6bb01b7313cdcfa93129da6bf2ce594cd6918211b0a9b083c90f72078b1dd24e`.
