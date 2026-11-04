# Round 368 preregistration: refined-mesh construction and replay

## Motivation

ABI v37 proposes child intervals but intentionally does not construct their physical
states or replay the certificate stack. Round 368 will turn one valid proposal into a
candidate refined Taylor mesh and require complete nested replay before acceptance.

## Proposed construction

Given parent $[a,b]$ and midpoint $m$, derive the left-cell residual/derivative center,
curvature interval, and affine generators from the parent start state. Derive the right
cell start state by exact Taylor propagation over $m-a$, preserving shared generator
IDs and adding curvature uncertainty constructively. Later cell orders shift by one.
The two children inherit partition, sensor, contact, frame, units, and provenance but
use ABI v37's collision-checked child IDs.

All cells, reduced sets, and certificates must be rebuilt in scratch output and replayed
through the existing APIs. No original certificate or caller input may be edited. If
the refined mesh exceeds fixed capacity, fails any nested physical gate, or remains
above the usefulness threshold, the operation abstains atomically.

## Frozen ownership and replay contract

ABI v38 owns fixed arrays of at most 128 candidate cells and 128 extended affine sets
inside its output certificate. A split requires one spare slot in both arrays. No
returned structure contains a pointer into scratch storage.

The candidate reuses each already replayed layer's request hash: cells retain the ABI
v31 partition hash and affine sets retain the ABI v34 reduction hash. ABI v38's own
nonzero construction hash identifies only the outer construction certificate. This is
necessary because changing a nested evidence hash would require constructing an entire
new request chain, not merely new evidence.

The implementation is one bounded transaction: replay ABI v37; construct candidate
arrays in local fixed-capacity scratch; replay ABI v31, v32, v34, v35, and v36 using
copied input wrappers that point at scratch; then copy complete pointer-free results to
the output. ABI v33 is not replayed because ABI v34's extended sets need not satisfy its
exact named-transition witness. ABI v37 is not recursively rerun on the candidate;
instead ABI v36 directly determines post-refinement usefulness.

If ABI v37 returns identity or budget exhaustion, ABI v38 returns the same nongranting
outcome without constructing a mesh. A proposed split whose parent extended set plus a
new curvature generator would exceed the eight-generator capacity abstains rather than
dropping uncertainty.

## Preregistered gates

1. child cells exactly cover the parent interval and preserve endpoint dynamics;
2. right-child state equals exact left-child Taylor propagation;
3. shared generators and curvature uncertainty propagate constructively;
4. complete ABI v31–v37 replay succeeds for a nondegenerate refined fixture;
5. usefulness improvement and remaining-above-threshold outcomes are distinguished;
6. hybrid ambiguity remains an atomic abstention;
7. child IDs/frame/unit/sensor/contact/partition/provenance binding;
8. capacity, ordering, nonfinite, duplicate, certificate mismatch, and alias failure;
9. source permutation and representation invariance within declared limits;
10. rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish one bounded refined-mesh construction and full replay. It will
not establish optimal meshes, guaranteed threshold satisfaction, general event-aware
integration, convergence, WCET, hardware safety, deployment, or execution authority.
