# Round 367: adaptive partition-refinement proposal

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-367-adaptive-partition-refinement.json`; package 0.37.0 passes
**40/40** native tests.

## Proposal rule

ABI v37 replays ABI v36 and returns at most one refinement proposal. It never edits the
mesh or claims the proposed children are certified. Unusable prefixes rank by decreasing
normalized inflation, then increasing partition, sensor, contact, and cell order. In
the selected prefix history, the predecessor cell with greatest $wE_J$ is chosen;
ties use lower order.

For parent interval $[a,b]$, the proposal uses $m=a+(b-a)/2$ and reports children
$[a,m]$ and $[m,b]$. With frozen $E_J$, each time-propagation contribution is half of
the parent's:

$$
(m-a)E_J=(b-m)E_J=\tfrac12(b-a)E_J.
$$

Child IDs are collision-checked FNV-1a-64 derivations over the domain tag
`WMREFINE37`, refinement evidence hash, parent ID, and side byte.

## Scientific finding

Time refinement cannot cure every form of representation loss. The accepted physical
fixture's reduction loss is Q-only, so every $wE_J$ contribution is zero. ABI v37
correctly reports budget exhaustion rather than proposing a meaningless split. The
nonzero derivative-risk halving and interval tiling properties are verified
analytically; constructing and replaying a physically consistent refined mesh is
deliberately deferred to ABI v38.

Useful-input identity, depth and minimum-duration exhaustion, hybrid abstention,
nested mutations, capacity/nonfinite/alias controls, source permutation, 32 replays,
allocation inspection, strict C17/C++17 compilation, metadata, and 40 regressions pass.
This proposal layer never publishes fused evidence.

## Claim boundary

This establishes a deterministic bounded proposal rule, not acceptance of a refined
mesh. It does not prove end-to-end threshold improvement, optimal refinement, event
detection, unlimited-refinement convergence, WCET, hardware safety, deployment, or
execution authority. The overall project remains open.
