# Round 599 plan: minimum-jerk grasp trajectory synthesis

Status: preregistered before implementation

## Objective

Generate—not merely receive—a bounded family of goal-conditioned rigid-object grasp
trajectories, analyze every generated candidate through ABI v242, and choose or
abstain through ABI v243. The goal is a declared translation and fixed-axis rotation;
the alternative durations are generated logarithmically between declared bounds.

This round addresses trajectory generation for one controlled analytic family. It
does not claim general manipulation planning, robot inverse kinematics, obstacle
avoidance, or learned policy generation.

## Minimum-jerk construction

For normalized time $\tau=t/T\in[0,1]$, use

$$
s(\tau)=10\tau^3-15\tau^4+6\tau^5,
$$

with

$$
\dot s=\frac{30\tau^2-60\tau^3+30\tau^4}{T},\qquad
\ddot s=\frac{60\tau-180\tau^2+120\tau^3}{T^2}.
$$

For translation $\Delta x$ and fixed-axis rotation $\theta\hat u$,

$$
a(\tau)=\Delta x\,\ddot s(\tau),\qquad
\omega(\tau)=\theta\hat u\,\dot s(\tau),\qquad
\alpha(\tau)=\theta\hat u\,\ddot s(\tau).
$$

The construction has zero endpoint velocity and acceleration and reaches the exact
declared displacement analytically. With $K\in[2,4]$ candidates,

$$
T_k=T_{\min}\left(\frac{T_{\max}}{T_{\min}}\right)^{k/(K-1)}.
$$

Each duration is sampled at the midpoints of eight equal substeps for dynamic loading.
The rigid-grasp hypothesis sets supplied local relative contact velocities to zero;
this is a falsifiable modeling assumption, not a robot-kinematic proof.

## Acceptance gates

1. C17 layout consumer reports ABI v244 and fixed candidate/step bounds.
2. Generated durations equal the preregistered logarithmic spacing and are strictly
   increasing from exact $T_{\min}$ to exact $T_{\max}$.
3. Position law reaches $s(0)=0,s(1)=1$ with zero endpoint velocity/acceleration;
   finite-difference and analytic derivative fixtures agree within declared tolerance.
4. Translation, angular velocity, and angular acceleration samples match the analytic
   equations with SI units and declared world frame.
5. A gentle goal produces at least one viable generated trajectory and a bounded
   recommendation; a fast candidate may be physically excluded.
6. A demand for which every generated duration is nonviable produces abstention.
7. Increasing the duration reduces peak acceleration by the exact $T^{-2}$ scaling
   at matched normalized time; peak angular velocity scales as $T^{-1}$.
8. Common rigid rotation preserves duration generation, candidate scores,
   admissibility, and selected duration/candidate identity.
9. Zero displacement produces zero generated motion without NaN axis normalization.
10. Generated v242 requests and the nested v243 decision retain all input, template,
    state, candidate, analysis, and certificate identities.
11. Invalid duration bounds/count, non-finite goal, non-unit rotation axis when angle
    is nonzero, invalid contact/template state, weights, reserved fields, and aliasing
    fail atomically.
12. Deterministic replay, input immutability, strict MSVC tests, ABI v227–v244 chain,
    installed C17 consumer, and public-header parity pass.
13. Output explicitly denies robot kinematic feasibility, collision freedom,
    perception, controller/safety/hardware/deployment/runtime/execution authority.

## Claim boundary

The generated motion is a smooth rigid-object reference under an assumed maintained
grasp. It does not prove that a particular robot can realize the object trajectory,
that contacts actually have zero relative velocity, or that the swept object/robot is
collision-free. Those require embodiment kinematics, coupled contact feedback,
current observations, and an independent safety supervisor.
