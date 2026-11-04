# Round 398: closed-loop tracking-error tube

## Result

**PASS.** ABI v62 independently checks an interval induced infinity-norm contraction and
propagates finite-horizon position, rate, and generalized-force error tubes.

## Evidence

- the one-step interval closed-loop matrix yields a computed contraction upper bound;
- only `rho < 1` is admissible; a noncontractive matrix explicitly abstains;
- initial-error and per-step disturbance radii propagate with outward rounding;
- tube radii are compared against position margins from calibrated channel limits, rate
  margins from ABI v58, and force margins from ABI v60;
- any finite-horizon margin escape yields abstention with no candidate;
- axis-row permutation produces a byte-identical channel-ordered receipt;
- missing/duplicate/unknown axes, malformed matrix bounds, negative/nonfinite radii,
  invalid horizon/timestep, and state mismatch fail atomically;
- upstream energy abstention propagates without reading controller axes;
- no hardware approval, command delivery, device I/O, or execution authority;
- package 0.62 advertises ABI v62; native/C17 suite passes 65/65.

Implementation: `native/worldmodel_closed_loop_error_tube.cpp`. Verifier:
`experiments/398_closed_loop_error_tube_harness.py`. Machine receipt:
`data/round-398-closed-loop-error-tube.json`.

## Model disclosure

The matrix is the supplied, already-discretized one-step error map. `timestep` binds the
model interpretation but is not multiplied into the map again. Infinity-norm contraction
is sufficient and conservative. Position, rate, and force tubes share the same linear map
but have separate initial and disturbance bounds; cross-domain state augmentation is not
represented in ABI v62.

## Claim boundary

ABI v62 does not prove global nonlinear stability, controller-code fidelity, saturation
recovery, nonlinear/contact residual bounds, sensing latency, hardware approval, command
delivery, or execution authorization.

