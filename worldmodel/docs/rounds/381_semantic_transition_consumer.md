# Round 381: semantic transition consumer

## Result

**PASS.** ABI v45 consumes negotiated ABI v44 Q/J affine states and applies the declared
linear transition while preserving the authority distinction between exact semantics,
geometric-only reachability, and no transition.

## Verified behavior

- capacity-nine exact inputs: 9 exact transitions;
- capacity-four box inputs: 4 exact and 5 geometric-only transitions;
- capacity-eight exact policy: 8 exact and 1 explicit no-transition result;
- centers and every affine axis match the independent matrix calculation exactly;
- semantic IDs remain stable;
- geometric-only output encloses the independently propagated coarsened set;
- nonfinite curvature, negative duration, evidence, certificate, and alias failures are
  atomic;
- native/C17 suite: 48/48;
- robot execution authority remains false.

The transition is

$$
q^+=q+h j+\tfrac12h^2\bar k,\qquad j^+=j+h\bar k,
$$

with every existing affine axis mapped by $(g_q,g_j)\mapsto(g_q+h g_j,g_j)$.

## Important limitation

The curvature request is a center value only. ABI v45 does not carry a bounded curvature
axis and therefore does not reproduce the complete uncertain Taylor transition from the
earlier lineage certificates. It proves generic negotiated-state propagation, not full
physical uncertainty propagation.

Implementation: `native/worldmodel_semantic_transition.cpp`. Verifier:
`experiments/381_semantic_transition_harness.py`. Receipt:
`data/round-381-semantic-transition.json`.

## Claim boundary

This establishes one linear Q/J consumer. It does not establish bounded curvature,
nonlinear/contact dynamics, planning, learned causality, WCET, safety, or deployment.

