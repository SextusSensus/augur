# Round 543 live robust actuator-envelope feasibility: sealed evidence

Round 543 is sealed.

ABI v206 evaluates every ABI v205 torque/force demand over its complete current
velocity interval. For the validated monotone piecewise-linear actuator model, fixed
effort makes motor effort piecewise constant in motoring and regeneration regions and
motor speed affine in joint velocity. Interval endpoints plus included zero therefore
form an exact finite witness set. Zero is retained because its quadrant semantics
differ from either one-sided limit.

The evaluator covers signed transmission, efficiency, continuous and peak effort,
no-load speed, positive/negative effort-speed envelopes, quadrant masks, sample gaps,
and peak-duration exposure. Exposure accumulates once per time step if any admissible
velocity exceeds continuous effort. Torque/force translation into the sealed ABI v10
unit convention is dimension-directed, preventing the legacy raw force-code collision
from becoming a semantic comparison.

Adversarial tests cover positive and negative transmission, motoring/regeneration,
zero-crossing and one-sided intervals, exact speed boundaries, envelope and quadrant
failures, peak and duration failures, model/exposure permutations, missing and
duplicate models, stale exposure, unit collision, trailing data, substitution,
aliasing, and determinism. Two hundred deterministic generated intervals are compared
with dense 10,001-point numerical oracles, totaling 2,000,200 oracle evaluations.

Complete suites pass 229/229 on Windows and 230/230 on Ubuntu 24.04 Linux. Independent
installed consumers report ABI v206; all 205 installed public headers match source on
both platforms. Declared-model robust feasibility is not model truth, inverse-dynamics
necessity, calibration, collision safety, control, hardware, deployment, or execution
authority.
