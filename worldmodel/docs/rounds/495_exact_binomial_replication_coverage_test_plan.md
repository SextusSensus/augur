# Round 495 preregistration: exact binomial replication-coverage test

## Objective

Test whether the pooled covered/trial counts from ABI v158 provide finite evidence
against a preregistered coverage floor. Empirical coverage alone is not a confidence
statement. This round will compute an exact one-sided binomial tail without
floating-point probability arithmetic.

For `C` covered outcomes among `N` trials and null floor
`p_0 = a/b`, compute

\[
P_{p_0}(X\ge C)
=\frac{1}{b^N}\sum_{j=C}^{N}
{N\choose j}a^j(b-a)^{N-j}.
\]

The null-floor test passes only when this exact tail probability is no greater than
the preregistered rational significance level `delta`. Equality is passing and must
be tested exactly.

## Preregistered gates

1. content-bind the complete ABI v158 certificate and summary, selected physical
   stratum, null coverage floor, significance level, and test revision;
2. require an audited, complete ABI v158 stratum with exact pooled covered and trial
   counts and no altered contribution or heterogeneity summary;
3. encode `p_0` and `delta` as canonical rationals strictly inside `(0,1)`;
4. require `p_0` to equal the preregistered ABI v158 coverage floor unless an
   explicitly distinct analysis role was sealed before observing outcomes;
5. compute every binomial coefficient and every integer power exactly with a
   fixed-capacity multiprecision unsigned-integer implementation;
6. compute the common-denominator binomial tail numerator exactly and compare
   `tail_numerator / b^N <= delta_numerator / delta_denominator` without division;
7. reject rather than round, saturate, wrap, or silently approximate if any
   multiprecision capacity is exceeded;
8. preserve `C`, `N`, `a`, `b`, exact tail numerator and denominator, `delta`, test
   direction, equality policy, and pass/fail result;
9. treat a well-formed nonsignificant tail as valid negative evidence, not malformed
   input and not permission to change `p_0`, `delta`, batch membership, or stratum;
10. return distinct accepted abstentions for unavailable ABI v158 replication,
    insufficient pooled trials, below-floor empirical coverage, and exact-arithmetic
    capacity insufficiency;
11. reject a post-outcome floor or significance change, alternative-tail switch,
    altered count, crossed stratum, noncanonical rational, hidden field, reserved
    field, duplicate analysis identity, and alias atomically;
12. prove byte-deterministic output under repeated evaluation;
13. expose deterministic C17 ABI v159 while distinguishing the conditional binomial
    calculation from proof of Bernoulli sampling, independence, identical
    distribution, representativeness, future coverage, transport, causality, model
    truth, safety, hardware approval, controller authority, or execution authority.

## Required adversarial tests

- `C=0`, `C=N`, and an interior covered count;
- tail probability exactly equal to `delta`;
- `p_0` or `delta` equal to zero or one;
- reducible and denominator-zero rationals;
- changed floor or significance after the ABI v158 result is observed;
- a success count greater than the trial count;
- a tail direction changed from `X >= C` to `X <= C`;
- forced multiprecision capacity exhaustion;
- a nonsignificant result silently removed or retuned into significance.

## Claim boundary

Passing will establish only the exact value and decision of the specified binomial
tail test conditional on its Bernoulli, independence, and common-probability model.
The ABI will explicitly leave those assumptions unproven. It will not establish
deployment-time coverage, transport to a new robot or environment, safety, or
authority to execute an action.

