# Round 383: certified interval materialization

## Result

**PASS.** ABI v47 converts semantic affine states into deterministic outward-rounded
coordinate intervals while retaining whether the source was exact, geometric-only, or
absent.

## Algorithm

For each coordinate, axis magnitudes are sorted by `(magnitude, semantic ID)`. Every
partial sum is advanced with `nextafter(...,+infinity)`. The lower and upper endpoints are
then separately advanced toward negative and positive infinity. This canonicalizes storage
order without modifying any source axis.

## Evidence

- high-precision Decimal reference enclosed for every frozen-chain endpoint;
- exact sources: 9, geometric-only sources: 0, no interval: 0;
- coarsened run: 4 exact and 5 geometric-only intervals;
- limited run: 8 exact and 1 explicit no-interval receipt;
- reversed axis storage produces byte-identical direct output;
- smallest subnormal and mixed-scale terms remain enclosed;
- finite endpoint overflow fails atomically;
- algorithm, evidence, certificate, and alias errors are atomic;
- deterministic replay and 50/50 native/C17 tests;
- no hardware or execution authority.

The direct generic entry point `wm_materialize_affine_state_interval` enables numerical
edge-case verification without forging an upstream ABI v46 certificate. The certified
chain entry point still replays and byte-binds the entire source lineage.

Implementation: `native/worldmodel_interval_materialization.cpp`. Verifier:
`experiments/383_interval_materialization_harness.py`. Receipt:
`data/round-383-interval-materialization.json`.

## Claim boundary

Coordinate intervals discard correlations. This round establishes conservative,
reproducible materialization only; it does not establish collision safety, action
selection, WCET, or deployment authority.

