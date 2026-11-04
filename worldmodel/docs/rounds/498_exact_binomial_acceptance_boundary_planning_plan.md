# Round 498 preregistration: exact binomial acceptance-boundary planning

## Objective

Build a prospective evaluation-planning primitive that tells an integrator how
many covered trials are required, for each sealed trial count, before the exact
one-sided binomial test can support a specified floor at a specified significance
level. This converts the Round 495–497 inference machinery into an auditable data
requirement without training a model or using observed evaluation outcomes.

## Mathematical object

For floor `p = a/b`, significance level `delta`, and planned trial count `N`, define

```text
C_min(N, p, delta) = min { C in {0,...,N} : P_p[X >= C] <= delta }.
```

If no `C <= N` passes, record an explicit unattainable state. For every attainable
row, minimality requires both:

```text
P_p[X >= C_min] <= delta
P_p[X >= C_min - 1] > delta, when C_min > 0.
```

All tail comparisons will use the existing exact integer arithmetic. The resulting
required empirical fraction `C_min/N` is an acceptance boundary, not an estimate of
true coverage and not a statistical power calculation under an alternative model.

## Required ABI resolution

ABI v162 will consume a single presealed planning object containing one canonical
rational floor, one canonical rational delta, and a unique strictly increasing list
of positive trial counts. It will evaluate every candidate count needed to certify
minimality, preserve the passing and predecessor exact tails, and expose an
installable deterministic C17 interface.

The planning object must be created before evaluation data exist and carry the role
`prospective_acceptance_boundary`. It must contain no observed covered counts.

## Preregistered gates

1. content-bind the floor, delta, complete trial-count schedule, planning role,
   provenance, identities, and seal before evaluation;
2. require canonical floor and delta fractions in `(0,1)` and unique strictly
   increasing positive trial counts within the declared arithmetic capacity;
3. compute each `C_min` using exact binomial upper-tail integer comparisons;
4. preserve the exact passing tail and, where defined, exact failing predecessor
   tail for every planned trial count;
5. verify minimality independently for every attainable row;
6. preserve unattainable rows explicitly rather than inventing a boundary;
7. reject observed-outcome fields, reordered or edited schedules, duplicates,
   identity mismatch, hidden fields, overflow, and aliases;
8. return distinct accepted abstentions for an all-unattainable schedule and
   arithmetic-capacity insufficiency;
9. prove byte-deterministic output under repeated evaluation;
10. deny achieved coverage, power, sample representativeness, sampling assumptions,
    future coverage, transport, causality, safety, hardware, controller, policy, and
    execution authority.

## Planned fixture

Use floor `p = 1/2`, delta `1/2`, and planned trial counts `[1, 2, 4]`. An independent
integer oracle must derive every minimal covered-count boundary and predecessor
failure before native output is accepted. A second fixture must exercise an
unattainable row using a sufficiently stringent delta.

## Claim boundary

Passing will establish exact prospective acceptance boundaries only for the sealed
finite plan. It will not establish how likely a trained model is to reach those
boundaries, validate a data-generating process, replace held-out evaluation, or
authorize deployment or physical action.
