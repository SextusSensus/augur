# Round 469 preregistration: final-partition conformal dynamics audit

## Objective

Evaluate an ABI v132 conformally inflated dynamics prediction against a previously
untouched physical-state observation from the policy's declared final-evaluation
partition. Measure continuous interval containment and discrete agreement without
reusing fitting or calibration evidence and without treating one final audit as proof
of the exchangeability assumption or future coverage.

## Preregistered gates

1. independently validate and content-bind ABI v132, the future physical-state binding,
   and an exact final-evaluation timing receipt;
2. require the observation partition to equal ABI v132's reserved final-evaluation
   partition and differ from every fitting and calibration partition;
3. reject any observation identity already present in the calibration collection and
   require an explicit non-reuse witness tied to that collection identity;
4. require identical channel schema, units, embodiment, action space, clock domain and
   scale, and exact prediction horizon;
5. compute finite signed and absolute nominal errors for continuous channels against
   the unchanged predicted nominal values;
6. classify each observed continuous uncertainty interval as contained, partial, or
   disjoint relative to the inflated interval;
7. compare discrete contact state without applying a conformal radius or fabricating a
   continuous error;
8. report exact counts and a canonical reduced final-partition empirical containment
   fraction, separately from calibration-set containment;
9. reject partition reuse, missing non-reuse evidence, crossed lineage, malformed
   inflation, nonfinite arithmetic, hidden tails, reserved fields, and aliases
   atomically;
10. expose deterministic C17 ABI v133 while denying observed/proven exchangeability,
    future repeated-sample coverage, simultaneous multichannel coverage, causal
    identification, model adequacy, safety, hardware approval, and execution authority.

## Claim boundary

Passing will measure one untouched final-partition observation against one conformally
inflated prediction. It will not validate exchangeability, establish a repeated-sample
coverage rate, prove joint coverage, or authorize deployment or action execution.
