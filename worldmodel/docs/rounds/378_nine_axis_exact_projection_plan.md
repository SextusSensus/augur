# Round 378 preregistration: nine-axis exact projection

## Objective

Implement a proposal-only native layer that expands ABI v42 compatible-merge receipts,
projects the full semantic generator set into a fixed nine-axis certificate, and proves
zero representation loss without modifying legacy ABIs v33–v42.

## Contract

The layer must replay and byte-bind ABI v42. For every merge receipt it restores the
original axis magnitude under the propagated generator ID and creates the recorded fresh
slack under the displaced remainder role. Unmerged sets are copied exactly. No inferred
split is allowed without a receipt.

## Gates

1. all ABI v42 inputs and nested evidence replay exactly;
2. every source generator is copied once and every merge is reversibly expanded;
3. no output contains more than nine generators;
4. witness cell `4007` contains nine distinct nonzero semantic axes;
5. all Q/J interval radii equal the ABI v42 geometry after expansion;
6. all seven transitions preserve exact propagated identity;
7. all nine representation-loss metrics are zero;
8. missing, duplicate, inconsistent, nonfinite, capacity, provenance, and alias cases fail
   atomically;
9. storage and generator order do not change canonical geometry or identities;
10. deterministic replay, fixed allocation, package metadata, install surface, C17 layout,
    timing disclosure, and non-granting authority all hold.

## Decision rule

Pass only if native ABI v43 reproduces the independent Round 377 capacity proof and
achieves exact zero loss without changing the frozen threshold or any prior ABI artifact.

## Claim boundary

Passing would establish one exact nine-axis projection on the frozen fixture. It would
not prove nine is sufficient for arbitrary robots, learned dynamics, longer horizons, or
deployment.

