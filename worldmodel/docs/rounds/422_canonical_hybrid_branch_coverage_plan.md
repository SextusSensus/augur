# Round 422 preregistration: canonical hybrid branch-coverage layer

## Objective

Canonicalize logical ABI v66 one-dimensional closed-interval branch coverage over one to
eight ABI v84 transition children, completing the originally declared ABI v66 portability
target.

## Gates

1. encode coverage provenance, declared/covered bounds, class, overlap count, common
   identities, and canonically sorted guard/transition/target/digest tuples;
2. prove equivalent branch-input permutations produce identical canonical bytes;
3. bind all ABI v84 children and recompute duplicate, common-source, event, and identity
   constraints;
4. recompute closed-domain coverage frontier and positive-width overlap pairs exactly;
5. reproduce disjoint, overlapping, uncovered, singleton, and component-abstention cases;
6. reject guard, class, overlap, frontier, identity, digest, child-order, malformed, count,
   NaN, and capacity tampering atomically;
7. report parent, expanded-tree, and content-addressed-DAG sizes separately;
8. expose deterministic C17/package ABI v86 and pass the full dependency suite;
9. mark full logical ABI v50-v66 canonical portability only if every chain gate passes;
10. preserve no runtime, hardware, or execution authority.

## Claim boundary

Passing completes portable serialization of the declared logical ABI v50-v66 chain. It
does not establish arbitrary-dimensional guard geometry, scenario-tree portability,
runtime safety, hardware control, or deployment authority.

