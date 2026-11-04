# Round 81: Factorial Mechanism Dataset

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-81-factorial-mechanism-dataset.json`

## Dataset

Round 81 reuses the exact isolated PyBullet physics, seven actions, and
three-transition exhaustive tree while independently crossing:

- five source and three untouched interpolation friction values;
- two surface gaps;
- three lateral offsets.

The result contains 48 contexts, 2,736 nodes, and 19,152 branches: 11,970
source and 7,182 external. Every sibling pre-state matches, every child pre-
state equals its parent post-state, outputs are finite, and maximum kinetic
energy is `0.292 J` against a `20 J` limit. Independent full regeneration
matches exactly.

## Frozen latent re-audit

The unchanged Round 80 fingerprint now identifies friction when validation
holds out complete friction values across all geometries. Ridge `0.01` wins.

- held-source mean absolute error: `0.0983`;
- held-source worst absolute error: `0.2772`;
- untouched unseen mean absolute error: `0.0273`;
- untouched unseen maximum absolute error: `0.0717`;
- geometry-averaged Spearman rho across eight friction values: `1.000`.

Shuffle error rises 197.10%, signal-removal error 129.63%, and geometry-only
error 286.39%. The fingerprint therefore contains mechanism information beyond
layout under the factorial design.

## Scientific interpretation

Round 80's failure was primarily experimental underidentification. Crossing
mechanism and geometry changes the same fixed estimator from unreliable to
strongly identifiable without architecture tuning. This establishes data
design as part of the world-model architecture: causal factor coverage cannot
be replaced by a more flexible predictor on confounded episodes.

## Accepted claim and boundary

Round 81 accepts a **factorial simulated mechanism dataset and observable
episode-physics latent identifiability** on it. The fingerprint aggregates the
full exhaustive episode tree; it is not yet an online latent obtainable from a
single robot trajectory. No latent-conditioned transition, recursion, planning,
policy, hardware, safety, or deployment authority follows.

## Identities

- core SHA-256: `3cab29d632be8eaa7e957bca8d790c1e9b83dd7379e88ebb4aa8b51eb2ea5d69`;
- evidence SHA-256: `af6373c255c1b6bf95d8254e66cc0bf3b8eac11e2cbb456bad118f2d68560933`.

## Next falsifiable step

Preregister a short executable calibration-probe sequence. Estimate the same
physics latent from only that causal prefix, compare candidate probes by
held-friction identifiability and energy/contact cost using source data, then
evaluate one frozen probe on untouched friction values.
