# Round 607 plan: tracked-object observation to motion-hypothesis adapter

Status: preregistered before implementation

## Objective

Define a sensor-independent ingress contract that converts externally produced,
time-stamped tracked-object state into ABI v249 moving-sphere hypotheses with explicit
uncertainty. This lets camera, LiDAR, radar, tactile, simulation, or virtual-experience
front ends plug into the reasoning core without adding image/video processing to it.

## Mathematical contract

For observed center $p$, velocity $v$, position covariance $P_p$, velocity covariance
$P_v$, confidence level $1-\alpha$, and horizon $h$, construct a conservative radial
tube

$$
\rho(t)=r_0+\kappa_\alpha\sqrt{\lambda_{\max}(P_p)}+
t\,\kappa_\alpha\sqrt{\lambda_{\max}(P_v)}+r_{\mathrm{model}}(t),
$$

where every inflation term and provenance identity is declared. Invalid covariance,
unsupported confidence semantics, stale observations, or missing association lineage
must refuse rather than fabricate a hypothesis.

## Acceptance gates

1. ABI v252 C17 layout, strict build, install, metadata, and header parity.
2. Structured observation includes entity/track/source/frame IDs, timestamp, position,
   velocity, physical radius, covariance, confidence multiplier, and association
   lineage; inactive storage is zero.
3. Symmetric positive-semidefinite covariance is validated and its largest eigenvalue
   is independently reproduced for diagonal and correlated fixtures.
4. Output hypotheses exactly preserve nominal kinematics and conservatively inflate
   initial/growth uncertainty according to the declared equation.
5. Increasing covariance, confidence multiplier, physical radius, or model residual
   cannot shrink the resulting tube.
6. Observation/source permutation, common rigid-frame rotation, and time-origin
   translation preserve semantic hypotheses.
7. Duplicate entity/track IDs, stale/future timestamps, nonfinite/asymmetric/non-PSD
   covariance, unknown units/frames, missing lineage, and aliasing refuse atomically.
8. Generated hypotheses integrate into ABI v249 and can change ABI v251 revalidation
   from unchanged to revised/cancel in end-to-end fixtures.
9. Deterministic replay, immutability, pointer-independent identity, installed C17
   consumption, focused regression, metadata, and progress validation pass.
10. Claims remain false for raw perception, detection, association correctness,
    covariance calibration, sensor authenticity, learned prediction, safety,
    hardware, deployment, runtime, and execution authorization.

## Claim boundary

ABI v252 will adapt declared tracked-object estimates into the reasoning contract. It
will not process pixels or point clouds, decide that a track is correct, calibrate a
sensor, or prove that supplied uncertainty has real-world coverage.
