# Round 244 Plan: Spatial Kinematic Jacobians

Support serial chains with revolute and prismatic joints whose fixed local axes are
principal unit axes. Propagate interval rigid transforms from bounded joint
coordinates and bounded local link translations. Principal-axis rotation matrices
use exact sine/cosine scalar ranges; interval matrix products conservatively carry
their dependencies forward.

At each joint, record world-axis and world-origin intervals. For a contact point at
link endpoint `p`, construct the geometric Jacobian column for joint `k<=p`:

- revolute: linear `z_k cross (p-o_k)`, angular `z_k`;
- prismatic: linear `z_k`, angular zero.

Return interleaved six-row `(linear xyz, angular xyz)` contact blocks with source
pose, joint type/axis, link geometry, contact links, and interval-dependency
provenance.

Require point agreement, all small-box pose corners, more than 20,000 sampled
spatial chains, mixed revolute/prismatic support, full-period trigonometric bounds,
causal zero columns after each contact link, width monotonicity, contact permutation,
deterministic replay, malformed refusal, and nongranting output.

This certifies spatial kinematics only. Axes are fixed principal local directions;
branched/closed chains, arbitrary screw axes, uncertain contact frames, 3D contact
cones, dynamics, hardware, and execution authority remain unsupported.
