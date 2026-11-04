# Round 454 preregistration: held-out conformal coverage audit

## Objective

Evaluate an ABI v116 bound on a second, explicitly disjoint audit partition. Count
covered absolute errors (s_j\le q), publish exact integer successes/trials, and reduce
the empirical coverage fraction. Keep calibration selection and audit evaluation
separate so the audit does not reuse the bound-selection sample.

## Preregistered gates

1. reproduce zero, partial, exact-boundary, and full empirical coverage counts;
2. reduce successes/trials to a canonical rational fraction;
3. content-bind the ABI v116 receipt and audit dataset/split/partition/source/sensor/body/
   action-space/axis/unit identities;
4. require the audit partition to differ from both training and calibration partitions;
5. reject stale identities, partition overlap, mixed contexts, nonfinite/negative audit
   errors, hidden tails, malformed bounds, overflow, reserved data, and aliases;
6. expose deterministic C17 ABI v118 without converting empirical coverage into a
   universal, exchangeability, sensor-calibration, safety, or execution claim.

## Claim boundary

Passing will establish exact empirical coverage on the supplied disjoint audit sample.
It will not by itself provide a confidence interval, prove exchangeability, guarantee
future coverage, authenticate data, certify hardware, or authorize actions.
