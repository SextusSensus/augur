# Round 595 acceleration-aware dynamic grasp ABI: sealed progress

Status: sealed on 2026-08-17  
ABI: v240  
Package version: 1.99.0

ABI v240 extends the static force-aware grasp boundary with an instantaneous
Newton–Euler motion demand. For every declared applied-wrench scenario, it forms the
d'Alembert load

$$
f_{\mathrm{eff}}=f_e+mg-ma,
\qquad
\tau_{\mathrm{eff}}=\tau_e-I\alpha-\omega\times(I\omega),
$$

with all quantities expressed in the declared world frame at the object center of
mass, then delegates bounded polyhedral resistance and proposal generation to ABI
v238. The output retains the effective wrenches and complete nested force certificate.

The one-kilogram static-gravity fixture is stable at utilization
`0.20536142810444769`; free fall gives zero inertial utilization; excessive upward
acceleration and angular acceleration fail stability. A non-spherical inertia with
angular velocity produces the expected gyroscopic torque of `2`, and a common rigid
rotation preserves the result (`0.28566177024753048` in the moving fixture).

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v240 layout and physics tests: 2/2 passed.
- ABI v227/v237/v238/v239/v240 focused chain: 10/10 passed.
- Isolated installed-package C17 consumer builds and runs.
- All 239 installed public headers are byte-identical to source.
- ABI v240 header SHA-256:
  `D714556A1E73B93432EC20DABFCEAC935626786096C546EEBE8AC0E4A6C738AB`.

Zero mass, non-positive-definite inertia, frame mismatch, nested identity alteration,
non-finite kinematics, reserved fields, and output aliasing fail atomically. Replay is
deterministic and inputs remain immutable.

Score change: robot physics 63% -> 65% (+0.24 weighted), multi-object/contact
dynamics 41% -> 43% (+0.20), and verification 95% -> 96% (+0.07). Overall moves
from 59.93% to **60.44%** (public shorthand 60%). This numerical crossing does not
certify the formal 60% milestone: no external dataset has yet trained, evaluated,
exported, and deployed learned and hybrid models. Actual training remains 2%.

ABI v240 is an instantaneous rigid-body loading certificate. It does not prove
trajectory-wide stability, compliance, evolving slip, collision freedom, perception,
control, safety, hardware approval, deployment, execution, or training.
