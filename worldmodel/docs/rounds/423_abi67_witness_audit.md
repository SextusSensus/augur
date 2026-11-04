# Round 423 ABI v67 witness-sufficiency audit

## Result

**SUFFICIENT.** Logical ABI v67 retains every active ABI v66 node certificate, node and
parent identities, parent transition, depth, complete edge and leaf transition tables,
tree/depth counts, observed depth, event horizon, common identities, and provenance.

These witnesses are sufficient to recompute root uniqueness, parent-before-child
topology, depth increments, parent-edge ownership, target-to-child source continuity,
global edge uniqueness, exact once-only child-or-leaf edge accounting, leaf validity,
event monotonicity, observed depth, horizon, and component abstention propagation.

## Canonical ordering requirement

The native validator requires parent-before-child input order. Canonical ABI v87 must
derive a deterministic topological order: root first, then available nodes ordered by
`(depth, parent_node_id, parent_transition_id, node_id)`. Edge and leaf tables must be
sorted independently by transition ID. Equivalent valid sibling permutations must share
canonical bytes.

No logical ABI v67 witness correction is required.

