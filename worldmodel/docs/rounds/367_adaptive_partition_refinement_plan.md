# Round 367 preregistration: adaptive partition refinement

## Motivation

ABI v36 can identify prefixes whose representation-risk bound is too large, but it can
only abstain. The next layer should propose a deterministic refinement of time cells so
that long propagation intervals are split before uncertainty becomes unusable.

## Proposed method

For each unusable prefix, bisect the responsible predecessor cell in time. Recompute
Taylor cells and all nested evidence through the existing APIs; no certificate may be
edited in place. Refinement is bounded by a caller-declared maximum depth and minimum
cell duration. Candidate choice must be deterministic: highest normalized inflation
first, then partition ID, sensor ID, contact ID, and cell order.

The refinement layer is proposal-only. It must distinguish:

- `refinement proposed`;
- `accepted after replayed refinement`;
- `refinement budget exhausted`;
- physical invalidity or hybrid ambiguity.

ABI v37 returns one proposal and does not edit or replay certificates. Select the
unusable prefix with highest normalized inflation, then partition/sensor/contact/order
ascending. Within its history select the predecessor interval maximizing $wE_J$;
ties use lower cell order. If no positive contribution is refinable, report budget
exhaustion. Bisect at the exact floating midpoint.

Child IDs are frozen FNV-1a-64 hashes of the domain tag `WMREFINE37`, evidence hash,
parent cell ID, and side byte 0 or 1. Zero or collision with any existing/other child ID
is an atomic failure. ABI v37 is proposal-only; replay and acceptance of the proposed
mesh are deferred to the next round.

## Preregistered gates

1. already-useful partitions remain exact identities;
2. proposed bisection halves the targeted $wE_J$ contribution;
3. refined cells cover the original interval without gaps or overlap;
4. deterministic candidate selection and ID derivation;
5. depth/minimum-duration exhaustion is distinct from physical invalidity;
6. hybrid ambiguity remains an atomic abstention;
7. nested ABI v36/frame/unit/provenance binding;
8. minimum duration, depth, capacity, nonfinite, duplicate, and alias atomic failure;
9. partition permutation and representation invariance within declared limits;
10. rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish bounded deterministic time-cell refinement for the frozen risk
metric. It will not establish optimal meshes, guaranteed threshold satisfaction for
every problem, convergence under unlimited refinement, event detection, WCET, hardware
safety, deployment, or execution authority.
