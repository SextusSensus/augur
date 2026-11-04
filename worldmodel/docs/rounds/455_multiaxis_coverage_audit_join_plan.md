# Round 455 preregistration: complete multiaxis coverage-audit join

## Objective

Join exactly one ABI v118 held-out coverage-audit receipt to every ordered axis in an
ABI v117 conformal uncertainty receipt. Preserve each axis's successes, trials, and
reduced empirical fraction, and report the weakest observed axis without pooling away
axis-specific failure.

## Preregistered gates

1. accept a complete, order-independent set of one audit receipt per ABI v117 axis;
2. bind every ABI v118 receipt by content identity and its corresponding ABI v116 bound;
3. require a common audit dataset, split, partition, source, sensor, embodiment, and
   action-space context while preserving ordered axis/unit correspondence;
4. reject omissions, extras, duplicate axes, duplicate receipts, stale identities,
   mismatched bounds or contexts, malformed receipts, hidden tails, reserved data,
   overflow, and aliases atomically;
5. select the weakest empirical axis by exact rational comparison using cross-products
   with checked integer overflow and deterministic axis-ID tie-breaking;
6. propagate any upstream ABI v117 or ABI v118 abstention to an aggregate abstention;
7. expose deterministic C17 ABI v119 without pooling trials or creating a confidence,
   exchangeability, universal-coverage, safety, or execution claim.

## Claim boundary

Passing will establish completeness and identify the minimum empirical per-axis
coverage over the supplied audit receipts. It will not prove joint trajectory coverage,
statistical independence, exchangeability, a population confidence bound, sensor truth,
hardware safety, or authority to execute an action.

