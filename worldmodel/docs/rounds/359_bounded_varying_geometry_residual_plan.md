# Round 359 preregistration: bounded varying geometry residual

## Question

Round 358 is first order and requires one interval to enclose a constant residual rate
$Q$. Round 359 will test the strictly stronger model in which $Q$ may vary and a caller
supplies a certified derivative enclosure $\dot Q\in J$ over the complete elapsed
interval.

## Proposed enclosure

With capture residual $Q_0$, nonnegative elapsed interval $D_t$, and derivative hull
$J$, the proposed correction is

$$\Delta G_Q=(Q_0\otimes D_t)\oplus\tfrac12(J\otimes D_t^2).$$

The design must explicitly resolve whether $Q_0$ is a capture-time or horizon-time
quantity and must not reuse ABI-v25 acceleration as $\dot Q$. The derivative contract
is an independent geometric statement.

## Preregistered requirements

1. derive the term from the integral remainder and independently enumerate interval
   endpoints;
2. reduce exactly to ABI v28 when $J=[0,0]$;
3. enclose sampled affine residual trajectories and adversarial derivative endpoints;
4. verify one/two/four/eight subdivision against one analytic terminal enclosure;
5. demonstrate that first-order ABI v28 excludes an admissible varying-rate endpoint;
6. abstain on corrected hybrid-threshold crossings;
7. bind derivative identity, epoch, frame, units, calibration, provenance, and validity
   interval to a byte-replayed ABI-v27/ABI-v25 transaction; ABI v28 is an external
   zero-derivative reduction oracle, not an input, because its constant-residual
   declaration would contradict a nonzero derivative;
8. reject nonfinite/order/capacity/alias and stale/future/missing contracts atomically;
9. preserve identity-keyed permutation and common-basis scalar covariance;
10. preserve downstream rollback, byte replay, allocation-free C ABI compatibility,
    package integrity, timing evidence, and nongranting authority.

## Claim boundary

Passing will establish an enclosure conditional on a declared derivative bound. It
will not establish derivative/model truth, arbitrary nonlinear geometry, tight
correlations, event localization, WCET, hardware safety, deployment, or authority.
