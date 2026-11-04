# Round 543 live robust actuator-envelope feasibility: sealed plan

Status: sealed after preregistered implementation  
Target ABI: v206

## Objective

Evaluate whether every ABI v205 joint-effort demand is feasible for its declared
actuator over the complete current joint-velocity interval, including transmission,
motoring/regeneration efficiency, continuous and peak effort, no-load speed,
piecewise-linear signed effort-speed envelopes, quadrant permissions, and peak-time
exposure.

## Exact interval method

For fixed joint effort $e$, joint velocity $v\in[v^-,v^+]$, signed motor/joint ratio
$r\ne0$, and efficiency $0<\eta\le1$,

$$\omega_m(v)=rv,$$

$$
\tau_m(v)=
\begin{cases}
e/(r\eta), & ev\ge0,\\
\eta e/r, & ev<0.
\end{cases}
$$

Thus motor effort is constant inside each motoring/regeneration sign region, motor
speed is affine, and the declared positive/negative envelope limit is nonincreasing in
$|\omega_m|$. Every worst ratio is therefore attained at a velocity-interval endpoint
within each sign region. If zero belongs to the interval, it is also evaluated exactly
because the legacy quadrant convention maps zero speed or effort to quadrant zero.
This finite endpoint-plus-zero set is exact for the validated monotone piecewise-linear
model; it is not a sampling approximation.

Robust feasibility requires every retained witness velocity to satisfy peak effort,
no-load speed, signed effort-speed envelope, and quadrant permission. Continuous
effort is an exposure condition: if any admissible velocity exceeds the continuous
limit, elapsed exposure accumulates once for the current time step. Peak-duration
feasibility is then evaluated against the declared maximum.

## Required gates

1. Export fixed-capacity C17 ABI v206 records and a content-addressed actuator registry.
2. Consume the exact bound ABI v205 certificate and require robot-target lineage.
3. Match every demand to exactly one actuator by joint ID; reject duplicate actuator
   or joint IDs and abstain on missing models.
4. Explicitly translate ABI v205 torque/force dimensions to the sealed ABI v10 model's
   revolute/prismatic unit convention; never compare the colliding raw force code
   directly with the new canonical force code.
5. Validate signed nonzero transmission, efficiency, continuous/peak limits, maximum
   exposure, no-load speed, sample gap, quadrant mask, knots, monotone signed envelope,
   and exact terminal speed knot.
6. Evaluate the exact finite endpoint-plus-zero witness set and publish the velocity
   producing each maximum robust constraint ratio.
7. Distinguish continuous, peak, speed, envelope, quadrant, and peak-duration limits.
8. Accumulate peak exposure once per interval/time step when any admissible state is
   above continuous effort; do not multiply exposure by witness count.
9. Exercise motoring and regeneration, positive and negative transmission, zero-
   crossing and one-sided intervals, exact boundaries, envelope-knot boundaries,
   forbidden quadrants, peak exposure, torque and force, model-order permutation,
   missing/duplicate models, stale exposure, unit collision, malformed/trailing data,
   substitution, aliasing, and byte determinism.
10. Cross-check the finite evaluator against a dense numerical oracle on deterministic
    generated intervals and valid monotone actuator envelopes.
11. Keep model truth, inverse-dynamics necessity, calibration correctness, collision,
    closed-loop stability, controller, hardware, safety, deployment, runtime, and
    execution authority false.
12. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove robust feasibility of the declared effort demand against the
declared actuator model for every velocity in the current rectangular interval. It
will not prove that the model parameters describe real hardware, that effort is the
correct inverse-dynamics requirement, that closed-loop control will track it, or that
the action is collision-safe or authorized to execute.
