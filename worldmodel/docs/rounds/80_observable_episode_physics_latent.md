# Round 80: Observable Episode-Physics Latent

Date: 2026-08-09  
Result: **rejected (7/10 gates passed)**  
Evidence: `data/round-80-observable-episode-physics-latent.json`

## Estimator

Round 80 maps each initialized transition to eight observable coordinates:
speed decay, dissipation, action tracking, path efficiency, velocity response
per impulse, impulse per action speed, lateral response, and contact. Median and
interquartile range produce a 16-coordinate episode fingerprint. All 3,136
initialized rows succeed; all 56 roots refuse as specified. Friction, context,
role, depth, and simulator identity are not estimator inputs.

## Identifiability results

The audit-only ridge decoder selects ridge 100. Source leave-one-context mean
absolute friction error is `0.277` and worst error `0.566`, exceeding limits
`0.20` and `0.30`. Untouched unseen MAE is `0.220` and maximum error `0.286`,
which pass their diagnostic gates, but ordering across all eight contexts is
weak: Spearman rho is `0.286` versus `0.80`.

Shuffled source labels increase held mean error by 59.83%, showing some genuine
signal. Removing action/contact/impulse coordinates increases error by only
15.47%, below the required 20%. Geometry-only error is 39.07% worse than the
full fingerprint, and fingerprints differ inside repeated geometry groups, so
the latent is not simply a geometry encoding.

## Scientific interpretation

Observable history contains physical signal, but not a stable friction ordering
under the current five-source design. Friction, gap, and lateral offset are not
fully crossed; each source context represents one coupled mechanism/geometry
combination. With only five episode fingerprints and 16 aggregate coordinates,
leave-one-context decoding is underidentified and dominated by regularization.

The external MAE pass does not override failed source identifiability and
ordering. Integrating this latent into the transition model would be premature.

## Claim boundary

No episode-physics latent identifiability claim is accepted. The fingerprint
remains an experimental diagnostic. No transition improvement, recursion,
planning, policy, hardware, safety, or deployment authority follows.

## Identities

- core SHA-256: `2415f02c9d71ac1697d90aa7e9a25611e4b03e6b01e4f7d9bb75a40f21c426b2`;
- evidence SHA-256: `3cd48ac795179412dfa164ac34f69213ccdd9b76f6b59c4ca0bef42827b6d69f`.

## Next falsifiable step

Preregister a factorial source-mechanism dataset that independently crosses
friction, surface gap, and lateral offset while preserving separate untouched
interpolation values. Regenerate structured trajectories, rerun the frozen
latent audit, and only then consider latent-conditioned transition heads.
