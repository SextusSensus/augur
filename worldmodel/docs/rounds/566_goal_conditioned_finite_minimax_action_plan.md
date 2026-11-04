# Round 566 goal-conditioned finite minimax action proposal: plan

Status: preregistered  
Target ABI: v229

## Product gap

ABI v228 produces memory-rooted alternative futures for one action but does not
express a task goal, compare candidate actions, or return an embodied action
proposal. Earlier minimax components operate on detached loss matrices rather than
the unified persistent-world representation.

## Mathematical objective

For candidate action \(a\), alternative future \(j\), target entity position
interval \(X_{a,j,k}\), goal interval \(G_k\), and nonnegative component weight
\(w_k\), define the conservative terminal position loss interval by

\[
L_{a,j}=\sum_{k\in K}w_k\,d(X_{a,j,k},G_k),
\]

where the lower distance is zero for overlapping intervals (otherwise the nearest
endpoint gap), the nominal distance is the absolute nominal-point difference, and
the upper distance is the greatest cross-endpoint distance. The finite robust score
is

\[
R(a)=\max_j L_{a,j}^{upper}.
\]

ABI v229 proposes the unique candidate with minimum \(R(a)\). Exact score ties
cause abstention; no hidden tie-break is permitted.

## Required invariants

1. Between 1 and 16 candidate ABI v228 certificates are bound byte-for-byte to their
   corresponding typed actions.
2. Every candidate shares the exact same memory certificate/world anchor and target
   entity ID.
3. All candidate alternatives are evaluated; probability is not used to erase a
   low-probability physical branch.
4. The selected action bytes are copied into the proposal certificate.
5. Candidate permutation changes neither selected action nor action scores keyed by
   action ID.
6. Missing targets and exact minimax ties abstain explicitly.
7. Invalid lineage, duplicate actions, malformed intervals, incompatible frames, or
   aliasing fail atomically.

## First benchmark scenarios

- Reach: three velocity actions produce near, far, and overshoot alternatives; the
  unique minimum robust terminal error is proposed.
- Uncertain push: a candidate with a better nominal future but worse uncertainty
  loses to the lower robust upper bound.
- Exact tie: equal robust scores abstain without choosing by array order.

## Explicit non-claims

Finite-set minimax does not prove candidate-set completeness, global action
optimality, long-horizon planning, task success, learned accuracy, probability
calibration, collision freedom, safety, controller stability, hardware approval,
deployment, runtime activation, policy authority, or execution authority.

