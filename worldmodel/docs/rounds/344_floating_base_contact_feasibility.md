# Round 344: floating-base contact feasibility

## Result

Accepted: **PASS, 10/10 preregistered gates**. The canonical sealed artifact is
`data/round-344-floating-base-contact-feasibility.json`.

## Physical and mathematical result

ABI v14 computes the six-axis contact wrench required at a floating base origin
from Newton-Euler balance. It includes base mass, COM offset, rotated COM inertia,
gravity, translational/angular acceleration, gyroscopic torque, declared external
wrench, and a declared articulated-tree reaction contribution.

Each declared stable contact owns a local wrench `(fx, fy, fn, mx, my, mz)` in the
exact convex set

`fn in [0, fn_max]`, `sqrt(fx^2 + fy^2) <= mu fn`,
`|mx| <= hy fn`, `|my| <= hx fn`, and `|mz| <= kt fn`.

The native allocation-free solver performs exact Euclidean projection onto this
set. The projection reduces to a monotone one-dimensional convex derivative in
normal force. Deterministic projected gradient then minimizes squared six-axis
wrench-balance residual. Feasibility requires both solver convergence and the
declared balance tolerance; iteration exhaustion produces an explicit abstention.

Static single support, symmetric double support, free fall, and external-load
identities pass. Single-contact unilateral, circular-friction, COP, torsion, and
net-balance infeasibility are isolated. Twelve randomized two-contact fixtures
agree with an independent SLSQP constrained optimizer to maximum objective error
`2.3286e-7`. Static, double-support, and external-load balance residuals are
`8.0597e-10`, `5.5762e-10`, and `8.2255e-10`.

The first strengthened sealed run failed optimizer parity at `7.2276e-5` because
the declared 20,000-iteration budget stopped before the redundant two-contact
fixtures reached the required optimizer accuracy. The accepted reference fixtures
declare 200,000 iterations and reduce error to `2.3286e-7`; a separate one-step
fixture still proves fail-closed solver abstention. No cone, balance, or feasibility
threshold was relaxed.

ABI-v14 model/request/contact/result/summary sizes are
`264 / 272 / 184 / 128 / 208` bytes. Sampled median/p99 evaluation time is
`200.75 / 309.349 us`; this is not WCET.

## Claim boundary

This establishes wrench feasibility only for declared stable rigid contacts,
parameters, frames, and articulated reaction wrench. It does not infer that a
contact exists or persists; model compliance, impact, slip transitions, terrain
truth, actuator tracking, perception, middleware, WCET, hardware safety,
deployment, or authority. It remains proposal-only and runtime/hardware/execution
false.
