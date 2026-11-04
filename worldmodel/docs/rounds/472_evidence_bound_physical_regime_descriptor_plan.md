# Round 472 preregistration: evidence-bound physical-regime descriptors

## Objective

Replace free-standing ABI v135 regime declarations with descriptors bound to explicit
nonvisual evidence receipts for contact mode, friction, payload, and disturbance. The
receipts will carry observation time, clock, physical units, uncertainty intervals,
source provenance, and calibration status without claiming that sensors or estimators
are correct.

## Preregistered gates

1. independently validate and content-bind the final audit, exact timing, declared
   regime descriptor, and every supporting physical-evidence receipt;
2. require all receipts to share the final observation identity, embodiment, clock
   domain, observation tick, and final-evaluation partition;
3. bind contact mode to a discrete contact-evidence receipt rather than inferring it
   from prediction success or failure;
4. bind friction to a dimensionless finite interval, payload to kilograms, and
   disturbance magnitude to newtons with matching or conservatively containing
   descriptor intervals;
5. distinguish direct measurement, calibrated estimator, simulator ground truth, and
   operator declaration as explicit source kinds;
6. require calibration identifiers and uncertainty provenance where calibrated status
   is asserted, while permitting an explicit uncalibrated status without promoting it;
7. derive an evidence-bound regime-key identity only from validated physical quantities
   and retain every contributing receipt identity;
8. refuse stale, crossed-observation, mixed-clock, mixed-partition, incompatible-unit,
   noncontaining, nonfinite, or outcome-derived evidence atomically;
9. propagate separate flags for evidence present, calibration declared, sensor truth
   proven, estimator correctness proven, and environment completeness proven;
10. expose deterministic C17 ABI v136 while denying sensor truth, estimator correctness,
    complete environmental understanding, causal identification, representative regime
    sampling, safety, hardware approval, and execution authority.

## Claim boundary

Passing will prove that a declared regime is traceably supported by compatible supplied
evidence. It will not prove that the evidence source is accurate, that the environment
is fully observed, or that the resulting regime is causally correct or sufficient for
deployment.
