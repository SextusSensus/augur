# Round 498: exact binomial acceptance-boundary planning

## Result

**PASS — ABI v162, package 1.62.0.**

Round 498 added a prospective evaluation-planning primitive. Given only a sealed
coverage floor, significance level, and finite trial-count schedule, it computes
the least covered count that would pass the exact one-sided binomial test. Its ABI
contains no observed-success or outcome input.

## Mathematical object

For floor `p`, significance level `delta`, and planned trial count `N`, ABI v162
computes

```text
C_min = min { C in {0,...,N} : P_p[X >= C] <= delta }.
```

It first evaluates `C=N` to determine whether the boundary is attainable. For an
attainable row it uses monotone search, then independently recomputes and preserves:

```text
P_p[X >= C_min]     <= delta
P_p[X >= C_min - 1] >  delta.
```

Every comparison uses multiprecision integer arithmetic. Floating-point values do
not participate in the search or minimality decision.

## Sealed fixture and independent oracle

- floor: `p = 1/2`
- significance level: `delta = 1/2`
- trial-count schedule: `[1, 2, 4]`
- minimum covered counts: `[1, 2, 3]`
- exact passing tails: `[1/2, 1/4, 5/16]`
- exact failing predecessor tails: `[1, 3/4, 11/16]`

The Python oracle derived these values independently with exact rational arithmetic
before comparing them with the native certificate.

## Negative and refusal evidence

ABI v162 distinguishes an entirely unattainable schedule from insufficient exact
arithmetic capacity. It rejects duplicate or unordered trial counts, the wrong
planning role, identity changes, nonzero reserved fields, noncanonical fractions,
direction changes, nonzero unused schedule entries, and output aliasing. Repeated
evaluation is byte deterministic.

## Verification evidence

- focused independent harness: `PASS`, 8/8 gates
- native regression: `165/165` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v162 header SHA-256:
  `35B5D4DE1890D16A81A9822412CE15E386D3422C64B5D6AA812AF36AC6F61A29`
- machine-readable record:
  `data/round-498-exact-binomial-acceptance-boundary-planning.json`

## Claim boundary

The result establishes prospective acceptance boundaries only for the sealed finite
plan. It does not establish that a trained model achieved a boundary, compute power
under an alternative, validate Bernoulli or iid sampling, establish population
representativeness, future coverage, transport, causality, model truth, objective
validity, safety, controller authority, hardware approval, policy authority, or
execution authority.

Project completion remains false.
