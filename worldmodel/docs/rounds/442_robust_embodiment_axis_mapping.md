# Round 442 result: robust embodiment axis mapping

## Result

PASS. ABI v106 maps the semantic axes of an ABI v105 action proposal to a target
embodiment/action-space schema through a complete bijection. Output channels are
canonically ordered by target axis identity.

For declared sign \(s_i\in\{-1,+1\}\), the transformation is

\[
u'_i=s_i u_i,
\]

with bounds

\[
[\ell'_i,h'_i]=
\begin{cases}
[\ell_i,h_i], & s_i=+1,\\
[-h_i,-\ell_i], & s_i=-1.
\end{cases}
\]

Units are preserved symbolically. This captures coordinate orientation, not unit
conversion or actuator calibration.

## Verified gates

- identity, target-axis permutation, and sign reversal for position, velocity, torque,
  and gripper modes;
- exact value and bound transformation, including the negative-sign bound swap;
- unique source/target axes, complete coverage, valid signs, canonical output order,
  and zero unused capacity;
- structurally empty propagation of upstream abstention;
- stale identities, embodiment/action-space mismatch, incomplete or duplicate maps,
  invalid signs, hidden tails, nonfinite upstream actions, malformed status, and aliases
  reject atomically;
- deterministic C17 ABI v106, package 1.6.0 metadata, and 109/109 native tests.

## Claim boundary

This establishes symbolic axis correspondence only. A sign-reversed normalized gripper
coordinate, for example, is not automatically a valid \([0,1]\) device command.
Calibration, unit conversion, actuator feasibility, controller stability, hardware
safety, and execution permission remain unproved. All authority fields remain false.

Evidence: `data/round-442-robust-embodiment-axis-mapping.json`.

