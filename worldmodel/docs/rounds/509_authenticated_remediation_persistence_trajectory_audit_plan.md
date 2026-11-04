# Round 509 preregistration: authenticated remediation-persistence trajectory audit

## Objective

Determine whether evidence-deficit closure persists across multiple independently
sealed follow-up cycles. A single favorable follow-up must not be presented as
stable improvement when later evaluations regress.

## Scientific object

For each novelty stratum and deficit dimension, observe a canonical sequence

```text
d_0, d_1, ..., d_T.
```

Derive:

```text
monotone_nonincreasing = AND(d_(t+1) <= d_t)
first_zero_cycle       = min{t : d_t = 0}
persistent_zero_run    = number of consecutive sealed cycles ending at T with d_t=0
total_regression       = sum(max(0, d_(t+1)-d_t)).
```

A stratum earns persistent closure only if every deficit dimension and policy flag
remain resolved for a preregistered minimum number of consecutive cycles and every
corresponding promotion result remains positive.

## Required ABI resolution

ABI v173 will consume a presealed ordered trajectory manifest and content-bound ABI
v171 remediation plus ABI v170 promotion evidence for every cycle. The plan binds
cycle IDs, evaluation times, minimum persistence length, required novelty masks,
policy identity, diversity-plan identity, provenance, and seal.

## Preregistered gates

1. bind every cycle, remediation certificate/summary, promotion certificate/summary,
   manifest position, evaluation time, identity, and seal;
2. require strictly increasing cycle IDs and evaluation times;
3. require unchanged policy, diversity plan, novelty masks, and stratum semantics;
4. compute exact monotonicity, first-zero, terminal-zero-run, and regression totals;
5. require the preregistered consecutive-cycle count for persistent closure;
6. preserve late regressions even after earlier full closure;
7. reject cycle omission, permutation, duplication, selective truncation, threshold
   changes, hidden cycles, and cross-run evidence substitution;
8. distinguish unavailable cycle evidence from certificate capacity;
9. reject identity mismatch and output aliases and prove byte determinism;
10. deny training causality, future persistence beyond observed cycles,
    generalization, safety, and execution authority.

## Planned fixture

Use four cycles and require two consecutive terminal closed cycles. Task and regime
remain closed throughout. Embodiment closes in cycle 2 and remains closed through
cycles 3-4. Composed novelty improves, closes in cycle 3, then regresses in cycle 4;
its persistent-closure result must be negative and the regression must remain
visible.

## Claim boundary

Passing will prove persistence only over the named finite observed cycles. It will
not prove indefinite future persistence, training causality, deployment
generalization, safety, or execution readiness.
