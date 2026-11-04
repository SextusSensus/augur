# Round 374 preregistration: full-lineage mesh reconstruction

## Motivation

Round 373 found a bounded eight-slot construction that certifies every refined transition
and reduces the ABI v36 maximum. ABI v42 will implement that construction natively as a
new layer, leaving ABI v38 unchanged as historical evidence.

## Proposed contract

ABI v42 takes ABI v38 inputs and certificate, replays them, then reconstructs every
lineage from its order-zero extended set across the candidate cells. It removes only
exact zero-amplitude placeholders; propagates nonzero generators and curvature; assigns
collision-checked fresh remainder roles; outwardly encloses cell Q/J intervals; and uses
a deterministic compatible-axis merge only when adding a new pure slack axis would exceed
eight slots.

Compatible merge candidates must be pure, nonnegative, and on the required axis. Choose
the smallest magnitude, then lowest generator ID. The candidate's ID becomes the current
destination remainder ID; its magnitude is enlarged by outward-rounded required slack.
No correlated generator may be merged under this rule.

## Preregistered gates

1. every reconstructed set contains its declared Q/J/curvature cell interval;
2. every nonzero predecessor generator and curvature generator propagates exactly unless
   explicitly consumed by a documented compatible-axis merge;
3. remainder IDs are collision-free and pure at every destination;
4. all seven frozen ABI v35 transitions are certified;
5. ABI v36 maximum is strictly below ABI v38 baseline and matches the independent probe;
6. hybrid ambiguity remains an atomic abstention;
7. lineage, cell, frame, unit, sensor, contact, partition, and provenance binding;
8. no compatible merge, capacity, duplicate, impure axis, nonfinite, certificate, and
   alias failures are atomic;
9. source permutation and exact zero-placeholder representation preserve output geometry;
10. deterministic replay, fixed allocation, rollback, package, C17, timing, and authority.

## Decision rule

ABI v42 passes only if it certifies all frozen transitions within eight generators and
reproduces the independent maximum $7.502187651193396\times10^{-9}$ within declared
IEEE-754 comparison semantics. A ninth slot may not be added after observation.

## Claim boundary

Passing establishes one bounded native full-lineage reconstruction. It does not establish
zero-loss refinement, threshold satisfaction, iterative convergence, arbitrary dynamics,
WCET, hardware safety, deployment, or execution authority.

