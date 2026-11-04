# Round 430: finite conservative risk frontier

## Result

**PASS.** Logical ABI v94 lifts ABI v93's strict pairwise relation to a bounded set of
up to 16 candidate-risk bundles. It returns a canonical non-dominated frontier, complete
directed relation matrix, exact chance-admissibility flags, and a named strict dominator
for every excluded admissible candidate.

## Construction

Candidates are sorted by candidate identity before any matrix position is assigned.
Every ABI v92 -> v91 -> v90 content chain is revalidated, and all candidates must share
objective, constraint semantics, embodiment, action space, clock domain, confidence
level, and exact chance denominator. A candidate is excluded only if an admissible peer
strictly dominates both its expected-loss and CVaR intervals. Equality, overlap, and
crossed criteria remain on the frontier.

## Evidence

- singleton and fully indeterminate sets are preserved;
- one-dominator and multiple-frontier cases reproduce exactly;
- an all-chance-inadmissible set returns a valid empty frontier rather than a winner;
- canonical certificate bytes and relation matrices are invariant under tested input
  permutations;
- every excluded admissible candidate has a nonzero, present strict-dominance witness;
- duplicates, mixed semantics/confidence/body/action space/clock, stale identities,
  capacity excess, nonzero hidden tail entries, and rational overflow reject atomically;
- runtime, hardware, execution, action-selection, policy, and safety authority stay false;
- package 0.94 exports C17 ABI v94 and all 97 native tests pass.

Verifier: `experiments/430_finite_risk_frontier_harness.py`. Receipt:
`data/round-430-finite-risk-frontier.json`.

## Claim boundary

The frontier is a conservative evidence set, not an action selector. Passing does not
establish empirical calibration, assign utility between indeterminate candidates, train
a policy, certify closed-loop safety, or command hardware.
