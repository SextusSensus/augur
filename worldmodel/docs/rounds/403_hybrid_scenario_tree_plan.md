# Round 403 preregistration: bounded hybrid scenario tree

## Objective

Compose ABI v66 branch families and ABI v64 transitions into a bounded hybrid scenario
tree so all declared physically possible successors are propagated through later events
without selecting or silently pruning one future.

## Mathematical contract

For root uncertainty set `X_0`, branching relation `B`, and reset/local propagation map
`F`, construct finite layers

`X_(k+1) = union_{x in X_k} union_{j in B(x)} F_j(x)`.

The implementation stores separate certificate-bearing nodes rather than replacing the
union by an uncertified convex hull. Every child must have exactly one declared parent,
and its source local certificate must equal the parent's target certificate byte for byte.
All possible children of each covered branch family must remain present.

## Gates

1. replay and byte-bind every ABI v66 branch-family and ABI v64 edge receipt;
2. bind tree ID/revision, root, depth, clock, state lineage, embodiment, and provenance;
3. require exact parent-target to child-source certificate continuity;
4. require every non-root node to have exactly one earlier parent and reject cycles;
5. require all target modes retained by each ABI v66 family to appear as children;
6. bound depth, nodes, edges, and event horizon with fixed allocation;
7. propagate abstention if any reachable family is uncovered or any required edge abstains;
8. reject orphaned, duplicate, reordered, pruned, stale, or identity-mismatched evidence
   atomically;
9. deterministic C17/package surface with no branch choice and false execution authority;
10. disclose finite-tree, supplied-branch, exponential-growth, probability, Zeno, and
    hybrid-completeness limits.

## Claim boundary

Passing will establish finite certificate continuity and declared-branch retention in a
supplied bounded scenario tree. It will not prove unknown branches absent, assign branch
probabilities, choose an action or path, solve unbounded hybrid reachability, approve
hardware, deliver commands, or authorize execution.

