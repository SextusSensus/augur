# Round 433 preregistration: distributionally robust chance bounds

## Objective

Use ABI v95 probability ambiguity and ABI v89 possible/certain violation indicators to
bound violation probability for all six physical quantities over every admissible
distribution.

For indicator vectors \(z_i^{certain}\le z_i^{possible}\), compute

\[
P_q^{certain,-}=\min_{p\in\mathcal P}\sum_i p_i z_{iq}^{certain},\qquad
P_q^{possible,+}=\max_{p\in\mathcal P}\sum_i p_i z_{iq}^{possible}.
\]

The complete certificate will also expose the complementary inner endpoints, exact
extremizing mass allocations, and the ambiguity common denominator.

## Preregistered gates

1. reproduce point-envelope equality with ABI v90 exact chance numerators;
2. compare all bounds and witness allocations against exhaustive integer-mass enumeration;
3. prove \(P^{certain,-}\le P^{certain,+}\le P^{possible,+}\) and corresponding
   possible-bound ordering for every quantity;
4. prove leaf-order invariance and monotonic widening under larger ambiguity sets;
5. reject stale/mismatched chains, nonbinary or inconsistent violation flags, missing
   rows, malformed envelopes, and arithmetic errors atomically;
6. expose deterministic C17 ABI v97 with no ranking, policy, runtime, hardware, safety,
   action-selection, or execution authority.

## Claim boundary

Passing will prove worst- and best-case chance bounds over supplied finite evidence. It
will not establish empirical coverage of the ambiguity envelope, calibrate thresholds,
certify closed-loop safety, or authorize execution.
