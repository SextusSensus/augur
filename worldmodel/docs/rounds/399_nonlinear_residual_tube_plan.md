# Round 399 preregistration: nonlinear residual augmentation

## Objective

Augment the ABI v62 linear closed-loop error tube with independently bounded nonlinear,
linearization, discretization, saturation, and contact-mode residuals.

## Mathematical contract

For local nonlinear error dynamics

`e_(k+1) = A_cl e_k + r(e_k, x_k, u_k) + w_k`,

bind an interval residual enclosure `R_k` that is valid over the entire certified state,
input, and error domain at each step. Propagate

`E_(k+1) = A_cl E_k (+) R_k (+) W_k`.

Residual evidence must state which sources are included. An absent source cannot silently
be treated as zero. The validator must check domain containment before using each residual.

## Gates

1. replay and byte-bind ABI v62;
2. bind residual model/revision, state/input/error domains, timestep, contact mode, units,
   sample, and provenance;
3. require explicit presence for nonlinear, linearization, discretization, saturation,
   and contact-mode residual sources;
4. validate that each ABI v62 tube step lies inside the residual certificate's domain;
5. add residual intervals with outward rounding at every step;
6. require complete position/rate/force margin containment after augmentation;
7. abstain on residual-domain escape or augmented-tube constraint escape;
8. reject malformed, nonfinite, missing, duplicate, stale, or identity-mismatched
   residual evidence atomically;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose residual-source completeness, local validity, dependency, and hardware
    boundaries.

## Claim boundary

Passing will establish a local finite-horizon tube under supplied residual enclosures. It
will not prove residual-model truth, global nonlinear stability, undisclosed mode changes,
controller implementation fidelity, hardware approval, command delivery, or execution
authorization.
