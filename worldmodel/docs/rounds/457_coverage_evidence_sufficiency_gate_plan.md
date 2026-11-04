# Round 457 preregistration: conditional coverage-evidence sufficiency gate

## Objective

Compare every ABI v120 per-axis simultaneous lower bound against a declared minimum
acceptable marginal coverage threshold \(\tau\in(0,1)\). Return evidence-sufficient
only when

\[
\min_i L_i\ge\tau,
\]

using the recomputed weakest axis. Otherwise return evidence-insufficient, preserving
the limiting axis and margin. This is a model-evidence gate, not a hardware safety gate.

## Preregistered gates

1. reproduce strict-failure, exact-boundary, and positive-margin comparisons;
2. accept a canonical exact rational threshold and compare its floating representation
   under an explicit deterministic tolerance contract;
3. independently validate and content-bind ABI v120, recompute its per-axis formula,
   and preserve assumption/failure-probability lineage;
4. reject stale identities, noncanonical/out-of-range thresholds, malformed numerical
   bounds, inconsistent weakest axes, hidden tails, reserved data, and aliases atomically;
5. propagate ABI v120 abstention without declaring sufficiency or insufficiency;
6. expose deterministic C17 ABI v121 while keeping IID proved, distribution-shift
   robustness, joint coverage, safety, policy, hardware, and execution authority false.

## Claim boundary

Passing will establish that the supplied conditional statistical lower bounds meet a
declared evidence threshold. It will not prove their IID premise, validate the choice of
threshold, imply collision or control safety, approve hardware, or authorize actions.

