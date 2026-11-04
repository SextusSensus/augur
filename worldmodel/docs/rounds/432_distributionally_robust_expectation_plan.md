# Round 432 preregistration: distributionally robust expected outcomes

## Objective

Combine one ABI v95 probability ambiguity envelope with ABI v89 dimensioned leaf-outcome
intervals to compute certified lower and upper expected cost for each physical quantity
over every distribution in the ambiguity set.

For lower leaf costs \(c_i^-\) and upper leaf costs \(c_i^+\), compute

\[
L=\min_{p\in\mathcal P}\sum_i p_i c_i^-,\qquad
U=\max_{p\in\mathcal P}\sum_i p_i c_i^+.
\]

The box-simplex linear programs will be solved by an exact-mass greedy allocation:
begin at all lower probability bounds, then assign remaining common-denominator mass in
ascending cost order for \(L\) and descending cost order for \(U\). Floating operations
must use outward rounding after the discrete probability allocation is proven exact.

## Preregistered gates

1. reproduce point-envelope equality with ABI v90 and proper-envelope widening;
2. compare all six quantities against an independent exhaustive integer-mass oracle;
3. prove invariance to input leaf order and deterministic tie handling by leaf identity;
4. prove monotonicity: widening the ambiguity set cannot tighten the robust interval;
5. reject stale/mismatched envelope-outcome-measure chains, missing quantities, invalid
   dimensions/directions, nonfinite costs, and arithmetic overflow atomically;
6. expose the exact extremizing mass allocations as audit witnesses;
7. expose deterministic C17 ABI v96 with no ranking, policy, runtime, hardware, safety,
   action-selection, or execution authority.

## Claim boundary

Passing will prove robust expectation over the supplied finite ambiguity set and outcome
intervals. It will not establish empirical coverage of either input, CVaR robustness,
optimal control, or permission to execute an action.
