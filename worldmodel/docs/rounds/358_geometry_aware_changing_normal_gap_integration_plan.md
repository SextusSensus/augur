# Round 358 preregistration: geometry-aware changing-normal gap integration

## Motivation and term ownership

ABI v25 advances signed gap with the record's horizon-frame component 2 velocity and
normal acceleration:

$$
G_{25}(T)=G_0\oplus(V_{p,z}\otimes D)
\oplus\tfrac12(A_z\otimes D^2).
$$

ABI v27 separately certifies the geometric gap rate

$$
\dot G_{geo}=N^TV_p\oplus\dot N^TD.
$$

Directly integrating $\dot G_{geo}$ and then invoking ABI v25 would count point
velocity twice. Round 358 therefore owns only the geometric residual relative to the
already-integrated ABI-v25 normal-component model:

$$
Q=\dot G_{geo}\ominus V_{p,z}.
$$

The changing-normal gap enclosure is

$$
G_{28}(T)=G_{25}(T)\oplus(Q\otimes D_t),
$$

where $D_t=[d^-,d^+]$ is ABI-v25's certified nonnegative elapsed-time interval. This
algebra is sound but dependency-conservative because $V_{p,z}$ appears in both
$G_{25}$ and $Q$. ABI v28 makes no tightness claim.

## Acceleration boundary

$\dot G_{geo}$ in ABI v27 is a capture/horizon-box rate certificate, not a time-
varying rate model. ABI v25 already accounts for declared component acceleration in
$V_{p,z}$. ABI v28 may integrate $Q$ only under an explicit constant-residual-rate
contract over the complete elapsed interval. Otherwise it abstains. The contract does
not imply that $N,V_p,\dot N,$ or displacement are individually constant; it declares
only that the supplied interval $Q$ encloses their residual combination throughout the
interval.

For a stronger varying-rate model, a future ABI must bound $\dot Q$ and add a second-
order remainder. Round 358 will not invent such a derivative from endpoint boxes.

## Publication order

The normative operation is:

1. ABI v26 encloses capture velocity in the authoritative horizon contact frame;
2. ABI v27 computes $V_p$, $\dot G_{geo}$, and $Q$ without temporal fusion;
3. ABI v25 advances velocity and baseline gap to the common epoch;
4. ABI v28 adds $Q\otimes D_t$ to the transported gap;
5. ABI v24 evaluates the corrected gap/velocity boxes and publishes only if every
   hybrid-mode corner agrees.

No additional ABI-v27 factoring is required. Its changing-normal transaction already
publishes a nongranting certificate containing (a) point-velocity and geometric-rate
bounds and (b) ABI-v25 transported baseline records and elapsed-time bounds, while
withholding fused ABI-v18 output. ABI v28 consumes those certificate fields, corrects
the transported gap, restores validity only in private scratch after every binding and
constant-residual check passes, and invokes ABI v24 directly. Existing ABI v27 behavior
remains byte-identical.

## ABI-v28 requirements

- exact binding to one accepted pure ABI-v27 certificate and ABI-v25 elapsed interval;
- explicit constant-residual-rate-over-interval declaration per identity;
- interval subtraction $Q=\dot G_{geo}\ominus V_{p,z}$ and exact product hull
  $Q\otimes D_t$;
- corrected gap replaces, rather than supplements with a second full rate integral,
  the geometry interpretation before ABI-v24 mode evaluation;
- complete identity/frame/unit/time/calibration/watermark binding, fixed capacity,
  no heap, no partial publication, and deep alias rejection;
- proposal-only with runtime, hardware, and execution authority false.

## Sealed gates

1. independent scalar interval reference reproduces baseline ABI-v25 gap, residual
   $Q$, residual integral, and final corrected gap;
2. zero normal rate with $N=e_z$ gives $Q=[0,0]$ and exactly reproduces ABI v25;
3. zero point velocity but nonzero $\dot N^TD$ produces only the geometric residual;
4. exhaustive sampled constant-residual trajectories lie inside $G_{28}$ for clock-
   error endpoints, all rate endpoints, and capture-gap endpoints;
5. one/two/four/eight subdivision under an interval-consistent residual law encloses
   the same analytic terminal set; subdivision is a diagnostic, not a general
   convergence claim;
6. naive full $\dot G_{geo}$ addition double-counts velocity and fails an analytic
   negative control; nominal-age integration fails a clock-endpoint control;
7. corrected gap or velocity crossing separation/impact/support thresholds abstains;
8. absent constant-residual contract, wrong certificate/identity/frame/unit/time,
   stale/future/age/calibration/watermark, nonfinite/order/capacity, and aliases fail
   or abstain without publication;
9. record/declaration/transform/model/calibration permutation and common world-basis
   covariance preserve identity-keyed results;
10. downstream rollback, byte replay, allocation-free warning-clean C17 ABI v28, ABI
    v1-v27 package integrity, empirical timing, and nongranting authority.

## Negative controls and claim boundary

Passing may establish conservative first-order integration of a caller-declared
residual geometric gap-rate interval, without double-counting ABI-v25 point velocity.
It cannot establish the constant-residual contract, geometry, normals, displacement,
derivative bounds, arbitrary changing-normal trajectories, event localization,
correlated-set tightness, perception/calibration truth, WCET, hardware safety,
deployment, or execution authority.
